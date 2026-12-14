# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# Copyright (c) IBM
# SPDX-License-Identifier: Apache-2.0
# pylint: disable=duplicate-code

# =============================================================================
# aix_disk_watch.py
#
# EDA Event Source Plugin — samples disk I/O statistics on one or more remote
# AIX hosts over SSH and pushes one event per disk into the ansible-rulebook
# event queue so EDA rules can react automatically.
#
# HOW IT WORKS (simple version):
#   1. Every N sec → SSH into each AIX host (all hosts at the same time),
#                    run "iostat -d 5 2" and parse the second report.
#   2. Per disk    → compare tps with tps_threshold and set "crossed".
#   3. EDA rules   → fire Ansible playbooks when a disk crosses the threshold.
#   4. On failure  → emit an error event so a rule can alert.
# =============================================================================

from __future__ import absolute_import, annotations, division, print_function
__metaclass__ = type

import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import paramiko  # pylint: disable=import-error

_logger = logging.getLogger("ibm.power_aix.aix_disk_watch")


# =============================================================================
# ANSIBLE DOCUMENTATION (used by ansible-doc and Galaxy)
# =============================================================================

DOCUMENTATION = r"""
---
name: aix_disk_watch
short_description: Watch disk I/O and performance metrics on AIX hosts over SSH and emit events.
description:
  - Connects to one or more AIX hosts over SSH and samples disk I/O performance
    using the C(iostat) command.
  - Emits one event per disk per host per interval (or only when crossing a threshold).
  - Monitors throughput (KB/s read and write) and I/O operations per second (tps).
  - Emits error events on connection/command failures so rules can alert.
version_added: 2.4.0
author:
  - "Shreyansh Chamola (@schamola)"
notes:
  - "Requires network connectivity and SSH access from the rulebook runner to the target AIX hosts."
  - "Uses Paramiko for SSH; ensure the runner environment has the dependency installed."
  - "The C(iostat) command must be available on the target AIX host (part of the bos.acct fileset)."
  - "Disk names in the C(disks) filter must match the AIX device name exactly (e.g. hdisk0)."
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
  interval:
    description: Seconds between samples (applies to the poll loop).
    required: false
    type: int
    default: 30
  tps_threshold:
    description:
      - Threshold for I/O operations per second used to set C(crossed) in emitted events.
      - When C(emit_only_above) is C(true), events are emitted only when C(disk.tps) is
        greater than or equal to this value.
    required: false
    type: float
    default: 100.0
  emit_only_above:
    description:
      - If C(true), emit only when C(disk.tps) is greater than or equal to C(tps_threshold).
      - If C(false), emit an event every interval for every disk and mark C(crossed) accordingly.
    required: false
    type: bool
    default: false
  disks:
    description:
      - List of specific disk device names to monitor (e.g. [hdisk0, hdisk1]).
      - If not specified, all disks reported by C(iostat) are monitored.
    required: false
    type: list
    elements: str
  sample_cmd:
    description:
      - Command used to sample disk I/O statistics.
      - The default runs C(iostat -d) with a 5 second window and two reports. The second
        report covers that window, whereas the first is the average since boot and is ignored.
      - A longer window smooths out short bursts, but activity between polls is still not
        sampled. Keep the per-host C(timeout) above the window length.
    required: false
    type: str
    default: "iostat -d 5 2"
"""

