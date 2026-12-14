#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2025 IBM
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = r'''
---
module: tcpdump
author:
  - AIX Development Team (@nitismis)
short_description: Capture and inspect network traffic using the AIX tcpdump command
description:
  - This module runs the AIX C(tcpdump) command to dump traffic on a network interface.
  - It can capture live traffic (bounded by a packet C(count) and/or a C(timeout)), save the raw
    packets to a file, read packets back from a saved file, list the capture interfaces and data
    link types, or dump the compiled packet-matching code.
  - The module never runs an unbounded capture. A live capture must be limited by C(count),
    C(timeout), or both; the capture stops when the first limit is reached.
  - The command is executed without a shell, so C(expression) does not need any shell quoting.
  - Reading packets from a network interface requires read access to C(/dev/bpf*), which is
    typically root-only. Use C(become) or an RBAC role that holds the required privileges.
version_added: "2.4.0"
requirements:
  - AIX >= 7.1
  - The C(-RR) flag (C(roce_capture)) is documented for AIX 7.2 only. It is rejected on AIX 7.1
    and a warning is issued on AIX 7.3 because it is not listed in the AIX 7.3.0 documentation.
options:
  interface:
    description:
      - Interface to listen on, using C(-i). An interface number reported by C(list_interfaces) can also be used.
      - If omitted, tcpdump selects the lowest numbered configured interface that is up (excluding loopback).
      - Cannot be combined with C(read_file).
    type: str
  count:
    description:
      - Exit after receiving this many packets, using C(-c).
    type: int
  timeout:
    description:
      - Maximum number of seconds the capture is allowed to run.
      - When reached, tcpdump is stopped with SIGINT so that it prints its packet counters, and the capture is
        treated as successful.
      - This is a module-side limit; it is not a tcpdump flag.
    type: int
  snaplen:
    description:
      - Number of bytes captured from each packet, using C(-s). The tcpdump default is 68.
      - C(0) means capture whole packets.
    type: int
  buffer_size:
    description:
      - Capture buffer size in kilobytes, using C(-B).
      - Values smaller than the Berkeley Packet Filter (BPF) minimum are ignored and the BPF value is used.
    type: int
  write_file:
    description:
      - Write the raw packets to this file instead of printing them, using C(-w).
      - The file can later be printed with C(read_file).
      - Setting this option makes the module report C(changed=true).
      - Cannot be combined with C(read_file), C(list_interfaces), C(list_data_link_types) or C(dump_filter_code).
    type: path
  read_file:
    description:
      - Read packets from this file (created with C(write_file)) instead of an interface, using C(-r).
    type: path
  filter_file:
    description:
      - Read the filter expression from this file, using C(-F). Mutually exclusive with C(expression).
    type: path
  file_size:
    description:
      - Before writing a packet to the C(write_file) savefile, check whether the file is larger than this many
        millions of bytes (1,000,000 bytes) and, if so, start a new savefile, using C(-C).
      - Requires C(write_file).
    type: int
  rotate_seconds:
    description:
      - Rotate the C(write_file) savefile every this many seconds, using C(-G).
      - Requires C(write_file).
    type: int
  post_rotate_command:
    description:
      - Command to run on each savefile, for example C(gzip) or C(bzip2), using C(-z).
      - Requires C(file_size) or C(rotate_seconds).
    type: str
  packet_buffered:
    description:
      - Write each packet to the C(write_file) as soon as it is received instead of when the buffer fills, using C(-U).
    type: bool
    default: false
  expression:
    description:
      - Boolean packet-selection expression, for example C(host sundown) or C(tcp port 22).
      - Passed to tcpdump as a single argument, so no shell quoting or escaping of parentheses is needed.
      - If omitted, all packets are processed. Mutually exclusive with C(filter_file).
    type: str
  list_interfaces:
    description:
      - List the network interfaces on which tcpdump can capture, using C(-D).
    type: bool
    default: false
  list_data_link_types:
    description:
      - List the known data link types for C(interface) and exit, using C(-L).
    type: bool
    default: false
  dump_filter_code:
    description:
      - Dump the compiled packet-matching code and stop.
      - C(d) uses C(-d) (human readable), C(dd) uses C(-dd) (C program fragment) and C(ddd) uses C(-ddd)
        (decimal numbers preceded by a count).
    type: str
    choices: ['d', 'dd', 'ddd']
  convert_to_names:
    description:
      - Attempt to convert network and broadcast addresses to names, using C(-a).
    type: bool
    default: false
  ascii:
    description:
      - Print each packet (minus its link level header) in ASCII, using C(-A).
    type: bool
    default: false
  link_level_header:
    description:
      - Print the link-level header on each dump line, using C(-e).
    type: bool
    default: false
  foreign_numeric:
    description:
      - Print foreign IPv4 addresses numerically rather than symbolically, using C(-f).
    type: bool
    default: false
  skip_tcp_checksum:
    description:
      - Skip verification of TCP checksums on interfaces that compute them in hardware, using C(-K).
    type: bool
    default: false
  no_name_resolution:
    description:
      - Do not convert host addresses and port numbers to names, using C(-n).
    type: bool
    default: false
  strip_domain:
    description:
      - Omit the domain name qualification of host names, using C(-N).
    type: bool
    default: false
  no_optimizer:
    description:
      - Do not run the packet-matching code optimizer, using C(-O).
    type: bool
    default: false
  no_promiscuous:
    description:
      - Do not put the interface into promiscuous mode, using C(-p).
    type: bool
    default: false
  quick:
    description:
      - Quick output, printing less protocol information, using C(-q).
    type: bool
    default: false
  absolute_sequence:
    description:
      - Print absolute rather than relative TCP sequence numbers, using C(-S).
    type: bool
    default: false
  undecoded_nfs:
    description:
      - Print undecoded NFS handles, using C(-u).
    type: bool
    default: false
  verbosity:
    description:
      - Output verbosity. C(1) uses C(-v), C(2) uses C(-vv) and C(3) uses C(-vvv).
    type: int
    choices: [0, 1, 2, 3]
  timestamp:
    description:
      - Timestamp format on each dump line.
      - C(none) uses C(-t), C(unformatted) uses C(-tt), C(delta) uses C(-ttt) (microseconds since the previous line),
        C(date) uses C(-tttt) (default format preceded by date) and C(delta_first) uses C(-ttttt)
        (microseconds since the first line).
    type: str
    choices: ['none', 'unformatted', 'delta', 'date', 'delta_first']
  hex_dump:
    description:
      - Print each packet in hexadecimal.
      - C(hex) uses C(-x) (without link level header), C(hex_link) uses C(-xx) (including link level header)
        and C(hex_ascii) uses C(-X) (hexadecimal and ASCII, without link level header).
    type: str
    choices: ['hex', 'hex_link', 'hex_ascii']
  packet_type:
    description:
      - Force packets selected by the expression to be interpreted as this type, using C(-T).
    type: str
    choices: ['cnfp', 'rpc', 'rtp', 'rtcp', 'snmp', 'tftp', 'vat', 'wb']
  data_link_type:
    description:
      - Set the data link type used while capturing, using C(-y).
    type: str
  run_as_user:
    description:
      - Run tcpdump with the system privileges of this user, using C(-Z).
    type: str
  mib_modules:
    description:
      - List of SMI MIB module definition files to load, each passed with C(-m).
    type: list
    elements: path
  tcp_md5_secret:
    description:
      - Shared secret used to validate the TCP-MD5 digests (RFC 2385) found in TCP segments, using C(-M).
    type: str
  esp_secret:
    description:
      - IPsec ESP decryption specification, using C(-E), in the form C(spi@ipaddr algo:secret).
      - Algorithms are C(des-cbc), C(3des-cbc), C(blowfish-cbc), C(rc3-cbc), C(cast128-cbc) or C(none).
      - Requires C(libcrypto) in C(LIBPATH); the module appends C(/opt/freeware/lib) to C(LIBPATH) for the command.
      - Intended for debugging only. The secret is hidden from the Ansible logs but is visible to other users
        in the process list while tcpdump runs.
    type: str
  old_esp_ah:
    description:
      - Assume ESP/AH packets are based on the old specification (RFC1825 to RFC1829), using C(-R).
    type: bool
    default: false
  roce_capture:
    description:
      - Capture RDMA over Converged Ethernet version 1 (RoCEv1) and version 2 (RoCEv2) kernel-bypass traffic in
        addition to regular traffic, using C(-RR).
      - Documented for AIX 7.2 only. The module fails on AIX 7.1 and warns on AIX 7.3.
      - Must be used with an interface directly backed by a RoCE capable hardware port (for example C(en1) on C(ent1)),
        and the ODM attribute C(sniffer_enable) of that port must be C(yes).
      - Intended to be used on its own, preferably together with C(write_file). Other flags may work but their
        behavior is not assured.
    type: bool
    default: false
  system_trace:
    description:
      - Enable filtered system tracing for the recorded packets, using C(-Q).
      - The AIX trace daemon must be running to record the network communication subsystem events.
    type: bool
    default: false
  socket_debug:
    description:
      - Set the socket debug flag (C(SO_DEBUG)) and the trace level on sockets, using C(-V).
      - Requires C(system_trace).
    type: bool
    default: false
notes:
  - Version differences between AIX 7.1, 7.2 and 7.3 are limited to C(roce_capture) (C(-RR)), which is only
    documented for AIX 7.2. All other flags are identical across the three releases.
  - The C(-l) flag (line-buffered stdout) is not exposed because the module always collects the output itself.
  - Packet tracing does not work inside a WPAR because the underlying BPF driver is not WPAR aware.
  - You can refer to the IBM documentation for additional information on the tcpdump command at
    U(https://www.ibm.com/docs/en/aix/7.1.0?topic=t-tcpdump-command),
    U(https://www.ibm.com/docs/en/aix/7.2.0?topic=t-tcpdump-command) and
    U(https://www.ibm.com/docs/en/aix/7.3.0?topic=t-tcpdump-command).
'''

