# Copyright (c) 2024, IBM Corporation
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: Apache-2.0

"""EDA Event Source Plugin — Watch failed login attempts of AIX users over SSH."""


from __future__ import annotations

import asyncio
import contextlib
from datetime import datetime, timezone

try:
    from datetime import UTC
except ImportError:
    UTC = timezone.utc  # type: ignore[attr-defined]

import logging
from pathlib import Path
import re
import shlex
from typing import Any

import paramiko

logger = logging.getLogger("ibm.power_aix.aix_failed_login_watch")

DOCUMENTATION = r"""
---
name: aix_failed_login_watch
short_description: Watch failed login attempts of AIX users over SSH and emit events.
description:
  - Connects to one or more AIX hosts over SSH and polls the failed login information AIX keeps for each user.
  - Runs C(lsuser -R files -C) to read C(unsuccessful_login_count), C(time_last_unsuccessful_login),
    C(tty_last_unsuccessful_login), C(host_last_unsuccessful_login), C(loginretries) and C(account_locked).
  - Emits an event when the failed login count of a user increases, or when the time of the last failed login changes.
  - Emits error events on connection/command failures so rules can alert.
  - It uses the same command and the same field names as the M(ibm.power_aix.failed_logins) module,
    so a rule can pass the user name of an event to a playbook that uses that module.
version_added: 2.4.0
author:
  - AIX Development Team (@nitismis)
notes:
  - "Requires network connectivity and SSH access from the rulebook runner to the target AIX hosts."
  - "The SSH user must be able to read the security attributes of the users, typically root."
  - "A rejected SSH login is itself a failed login on the monitored host and counts against C(loginretries) of the SSH user.
    After an authentication failure the plugin emits one error event and stops polling that host. Connection errors
    (network down, timeout) are retried at every interval."
  - "Uses Paramiko for SSH; ensure the runner environment has the dependency installed."
  - "The first successful poll of a host only records the current state. Failures that happened before it are not reported
    unless I(emit_initial) is true."
  - "AIX keeps only the last failed attempt of each user. If several failures from different sources happen between
    two polls, the event shows the tty and host of the last one and I(new_failures) shows how many were counted."
  - "AIX locks a user out of logins when the failed login count reaches C(loginretries). This does not set
    C(account_locked). Use I(retries_exceeded) in rules to detect the lockout."
requirements:
  - "python >= 3.9"
  - "ansible-rulebook"
  - "paramiko"
options:
  hosts:
    description:
      - List of host connection dictionaries.
      - Each entry must include C(host) and may include authentication fields.
    required: true
    type: list
    elements: dict
    suboptions:
      host:
        description: Target AIX host (hostname/IP).
        required: true
        type: str
      username:
        description: SSH username.
        required: false
        type: str
        default: root
      port:
        description: SSH port.
        required: false
        type: int
        default: 22
      key_path:
        description: Path to private key file (on the rulebook runner).
        required: false
        type: str
      password:
        description: SSH password (used if key is not provided/usable).
        required: false
        type: str
      timeout:
        description: SSH connect and command timeout in seconds.
        required: false
        type: int
        default: 10
      known_hosts_file:
        description:
          - Path to the SSH known_hosts file for strict host key verification.
          - If not provided, defaults to C(~/.ssh/known_hosts).
          - The target host key must exist in this file before connecting.
          - Use C(ssh-keyscan <host> >> ~/.ssh/known_hosts) to add a host key.
        required: false
        type: str
        default: ~/.ssh/known_hosts
  interval:
    description: Seconds between checks (applies to the poll loop).
    required: false
    type: int
    default: 30
  threshold:
    description:
      - Emit events only for users whose failed login count is greater than or equal to this value.
      - Must be 1 or greater.
    required: false
    type: int
    default: 1
  users:
    description:
      - List of user names to watch.
      - If not specified, all users are watched.
    required: false
    type: list
    elements: str
  load_module:
    description: Registry (C(lsuser -R)) the users are read from.
    required: false
    type: str
    choices: [files, LDAP]
    default: files
  emit_initial:
    description:
      - If C(true), emit an event with I(action=initial) at startup for every user that already has at least I(threshold) failed logins.
      - If C(false), only emit events for failures that happen after startup.
    required: false
    type: bool
    default: false
"""