EXAMPLES = r"""
- name: Disk watch on a single AIX host (emit every interval)
  hosts: localhost
  sources:
    - ibm.power_aix.aix_disk_watch:
        hosts:
          - host: "aix1.example.com"
            username: "root"
            key_path: "/home/user/.ssh/id_rsa"
        interval: 30
        tps_threshold: 100.0
        emit_only_above: false
  rules:
    - name: Print disk events
      condition: event.disk is defined
      action:
        debug:
          msg: "Host={{ event.host }} Disk={{ event.disk.name }} tps={{ event.disk.tps }} crossed={{ event.crossed }}"

- name: Disk watch on multiple AIX hosts (emit only on threshold crossing)
  hosts: localhost
  sources:
    - ibm.power_aix.aix_disk_watch:
        hosts:
          - host: "aix1.example.com"
            username: "root"
            key_path: "/home/user/.ssh/id_rsa"
          - host: "aix2.example.com"
            username: "root"
            password: "REDACTED"
        interval: 60
        tps_threshold: 200.0
        emit_only_above: true
        disks:
          - hdisk0
          - hdisk1
  rules:
    - name: Alert when disk I/O crosses threshold
      condition: event.disk is defined and event.crossed == true
      action:
        debug:
          msg: "ALERT: {{ event.host }} disk {{ event.disk.name }} tps={{ event.disk.tps }} (thr={{ event.tps_threshold }})"

- name: Handle errors (always emitted)
  hosts: localhost
  sources:
    - ibm.power_aix.aix_disk_watch:
        hosts:
          - host: "aix-bad.example.com"
            username: "root"
            key_path: "/home/user/.ssh/id_rsa"
  rules:
    - name: Notify on source errors
      condition: event.error is defined
      action:
        debug:
          msg: "ERROR from {{ event.host }}: {{ event.error }}"
"""