EXAMPLES = r'''
- name: List the interfaces tcpdump can capture on
  ibm.power_aix.tcpdump:
    list_interfaces: true

- name: Capture 20 ICMP packets on en0 without name resolution
  ibm.power_aix.tcpdump:
    interface: en0
    count: 20
    no_name_resolution: true
    expression: icmp

- name: Capture SSH traffic for 30 seconds into a file, rotating and compressing it
  ibm.power_aix.tcpdump:
    interface: en0
    timeout: 30
    snaplen: 0
    write_file: /tmp/ssh.pcap
    file_size: 10
    post_rotate_command: gzip
    expression: tcp port 22

- name: Print the first 50 packets from a saved capture in hex and ASCII
  ibm.power_aix.tcpdump:
    read_file: /tmp/ssh.pcap
    count: 50
    hex_dump: hex_ascii

- name: Capture RoCE traffic on a RoCE backed interface (AIX 7.2)
  ibm.power_aix.tcpdump:
    interface: en1
    roce_capture: true
    count: 1000
    write_file: /tmp/roce.pcap
'''

RETURN = r'''
msg:
    description: The execution message.
    returned: always
    type: str
    sample: 'tcpdump executed successfully'
cmd:
    description: The tcpdump command that was (or, in check mode, would be) run.
    returned: always
    type: str
    sample: '/usr/sbin/tcpdump -i en0 -c 20 -n icmp'
rc:
    description: The return code of the tcpdump command.
    returned: always
    type: int
stdout:
    description: The standard output of the tcpdump command (the captured packet lines).
    returned: always
    type: str
stderr:
    description: The standard error of the tcpdump command (including the packet counters).
    returned: always
    type: str
timed_out:
    description: Whether the capture was stopped because C(timeout) was reached.
    returned: always
    type: bool
packets_captured:
    description: Number of packets captured, parsed from the tcpdump summary.
    returned: when tcpdump printed the summary
    type: int
packets_received_by_filter:
    description: Number of packets received by the filter, parsed from the tcpdump summary.
    returned: when tcpdump printed the summary
    type: int
packets_dropped_by_kernel:
    description: Number of packets dropped by the kernel for lack of buffer space, parsed from the tcpdump summary.
    returned: when tcpdump printed the summary
    type: int
'''

