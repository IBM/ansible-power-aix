# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# Copyright (c) IBM
# SPDX-License-Identifier: Apache-2.0

# =============================================================================
# aix_errpt_monitor.py
#
# EDA Event Source Plugin — monitors the AIX system error log (errpt) on one
# or more remote AIX hosts over SSH and pushes new error entries into the
# ansible-rulebook event queue so EDA rules can react automatically.
#
# HOW IT WORKS (simple version):
#   1. On startup  → SSH into each AIX host, read the current error log,
#                    remember the newest entry seen (the "watermark").
#   2. Every N sec → SSH back in, ask AIX for entries since last poll,
#                    drop anything already seen, push the rest to EDA.
#   3. EDA rules   → fire Ansible playbooks based on severity / class.
# =============================================================================

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import paramiko  # pylint: disable=import-error

_logger = logging.getLogger("ibm.power_aix.aix_errpt_monitor")


# =============================================================================
# ANSIBLE DOCUMENTATION (used by ansible-doc and Galaxy)
# =============================================================================

DOCUMENTATION = r"""
---
name: aix_errpt_monitor
short_description: Monitor AIX error log (errpt) on remote hosts over SSH and emit events.
description:
  - Connects to one or more AIX hosts over SSH and polls the system error log via C(errpt).
  - Uses C(errpt) summary mode (no C(-a) flag) for efficient, line-by-line output.
  - Emits one event per new error log entry into the EDA event bus.
  - Deduplicates events using a per-host timestamp watermark so no entry is emitted twice.
  - Emits error events on connection/command failures so rules can alert.
version_added: 2.2.0
author:
  - AIX Development Team (@vivekpandeyibm)
notes:
  - "Requires SSH access from the rulebook runner to the target AIX hosts."
  - "Uses Paramiko for SSH — install it in the runner environment."
  - "Do NOT pass C(-a) to errpt — summary mode is required for correct parsing."
  - "The C(errdemon) daemon must be running on the AIX host."
  - "Watermark state is in-memory only — restarting ansible-rulebook resets it."
requirements:
  - "python >= 3.9"
  - "ansible-rulebook"
  - "paramiko"
options:
  hosts:
    description: List of AIX hosts to monitor. Each entry needs at least C(host).
    required: true
    type: list
    elements: dict
    suboptions:
      host:
        description: AIX hostname or IP address.
        required: true
        type: str
      username:
        description: SSH login username.
        required: false
        type: str
        default: root
      port:
        description: SSH port number.
        required: false
        type: int
        default: 22
      key_path:
        description: Path to the SSH private key file on the runner.
        required: false
        type: str
      password:
        description: SSH password. Used only when no key is provided.
        required: false
        type: str
      timeout:
        description: SSH connection timeout in seconds.
        required: false
        type: int
        default: 10
      known_hosts_file:
        description:
          - Path to the SSH known_hosts file used to verify the remote host key.
          - Defaults to C(~/.ssh/known_hosts).
          - Use C(ssh-keyscan <host> >> ~/.ssh/known_hosts) to add a host.
        required: false
        type: str
        default: "~/.ssh/known_hosts"
  interval:
    description: How often to poll errpt, in seconds.
    required: false
    type: int
    default: 60
  error_class:
    description:
      - Filter by error class. Passed to C(errpt -d).
      - Valid values — H (Hardware), S (Software), O (Operator), U (Undetermined).
      - Example C(H,S) returns hardware and software errors only.
    required: false
    type: str
  error_type:
    description:
      - Filter by error type. Passed to C(errpt -T).
      - Valid values — PERM, TEMP, PEND, PERF, INFO, UNKN.
      - Example C(PERM,TEMP) returns permanent and temporary errors only.
    required: false
    type: str
  include_labels:
    description:
      - Only return entries matching these errpt labels. Passed to C(errpt -J).
    required: false
    type: str
  exclude_labels:
    description:
      - Suppress entries matching these errpt labels. Passed to C(errpt -K).
    required: false
    type: str
  resource_names:
    description:
      - Filter by resource name. Passed to C(errpt -N).
      - For software errors, lists names of resources that detected the error.
      - For hardware errors, lists names of devices or system components.
        Note — this does NOT mean the component is faulty; it selects the
        diagnostic module used to analyse the error.
      - Values are the names exactly as shown in the RESOURCE_NAME column of errpt output.
      - Multiple names can be comma-separated — Example C(hdisk0,hdisk1).
      - Names with spaces must be quoted — Example C("proc0, mem0").
    required: false
    type: str
  resource_type:
    description:
      - Filter by resource type. Passed to C(errpt -R).
      - For hardware errors, this is the device type (e.g. C(disk), C(mem)).
      - For software errors, this is the LPP (Licensed Program Product) value.
      - Multiple types can be comma-separated — Example C(disk,cdrom).
    required: false
    type: str
  start_time:
    description:
      - Where to start reading the error log, in AIX format C(mmddHHMMyy).
      - If set, the first scan reads entries from this point onwards.
      - If not set, monitoring starts from right now.
      - Example C(0501090025) starts from May 1 09:00 year 25.
    required: false
    type: str
  min_severity:
    description:
      - Drop events below this severity level before they reach EDA rules.
      - Order is info < warning < critical.
      - Example C(warning) drops all info events.
    required: false
    type: str
    choices: [info, warning, critical]
  include_classes:
    description:
      - Only emit events whose class is in this list.
      - Example C(['H','S']) passes hardware and software errors only.
    required: false
    type: list
    elements: str
  exclude_classes:
    description:
      - Drop events whose class is in this list.
      - Example C(['O']) suppresses all operator messages.
    required: false
    type: list
    elements: str
  emit_initial:
    description:
      - If C(true), emit existing errpt entries as events on first startup.
      - If C(false), set the watermark silently and only emit new entries.
    required: false
    type: bool
    default: false
"""

