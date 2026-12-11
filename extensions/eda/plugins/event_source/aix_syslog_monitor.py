# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# Copyright (c) IBM
# SPDX-License-Identifier: Apache-2.0

# =============================================================================
# aix_syslog_monitor.py
#
# EDA Event Source Plugin — monitors the AIX syslog file on one or more
# remote AIX hosts over SSH and pushes new log entries into the
# ansible-rulebook event queue so EDA rules can react automatically.
#
# HOW IT WORKS (simple version):
#   1. On startup  -> SSH into each AIX host, read the syslog file,
#                     remember how many bytes have been read (the "watermark").
#   2. Every N sec -> SSH back in, read only the NEW bytes since last poll,
#                     parse each new line, push matching entries to EDA.
#   3. EDA rules   -> fire Ansible playbooks based on severity / facility.
#
# =============================================================================

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import asyncio
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import paramiko  # pylint: disable=import-error

_logger = logging.getLogger("ibm.power_aix.aix_syslog_monitor")


# =============================================================================
# ANSIBLE DOCUMENTATION (used by ansible-doc and Galaxy)
# =============================================================================

DOCUMENTATION = r"""
---
name: aix_syslog_monitor
short_description: Monitor AIX syslog file on remote hosts over SSH and emit events.
description:
  - Connects to one or more AIX hosts over SSH and monitors the syslog log file.
  - Reads only NEW lines since the last poll using a byte-offset watermark.
  - Emits one event per new syslog line into the EDA event bus.
  - Parses AIX syslog format including facility aliases (auth|security),
    severity aliases (warn|warning, err|error, panic|emerg), and blank
    facility names (cron shows as empty string on AIX syslogd).
  - Handles log rotation automatically — resets offset when file shrinks.
  - Emits error events on connection or command failures.
version_added: "2.2.0"
author:
  - AIX Development Team (@vivekpandeyibm)
notes:
  - "Requires SSH access from the rulebook runner to the target AIX hosts."
  - "Uses Paramiko for SSH — install it in the runner environment."
  - "The syslogd daemon must be running and configured to write to log_path."
  - "Configure /etc/syslog.conf with *.info to capture all meaningful events."
  - "Offset state is in-memory only — restarting ansible-rulebook resets it."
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
    description: How often to poll the syslog file, in seconds.
    required: false
    type: int
    default: 30
  log_path:
    description: Full path to the syslog file on the remote AIX host.
    required: false
    type: str
    default: /var/adm/syslog/syslog.log
  min_severity:
    description:
      - Drop events below this severity level before they reach EDA rules.
      - Order is info < warning < error < critical.
      - Example C(warning) drops all info events.
    required: false
    type: str
    choices: [info, warning, error, critical]
  include_facilities:
    description:
      - Only emit events whose facility is in this list.
      - Example C(['auth', 'kern']) passes only authentication and kernel messages.
    required: false
    type: list
    elements: str
  exclude_facilities:
    description:
      - Drop events whose facility is in this list.
      - Example C(['aso', 'caa']) suppresses ASO and CAA noise.
    required: false
    type: list
    elements: str
  emit_initial:
    description:
      - If C(true), emit all existing syslog lines as events on first startup.
      - If C(false), set the offset watermark silently and only emit new lines.
    required: false
    type: bool
    default: false
"""

EXAMPLES = r"""
- name: Monitor AIX syslog for security and error events
  hosts: localhost
  sources:
    - ibm.power_aix.aix_syslog_monitor:
        hosts:
          - host: "aix-lpar-01.example.com"
            username: "root"
            key_path: "/home/ansible/.ssh/id_rsa"
        interval: 30
        log_path: /var/adm/syslog/syslog.log
        min_severity: warning
        exclude_facilities: ["aso", "caa"]
        emit_initial: false
  rules:
    - name: React to critical syslog entry
      condition: event.aix_syslog.severity == "critical"
      action:
        run_playbook:
          name: playbooks/critical_alert.yml

    - name: React to failed SSH login
      condition: >
        event.aix_syslog.facility == "auth" and
        "Failed" in event.aix_syslog.message
      action:
        run_playbook:
          name: playbooks/security_alert.yml
"""