import os
import re
import signal
import threading

from ansible.module_utils.basic import AnsibleModule

TCPDUMP_SEARCH_DIRS = ['/usr/sbin', '/usr/bin', '/opt/freeware/sbin']
FREEWARE_LIB = '/opt/freeware/lib'

# Seconds to wait after SIGINT before a timed-out tcpdump is killed.
KILL_GRACE_SECONDS = 10

# Lowest AIX release on which -RR is documented, and the release for which the
# documentation (7.3.0) does not list it.
ROCE_MIN_VERSION = (7, 2)
ROCE_UNDOCUMENTED_VERSION = (7, 3)

TIMESTAMP_FLAGS = {
    'none': '-t',
    'unformatted': '-tt',
    'delta': '-ttt',
    'date': '-tttt',
    'delta_first': '-ttttt',
}
HEX_FLAGS = {
    'hex': '-x',
    'hex_link': '-xx',
    'hex_ascii': '-X',
}
BOOLEAN_FLAGS = [
    # (parameter, flag)
    ('convert_to_names', '-a'),
    ('ascii', '-A'),
    ('link_level_header', '-e'),
    ('foreign_numeric', '-f'),
    ('skip_tcp_checksum', '-K'),
    ('no_name_resolution', '-n'),
    ('strip_domain', '-N'),
    ('no_optimizer', '-O'),
    ('no_promiscuous', '-p'),
    ('system_trace', '-Q'),
    ('socket_debug', '-V'),
    ('quick', '-q'),
    ('old_esp_ah', '-R'),
    ('absolute_sequence', '-S'),
    ('undecoded_nfs', '-u'),
    ('packet_buffered', '-U'),
]
# Options whose presence selects a mode of operation; at most one may be used.
MODE_PARAMS = ['list_interfaces', 'list_data_link_types', 'dump_filter_code', 'read_file', 'write_file']
POSITIVE_INT_PARAMS = ['count', 'timeout', 'buffer_size', 'file_size', 'rotate_seconds']


