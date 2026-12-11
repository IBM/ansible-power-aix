# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# Copyright (c) IBM
# SPDX-License-Identifier: Apache-2.0
# pylint: disable=duplicate-code

# =============================================================================
# aix_audit_events.py
#
# EDA Event Source Plugin — streams AIX audit records from one or more remote
# AIX hosts over SSH and pushes the requested audit events into the
# ansible-rulebook event queue so EDA rules can react automatically.
#
# HOW IT WORKS (simple version):
#   1. On startup  → SSH into each AIX host, check that auditing is running
#                    and that stream mode is enabled.
#   2. Streaming   → run "auditstream | auditpr -v" and parse each record
#                    (header line + indented tail lines) as it arrives.
#   3. EDA rules   → fire Ansible playbooks based on the audit event name.
#   4. On failure  → emit an error event, wait, then reconnect.
# =============================================================================

from __future__ import absolute_import, annotations, division, print_function
__metaclass__ = type

import asyncio
import contextlib
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import paramiko  # pylint: disable=import-error

_logger = logging.getLogger("ibm.power_aix.aix_audit_events")


# =============================================================================
# ANSIBLE DOCUMENTATION (used by ansible-doc and Galaxy)
# =============================================================================

DOCUMENTATION = r"""
---
name: aix_audit_events
short_description: Stream AIX audit events from AIX hosts over SSH and emit events.
description:
  - Connects to one or more AIX hosts over SSH and streams audit records in real time.
  - Runs C(auditstream | auditpr -v) on the host and parses each record into an event.
  - Emits only the audit events listed in C(events).
  - Emits error events on connection/command failures so rules can alert.
  - Reconnects automatically after a failure.
version_added: 2.4.0
author:
  - "Shreyansh Chamola (@schamola)"
notes:
  - "Requires network connectivity and SSH access from the rulebook runner to the target AIX hosts."
  - "Uses Paramiko for SSH; ensure the runner environment has the dependency installed."
  - "Auditing must be running on the host (C(audit start)) with C(streammode = on) in /etc/security/audit/config."
  - "The requested events must belong to an audit class assigned to the users whose actions should be seen."
  - "Records generated while the SSH connection is down are not replayed."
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
        description: SSH command timeout in seconds.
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
  events:
    description:
      - List of AIX audit event names to emit (for example C(USER_Change)).
      - Names must exist in /etc/security/audit/events on the host.
    required: true
    type: list
    elements: str
  audit_class:
    description:
      - Audit class passed to C(auditstream -c) so that only records of this class leave the kernel stream.
      - If not set, all audit classes are streamed and filtered by C(events) in the plugin.
    required: false
    type: str
  exclude_logins:
    description:
      - Login names whose events are dropped.
      - Use this for the account that runs remediation, so its own changes do not trigger rules again.
    required: false
    type: list
    elements: str
    default: []
  reconnect_interval:
    description: Seconds to wait before reconnecting after a failure.
    required: false
    type: int
    default: 30
"""

EXAMPLES = r"""
- name: Watch user account changes on AIX
  hosts: localhost
  sources:
    - ibm.power_aix.aix_audit_events:
        hosts:
          - host: "aix1.example.com"
            username: "root"
            key_path: "/home/user/.ssh/id_rsa"
        events:
          - USER_Create
          - USER_Change
          - USER_Remove
          - PASSWORD_Change
        audit_class: users
        exclude_logins:
          - ansible
  rules:
    - name: Alert on user attribute change
      condition: event.audit_event == "USER_Change"
      action:
        debug:
          msg: "{{ event.login_user }} ran {{ event.command }} on {{ event.host }}: {{ event.details }}"
"""