EXAMPLES = r"""
- name: Monitor hardware and software errors — drop info noise
  hosts: localhost
  sources:
    - ibm.power_aix.aix_errpt_monitor:
        hosts:
          - host: "aix-lpar-01.example.com"
            username: "root"
            key_path: "/home/ansible/.ssh/id_rsa"
            timeout: 15
        interval: 60
        error_class: "H,S"
        min_severity: warning
        exclude_classes: ["O"]
        emit_initial: false
  rules:
    - name: React to critical hardware error
      condition: event.aix_errpt.severity == "critical" and event.aix_errpt.class == "H"
      action:
        run_playbook:
          name: playbooks/hardware_remediation.yml
          extra_vars:
            target_host: "{{ event.aix_errpt.host }}"
            identifier: "{{ event.aix_errpt.identifier }}"

    - name: Alert on monitoring failure (SSH down)
      condition: event.severity == "error" and event.source == "aix_errpt_monitor"
      action:
        run_playbook:
          name: playbooks/notify_admin.yml
          extra_vars:
            target_host: "{{ event.host }}"
            error_msg: "{{ event.error }}"

- name: Replay errors from a specific date
  hosts: localhost
  sources:
    - ibm.power_aix.aix_errpt_monitor:
        hosts:
          - host: "aix-lpar-01.example.com"
            username: "root"
            key_path: "/home/ansible/.ssh/id_rsa"
        interval: 60
        start_time: "0501090025"
        emit_initial: true
        min_severity: critical
        include_classes: ["H"]
"""

RETURN = r"""
aix_errpt:
  description: Emitted for every new errpt entry that passes all filters.
  type: dict
  returned: on new errpt entry
  contains:
    identifier:
      description: 8-character hex error identifier.
      type: str
    timestamp:
      description: AIX errpt timestamp in mmddHHMMyy format.
      type: str
    type:
      description: Single-character type code. P=PERM T=TEMP t=PEND F=PERF I=INFO U=UNKN.
      type: str
    severity:
      description: Human-readable severity — critical, warning, or info.
      type: str
    class:
      description: Single-character class code. H=Hardware S=Software O=Operator U=Undetermined.
      type: str
    resource_name:
      description: Device or component that logged the error.
      type: str
    description:
      description: Human-readable error text.
      type: str
    host:
      description: AIX host that produced the entry.
      type: str
    event_timestamp:
      description: UTC ISO 8601 time when the event was emitted by this plugin.
      type: str
error:
  description: SSH or command failure message. Only present when monitoring fails.
  type: str
  returned: on error
"""