def validate_params(module):
    """
    Validate option combinations that tcpdump itself would reject or that would
    make the module hang.
    """
    p = module.params

    modes = [m for m in MODE_PARAMS if p.get(m)]
    if len(modes) > 1:
        module.fail_json(msg="Only one of %s can be used at a time, got: %s." % (', '.join(MODE_PARAMS), ', '.join(modes)))

    if p.get('expression') and p.get('filter_file'):
        module.fail_json(msg="'expression' and 'filter_file' are mutually exclusive.")

    for name in POSITIVE_INT_PARAMS:
        if p.get(name) is not None and p[name] < 1:
            module.fail_json(msg="'%s' must be greater than 0." % name)
    if p.get('snaplen') is not None and p['snaplen'] < 0:
        module.fail_json(msg="'snaplen' must be 0 or greater.")

    for name in ('read_file', 'write_file'):
        if p.get(name) == '-':
            module.fail_json(msg="'%s' cannot be '-' (standard input/output); use a regular file path." % name)

    if p.get('read_file') and p.get('interface'):
        module.fail_json(msg="'interface' cannot be used together with 'read_file'.")

    for name in ('file_size', 'rotate_seconds'):
        if p.get(name) and not p.get('write_file'):
            module.fail_json(msg="'%s' requires 'write_file'." % name)

    if p.get('post_rotate_command') and not (p.get('file_size') or p.get('rotate_seconds')):
        module.fail_json(msg="'post_rotate_command' requires 'file_size' or 'rotate_seconds'.")

    if p.get('old_esp_ah') and p.get('roce_capture'):
        module.fail_json(msg="'old_esp_ah' (-R) and 'roce_capture' (-RR) cannot be used together.")

    if p.get('socket_debug') and not p.get('system_trace'):
        module.fail_json(msg="'socket_debug' (-V) must be used together with 'system_trace' (-Q).")

    # A live capture would otherwise run until interrupted, which would hang the play.
    live_capture = not (p.get('list_interfaces') or p.get('list_data_link_types')
                        or p.get('dump_filter_code') or p.get('read_file'))
    if live_capture and not (p.get('count') or p.get('timeout')):
        module.fail_json(msg="A live capture must be bounded: set 'count', 'timeout', or both.")


def get_aix_version(module):
    """
    Return the AIX (major, minor) version, e.g. (7, 2), or None if it cannot be determined.
    """
    oslevel = module.get_bin_path('oslevel')
    if oslevel:
        rc, out, dummy = module.run_command([oslevel])
        match = re.match(r'^\s*(\d+)\.(\d+)', out or '')
        if rc == 0 and match:
            return int(match.group(1)), int(match.group(2))
    return None


def check_roce_support(module):
    """
    -RR is documented for AIX 7.2 only: reject it on releases that predate it and
    warn on releases whose documentation does not list it.
    """
    version = get_aix_version(module)
    if version is None:
        module.warn("Unable to determine the AIX version; 'roce_capture' (-RR) is passed to tcpdump as is.")
        return
    if version < ROCE_MIN_VERSION:
        module.fail_json(msg="'roce_capture' (-RR) is not supported on AIX %d.%d; it requires AIX %d.%d." %
                         (version[0], version[1], ROCE_MIN_VERSION[0], ROCE_MIN_VERSION[1]))
    if version >= ROCE_UNDOCUMENTED_VERSION:
        module.warn("'roce_capture' (-RR) is documented for AIX 7.2 but is not listed in the AIX %d.%d "
                    "documentation; tcpdump fails if this level does not support it." % version)