RETURN = r"""
timestamp:
  description: UTC timestamp in ISO 8601 format.
  type: str
  returned: always
host:
  description: Hostname/IP for which the event was generated.
  type: str
  returned: always
disk:
  description: Disk I/O metrics (present for successful samples).
  type: dict
  returned: when successful
  contains:
    name:
      description: AIX disk device name (e.g. hdisk0).
      type: str
    tps:
      description: I/O operations (transfers) per second.
      type: float
    tm_act:
      description: Percentage of time the disk was active (C(% tm_act) from C(iostat)).
      type: float
    kbps_read:
      description:
        - Kilobytes read per second.
        - Derived from C(kbps_total) split by the read/write share of the sample,
          so it stays a per-second rate whatever interval C(sample_cmd) uses.
      type: float
    kbps_write:
      description:
        - Kilobytes written per second.
        - Derived the same way as C(kbps_read).
      type: float
    kbps_total:
      description: Total kilobytes transferred per second (read + write).
      type: float
tps_threshold:
  description: Threshold used to compute crossed.
  type: float
  returned: when disk is present
crossed:
  description: True if disk.tps >= tps_threshold, else False.
  type: bool
  returned: when disk is present
error:
  description: Error message if polling failed for the host.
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

# Columns in one AIX iostat -d disk line: name %tm_act Kbps tps Kb_read Kb_wrtn
_IOSTAT_FIELDS = 6

# Private key types tried in order. DSA keys are not listed:
# paramiko.DSSKey no longer exists in current Paramiko.
_KEY_CLASSES = (paramiko.RSAKey, paramiko.Ed25519Key, paramiko.ECDSAKey)


# =============================================================================
# SMALL HELPER FUNCTIONS
# =============================================================================

def get_current_timestamp() -> str:
    """Return the current UTC time as an ISO 8601 string.

    Example return value: '2026-05-01T10:23:44.123456+00:00'
    This is stamped onto every event so EDA rules know when it was emitted.
    """
    return datetime.now(timezone.utc).isoformat()


def load_ssh_key(key_path: str | None, hostname: str) -> paramiko.PKey | None:
    """Try to load an SSH private key from the given file path.

    Tries RSA, then Ed25519, then ECDSA. Returns None if the file cannot be
    loaded (passphrase-protected keys end up here too); the caller then falls
    back to password or agent authentication.
    """
    if not key_path:
        return None

    expanded = str(Path(key_path).expanduser())
    load_errors = []
    for key_cls in _KEY_CLASSES:
        try:
            return key_cls.from_private_key_file(expanded)
        except (paramiko.SSHException, OSError) as exc:
            load_errors.append(f"{key_cls.__name__}: {exc}")

    _logger.warning(
        "Could not load private key '%s' for %s (%s). "
        "Falling back to password/agent authentication.",
        expanded, hostname, "; ".join(load_errors),
    )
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

    private_key = load_ssh_key(host_info.get("key_path"), host_info["host"])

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
        "source": "aix_disk_watch",
        "severity": "error",
    }


def create_disk_event(
    hostname: str,
    disk: dict[str, Any],
    tps_threshold: float,
) -> dict[str, Any]:
    """Build the event dict for one disk sample.

    'crossed' is True when the disk's tps is at or above tps_threshold.
    """
    return {
        "timestamp": get_current_timestamp(),
        "host": hostname,
        "disk": {
            "name": disk["name"],
            "tm_act": disk["tm_act"],
            "tps": disk["tps"],
            "kbps_read": disk["kbps_read"],
            "kbps_write": disk["kbps_write"],
            "kbps_total": disk["kbps_total"],
        },
        "tps_threshold": tps_threshold,
        "crossed": disk["tps"] >= tps_threshold,
        "source": "aix_disk_watch",
    }


# =============================================================================
# IOSTAT COMMAND AND PARSER
# =============================================================================

def run_sample_cmd(
    ssh_client: paramiko.SSHClient,
    sample_cmd: str,
    timeout: int,
) -> str:
    """Run the sampling command on the remote AIX host and return its stdout.

    Raises RuntimeError if the command printed only to stderr, so the caller
    can emit an error event instead of reporting "no disks".
    """
    _stdin, stdout, stderr = ssh_client.exec_command(sample_cmd, timeout=timeout)
    out = stdout.read().decode(errors="ignore")
    err = stderr.read().decode(errors="ignore")
    if err and not out:
        msg = f"Command error: {err.strip()}"
        raise RuntimeError(msg)
    return out


def parse_iostat_output(output: str, filter_disks: list[str] | None = None) -> list[dict[str, Any]]:
    """Parse AIX C(iostat -d) output and extract per-disk I/O statistics.

    AIX C(iostat -d) output format (second sample block is used)::

        Disks:        % tm_act     Kbps      tps    Kb_read   Kb_wrtn
        hdisk0           0.5      64.0      4.0       128       0
        hdisk1           0.0       0.0      0.0         0       0

    The values from the last sample block (activity since the previous
    sample) are returned rather than the cumulative boot-time averages.
    Disks are keyed by name and later rows overwrite earlier ones, so this
    holds whether C(iostat) prints the header before every block or only once.

    Args:
        output: Raw text output from the C(iostat -d) command.
        filter_disks: Optional list of disk names to include; C(None) means all disks.

    Returns:
        List of per-disk dictionaries with keys:
        ``name``, ``tm_act``, ``tps``, ``kbps_read``, ``kbps_write``, ``kbps_total``.
        ``kbps_read`` and ``kbps_write`` are per-second rates: the ``Kbps`` column
        is split in proportion to the ``Kb_read`` and ``Kb_wrtn`` columns, which
        hold KB transferred over the sample and are not rates themselves.

    """
    disks: dict[str, dict[str, Any]] = {}
    lines = output.strip().splitlines()

    # Locate the first header line; everything before it is not disk data.
    first_header_idx = -1
    for idx, line in enumerate(lines):
        if line.lstrip().startswith("Disks:"):
            first_header_idx = idx
            break

    if first_header_idx == -1:
        return []

    for line in lines[first_header_idx + 1:]:
        stripped = line.strip()
        if not stripped or stripped.startswith("Disks:"):
            continue

        parts = stripped.split()
        if len(parts) < _IOSTAT_FIELDS:
            continue

        name = parts[0]

        if filter_disks and name not in filter_disks:
            continue

        try:
            # Column indices: 0=name, 1=%tm_act, 2=Kbps(total), 3=tps, 4=Kb_read, 5=Kb_wrtn
            tm_act = float(parts[1])
            kbps_total = float(parts[2])
            tps = float(parts[3])
            kb_read = float(parts[4])
            kb_write = float(parts[5])
        except ValueError:
            # Skip lines that do not parse correctly (e.g. aggregate lines).
            continue

        # Kb_read/Kb_wrtn are KB moved during the sample, not rates. Split the
        # Kbps rate by their share so the result is KB/s for any sample length.
        kb_moved = kb_read + kb_write
        read_share = kb_read / kb_moved if kb_moved > 0 else 0.0
        kbps_read = kbps_total * read_share
        kbps_write = kbps_total - kbps_read

        # Later sample blocks overwrite earlier ones for the same disk
        disks[name] = {
            "name": name,
            "tm_act": round(tm_act, 2),
            "tps": round(tps, 2),
            "kbps_read": round(kbps_read, 2),
            "kbps_write": round(kbps_write, 2),
            "kbps_total": round(kbps_total, 2),
        }

    return list(disks.values())


def sample_host(host_info: dict[str, Any], settings: dict[str, Any]) -> list[dict[str, Any]]:
    """Connect to one AIX host, run the sampling command and parse the result.

    Blocking (Paramiko); called from a worker thread by poll_host().
    The SSH connection is always closed before returning.
    """
    ssh_client = create_ssh_client(host_info)
    try:
        output = run_sample_cmd(
            ssh_client,
            settings["sample_cmd"],
            int(host_info.get("timeout", 10)),
        )
    finally:
        ssh_client.close()
    return parse_iostat_output(output, settings["filter_disks"])


# =============================================================================
# CORE ASYNC FUNCTIONS — POLL CYCLE
# =============================================================================

async def poll_host(
    host_info: dict[str, Any],
    settings: dict[str, Any],
    event_queue: asyncio.Queue,
) -> None:
    """Run one poll cycle for a single AIX host.

    What this does every interval seconds:
      1. SSHes in, runs sample_cmd (iostat) and parses the per-disk numbers.
      2. Builds one event per disk and marks it 'crossed' if tps >= tps_threshold.
      3. Pushes every event, or only crossed ones when emit_only_above is true.
      4. If SSH or the command fails, or no disk data came back, emits an
         error event instead. Failures never propagate, so one bad host
         cannot stop monitoring of the others.
    """
    hostname = host_info["host"]

    try:
        disks = await asyncio.to_thread(sample_host, host_info, settings)
    except (OSError, paramiko.SSHException, RuntimeError) as e:
        # SSH or command failed — tell EDA so a rule can alert
        _logger.exception("Disk sampling failed for host '%s'", hostname)
        await event_queue.put(create_error_event(hostname, str(e)))
        return

    if not disks:
        await event_queue.put(
            create_error_event(hostname, "No disk data returned or no disks match filter"),
        )
        return

    for disk in disks:
        event = create_disk_event(hostname, disk, settings["tps_threshold"])
        if not settings["emit_only_above"] or event["crossed"]:
            await event_queue.put(event)


# =============================================================================
# PLUGIN ENTRY POINT
# =============================================================================

async def main(queue: asyncio.Queue, args: dict[str, Any]) -> None:
    """Entry point called by ansible-rulebook when the rulebook starts.

    Steps:
      1. Validate that 'hosts' list is present.
      2. Loop forever — poll every host at the same time, then sleep for
         the rest of the interval.

    Args:
        queue: The EDA event queue. We put() events here and
               ansible-rulebook delivers them to the rule engine.
        args:  Everything the user wrote under the plugin name in the
               rulebook YAML, as a Python dict.

    """
    # ── Validate required args ──────────────────────────────────────────────
    host_list = args.get("hosts", [])
    if not host_list:
        msg = "AIXDiskWatch: 'hosts' list is required."
        raise ValueError(msg)

    check_interval = int(args.get("interval", 30))
    settings: dict[str, Any] = {
        "sample_cmd": args.get("sample_cmd", "iostat -d 5 2"),
        "filter_disks": args.get("disks"),
        "tps_threshold": float(args.get("tps_threshold", 100.0)),
        "emit_only_above": bool(args.get("emit_only_above", False)),
    }

    loop = asyncio.get_running_loop()

    # ── Poll loop — runs forever ────────────────────────────────────────────
    while True:
        start = loop.time()

        # Poll all hosts concurrently
        await asyncio.gather(*(poll_host(host_info, settings, queue) for host_info in host_list))

        # Sleep until next tick (interval measured from loop start)
        elapsed = loop.time() - start
        await asyncio.sleep(max(0, check_interval - elapsed))