# =============================================================================
# SEVERITY TABLES
# =============================================================================

# Used to compare severity levels numerically.
# Higher number = more severe.  "critical" > "warning" > "info"
SEVERITY_RANK: dict[str, int] = {
    "critical": 3,
    "warning": 2,
    "info": 1,
}

# Length of an AIX errpt timestamp (mmddHHMMyy) and number of fields in one
# errpt summary line (identifier, timestamp, type, class, resource, description).
_AIX_TS_LEN = 10
_ERRPT_FIELDS = 6

# AIX errpt outputs a single character for the error type.
# This table maps that character to the full AIX type name.
_TYPE_CODE_TO_NAME: dict[str, str] = {
    "P": "PERM",   # Permanent   — could not be recovered, most severe
    "T": "TEMP",   # Temporary   — recovered after retries
    "t": "PEND",   # Pending     — loss of device is imminent
    "F": "PERF",   # Performance — device degraded but still working
    "I": "INFO",   # Info        — not an error, just a log entry
    "U": "UNKN",   # Unknown     — severity cannot be determined
}


def _map_severity(error_type: str, error_class: str) -> str:
    """Convert AIX errpt type + class codes into a plain severity word.

    AIX gives us two single-character codes per error:
      type  (P/T/t/F/I/U) — how bad the error is
      class (H/S/O/U)     — what kind of component caused it

    We use BOTH to decide the final severity:
      critical → permanent hardware/software failure, or imminent device loss
      warning  → temporary failure, performance issue, or unknown severity
      info     → informational entries and all Operator messages

    Examples:
      P + H  → critical  (permanent hardware failure — disk crash)
      P + S  → critical  (permanent software failure)
      t + H  → critical  (device loss imminent)
      T + H  → warning   (temporary hardware error — recovered)
      F + S  → warning   (software performance degraded)
      I + S  → info      (informational log entry)
      P + O  → info      (operator message — always informational)

    """
    # Operator class is always informational, regardless of type
    if error_class == "O":
        return "info"

    full_type = _TYPE_CODE_TO_NAME.get(error_type, "")

    # Permanent hardware/software failure, or device loss imminent
    if full_type == "PEND" or (full_type == "PERM" and error_class in ("H", "S")):
        return "critical"

    # Temporary / performance / unknown errors.
    # PERM on Undetermined class — not confident enough to say critical.
    if full_type in ("PERM", "TEMP", "PERF", "UNKN"):
        return "warning"

    # INFO entries and any unrecognised type code
    return "info"


# =============================================================================
# SMALL HELPER FUNCTIONS
# =============================================================================

def get_current_timestamp() -> str:
    """Return the current UTC time as an ISO 8601 string.

    Example return value: '2026-05-01T10:23:44.123456+00:00'
    This is stamped onto every event so EDA rules know when it was emitted.
    """
    return datetime.now(timezone.utc).isoformat()


def get_poll_timestamp() -> str:
    """Return the Mac/runner local time in AIX errpt format (mmddHHMMyy).

    NOTE: This is kept only as a fallback.  The preferred function is
    get_aix_timestamp() which asks AIX for its own clock over SSH.
    Using the runner's clock risks timezone mismatch if the runner and
    the AIX host are in different timezones.
    """
    return datetime.now().astimezone().strftime("%m%d%H%M%y")


def get_aix_timestamp(ssh_client: paramiko.SSHClient) -> str:
    """Ask the AIX host for its own current time in errpt -s format (mmddHHMMyy).

    This is the correct way to build the -s window because errpt interprets
    the timestamp in AIX's local timezone.  If we use the runner's clock
    instead, a timezone difference between the Mac and AIX will push the
    -s argument into the future on AIX and errpt will return nothing.

    Runs: date +"%m%d%H%M%y"  on the remote AIX host over the open SSH session.
    Falls back to the runner's local clock if the command fails for any reason.
    """
    try:
        stdout = ssh_client.exec_command('date +"%m%d%H%M%y"')[1]
        result = stdout.read().decode(errors="ignore").strip()
        if result and len(result) == _AIX_TS_LEN and result.isdigit():
            return result
    except Exception:
        _logger.warning("Could not read AIX clock; using runner clock.", exc_info=True)
    # Fallback — runner local clock (may be wrong timezone but better than nothing)
    return datetime.now().astimezone().strftime("%m%d%H%M%y")