def build_tcpdump_command(module, tcpdump_path='/usr/sbin/tcpdump'):
    """
    Build the tcpdump command as an argument list (no shell involved).
    """
    p = module.params
    cmd = [tcpdump_path]

    if p.get('list_interfaces'):
        cmd.append('-D')
    if p.get('list_data_link_types'):
        cmd.append('-L')
    if p.get('dump_filter_code'):
        cmd.append('-' + p['dump_filter_code'])

    if p.get('interface'):
        cmd.extend(['-i', p['interface']])
    if p.get('count'):
        cmd.extend(['-c', str(p['count'])])
    if p.get('snaplen') is not None:
        cmd.extend(['-s', str(p['snaplen'])])
    if p.get('buffer_size'):
        cmd.extend(['-B', str(p['buffer_size'])])

    if p.get('read_file'):
        cmd.extend(['-r', p['read_file']])
    if p.get('write_file'):
        cmd.extend(['-w', p['write_file']])
    if p.get('file_size'):
        cmd.extend(['-C', str(p['file_size'])])
    if p.get('rotate_seconds'):
        cmd.extend(['-G', str(p['rotate_seconds'])])
    if p.get('post_rotate_command'):
        cmd.extend(['-z', p['post_rotate_command']])
    if p.get('filter_file'):
        cmd.extend(['-F', p['filter_file']])

    for param, flag in BOOLEAN_FLAGS:
        if p.get(param):
            cmd.append(flag)
    if p.get('roce_capture'):
        cmd.append('-RR')

    if p.get('verbosity'):
        cmd.append('-' + 'v' * p['verbosity'])
    if p.get('timestamp'):
        cmd.append(TIMESTAMP_FLAGS[p['timestamp']])
    if p.get('hex_dump'):
        cmd.append(HEX_FLAGS[p['hex_dump']])
    if p.get('packet_type'):
        cmd.extend(['-T', p['packet_type']])
    if p.get('data_link_type'):
        cmd.extend(['-y', p['data_link_type']])
    if p.get('run_as_user'):
        cmd.extend(['-Z', p['run_as_user']])
    for mib in p.get('mib_modules') or []:
        cmd.extend(['-m', mib])
    if p.get('tcp_md5_secret'):
        cmd.extend(['-M', p['tcp_md5_secret']])
    if p.get('esp_secret'):
        cmd.extend(['-E', p['esp_secret']])

    if p.get('expression'):
        cmd.append(p['expression'])
    return cmd


def build_environ_update(module):
    """
    Environment variables to add for the command. -E needs libcrypto from the AIX Toolbox in LIBPATH.
    """
    if not module.params.get('esp_secret'):
        return {}
    libpath = os.environ.get('LIBPATH', '')
    if FREEWARE_LIB not in libpath.split(':'):
        libpath = (libpath + ':' if libpath else '') + FREEWARE_LIB
    return {'LIBPATH': libpath}


def run_tcpdump(module, cmd, environ_update=None, timeout=None):
    """
    Run tcpdump with module.run_command, stopping it with SIGINT after `timeout` seconds so that it
    still prints its packet counters (and killing it if it does not exit). run_command has no timeout
    of its own, so the timers are started from its before_communicate_callback.
    Returns (rc, stdout, stderr, timed_out).
    """
    state = {'timed_out': False}
    timers = []

    def kill(proc):
        try:
            proc.kill()
        except OSError:
            pass

    def interrupt(proc):
        state['timed_out'] = True
        try:
            proc.send_signal(signal.SIGINT)
        except OSError:
            pass
        killer = threading.Timer(KILL_GRACE_SECONDS, kill, [proc])
        killer.daemon = True
        timers.append(killer)
        killer.start()

    def start_timer(proc):
        if timeout:
            timer = threading.Timer(timeout, interrupt, [proc])
            timer.daemon = True
            timers.append(timer)
            timer.start()

    try:
        # expand_user_and_vars=False keeps '~' and '$' in the expression and file names literal.
        rc, stdout, stderr = module.run_command(cmd, environ_update=environ_update, expand_user_and_vars=False,
                                                before_communicate_callback=start_timer)
    finally:
        for timer in timers:
            timer.cancel()
    return rc, stdout, stderr, state['timed_out']