RETURN = r"""
aix_syslog:
  description: Emitted for every new syslog line that passes all filters.
  type: dict
  returned: on new syslog line
  contains:
    host:
      description: AIX host that produced the entry.
      type: str
    timestamp:
      description: Timestamp from the syslog line (e.g. Aug  6 05:04:22).
      type: str
    hostname:
      description: Hostname recorded in the syslog line.
      type: str
    facility:
      description: Syslog facility (e.g. auth, user, kern, daemon).
      type: str
    severity:
      description: Human-readable severity - critical, error, warning, or info.
      type: str
    raw_severity:
      description: Raw severity word from the syslog line (e.g. warn, err, panic).
      type: str
    program:
      description: Program name that wrote the log entry (e.g. sshd).
      type: str
    pid:
      description: PID of the program. Empty string if not present in line.
      type: str
    message:
      description: The actual log message text.
      type: str
    raw_line:
      description: The complete original syslog line as-is.
      type: str
    event_timestamp:
      description: UTC ISO 8601 time when this event was emitted by the plugin.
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
# Higher number = more severe.
SEVERITY_RANK: dict[str, int] = {
    "critical": 4,
    "error": 3,
    "warning": 2,
    "info": 1,
}

# Maps the raw syslog severity word (as AIX writes it) to our EDA severity name.
# AIX writes aliases like panic|emerg, warn|warning, err|error.
# We always split on | and take the first word, then look it up here.
#
# Examples seen on real AIX output:
#   panic|emerg  -> first word = "panic"  -> "critical"
#   warn|warning -> first word = "warn"   -> "warning"
#   err|error    -> first word = "err"    -> "error"
_SYSLOG_SEVERITY_MAP: dict[str, str] = {
    "emerg": "critical",   # system unusable
    "panic": "critical",   # AIX alias for emerg
    "alert": "critical",   # immediate action needed
    "crit": "critical",   # critical condition
    "err": "error",      # error condition
    "error": "error",      # long form alias
    "warn": "warning",    # warning condition
    "warning": "warning",    # long form alias
    "notice": "info",       # normal but significant
    "info": "info",       # informational
    "debug": "info",       # debug detail
}


# =============================================================================
# SYSLOG LINE PARSER
# =============================================================================

# AIX syslog line format (confirmed from real AIX output):
#
#   Aug  6 05:04:22 p9zpa-ansible-nim2 auth|security:info sshd[12345]: message
#   ─────────────── ─────────────────── ──────────────── ─────────────────────
#   timestamp(3 fld)    hostname         facility:sev     program[pid]: message
#
# Notes learned from real AIX testing:
#   - facility may have alias:  auth|security  -> take first part "auth"
#   - severity may have alias:  warn|warning   -> take first part "warn"
#   - facility may be blank:    :info          -> cron shows as empty string
#   - program may have no PID:  unix: NFS...   -> [pid] is optional
#   - month+day takes 3+2 or 3+3 chars (single digit day has extra space)

# This regex matches all AIX syslog line variants.
# Groups:
#   1 = month (e.g. "Aug")
#   2 = day   (e.g. " 6" or "06")
#   3 = time  (e.g. "05:04:22")
#   4 = hostname
#   5 = facility_severity field (e.g. "auth|security:warn|warning" or ":info")
#   6 = program name
#   7 = pid (optional — may be None)
#   8 = message text
_SYSLOG_LINE_RE = re.compile(
    r"^(\w{3})\s+(\d{1,2})\s+"          # month + day
    r"(\d{2}:\d{2}:\d{2})\s+"           # HH:MM:SS
    r"(\S+)\s+"                          # hostname
    r"([^:]*:[^\s]*)\s+"                 # facility:severity field
    r"(\S+?)(?:\[(\d+)\])?:\s+"         # program[pid]: (pid optional)
    r"(.*)"                              # message (rest of line)
)


def _parse_facility_severity(field: str) -> tuple[str, str, str]:
    """Extract clean facility, raw_severity, and eda_severity from the field.

    The field looks like one of:
      "auth|security:warn|warning"   -> facility="auth", raw="warn", eda="warning"
      "user:panic|emerg"             -> facility="user", raw="panic", eda="critical"
      ":info"                        -> facility="unknown" (cron blank), eda="info"
      "user:info"                    -> facility="user", raw="info", eda="info"

    Steps:
      1. Split on ":" to separate facility side from severity side.
      2. Take first part before "|" on each side to get the clean short name.
      3. Look up the severity in _SYSLOG_SEVERITY_MAP for the EDA word.
    """
    # Split on the colon that separates facility from severity
    if ":" not in field:
        return "unknown", "unknown", "info"

    facility_part, severity_part = field.split(":", 1)

    # Take the first name before any "|" alias
    facility = facility_part.split("|")[0].strip()
    raw_severity = severity_part.split("|")[0].strip().lower()

    # Blank facility means cron on AIX — syslogd does not name it
    if not facility:
        facility = "unknown"

    # Map raw severity word to our EDA severity name
    eda_severity = _SYSLOG_SEVERITY_MAP.get(raw_severity, "info")

    return facility, raw_severity, eda_severity


def parse_syslog_line(line: str, source_host: str) -> dict[str, Any] | None:
    """Parse one AIX syslog line into an event dict.

    Returns None if the line does not match the expected format.

    Example input:
      Aug  6 05:04:22 p9zpa-ansible-nim2 auth|security:info sshd[12345]: Accepted key

    Example output dict:
      {
        "host":            "10.32.148.132",
        "timestamp":       "Aug  6 05:04:22",
        "hostname":        "p9zpa-ansible-nim2",
        "facility":        "auth",
        "severity":        "info",
        "raw_severity":    "info",
        "program":         "sshd",
        "pid":             "12345",
        "message":         "Accepted key",
        "raw_line":        "Aug  6 ...",
        "event_timestamp": "2026-08-06T05:04:22.123456+00:00",
      }
    """
    line = line.strip()
    if not line:
        return None

    match = _SYSLOG_LINE_RE.match(line)
    if not match:
        return None

    month, day, time_str, hostname, fac_sev_field, program, pid, message = match.groups()

    # Build a readable timestamp string from the matched parts
    timestamp = f"{month} {day:>2} {time_str}"

    # Parse facility and severity from the combined field
    facility, raw_severity, eda_severity = _parse_facility_severity(fac_sev_field)

    return {
        "host": source_host,
        "timestamp": timestamp,
        "hostname": hostname,
        "facility": facility,
        "severity": eda_severity,
        "raw_severity": raw_severity,
        "program": program,
        "pid": pid or "",
        "message": message,
        "raw_line": line,
        "event_timestamp": get_current_timestamp(),
    }


def _should_emit(entry: dict[str, Any], args: dict[str, Any]) -> bool:
    """Return True if this syslog entry should be sent to the EDA queue.

    Applies three optional filters in order:
      1. include_facilities — only allow listed facilities through
      2. exclude_facilities — block listed facilities
      3. min_severity       — block entries below the minimum severity level

    If no filters are configured all entries pass through.
    """
    facility = entry.get("facility", "")
    severity = entry.get("severity", "info")

    # 1. include_facilities — entry facility must be in the allowed list
    include_facilities = args.get("include_facilities", [])
    if include_facilities and facility not in include_facilities:
        return False

    # 2. exclude_facilities — entry facility must NOT be in the blocked list
    exclude_facilities = args.get("exclude_facilities", [])
    if exclude_facilities and facility in exclude_facilities:
        return False

    # 3. min_severity — entry rank must be >= configured minimum rank
    min_sev = args.get("min_severity")
    return not min_sev or SEVERITY_RANK.get(severity, 0) >= SEVERITY_RANK.get(min_sev, 0)


# =============================================================================
# SMALL HELPER FUNCTIONS
# =============================================================================

def get_current_timestamp() -> str:
    """Return the current UTC time as an ISO 8601 string.

    Example: '2026-08-06T05:04:22.123456+00:00'
    Stamped onto every event so EDA rules know exactly when it was emitted.
    """
    return datetime.now(timezone.utc).isoformat()


def load_ssh_key(key_path: str | None) -> paramiko.PKey | None:
    """Try to load an SSH private key from the given file path.

    Tries RSA format first, then ECDSA.
    Returns None if the file cannot be loaded — caller falls back to password.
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

    Emitted to the EDA queue so rules can detect when a host is unreachable.
    Match with:  condition: event.severity == "error" and event.source == "aix_syslog_monitor"
    """
    return {
        "timestamp": get_current_timestamp(),
        "host": hostname,
        "error": error_message,
        "source": "aix_syslog_monitor",
        "severity": "error",
    }


# =============================================================================
# FILE SIZE AND NEW LINE READER — THE CORE OF OFFSET TRACKING
# =============================================================================

def check_syslog_configured(
    ssh_client: paramiko.SSHClient,
    log_path: str,
    hostname: str,
) -> str | None:
    """Check that the syslog file exists AND syslogd is writing to it.

    Runs two checks on the remote AIX host:
      1. Does the log file exist?           → ls -1 <log_path>
      2. Is syslogd configured to write to it?  → grep in /etc/syslog.conf

    Returns None if everything is fine.
    Returns a clear human-readable error string if something is wrong.

    The caller (initial_scan) emits this string as an error event AND
    raises a RuntimeError so the plugin stops trying to monitor this host.
    """
    # ── Check 1: Does the log file exist? ────────────────────────────────────
    stdout = ssh_client.exec_command(f"ls {log_path} 2>&1")[1]
    ls_output = stdout.read().decode(errors="ignore").strip()

    if "not found" in ls_output or "No such" in ls_output or ls_output == "":
        return (
            f"Syslog file not found on {hostname}: {log_path}\n"
            f"The file does not exist. You must create it first.\n"
            f"\nFix — run these commands on {hostname}:\n"
            f"  mkdir -p {'/'.join(log_path.split('/')[:-1])}\n"
            f"  touch {log_path}\n"
            f"  echo '*.info  {log_path}  rotate size 10m files 4 compress'"
            f" >> /etc/syslog.conf\n"
            f"  refresh -s syslogd\n"
            f"\nThen restart ansible-rulebook."
        )

    # ── Check 2: Is syslogd configured to write to this file? ────────────────
    # Search /etc/syslog.conf for any non-commented line that mentions log_path
    grep_cmd = f"grep -v '^#' /etc/syslog.conf | grep '{log_path}'"
    stdout = ssh_client.exec_command(grep_cmd)[1]
    conf_output = stdout.read().decode(errors="ignore").strip()

    if not conf_output:
        return (
            f"Syslog file exists on {hostname} but syslogd is NOT configured "
            f"to write to it.\n"
            f"The file {log_path} was found but there is no matching line in "
            f"/etc/syslog.conf.\n"
            f"\nFix — run these commands on {hostname}:\n"
            f"  echo '*.info  {log_path}  rotate size 10m files 4 compress'"
            f" >> /etc/syslog.conf\n"
            f"  refresh -s syslogd\n"
            f"  logger -p user.info 'syslog test' && cat {log_path}\n"
            f"\nThen restart ansible-rulebook."
        )

    # ── Check 3: Is syslogd itself running? ──────────────────────────────────
    stdout = ssh_client.exec_command("lssrc -s syslogd")[1]
    lssrc_output = stdout.read().decode(errors="ignore")

    if "active" not in lssrc_output:
        return (
            f"syslogd is NOT running on {hostname}.\n"
            f"\nFix — run this command on {hostname}:\n"
            f"  startsrc -s syslogd\n"
            f"\nThen restart ansible-rulebook."
        )

    # All checks passed — syslog is properly configured
    return None


def get_file_size(ssh_client: paramiko.SSHClient, log_path: str) -> int:
    """Ask the AIX host for the current byte size of the syslog file.

    Runs: wc -c < /var/adm/syslog/syslog.log
    Returns 0 if the command fails or the file does not exist.

    This is used to:
      1. Set the initial watermark (last_offset) at startup.
      2. Detect log rotation — if current size < last_offset the file shrank.
    """
    try:
        stdout = ssh_client.exec_command(f"wc -c < {log_path}")[1]
        result = stdout.read().decode(errors="ignore").strip()
        if result.isdigit():
            return int(result)
    except Exception:
        _logger.warning("Could not get size of '%s'; using 0.", log_path, exc_info=True)
    return 0


def read_new_lines(
    ssh_client: paramiko.SSHClient,
    log_path: str,
    last_offset: int,
) -> tuple[str, int]:
    """Read all new bytes from the syslog file since last_offset.

    Uses: tail -c +<N> /path/syslog.log
    where N = last_offset + 1  (tail -c +1 reads from byte 1, i.e. the start)

    Returns a tuple of:
      (new_text, new_offset)
      new_text   — string of new lines (may be empty if nothing new)
      new_offset — updated byte position after reading

    Why tail -c +N?
      It reads from byte N to end of file in one command.
      No need to transfer the whole file — very efficient on large logs.
    """
    # tail -c +1 means "from byte 1" = start of file
    # tail -c +N means "from byte N" = skip first N-1 bytes
    start_byte = last_offset + 1

    try:
        cmd = f"tail -c +{start_byte} {log_path}"
        stdout = ssh_client.exec_command(cmd)[1]
        new_text = stdout.read().decode(errors="ignore")

        # New offset = old offset + number of bytes we just read
        new_offset = last_offset + len(new_text.encode())

    except Exception:
        # Return empty text and keep the old offset unchanged
        _logger.warning("Could not read new lines from '%s'.", log_path, exc_info=True)
        return "", last_offset

    return new_text, new_offset


# =============================================================================
# CORE ASYNC FUNCTIONS — STARTUP SCAN AND POLL CYCLE
# =============================================================================

async def initial_scan(
    host_info: dict[str, Any],
    args: dict[str, Any],
    syslog_states: dict[str, Any],
    event_queue: asyncio.Queue,
    *,
    emit_initial: bool,
) -> None:
    """Run once per host at startup to set the offset watermark.

    What this does:
      - SSHes in and gets the current file size.
      - Sets last_offset = current file size (the watermark).
      - If emit_initial=True, reads and emits ALL existing lines first.
      - If emit_initial=False, silently sets the watermark — no events fired.

    After initial_scan, poll cycles only see NEW lines written after startup.
    """
    hostname = host_info["host"]
    log_path = args.get("log_path", "/var/adm/syslog/syslog.log")

    try:
        ssh_client = create_ssh_client(host_info)

        # ── Syslog configuration check ───────────────────────────────────────
        # Verify the log file exists AND syslogd is configured to write to it.
        # If not, emit a clear error event with exact fix instructions and stop
        # monitoring this host — there is no point polling a missing file.
        config_error = check_syslog_configured(ssh_client, log_path, hostname)
        if config_error:
            await event_queue.put({
                "aix_syslog_config_error": {
                    "host": hostname,
                    "log_path": log_path,
                    "error": config_error,
                    "source": "aix_syslog_monitor",
                    "severity": "critical",
                    "event_timestamp": get_current_timestamp(),
                }
            })
            ssh_client.close()
            return   # stop processing this host — do not set a watermark

        if emit_initial:
            # Read ALL existing lines from the beginning of the file
            new_text, new_offset = read_new_lines(ssh_client, log_path, last_offset=0)

            # Parse and emit each line
            for line in new_text.splitlines():
                entry = parse_syslog_line(line, hostname)
                if entry and _should_emit(entry, args):
                    await event_queue.put({"aix_syslog": entry})

            # Watermark = end of file after reading everything
            syslog_states[hostname] = {"last_offset": new_offset}

        else:
            # Silent start — just record where the file ends right now.
            # Poll cycles will only see lines written AFTER this point.
            current_size = get_file_size(ssh_client, log_path)
            syslog_states[hostname] = {"last_offset": current_size}

        ssh_client.close()

    except (OSError, paramiko.SSHException) as e:
        # SSH failed — tell EDA so a rule can alert on it
        _logger.exception("SSH connection failed for host '%s'", hostname)
        await event_queue.put(create_error_event(hostname, f"Initial connection failed: {e!s}"))
        # Start from 0 so the first successful poll reads the whole file
        syslog_states[hostname] = {"last_offset": 0}


async def monitor_host(
    host_info: dict[str, Any],
    args: dict[str, Any],
    syslog_states: dict[str, Any],
    event_queue: asyncio.Queue,
) -> None:
    """Run one poll cycle for a single AIX host.

    What this does every interval seconds:
      1. SSHes in and gets current file size.
      2. Checks for log rotation — if file shrank, resets offset to 0.
      3. Reads only the NEW bytes since last_offset.
      4. Parses each new line into an event dict.
      5. Pushes entries that pass _should_emit() to the EDA queue.
      6. Advances last_offset to the new end of file.

    Why is this simpler than the errpt plugin?
      No timezone issue — byte count has no timezone.
      No same-minute duplicate problem — every new byte is genuinely new.
      Log rotation handled by a single size comparison.
    """
    hostname = host_info["host"]
    log_path = args.get("log_path", "/var/adm/syslog/syslog.log")
    last_offset = syslog_states.get(hostname, {}).get("last_offset", 0)

    try:
        ssh_client = create_ssh_client(host_info)

        # ── Log rotation check ───────────────────────────────────────────────
        # If the file is now SMALLER than our offset, syslogd rotated the log.
        # The old file was renamed and a new empty file started.
        # Reset offset to 0 so we read the new file from the beginning.
        current_size = get_file_size(ssh_client, log_path)
        if current_size < last_offset:
            last_offset = 0

        # ── Read new lines since last poll ───────────────────────────────────
        new_text, new_offset = read_new_lines(ssh_client, log_path, last_offset)

        # ── Parse and emit each new line ─────────────────────────────────────
        for line in new_text.splitlines():
            entry = parse_syslog_line(line, hostname)
            if entry and _should_emit(entry, args):
                await event_queue.put({"aix_syslog": entry})

        # ── Advance the watermark ────────────────────────────────────────────
        # Always update — even if no new lines were found.
        syslog_states[hostname]["last_offset"] = new_offset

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
      2. Run initial_scan() once per host to set offset watermarks.
      3. Loop forever — sleep N seconds, then poll every host.

    Args:
        queue: The EDA event queue. We put() events here and
               ansible-rulebook delivers them to the rule engine.
        args:  Everything the user wrote under the plugin name in the
               rulebook YAML, as a Python dict.

    """
    # ── Validate required args ───────────────────────────────────────────────
    host_list = args.get("hosts", [])
    if not host_list:
        msg = "AIXSyslogMonitor: 'hosts' list is required."
        raise ValueError(msg)

    check_interval = int(args.get("interval", 30))
    emit_initial = bool(args.get("emit_initial", False))

    # ── Per-host state dict ──────────────────────────────────────────────────
    # Stores the byte offset watermark for each host.
    # Each key is a host name; each value holds that host's last_offset (bytes read).
    syslog_states: dict[str, Any] = {}

    # ── Step 1: Initial scan — run once per host on startup ──────────────────
    for host_info in host_list:
        await initial_scan(host_info, args, syslog_states, queue, emit_initial=emit_initial)

    # ── Step 1b: Drop hosts that failed the syslog configuration check ───────
    # initial_scan() does not set a watermark for those hosts (it already
    # emitted an aix_syslog_config_error event with fix instructions).
    # Polling them would raise KeyError in monitor_host() and stop the whole
    # plugin, including monitoring of every healthy host, so skip them.
    # Hosts that only had an SSH failure still have a watermark and stay.
    active_hosts = []
    for host_info in host_list:
        if host_info["host"] in syslog_states:
            active_hosts.append(host_info)
        else:
            _logger.warning(
                "Not monitoring host '%s': syslog is not configured. "
                "Fix it on the host and restart ansible-rulebook.",
                host_info["host"],
            )

    # ── Step 2: Poll loop — runs forever ─────────────────────────────────────
    while True:
        await asyncio.sleep(check_interval)        # wait N seconds
        for host_info in active_hosts:
            await monitor_host(host_info, args, syslog_states, queue)