def load_ssh_key(key_path: str | None) -> paramiko.PKey | None:
    """Try to load an SSH private key from the given file path.

    Tries RSA format first, then ECDSA. Returns None if the file
    cannot be loaded — the caller will fall back to password auth.
    """
    if not key_path:
        return None
    try:
        return paramiko.RSAKey.from_private_key_file(key_path)
    except (paramiko.SSHException, OSError):
        try:
            return paramiko.ECDSAKey.from_private_key_file(key_path)
        except (paramiko.SSHException, OSError):
            return None


def create_ssh_client(host_info: dict[str, Any]) -> paramiko.SSHClient:
    """Open an SSH connection to an AIX host and return the connected client.

    Prefers key-based auth. Falls back to password if no key is provided.
    Raises OSError or paramiko.SSHException on failure — callers catch these.
    """
    client = paramiko.SSHClient()
    known_hosts = host_info.get("known_hosts_file", "~/.ssh/known_hosts")
    expanded = Path(known_hosts).expanduser()
    if expanded.exists():
        client.load_host_keys(str(expanded))
    else:
        _logger.warning(
            "known_hosts file not found at '%s'. "
            "All connections will be rejected. "
            "Run: ssh-keyscan %s >> %s",
            expanded, host_info["host"], expanded,
        )
    client.set_missing_host_key_policy(paramiko.RejectPolicy())

    private_key = load_ssh_key(host_info.get("key_path"))

    client.connect(
        hostname=host_info["host"],
        port=int(host_info.get("port", 22)),
        username=host_info.get("username", "root"),
        password=host_info.get("password") if not private_key else None,
        pkey=private_key,
        look_for_keys=False,
        allow_agent=True,
        timeout=int(host_info.get("timeout", 10)),
    )
    return client


def create_error_event(hostname: str, error_message: str) -> dict[str, Any]:
    """Build a standard error event dict for SSH or command failures.

    This is emitted to the EDA queue so rules can detect when a host
    is unreachable. The 'severity' is always 'error' so it is easy
    to match:  condition: event.severity == "error"
    """
    return {
        "timestamp": get_current_timestamp(),
        "host": hostname,
        "error": error_message,
        "source": "aix_errpt_monitor",
        "severity": "error",
    }


# =============================================================================
# ERRPT COMMAND BUILDER AND PARSER
# =============================================================================

def _normalize_list_arg(value: str) -> str:
    """Remove spaces around commas in a comma-separated argument string.

    Users sometimes write "mcproxy, errdemon" (comma + space) in YAML.
    AIX errpt treats the space as part of the name, so " errdemon" would
    not match "errdemon" and the filter would silently miss entries.

    This function turns "mcproxy, errdemon" → "mcproxy,errdemon" so AIX
    always receives clean, space-free names regardless of how the user
    typed the value in the rulebook.

    Examples:
        "hdisk0, hdisk1"    → "hdisk0,hdisk1"
        "PERM, TEMP"        → "PERM,TEMP"
        "mcproxy, errdemon" → "mcproxy,errdemon"
        "errdemon"          → "errdemon"          (single value, unchanged)

    """
    # Split on comma, strip whitespace from each item, rejoin with bare comma
    return ",".join(item.strip() for item in value.split(","))