RETURN = r"""
timestamp:
  description: UTC timestamp in ISO 8601 format when the plugin received the record.
  type: str
  returned: always
host:
  description: Hostname/IP for which the event was generated.
  type: str
  returned: always
audit_event:
  description: AIX audit event name (for example USER_Change).
  type: str
  returned: when successful
login_user:
  description: Login name of the user who caused the event.
  type: str
  returned: when the audit record header could be parsed
status:
  description: Result of the audited action as printed by auditpr (for example OK or FAIL).
  type: str
  returned: when the audit record header could be parsed
audit_time:
  description: Time of the audit record as printed by auditpr (host local time).
  type: str
  returned: when the audit record header could be parsed
command:
  description: Command that caused the event.
  type: str
  returned: when the audit record header could be parsed
details:
  description: Event-specific tail printed by auditpr -v (format comes from /etc/security/audit/events).
  type: str
  returned: when successful
raw_header:
  description: Unparsed auditpr header line of the record.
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
source:
  description: Source identifier.
  type: str
  returned: always
"""


# =============================================================================
# CONSTANTS
# =============================================================================

# Audit event and class names, used to validate input before it reaches a shell command
NAME_PATTERN = re.compile(r"^[A-Za-z0-9_]+$")

# Default auditpr header: event, login, status, time, command [, wpar]
AUDITPR_HEADER_PATTERN = re.compile(
    r"^(?P<event>\S+)\s+(?P<login>\S+)\s+(?P<status>\S+)\s+"
    r"(?P<time>\w{3}\s+\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+\d{4})\s+"
    r"(?P<command>\S+)",
)

# Seconds without new output after which a buffered record is emitted
FLUSH_INTERVAL = 1.0


# =============================================================================
# SMALL HELPER FUNCTIONS
# =============================================================================

def get_current_timestamp() -> str:
    """Get current UTC timestamp in ISO 8601 format for event timestamping.

    Args:
        None

    Note:
        Uses timezone-aware datetime for consistency.

    Returns:
        str: ISO 8601 timestamp (e.g., '2026-04-01T06:54:42.123456+00:00')

    """
    return datetime.now(timezone.utc).isoformat()


def load_ssh_key(key_path: str | None) -> paramiko.PKey | None:
    """Load SSH private key from file for authentication to AIX hosts.

    Tries RSA format first, then ECDSA format.

    Args:
        key_path: Path to the private key file

    Note:
        Returns None if key cannot be loaded. Does not raise exceptions.

    Returns:
        paramiko.PKey or None: Loaded private key object, or None if failed

    """
    if not key_path:
        return None

    expanded_path = str(Path(key_path).expanduser())

    # Try RSA key
    try:
        return paramiko.RSAKey.from_private_key_file(expanded_path)
    except (paramiko.SSHException, OSError):
        # Try ECDSA if RSA fails
        try:
            return paramiko.ECDSAKey.from_private_key_file(expanded_path)
        except (paramiko.SSHException, OSError):
            return None


def create_ssh_client(host_info: dict[str, Any]) -> paramiko.SSHClient:
    """Create and establish SSH connection to a remote AIX host using Paramiko.

    Handles both key-based and password-based authentication.

    Args:
        host_info: Connection parameters (host, username, port, key_path, password, timeout)

    Note:
        Prefers key-based auth over password. Enables keepalive so a dead
        connection is detected on a quiet audit stream. Raises exceptions on failure.

    Returns:
        paramiko.SSHClient: Connected SSH client object

    """
    # Extract connection details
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
        _logger.warning(
            "known_hosts file not found at '%s'. "
            "All connections will be rejected by RejectPolicy. "
            "Run: ssh-keyscan %s >> %s",
            expanded,
            host_info.get("host", "TARGET_HOST"),
            expanded,
        )

    client.set_missing_host_key_policy(paramiko.RejectPolicy())

    # Load private key if provided
    private_key = load_ssh_key(key_path)

    # Connect to host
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

    # Detect dead connections while the stream is idle
    transport = client.get_transport()
    if transport is not None:
        transport.set_keepalive(30)

    return client