EXAMPLES = r"""
- name: Alert on repeated failed logins on AIX
  hosts: localhost
  sources:
    - ibm.power_aix.aix_failed_login_watch:
        hosts:
          - host: "aix1.example.com"
            username: "root"
            key_path: "/home/user/.ssh/id_rsa"
        interval: 30
        threshold: 3
  rules:
    - name: Account is locked out by failed logins
      condition: event.retries_exceeded is defined and event.retries_exceeded == true
      action:
        debug:
          msg: "{{ event.user }} on {{ event.host }} is locked out after {{ event.count }} failed logins from {{ event.remote_host }}"

- name: Run a playbook when someone keeps failing from the same place
  hosts: localhost
  sources:
    - ibm.power_aix.aix_failed_login_watch:
        hosts:
          - host: "aix1.example.com"
            key_path: "/home/user/.ssh/id_rsa"
        threshold: 5
  rules:
    - name: Possible brute force
      condition: event.action == "failed_login"
      throttle:
        once_within: 15 minutes
        group_by_attributes:
          - event.host
          - event.user
      action:
        run_playbook:
          name: playbooks/handle_failed_logins.yml
"""

RETURN = r"""
timestamp:
  description: UTC timestamp in ISO 8601 format.
  type: str
  returned: always
host:
  description: Hostname/IP of the monitored AIX host.
  type: str
  returned: always
source:
  description: Source identifier (C(aix_failed_login_watch)).
  type: str
  returned: always
action:
  description: Type of event, C(failed_login) or C(initial).
  type: str
  returned: when successful
user:
  description: User name.
  type: str
  returned: when successful
count:
  description: Number of consecutive failed logins since the last successful login.
  type: int
  returned: when successful
previous_count:
  description: Count seen at the previous poll.
  type: int
  returned: when action is failed_login
new_failures:
  description: Failures counted since the previous poll. When the count was reset in between, it is the new count.
  type: int
  returned: when action is failed_login
loginretries:
  description: Failed logins allowed before AIX refuses logins of the user. C(0) means unlimited.
  type: int
  returned: when successful
locked:
  description: Whether C(account_locked) is set (administrative lock).
  type: bool
  returned: when successful
retries_exceeded:
  description: Whether C(loginretries) is greater than 0 and I(count) has reached it. AIX refuses logins of the user in that case.
  type: bool
  returned: when successful
last_attempt:
  description: Time of the last failed login as an ISO 8601 UTC timestamp.
  type: str
  returned: when successful
last_attempt_epoch:
  description: Time of the last failed login in seconds since the epoch.
  type: int
  returned: when successful
tty:
  description: Terminal of the last failed login.
  type: str
  returned: when successful
remote_host:
  description: Remote host of the last failed login.
  type: str
  returned: when successful
error:
  description: Error message if monitoring failed for the host.
  type: str
  returned: on error
severity:
  description: Severity of error events.
  type: str
  returned: on error
"""

SOURCE_NAME = "aix_failed_login_watch"

ATTRIBUTES = [
    "unsuccessful_login_count",
    "time_last_unsuccessful_login",
    "tty_last_unsuccessful_login",
    "host_last_unsuccessful_login",
    "loginretries",
    "account_locked",
]

# 'lsuser -C' writes each colon inside a value as '#!:' (so the IPv6 host '::1' is '#!:#!:1').
# A separator colon is therefore any colon that is not preceded by '#!'.
COLON_ESCAPE = "#!:"
FIELD_SEPARATOR = re.compile(r"(?<!#!):")
TRUE_VALUES = ("true", "yes", "always")
USER_NAME = re.compile(r"^[A-Za-z0-9_.$@-]+$")