def build_errpt_cmd(args: dict[str, Any], last_poll_time: str | None) -> str:
    """Build the errpt shell command with all user-configured filters.

    The command is run on the remote AIX host over SSH.
    All comma-separated list arguments are normalized (spaces around commas
    stripped) before being passed to AIX — see _normalize_list_arg().

    Args:
        args:           Plugin args from the rulebook YAML.
        last_poll_time: AIX mmddHHMMyy timestamp passed as -s to limit output
                        to entries after this time.  None = no time limit.

    Returns the complete command string, for example:
        errpt -s 0501102344 -d H,S -T PERM,TEMP -N hdisk0,hdisk1 -R disk

    """
    cmd = "errpt"

    if last_poll_time:
        cmd += f" -s {last_poll_time}"          # only entries after this time

    if args.get("error_class"):
        cmd += f" -d {_normalize_list_arg(args['error_class'])}"     # filter by class (H/S/O/U)

    if args.get("error_type"):
        cmd += f" -T {_normalize_list_arg(args['error_type'])}"      # filter by type (PERM/TEMP/...)

    if args.get("include_labels"):
        cmd += f" -J {_normalize_list_arg(args['include_labels'])}"  # whitelist specific labels

    if args.get("exclude_labels"):
        cmd += f" -K {_normalize_list_arg(args['exclude_labels'])}"  # blacklist specific labels

    if args.get("resource_names"):
        # -N: filter by resource name (RESOURCE_NAME column in errpt output).
        # For hardware errors — device or component name (e.g. hdisk0,hdisk1).
        # For software errors — name of the resource that detected the error.
        # AIX treats a space after a comma as part of the next name, so we
        # normalize first: "mcproxy, errdemon" → "mcproxy,errdemon"
        cmd += f" -N {_normalize_list_arg(args['resource_names'])}"

    if args.get("resource_type"):
        # -R: filter by resource type.
        # For hardware errors — device type (e.g. disk, mem, proc).
        # For software errors — LPP (Licensed Program Product) value.
        # Multiple types comma-separated (normalized — spaces stripped).
        cmd += f" -R {_normalize_list_arg(args['resource_type'])}"

    return cmd


def _ts_key(timestamp: str) -> int:
    """Turn an errpt timestamp (mmddHHMMyy) into a number that sorts by time.

    errpt puts the year LAST, so comparing the raw digits breaks at New Year:
      Dec 31 2026 23:59 -> "1231235926" -> 1231235926
      Jan  1 2027 00:01 -> "0101000127" ->  101000127   (looks OLDER — wrong)

    Moving the year to the front (yymmddHHMM) fixes the ordering:
      "1231235926" -> 2612312359
      "0101000127" -> 2701010001                       (newer — correct)

    Anything that is not exactly 10 characters is compared as before.
    """
    if len(timestamp) != _AIX_TS_LEN:
        return int(timestamp)
    return int(timestamp[8:10] + timestamp[0:8])


def parse_errpt_output(output: str, hostname: str) -> list[dict[str, Any]]:
    """Parse errpt summary-mode output into a list of event dicts.

    Each line of errpt summary output looks like:
        CB4A951F  0501102344  P  H  hdisk0  DISK OPERATION ERROR
        id        timestamp  type cls resource  description

    We split each line into exactly 6 parts (maxsplit=5 keeps the
    description together even if it contains spaces).

    Skips the header line and any malformed lines.
    Calls _map_severity() to add a human-readable 'severity' field to every entry.
    """
    entries = []

    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        parts = line.split(maxsplit=5)

        if parts[0] == "IDENTIFIER":    # skip the header row
            continue

        if len(parts) < _ERRPT_FIELDS:  # skip malformed / incomplete lines
            continue

        error_type = parts[2]
        error_class = parts[3]

        entries.append({
            "identifier": parts[0],
            "timestamp": parts[1],
            "type": error_type,
            "severity": _map_severity(error_type, error_class),
            "class": error_class,
            "resource_name": parts[4],
            "description": parts[5],
            "host": hostname,
            "event_timestamp": get_current_timestamp(),
        })

    return entries


def _should_emit(entry: dict[str, Any], args: dict[str, Any]) -> bool:
    """Return True if this entry should be sent to the EDA queue.

    Applies three optional filters in order:
      1. include_classes — only allow listed classes through
      2. exclude_classes — block listed classes
      3. min_severity    — block entries below the minimum severity level

    If no filters are configured all entries pass through.
    """
    error_class = entry.get("class", "")
    severity = entry.get("severity", "info")

    # 1. include_classes filter — entry class must be in the allowed list
    include_classes = args.get("include_classes", [])
    if include_classes and error_class not in include_classes:
        return False

    # 2. exclude_classes filter — entry class must NOT be in the blocked list
    exclude_classes = args.get("exclude_classes", [])
    if exclude_classes and error_class in exclude_classes:
        return False

    # 3. min_severity filter — entry rank must be >= configured minimum rank
    min_sev = args.get("min_severity")
    return not min_sev or SEVERITY_RANK.get(severity, 0) >= SEVERITY_RANK.get(min_sev, 0)


