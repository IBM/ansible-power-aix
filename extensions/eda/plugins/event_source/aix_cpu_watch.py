# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

# Copyright (c) IBM
# SPDX-License-Identifier: Apache-2.0
#
# NOTE: Technology Preview
# This EDA event source is provided as a Technology Preview (Beta).
# It is intended for early evaluation and feedback and is not recommended
# for production use. Interfaces/behavior may change in future releases.

# pylint: disable=duplicate-code

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import paramiko  # pylint: disable=import-error

logger = logging.getLogger("ibm.power_aix.aix_cpu_watch")

DOCUMENTATION = r"""
---
name: aix_cpu_watch
short_description: Watch CPU utilization on AIX hosts over SSH and emit events.
description:
  - Connects to one or more AIX hosts over SSH and samples CPU utilization using
    the C(vmstat) command.
  - The CPU columns (C(us), C(sy), C(id), C(wa)) are located by name from the
    C(vmstat) header, so both dedicated and shared processor LPARs are supported.
  - Emits an event per host per interval (or only when crossing a threshold).
  - Emits error events on connection/command/parse failures so rules can alert.
version_added: 2.2.0
author:
  - "Nitish K Mishra (@nitismis)"
notes:
  - "Technology Preview (Beta): not production-hardened; behavior and interfaces may change."
  - "Requires network connectivity and SSH access from the rulebook runner to the target AIX hosts."
  - "Uses Paramiko for SSH; ensure the runner environment has the dependency installed."
  - "Strict host key checking is enforced. Add the target host key to the known_hosts file
    before starting the rulebook, for example C(ssh-keyscan <host> >> ~/.ssh/known_hosts)."
  - "On dedicated processor LPARs C(vmstat) does not print the C(pc) and C(ec) columns;
    on shared processor LPARs it does. Both layouts are handled."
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
        required: false
        type: str
        default: ~/.ssh/known_hosts
  interval:
    description: Seconds between samples (applies to the poll loop).
    required: false
    type: int
    default: 10
  threshold:
    description:
      - Threshold percent used to set C(crossed) in emitted events.
      - CPU percent is computed as C(us + sy + wa) from the AIX C(vmstat) output.
    required: false
    type: float
    default: 80.0
  emit_only_above:
    description:
      - If C(true), emit only when computed CPU percent is greater than or equal to C(threshold).
      - If C(false), emit an event every interval and mark C(crossed) accordingly.
    required: false
    type: bool
    default: false
  sample_cmd:
    description:
      - Command used to sample CPU.
      - The full output, including the column header, is parsed and the last sample row is used.
      - A command that returns only the data row (for example C(vmstat 1 2 | tail -1)) is also
        accepted; the layout is then detected from the number of columns.
    required: false
    type: str
    default: "vmstat 1 2"
"""