def get_current_timestamp() -> str:
    """Get current UTC timestamp in ISO 8601 format for event timestamping."""
    return datetime.now(UTC).isoformat()


def to_int(value: object) -> int:
    """Return value as int, or 0 if it is empty or not numeric."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def to_iso(epoch: int) -> str:
    """Return an ISO 8601 UTC timestamp for epoch seconds, or '' if epoch is 0."""
    if not epoch:
        return ""
    return datetime.fromtimestamp(epoch, tz=UTC).isoformat()


def parse_lsuser(stdout: str) -> list[dict[str, str]]:
    """Parse 'lsuser -C' output into a list of dicts {attribute: value}, one per user.

    A header line such as '#name:loginretries:account_locked' applies to
    the user lines that follow it.
    """
    header = None
    users = []
    for line in stdout.splitlines():
        if not line.strip():
            continue
        if line.startswith("#"):
            header = line.lstrip("#").split(":")
        elif header:
            values = [v.replace(COLON_ESCAPE, ":") for v in FIELD_SEPARATOR.split(line)]
            # pad so that a short line cannot raise IndexError
            values += [""] * (len(header) - len(values))
            users.append(dict(zip(header, values, strict=False)))
    return users


def build_entry(record: dict[str, str]) -> dict[str, Any]:
    """Build the entry of one user from a parsed lsuser record."""
    count = to_int(record.get("unsuccessful_login_count"))
    retries = to_int(record.get("loginretries"))
    epoch = to_int(record.get("time_last_unsuccessful_login"))
    return {
        "user": record["name"],
        "count": count,
        "loginretries": retries,
        "locked": record.get("account_locked", "").strip().lower() in TRUE_VALUES,
        "retries_exceeded": 0 < retries <= count,
        "last_attempt": to_iso(epoch),
        "last_attempt_epoch": epoch,
        "tty": record.get("tty_last_unsuccessful_login", ""),
        "remote_host": record.get("host_last_unsuccessful_login", ""),
    }


def build_command(users: list[str] | None, load_module: str) -> str:
    """Build the lsuser command line. User names are validated and quoted."""
    for name in users or []:
        if not USER_NAME.match(name):
            msg = f"AIXFailedLoginWatch: invalid user name '{name}'."
            raise ValueError(msg)
    target = ",".join(users) if users else "ALL"
    return "/usr/sbin/lsuser " + shlex.join(["-R", load_module, "-C", "-a", *ATTRIBUTES, target])


def create_event(
    hostname: str,
    entry: dict[str, Any],
    action: str,
    previous_count: int | None = None,
) -> dict[str, Any]:
    """Create a standardized event dictionary for a user with failed logins."""
    event = {
        "timestamp": get_current_timestamp(),
        "host": hostname,
        "action": action,
        "source": SOURCE_NAME,
        **entry,
    }
    if previous_count is not None:
        event["previous_count"] = previous_count
        cur_cnt = entry["count"]
        event["new_failures"] = cur_cnt - previous_count if cur_cnt > previous_count else cur_cnt
    return event


def create_error_event(hostname: str, error_message: str) -> dict[str, Any]:
    """Create a standardized event dictionary for error conditions."""
    return {
        "timestamp": get_current_timestamp(),
        "host": hostname,
        "error": error_message,
        "source": SOURCE_NAME,
        "severity": "error",
    }


def detect_events(
    hostname: str,
    entries: list[dict[str, Any]],
    previous: dict[str, dict[str, int]] | None,
    threshold: int,
    *,
    emit_initial: bool,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, int]]]:
    """Compare the current entries with the state of the previous poll.

    Args:
        hostname: Monitored host.
        entries: Entries built from the current lsuser output.
        previous: State of previous poll {user: {count, epoch}}, or None for first poll.
        threshold: Minimum failed login count to emit an event.
        emit_initial: Emit "initial" events on the first poll.

    Note:
        A failed login is detected when count increased, or time of last failed login changed
        (the count may have been reset by a successful login in between).

    Returns:
        tuple: (events, new state)

    """
    events = []
    state = {}
    for entry in entries:
        user = entry["user"]
        count = entry["count"]
        epoch = entry["last_attempt_epoch"]
        state[user] = {"count": count, "epoch": epoch}

        if previous is None:
            if emit_initial and count >= threshold:
                events.append(create_event(hostname, entry, "initial"))
            continue

        before = previous.get(user, {"count": 0, "epoch": 0})
        failed = count > before["count"] or (epoch > 0 and epoch != before["epoch"])
        if failed and count >= threshold:
            events.append(create_event(hostname, entry, "failed_login", before["count"]))
    return events, state


def load_ssh_key(key_path: str | None) -> paramiko.PKey | None:
    """Load SSH private key from file. Tries RSA, ECDSA and Ed25519."""
    if not key_path:
        return None
    for key_class in (paramiko.RSAKey, paramiko.ECDSAKey, paramiko.Ed25519Key):
        with contextlib.suppress(paramiko.SSHException, OSError):
            return key_class.from_private_key_file(key_path)
    return None


def create_ssh_client(host_info: dict[str, Any]) -> paramiko.SSHClient:
    """Create and establish SSH connection to remote AIX host with strict host key checking."""
    hostname = host_info["host"]
    username = host_info.get("username", "root")
    port = int(host_info.get("port", 22))
    key_path = host_info.get("key_path")
    password = host_info.get("password")
    timeout = int(host_info.get("timeout", 10))

    client = paramiko.SSHClient()

    # Load known_hosts for strict host key verification
    known_hosts = host_info.get("known_hosts_file", "~/.ssh/known_hosts")
    expanded = Path(known_hosts).expanduser()
    if expanded.exists():
        client.load_host_keys(str(expanded))
    else:
        logger.warning(
            "known_hosts file not found at '%s'. "
            "All connections will be rejected by RejectPolicy. "
            "Run: ssh-keyscan %s >> %s",
            expanded,
            hostname,
            expanded,
        )

    client.set_missing_host_key_policy(paramiko.RejectPolicy())

    private_key = load_ssh_key(key_path)

    client.connect(
        hostname,
        port=port,
        username=username,
        password=password if not private_key else None,
        pkey=private_key,
        look_for_keys=False,
        allow_agent=True,
        timeout=timeout,
    )

    return client


def run_remote_command(host_info: dict[str, Any], command: str) -> str:
    """Run command on AIX host and return stdout. Raises RuntimeError if exit code != 0."""
    timeout = int(host_info.get("timeout", 10))
    client = create_ssh_client(host_info)
    try:
        _stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
        output = stdout.read().decode(errors="ignore")
        error = stderr.read().decode(errors="ignore")
        rc = stdout.channel.recv_exit_status()
    finally:
        client.close()

    if rc != 0:
        msg = f"lsuser failed with rc={rc}: {error.strip()}"
        raise RuntimeError(msg)
    return output


async def poll_host(
    host_info: dict[str, Any],
    command: str,
    threshold: int,
    states: dict[str, Any],
    event_queue: asyncio.Queue,
    *,
    emit_initial: bool,
) -> bool:
    """Poll a single host once, emit events for new failed logins, and update the stored state.

    Emits an error event, and keeps the previous state, if the host cannot be read.

    Note:
        A rejected SSH login is itself a failed login on the monitored host. Retrying it
        every interval counts against loginretries, so polling of the host must stop.

    Returns:
        bool: False if the host must not be polled again (auth failed), otherwise True

    """
    hostname = host_info["host"]

    try:
        output = await asyncio.to_thread(run_remote_command, host_info, command)
    except paramiko.AuthenticationException as e:
        msg = (
            f"{e} Polling of this host is stopped to avoid locking the SSH user out "
            "with repeated failed logins."
        )
        logger.exception("Polling host '%s' failed: %s", hostname, msg)
        await event_queue.put(create_error_event(hostname, msg))
        return False
    except (OSError, paramiko.SSHException, RuntimeError) as e:
        logger.exception("Polling host '%s' failed", hostname)
        await event_queue.put(create_error_event(hostname, str(e)))
        return True

    entries = [build_entry(r) for r in parse_lsuser(output)]
    if not entries:
        # Never replace state with empty one, or failure reported again at next poll
        await event_queue.put(create_error_event(hostname, "lsuser returned no users"))
        return True

    events, states[hostname] = detect_events(
        hostname, entries, states.get(hostname), threshold, emit_initial=emit_initial,
    )
    for event in events:
        await event_queue.put(event)
    return True


async def main(queue: asyncio.Queue, args: dict[str, Any]) -> None:
    """Serve as main entry point for the AIX Failed Login Watch event source plugin.

    Args:
        queue: Event queue provided by ansible-rulebook
        args: Configuration parameters (hosts, interval, threshold,
            users, load_module, emit_initial)

    Note:
        Runs an infinite loop with asyncio.sleep between polls. Validates required args.

    Returns:
        None (runs indefinitely, emitting events to queue)

    """
    host_list = args.get("hosts", [])
    if not host_list:
        msg = "AIXFailedLoginWatch: 'hosts' list is required."
        raise ValueError(msg)

    check_interval = int(args.get("interval", 30))
    threshold = int(args.get("threshold", 1))
    if threshold < 1:
        msg = "AIXFailedLoginWatch: 'threshold' must be 1 or greater."
        raise ValueError(msg)

    load_module = args.get("load_module", "files")
    if load_module not in ("files", "LDAP"):
        msg = "AIXFailedLoginWatch: 'load_module' must be 'files' or 'LDAP'."
        raise ValueError(msg)

    emit_initial = bool(args.get("emit_initial", False))
    command = build_command(args.get("users"), load_module)

    # Storage for user states: {hostname: {user: {count, epoch}}}
    states = {}
    active_hosts = list(host_list)

    while active_hosts:
        results = await asyncio.gather(
            *(
                poll_host(h, command, threshold, states, queue, emit_initial=emit_initial)
                for h in active_hosts
            ),
        )
        active_hosts = [
            h for h, keep_polling in zip(active_hosts, results, strict=False) if keep_polling
        ]
        if active_hosts:
            await asyncio.sleep(check_interval)

    logger.error("No host can be polled any more, the event source stops.")


if __name__ == "__main__":
    import argparse
    import getpass
    import json

    class MockQueue:
        """Print events instead of sending them to ansible-rulebook."""

        async def put(self, event: dict[str, Any]) -> None:
            """Print the event."""
            print(json.dumps(event), flush=True)  # noqa: T201

    parser = argparse.ArgumentParser(
        description="Run aix_failed_login_watch outside of ansible-rulebook.",
    )
    parser.add_argument("--host", required=True)
    parser.add_argument("--username", default="root")
    parser.add_argument("--key-path")
    parser.add_argument("--ask-pass", action="store_true", help="Prompt for the SSH password")
    parser.add_argument("--known-hosts-file", default="~/.ssh/known_hosts")
    parser.add_argument(
        "--timeout", type=int, default=10, help="SSH connect and command timeout in seconds",
    )
    parser.add_argument("--interval", type=int, default=10)
    parser.add_argument("--threshold", type=int, default=1)
    parser.add_argument("--emit-initial", action="store_true")
    cli = parser.parse_args()

    host = {
        "host": cli.host,
        "username": cli.username,
        "known_hosts_file": cli.known_hosts_file,
        "timeout": cli.timeout,
    }
    if cli.key_path:
        host["key_path"] = cli.key_path
    if cli.ask_pass:
        host["password"] = getpass.getpass("SSH password: ")

    logging.basicConfig(level=logging.INFO)
    asyncio.run(
        main(
            MockQueue(),  # type: ignore[arg-type]
            {
                "hosts": [host],
                "interval": cli.interval,
                "threshold": cli.threshold,
                "emit_initial": cli.emit_initial,
            },
        ),
    )