# =============================================================================
# REMOTE COMMANDS AND AUDIT RECORD PARSING
# =============================================================================

def run_command(ssh_client: paramiko.SSHClient, command: str) -> str:
    """Run a short command on the AIX host and return its output.

    Args:
        ssh_client: Active SSH connection to the AIX host
        command: Shell command to run

    Note:
        stderr is not returned; add 2>&1 to the command to include it.

    Returns:
        str: Command standard output, stripped

    """
    _stdin, stdout, _stderr = ssh_client.exec_command(command)
    return stdout.read().decode(errors="ignore").strip()


def check_audit_ready(ssh_client: paramiko.SSHClient) -> str | None:
    """Verify that AIX auditing is running and stream mode is enabled.

    Args:
        ssh_client: Active SSH connection to the AIX host

    Note:
        Only reads state; never starts auditing or changes the audit configuration.

    Returns:
        str or None: Error message if the host is not ready, otherwise None

    """
    status = run_command(ssh_client, "audit query 2>&1")
    if not re.search(r"auditing\s+(?:is\s+)?on", status, re.IGNORECASE):
        first_line = status.splitlines()[0] if status else "no output"
        return (
            "AIX auditing is not running. Configure /etc/security/audit/config "
            f"and run 'audit start'. 'audit query' returned: {first_line}"
        )

    stream_mode = run_command(
        ssh_client,
        "grep -E '^[[:space:]]*streammode[[:space:]]*=[[:space:]]*on' /etc/security/audit/config",
    )
    if not stream_mode:
        return (
            "AIX audit stream mode is off. Set 'streammode = on' in the start stanza "
            "of /etc/security/audit/config and restart auditing."
        )

    return None


def build_stream_command(audit_class: str | None) -> str:
    """Build the command that streams formatted audit records.

    Args:
        audit_class: Audit class to stream, or None for all classes

    Note:
        auditpr -v adds the event-specific tail lines under each record.

    Returns:
        str: Shell command for the AIX host

    """
    if audit_class:
        return f"auditstream -c {audit_class} | auditpr -v"
    return "auditstream | auditpr -v"


def parse_header(line: str) -> dict[str, Any] | None:
    """Parse an auditpr record header line.

    Title and separator lines are ignored. If the line does not match the
    expected column layout, only the event name is kept.

    Args:
        line: One line of auditpr output that does not start with whitespace

    Note:
        Returns None for lines that are not record headers.

    Returns:
        dict or None: Header fields (event, login, status, time, command, raw)

    """
    parts = line.split()
    if not parts or parts[0] == "event" or not NAME_PATTERN.match(parts[0]):
        return None

    match = AUDITPR_HEADER_PATTERN.match(line)
    if match:
        header = match.groupdict()
    else:
        header = {"event": parts[0], "login": None, "status": None, "time": None, "command": None}

    header["raw"] = line.strip()
    return header


def create_audit_event(
    hostname: str,
    header: dict[str, Any],
    tail_lines: list[str],
) -> dict[str, Any]:
    """Create a standardized event dictionary for an audit record.

    Args:
        hostname: Hostname or IP of the AIX system where the record was generated
        header: Parsed header from parse_header()
        tail_lines: Event-specific tail lines printed by auditpr -v

    Note:
        timestamp is the receive time; audit_time is the host's own record time.

    Returns:
        dict: Event with timestamp, host, audit fields and details

    """
    return {
        "timestamp": get_current_timestamp(),
        "host": hostname,
        "audit_event": header["event"],
        "login_user": header["login"],
        "status": header["status"],
        "audit_time": header["time"],
        "command": header["command"],
        "details": "\n".join(tail_lines),
        "raw_header": header["raw"],
        "source": "aix_audit_events",
    }