EXAMPLES = r"""
- name: CPU watch on a single AIX host (emit every interval)
  hosts: localhost
  sources:
    - ibm.power_aix.aix_cpu_watch:
        hosts:
          - host: "aix1.example.com"
            username: "root"
            key_path: "/home/user/.ssh/id_rsa"
        interval: 10
        threshold: 80.0
        emit_only_above: false
  rules:
    - name: Print CPU events
      condition: event.cpu is defined
      action:
        debug:
          msg: "Host={{ event.host }} CPU={{ event.cpu.percent }} crossed={{ event.crossed }}"

- name: CPU watch on multiple AIX hosts (emit only on threshold crossing)
  hosts: localhost
  sources:
    - ibm.power_aix.aix_cpu_watch:
        hosts:
          - host: "aix1.example.com"
            username: "root"
            key_path: "/home/user/.ssh/id_rsa"
          - host: "aix2.example.com"
            username: "root"
            password: "REDACTED"
        interval: 15
        threshold: 90.0
        emit_only_above: true
  rules:
    - name: Alert when CPU crosses threshold
      condition: event.cpu is defined and event.crossed == true
      throttle:
        once_within: 5 minutes
        group_by_attributes:
          - host
      action:
        debug:
          msg: "ALERT: {{ event.host }} CPU {{ event.cpu.percent }}% (thr={{ event.threshold }})"

- name: Handle errors (always emitted)
  hosts: localhost
  sources:
    - ibm.power_aix.aix_cpu_watch:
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
cpu:
  description: CPU metrics (present for successful samples).
  type: dict
  returned: when successful
  contains:
    percent:
      description: Computed CPU usage percent (us + sy + wa).
      type: float
    us:
      description: User CPU percent from vmstat.
      type: float
    sy:
      description: System CPU percent from vmstat.
      type: float
    id:
      description: Idle CPU percent from vmstat.
      type: float
    wa:
      description: IO wait percent from vmstat.
      type: float
threshold:
  description: Threshold used to compute crossed.
  type: float
  returned: when cpu is present
crossed:
  description: True if cpu.percent >= threshold, else False.
  type: bool
  returned: when cpu is present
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

SOURCE_ID = "aix_cpu_watch"
DEFAULT_SAMPLE_CMD = "vmstat 1 2"

# Width of an AIX vmstat data row, used when no header is available:
#   dedicated LPAR: r b avm fre re pi po fr sr cy in sy cs us sy id wa        (17)
#   shared LPAR:    r b avm fre re pi po fr sr cy in sy cs us sy id wa pc ec  (19)
VMSTAT_DEDICATED_COLS = 17
VMSTAT_SHARED_COLS = 19

# us + sy + id + wa must add up to ~100; allow for vmstat rounding.
CPU_TOTAL_MIN = 95.0
CPU_TOTAL_MAX = 105.0


def _is_number(token: str) -> bool:
    return token.replace(".", "", 1).isdigit()


def _compute_cpu_usage_from_vmstat(output: str) -> dict[str, float]:
    """Parse us/sy/id/wa from AIX vmstat output.

    The CPU columns are located by name from the vmstat header row
    (``... us sy id wa [pc ec]``). If the header is not present (for example
    when the sample command pipes through ``tail -1``), the layout is detected
    from the number of columns in the data row.

    usage = us + sy + wa
    """
    rows = [ln.split() for ln in output.splitlines() if ln.strip()]
    data_rows = [r for r in rows if all(_is_number(t) for t in r)]
    if not data_rows:
        msg = f"Unexpected vmstat output: {output.strip()!r}"
        raise ValueError(msg)
    row = data_rows[-1]

    header = next(
        (r for r in reversed(rows) if "us" in r and "id" in r and "wa" in r),
        None,
    )

    if header and len(header) == len(row):
        idx = header.index("id")
        us, sy, idl, wa = (float(row[i]) for i in (idx - 2, idx - 1, idx, idx + 1))
    elif len(row) == VMSTAT_DEDICATED_COLS:
        us, sy, idl, wa = map(float, row[-4:])
    elif len(row) == VMSTAT_SHARED_COLS:
        us, sy, idl, wa = map(float, row[-6:-2])
    else:
        msg = f"Unrecognized vmstat layout ({len(row)} columns): {' '.join(row)!r}"
        raise ValueError(msg)

    total = us + sy + idl + wa
    if not CPU_TOTAL_MIN <= total <= CPU_TOTAL_MAX:
        msg = (
            f"vmstat CPU columns do not add up to 100 "
            f"(us+sy+id+wa={total}): {' '.join(row)!r}"
        )
        raise ValueError(msg)

    return {"us": us, "sy": sy, "id": idl, "wa": wa, "usage": us + sy + wa}


def _error_event(host: str, error: str) -> dict[str, Any]:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": host,
        "error": error,
        "source": SOURCE_ID,
        "severity": "error",
    }


def _try_load_key(key_cls: type[paramiko.PKey], key_path: str) -> paramiko.PKey | None:
    try:
        return key_cls.from_private_key_file(key_path)
    except (paramiko.SSHException, OSError):
        return None


# pylint: disable=too-many-instance-attributes
class _SSHClient:
    def __init__(
        self,
        host: str,
        username: str,
        *,
        port: int = 22,
        key_path: str | None = None,
        password: str | None = None,
        timeout: int = 10,
        known_hosts_file: str = "~/.ssh/known_hosts",
    ) -> None:
        self.host = host
        self.username = username
        self.port = port
        self.key_path = key_path
        self.password = password
        self.timeout = timeout
        self.known_hosts_file = known_hosts_file
        self._client: paramiko.SSHClient | None = None

    def _load_key(self) -> paramiko.PKey | None:
        if not self.key_path:
            return None
        for key_cls in (paramiko.RSAKey, paramiko.ECDSAKey, paramiko.Ed25519Key):
            pkey = _try_load_key(key_cls, self.key_path)
            if pkey:
                return pkey
        logger.warning("Could not load private key '%s' for host '%s'", self.key_path, self.host)
        return None

    def connect(self) -> None:
        if self._client:
            return
        client = paramiko.SSHClient()
        expanded = Path(self.known_hosts_file).expanduser()
        if expanded.exists():
            client.load_host_keys(str(expanded))
        else:
            logger.warning(
                "known_hosts file not found at '%s'. "
                "All connections will be rejected. "
                "Run: ssh-keyscan %s >> %s",
                expanded, self.host, expanded,
            )
        client.set_missing_host_key_policy(paramiko.RejectPolicy())
        pkey = self._load_key()
        try:
            client.connect(
                self.host,
                port=self.port,
                username=self.username,
                password=self.password if not pkey else None,
                pkey=pkey,
                look_for_keys=False,
                allow_agent=True,
                timeout=self.timeout,
            )
        except Exception:
            client.close()
            raise
        # Only keep the client once the connection has succeeded, so a failed
        # connect is retried on the next poll instead of reusing a dead client.
        self._client = client

    def run(self, cmd: str) -> str:
        self.connect()
        _stdin, stdout, stderr = self._client.exec_command(cmd, timeout=self.timeout)
        out = stdout.read().decode(errors="ignore")
        err = stderr.read().decode(errors="ignore")
        stdout.channel.close()
        if err and not out:
            msg = f"Command error on {self.host}: {err.strip()}"
            raise RuntimeError(msg)
        return out

    def close(self) -> None:
        try:
            if self._client:
                self._client.close()
        finally:
            self._client = None


async def _poll_host(
    host_info: dict[str, Any],
    cli: _SSHClient,
    sample_cmd: str,
    threshold: float,
    *,
    emit_only_above: bool,
    queue: asyncio.Queue,
) -> None:
    host = host_info["host"]
    try:
        out = await asyncio.to_thread(cli.run, sample_cmd)
        # Empty output raises ValueError("Unexpected vmstat output") in the parser.
        cpu = _compute_cpu_usage_from_vmstat(out)
    except paramiko.SSHException as e:
        logger.exception("SSH failure for host '%s'", host)
        cli.close()
        await queue.put(_error_event(host, str(e)))
        return
    except (RuntimeError, OSError) as e:
        logger.exception("Polling failed for host '%s'", host)
        cli.close()
        await queue.put(_error_event(host, str(e)))
        return
    except ValueError as e:
        logger.exception("Could not parse vmstat output from host '%s'", host)
        await queue.put(_error_event(host, str(e)))
        return

    crossed = cpu["usage"] >= threshold
    if emit_only_above and not crossed:
        return

    await queue.put(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "host": host,
            "cpu": {
                "percent": round(cpu["usage"], 2),
                "us": cpu["us"],
                "sy": cpu["sy"],
                "id": cpu["id"],
                "wa": cpu["wa"],
            },
            "threshold": threshold,
            "crossed": crossed,
            "source": SOURCE_ID,
        }
    )


async def main(queue: asyncio.Queue, args: dict[str, Any]) -> None:
    """EDA event source: aix_cpu_watch.

    Main entry point for the event source plugin.
    """
    hosts: list[dict[str, Any]] = args.get("hosts") or []
    if not hosts:
        msg = "aix_cpu_watch: 'hosts' list is required."
        raise ValueError(msg)
    for h in hosts:
        if not h.get("host"):
            msg = f"aix_cpu_watch: every entry in 'hosts' needs a 'host' key: {h!r}"
            raise ValueError(msg)

    interval = int(args.get("interval", 10))
    threshold = float(args.get("threshold", 80.0))
    emit_only_above = bool(args.get("emit_only_above", False))
    sample_cmd = args.get("sample_cmd", DEFAULT_SAMPLE_CMD)

    clients: dict[str, _SSHClient] = {
        h["host"]: _SSHClient(
            h["host"],
            h.get("username", "root"),
            port=int(h.get("port", 22)),
            key_path=h.get("key_path"),
            password=h.get("password"),
            timeout=int(h.get("timeout", 10)),
            known_hosts_file=h.get("known_hosts_file", "~/.ssh/known_hosts"),
        )
        for h in hosts
    }

    loop = asyncio.get_running_loop()
    try:
        while True:
            start = loop.time()
            await asyncio.gather(
                *(
                    _poll_host(
                        h,
                        clients[h["host"]],
                        sample_cmd,
                        threshold,
                        emit_only_above=emit_only_above,
                        queue=queue,
                    )
                    for h in hosts
                )
            )
            await asyncio.sleep(max(0.0, interval - (loop.time() - start)))
    finally:
        for cli in clients.values():
            cli.close()