def parse_summary(stderr):
    """
    Parse the 'N packets captured' summary tcpdump prints on stderr.
    """
    summary = {}
    for key, pattern in (('packets_captured', r'(\d+) packets? captured'),
                         ('packets_received_by_filter', r'(\d+) packets? received by filter'),
                         ('packets_dropped_by_kernel', r'(\d+) packets? dropped by kernel')):
        match = re.search(pattern, stderr or '')
        if match:
            summary[key] = int(match.group(1))
    return summary


def main():
    module = AnsibleModule(
        argument_spec=dict(
            interface=dict(type='str'),
            count=dict(type='int'),
            timeout=dict(type='int'),
            snaplen=dict(type='int'),
            buffer_size=dict(type='int'),
            write_file=dict(type='path'),
            read_file=dict(type='path'),
            filter_file=dict(type='path'),
            file_size=dict(type='int'),
            rotate_seconds=dict(type='int'),
            post_rotate_command=dict(type='str'),
            packet_buffered=dict(type='bool', default=False),
            expression=dict(type='str'),
            list_interfaces=dict(type='bool', default=False),
            list_data_link_types=dict(type='bool', default=False),
            dump_filter_code=dict(type='str', choices=['d', 'dd', 'ddd']),
            convert_to_names=dict(type='bool', default=False),
            ascii=dict(type='bool', default=False),
            link_level_header=dict(type='bool', default=False),
            foreign_numeric=dict(type='bool', default=False),
            skip_tcp_checksum=dict(type='bool', default=False),
            no_name_resolution=dict(type='bool', default=False),
            strip_domain=dict(type='bool', default=False),
            no_optimizer=dict(type='bool', default=False),
            no_promiscuous=dict(type='bool', default=False),
            quick=dict(type='bool', default=False),
            absolute_sequence=dict(type='bool', default=False),
            undecoded_nfs=dict(type='bool', default=False),
            verbosity=dict(type='int', choices=[0, 1, 2, 3]),
            timestamp=dict(type='str', choices=sorted(TIMESTAMP_FLAGS)),
            hex_dump=dict(type='str', choices=sorted(HEX_FLAGS)),
            packet_type=dict(type='str', choices=['cnfp', 'rpc', 'rtp', 'rtcp', 'snmp', 'tftp', 'vat', 'wb']),
            data_link_type=dict(type='str'),
            run_as_user=dict(type='str'),
            mib_modules=dict(type='list', elements='path'),
            tcp_md5_secret=dict(type='str', no_log=True),
            esp_secret=dict(type='str', no_log=True),
            old_esp_ah=dict(type='bool', default=False),
            roce_capture=dict(type='bool', default=False),
            system_trace=dict(type='bool', default=False),
            socket_debug=dict(type='bool', default=False),
        ),
        supports_check_mode=True,
    )

    result = dict(changed=False, msg='', cmd='', rc=0, stdout='', stderr='', timed_out=False)

    validate_params(module)
    if module.params['roce_capture']:
        check_roce_support(module)

    tcpdump_path = module.get_bin_path('tcpdump', required=True, opt_dirs=TCPDUMP_SEARCH_DIRS)
    cmd = build_tcpdump_command(module, tcpdump_path)
    result['cmd'] = ' '.join(cmd)
    writes_file = bool(module.params['write_file'])

    if module.check_mode:
        result.update(changed=writes_file, msg='Check mode: tcpdump was not run.')
        module.exit_json(**result)

    rc, stdout, stderr, timed_out = run_tcpdump(module, cmd, build_environ_update(module), module.params['timeout'])

    result.update(rc=rc, stdout=stdout, stderr=stderr, timed_out=timed_out)
    result.update(parse_summary(stderr))

    # A capture stopped by the module's own timeout ends through SIGINT, which is expected.
    if rc != 0 and not (timed_out and rc in (-signal.SIGINT, -signal.SIGTERM)):
        result['msg'] = 'tcpdump failed with rc=%s: %s' % (rc, (stderr or '').strip())
        module.fail_json(**result)

    result['changed'] = writes_file
    result['msg'] = 'tcpdump executed successfully'
    if timed_out:
        result['msg'] += ' (stopped after %s seconds)' % module.params['timeout']
    module.exit_json(**result)


if __name__ == '__main__':
    main()