def create_error_event(hostname: str, error_message: str) -> dict[str, Any]:
    """Create a standardized event dictionary for error conditions.

    Allows EDA rules to detect and respond to monitoring failures.

    Args:
        hostname: Hostname or IP where the error occurred
        error_message: Description of the error that occurred

    Note:
        Always sets severity="error" for filtering in rules.

    Returns:
        dict: Event with timestamp, host, error, source, and severity

    """
    return {
        "timestamp": get_current_timestamp(),
        "host": hostname,
        "error": error_message,
        "source": "aix_audit_events",
        "severity": "error",
    }


# =============================================================================
# CORE ASYNC FUNCTIONS — STREAM READER AND RECONNECT LOOP
# =============================================================================

def read_stream_lines(
    channel: paramiko.Channel,
    loop: asyncio.AbstractEventLoop,
    line_queue: asyncio.Queue,
) -> None:
    """Read lines from the remote audit stream and hand them to the event loop.

    Runs in a worker thread because Paramiko reads block.

    Args:
        channel: SSH channel running the stream command
        loop: Event loop that owns line_queue
        line_queue: Queue receiving each line, then None when the stream ends

    Note:
        Closing the channel ends the read and the thread.

    Returns:
        None

    """
    try:
        for raw_line in channel.makefile("rb"):
            line = raw_line.decode(errors="ignore").rstrip("\r\n")
            loop.call_soon_threadsafe(line_queue.put_nowait, line)
    except (OSError, paramiko.SSHException):
        _logger.exception("Audit stream read failed")
    finally:
        # RuntimeError: event loop already closed during shutdown
        with contextlib.suppress(RuntimeError):
            loop.call_soon_threadsafe(line_queue.put_nowait, None)


async def emit_record(
    hostname: str,
    header: dict[str, Any] | None,
    tail_lines: list[str],
    config: dict[str, Any],
    event_queue: asyncio.Queue,
) -> None:
    """Emit a buffered audit record if it is one of the requested events.

    Args:
        hostname: Hostname or IP of the AIX system
        header: Parsed header of the buffered record, or None if nothing is buffered
        tail_lines: Event-specific tail lines of the buffered record
        config: Plugin settings (events, exclude_logins)
        event_queue: Queue for emitting events to the rulebook

    Returns:
        None (emits events to queue)

    """
    if header is None:
        return
    if header["event"] in config["events"] and header["login"] not in config["exclude_logins"]:
        await event_queue.put(create_audit_event(hostname, header, tail_lines))


async def stream_host_events(
    ssh_client: paramiko.SSHClient,
    hostname: str,
    config: dict[str, Any],
    event_queue: asyncio.Queue,
) -> None:
    """Stream audit records from one AIX host and emit them as events.

    Each record is a header line followed by indented tail lines. A record is
    emitted when the next header arrives or when the stream goes quiet.

    Args:
        ssh_client: Active SSH connection to the AIX host
        hostname: Hostname or IP of the AIX system
        config: Plugin settings (events, audit_class, exclude_logins)
        event_queue: Queue for emitting events to the rulebook

    Note:
        Returns when the remote stream ends. Async function using await.

    Returns:
        None (emits events to queue)

    """
    # A pseudo-terminal keeps auditpr output line-buffered and stops the remote
    # pipeline when the connection drops
    channel = ssh_client.get_transport().open_session()
    channel.get_pty(width=512)
    channel.exec_command(build_stream_command(config["audit_class"]))

    loop = asyncio.get_running_loop()
    line_queue: asyncio.Queue = asyncio.Queue()
    reader = asyncio.ensure_future(asyncio.to_thread(read_stream_lines, channel, loop, line_queue))

    # Record being buffered: its parsed header and its tail lines
    current_header: dict[str, Any] | None = None
    current_tail: list[str] = []

    try:
        while True:
            try:
                line = await asyncio.wait_for(line_queue.get(), timeout=FLUSH_INTERVAL)
            except asyncio.TimeoutError:  # noqa: UP041  # not builtin TimeoutError before Python 3.11
                # Stream is quiet: emit the buffered record now
                await emit_record(hostname, current_header, current_tail, config, event_queue)
                current_header, current_tail = None, []
                continue

            # Stream ended
            if line is None:
                await emit_record(hostname, current_header, current_tail, config, event_queue)
                break

            # Tail line of the current record
            if line[:1].isspace():
                if current_header is not None and line.strip():
                    current_tail.append(line.strip())
                continue

            # New record header (title and separator lines return None)
            header = parse_header(line)
            if header is not None:
                await emit_record(hostname, current_header, current_tail, config, event_queue)
                current_header, current_tail = header, []
    finally:
        channel.close()
        await reader