def run_errpt_on_host(
    ssh_client: paramiko.SSHClient,
    hostname: str,
    args: dict[str, Any],
    last_poll_time: str | None,
) -> list[dict[str, Any]]:
    """Run errpt on the remote AIX host and return parsed entries.

    Builds the command, executes it over SSH, reads stdout, and
    passes the raw output to parse_errpt_output().
    """
    cmd = build_errpt_cmd(args, last_poll_time)
    stdout = ssh_client.exec_command(cmd)[1]
    output = stdout.read().decode(errors="ignore").strip()
    return parse_errpt_output(output, hostname)


# =============================================================================
# CORE ASYNC FUNCTIONS — STARTUP SCAN AND POLL CYCLE
# =============================================================================

async def initial_scan(
    host_info: dict[str, Any],
    args: dict[str, Any],
    errpt_states: dict[str, Any],
    event_queue: asyncio.Queue,
    *,
    emit_initial: bool,
    start_time: str | None = None,
) -> None:
    """Run once per host at startup to set the watermark.

    What this does:
      - SSHes in and reads errpt (from start_time if given, else full log).
      - Records the newest timestamp seen as last_seen_ts (the watermark).
      - Records the current time as last_poll_time (used as -s by Cycle 1).
      - If emit_initial=True, pushes all found entries through _should_emit()
        and into the EDA queue.
      - If SSH fails, emits an error event and sets watermark to 0.

    The watermark ensures that once we have seen an entry, it is never
    emitted again — even if errpt returns it in a future poll.
    """
    hostname = host_info["host"]

    try:
        ssh_client = create_ssh_client(host_info)

        # Read errpt from start_time if the user gave one, otherwise full log
        entries = run_errpt_on_host(ssh_client, hostname, args, last_poll_time=start_time)

        # Set watermark to the newest timestamp we have seen.
        # If no entries were returned at all, start the watermark at 0.
        if entries:
            all_timestamps = [_ts_key(entry["timestamp"]) for entry in entries]
            max_ts = max(all_timestamps)
        else:
            max_ts = 0

        errpt_states[hostname] = {
            "last_seen_ts": max_ts,
            # Cycle 1 starts from RIGHT NOW on AIX's own clock — not start_time,
            # and not the runner's clock (which may be in a different timezone).
            "last_poll_time": get_aix_timestamp(ssh_client),
        }

        # Emit existing entries if the user asked for it
        if emit_initial:
            for entry in entries:
                if _should_emit(entry, args):
                    await event_queue.put({"aix_errpt": entry})

        ssh_client.close()

    except (OSError, paramiko.SSHException) as e:
        # SSH failed — tell EDA so a rule can alert on it
        _logger.exception("SSH connection failed for host '%s'", hostname)
        await event_queue.put(create_error_event(hostname, f"Initial connection failed: {e!s}"))
        errpt_states[hostname] = {
            "last_seen_ts": 0,
            "last_poll_time": get_poll_timestamp(),   # fallback — SSH is down so can't ask AIX
        }


async def monitor_host(
    host_info: dict[str, Any],
    args: dict[str, Any],
    errpt_states: dict[str, Any],
    event_queue: asyncio.Queue,
) -> None:
    """Run one poll cycle for a single AIX host.

    What this does every interval seconds:
      1. SSHes in and asks AIX for its own current time (current_poll_time).
         This is snapshotted BEFORE running errpt so no entries fall in a gap.
      2. Runs: errpt -s <previous_poll_time>
         AIX returns only entries logged after the previous poll started.
      3. Drops entries whose timestamp <= last_seen_ts (already emitted).
      4. Pushes remaining new entries through _should_emit() then to the queue.
      5. Advances last_seen_ts and last_poll_time for the next cycle.

    Why ask AIX for the time instead of using the runner's clock?
      errpt -s interprets the timestamp in AIX's local timezone.
      If the runner (Mac/Linux) is in a different timezone than AIX, using
      the runner's clock pushes -s into the future on AIX and errpt returns
      nothing.  Asking AIX guarantees the timestamp is always in AIX's zone.

    Why keep last_seen_ts as well as last_poll_time?
      errpt timestamps have no seconds — two errors in the same minute share
      the same timestamp.  The -s flag cannot tell them apart.
      last_seen_ts is the safety net that prevents same-minute duplicates.
    """
    hostname = host_info["host"]

    # Read current state for this host
    last_ts = errpt_states.get(hostname, {}).get("last_seen_ts", 0)
    previous_poll_time = errpt_states.get(hostname, {}).get("last_poll_time")

    try:
        ssh_client = create_ssh_client(host_info)

        # Ask AIX for its own current time BEFORE running errpt.
        # This becomes last_poll_time for the NEXT cycle.
        # We do this first so no entry logged during SSH setup falls in a gap.
        current_poll_time = get_aix_timestamp(ssh_client)

        # Ask AIX for entries since the previous poll started
        entries = run_errpt_on_host(ssh_client, hostname, args,
                                    last_poll_time=previous_poll_time)

        # Drop anything we have already emitted (same-minute duplicates).
        # Only keep entries whose timestamp is strictly newer than the watermark.
        new_entries = [
            entry for entry in entries
            if _ts_key(entry["timestamp"]) > last_ts
        ]

        # Push new entries to EDA (after class / severity filter)
        for entry in new_entries:
            if _should_emit(entry, args):
                await event_queue.put({"aix_errpt": entry})

        # Move watermark forward to the newest entry we just saw
        if new_entries:
            errpt_states[hostname]["last_seen_ts"] = max(
                _ts_key(e["timestamp"]) for e in new_entries
            )

        # Always slide the poll window forward — even if nothing was new
        errpt_states[hostname]["last_poll_time"] = current_poll_time

        ssh_client.close()

    except (OSError, paramiko.SSHException) as e:
        # SSH failed mid-monitoring — tell EDA so a rule can alert
        _logger.exception("SSH connection failed for host '%s'", hostname)
        await event_queue.put(create_error_event(hostname, str(e)))


# =============================================================================
# PLUGIN ENTRY POINT
# =============================================================================

async def main(queue: asyncio.Queue, args: dict[str, Any]) -> None:
    """Entry point called by ansible-rulebook when the rulebook starts.

    Steps:
      1. Validate that 'hosts' list is present.
      2. Run initial_scan() once per host to set watermarks.
      3. Loop forever — sleep N seconds, then poll every host.

    Args:
        queue: The EDA event queue. We put() events here and
               ansible-rulebook delivers them to the rule engine.
        args:  Everything the user wrote under the plugin name in the
               rulebook YAML, as a Python dict.

    """
    # ── Validate required args ──────────────────────────────────────────────
    host_list = args.get("hosts", [])
    if not host_list:
        msg = "AIXErrptMonitor: 'hosts' list is required."
        raise ValueError(msg)

    check_interval = int(args.get("interval", 60))
    emit_initial = bool(args.get("emit_initial", False))
    # start_time is optional — None means "start from right now"
    start_time: str | None = args.get("start_time") or None

    # ── Per-host state dict ─────────────────────────────────────────────────
    # Stores the watermark and last poll time for each host.
    # Each key is a host name; each value holds last_seen_ts (newest entry seen,
    # as a yymmddHHMM number) and last_poll_time (AIX mmddHHMMyy, used for -s).
    errpt_states: dict[str, Any] = {}

    # ── Step 1: Initial scan — run once per host on startup ─────────────────
    for host_info in host_list:
        await initial_scan(
            host_info, args, errpt_states, queue,
            emit_initial=emit_initial, start_time=start_time,
        )

    # ── Step 2: Poll loop — runs forever ────────────────────────────────────
    while True:
        await asyncio.sleep(check_interval)         # wait N seconds
        for host_info in host_list:
            await monitor_host(host_info, args, errpt_states, queue)