async def monitor_host(
    host_info: dict[str, Any],
    config: dict[str, Any],
    event_queue: asyncio.Queue,
) -> None:
    """Keep an audit stream open to a single host, reconnecting after failures.

    Creates SSH connection, checks audit readiness, streams events, and handles errors.

    Args:
        host_info: Connection parameters for the host
        config: Plugin settings (events, audit_class, exclude_logins, reconnect_interval)
        event_queue: Queue for emitting events to the rulebook

    Note:
        Emits error events on connection or command failures. Runs indefinitely.

    Returns:
        None (emits events to queue)

    """
    hostname = host_info["host"]

    while True:
        ssh_client = None
        try:
            # Connect to host
            ssh_client = await asyncio.to_thread(create_ssh_client, host_info)

            # Check that auditing can deliver records
            error = await asyncio.to_thread(check_audit_ready, ssh_client)
            if error:
                _logger.error("Host '%s' not ready: %s", hostname, error)
                await event_queue.put(create_error_event(hostname, error))
            else:
                _logger.info("Streaming audit events from host '%s'", hostname)
                await stream_host_events(ssh_client, hostname, config, event_queue)
                await event_queue.put(create_error_event(hostname, "Audit stream ended; reconnecting."))

        except (OSError, paramiko.SSHException) as e:
            # Emit error event
            _logger.exception("SSH connection failed for host '%s'", hostname)
            await event_queue.put(create_error_event(hostname, str(e)))

        finally:
            # Close connection
            if ssh_client is not None:
                ssh_client.close()

        # Wait before reconnecting
        await asyncio.sleep(config["reconnect_interval"])


async def main(queue: asyncio.Queue, args: dict[str, Any]) -> None:
    """Serve as main entry point for AIX Audit Events event source plugin.

    Starts one audit stream per host and runs until the rulebook stops.

    Args:
        queue: Event queue provided by ansible-rulebook
        args: Configuration parameters (hosts, events, audit_class, exclude_logins, reconnect_interval)

    Note:
        Validates required args. Event and class names are checked before use in shell commands.

    Returns:
        None (runs indefinitely, emitting events to queue)

    """
    # Get configuration
    host_list = args.get("hosts", [])
    if not host_list:
        msg = "AIXAuditEvents: 'hosts' list is required."
        raise ValueError(msg)

    event_list = args.get("events", [])
    if not event_list:
        msg = "AIXAuditEvents: 'events' list is required."
        raise ValueError(msg)

    for event_name in event_list:
        if not NAME_PATTERN.match(str(event_name)):
            msg = f"AIXAuditEvents: invalid audit event name '{event_name}'."
            raise ValueError(msg)

    audit_class = args.get("audit_class")
    if audit_class and not NAME_PATTERN.match(str(audit_class)):
        msg = f"AIXAuditEvents: invalid audit class name '{audit_class}'."
        raise ValueError(msg)

    config = {
        "events": set(event_list),
        "audit_class": audit_class,
        "exclude_logins": set(args.get("exclude_logins") or []),
        "reconnect_interval": int(args.get("reconnect_interval", 30)),
    }

    # One stream per host
    await asyncio.gather(*(monitor_host(host_info, config, queue) for host_info in host_list))
