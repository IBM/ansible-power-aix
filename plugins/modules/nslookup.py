#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

ANSIBLE_METADATA = {
    "metadata_version": "1.1",
    "status": ["preview"],
    "supported_by": "community",
}

DOCUMENTATION = r"""
---
author:
- Shreyansh Chamola (@schamola)
module: nslookup
short_description: Query Internet domain name servers using nslookup on AIX.
description:
- This module queries Domain Name System (DNS) servers using the AIX C(nslookup) command.
- The command is always run in non-interactive mode, looking up a single host or domain name.
- The module only reads information, it never makes any change on the system.
- Along with the raw output, the module returns a parsed version of the lookup result in I(nslookup_info).
version_added: '2.4.0'
requirements:
- AIX >= 7.1
- Python >= 3.8
options:
  name:
    description:
    - Specifies the host name, domain name or IP address that needs to be looked up.
    - If an IP address is provided, a reverse lookup is performed.
    - Only letters, digits, and the characters C(.), C(-), C(_), C(:) and C(*) are allowed,
      and the value cannot start with C(-).
    type: str
    required: true
  server:
    description:
    - Specifies the host name or IP address of the name server that needs to be queried.
    - If not provided, the default name server from C(/etc/resolv.conf) is used.
    type: str
  query_type:
    description:
    - Specifies the type of the DNS record to be queried, it maps to the C(-querytype) option.
    - If not provided, nslookup queries C(A) records, or C(PTR) records for an IP address.
    type: str
    choices: [ A, AAAA, ANY, CNAME, HINFO, MINFO, MX, NS, PTR, SOA, SRV, TXT, UINFO, WKS ]
  query_class:
    description:
    - Specifies the query class, it maps to the C(-class) option.
      C(IN) is Internet;
      C(CH) is Chaos;
      C(HESIOD) is MIT Athena Hesiod;
      C(ANY) matches any of the above.
    type: str
    choices: [ IN, CH, HESIOD, ANY ]
  domain:
    description:
    - Specifies the default domain name that is used for the lookup, it maps to the C(-domain) option.
    type: str
  port:
    description:
    - Specifies the TCP/UDP port of the name server, it maps to the C(-port) option.
    - The value must be between 1 and 65535. nslookup uses port 53 by default.
    type: int
  timeout:
    description:
    - Specifies the initial number of seconds to wait for a reply, it maps to the C(-timeout) option.
    - The value must be greater than 0.
    type: int
  retry:
    description:
    - Specifies the number of times a request is retried, it maps to the C(-retry) option.
    - The value must be greater than or equal to 0.
    type: int
  recurse:
    description:
    - If C(true), the name server is asked to query other servers if it does not have the information (C(-recurse)).
    - If C(false), recursion is disabled (C(-norecurse)).
    - If not provided, the nslookup default is used.
    type: bool
  search:
    description:
    - If C(true), the domain names in the search list are appended to the lookup name (C(-search)).
    - If C(false), the search list is not used (C(-nosearch)).
    - If not provided, the nslookup default is used.
    type: bool
  vc:
    description:
    - If C(true), a virtual circuit (TCP) is always used for the requests (C(-vc)).
    - If C(false), UDP is used (C(-novc)).
    - If not provided, the nslookup default is used.
    type: bool
  fail:
    description:
    - If C(true), the query is terminated when a SERVFAIL or referral response is received (C(-fail)).
    - If C(false), the next name server is tried (C(-nofail)).
    - If not provided, the nslookup default is used.
    type: bool
  debug:
    description:
    - Turns on debugging mode (C(-debug)), which prints details about the packets exchanged.
    - Parsing of the output into I(nslookup_info) is best effort when debugging is enabled.
    type: bool
    default: false
  d2:
    description:
    - Turns on the exhaustive debugging mode (C(-d2)), which prints every field of every packet.
    - Parsing of the output into I(nslookup_info) is best effort when debugging is enabled.
    type: bool
    default: false
notes:
  - Interactive mode of nslookup is not supported.
  - The module does not change anything on the system, so it always runs, even in check mode.
  - You can refer to the IBM documentation for additional information on the command used at
    U(https://www.ibm.com/docs/en/aix/7.2.0?topic=n-nslookup-command).
"""

EXAMPLES = r"""
- name: Look up the IP addresses of a host using the default name server
  ibm.power_aix.nslookup:
    name: ibm.com

- name: Look up a host using a specific name server
  ibm.power_aix.nslookup:
    name: ibm.com
    server: 8.8.8.8

- name: Perform a reverse lookup of an IP address
  ibm.power_aix.nslookup:
    name: 8.8.8.8

- name: Look up the mail exchanger records of a domain over TCP
  ibm.power_aix.nslookup:
    name: ibm.com
    query_type: MX
    vc: true

- name: Look up the name servers of a domain with a timeout and retries
  ibm.power_aix.nslookup:
    name: ibm.com
    query_type: NS
    timeout: 5
    retry: 2
  register: ns_result
"""

RETURN = r"""
msg:
    description: The execution message.
    returned: always
    type: str
    sample: "Successfully ran the following command: /usr/bin/nslookup ibm.com"
cmd:
    description: The command executed.
    returned: always
    type: str
    sample: "/usr/bin/nslookup -querytype=MX ibm.com"
rc:
    description: The command return code.
    returned: always
    type: int
stdout:
    description: The standard output of the command.
    returned: always
    type: str
stderr:
    description: The standard error of the command.
    returned: always
    type: str
changed:
    description: Shows if any change was made. It is always C(false) as the module only reads information.
    returned: always
    type: bool
nslookup_info:
    description: Parsed result of the lookup.
    returned: If the command ran successfully.
    type: dict
    contains:
        server:
            description: The name server that answered the query.
            type: str
            sample: "9.0.0.1"
        server_address:
            description: The address and port of the name server that answered the query.
            type: str
            sample: "9.0.0.1#53"
        authoritative:
            description: Whether the answer came from an authoritative name server.
            type: bool
        addresses:
            description: The name and address pairs found by the lookup.
            type: list
            elements: dict
            sample: [{"name": "ibm.com", "address": "104.67.152.5"}]
        records:
            description:
            - The other records found by the lookup, like MX, NS, PTR, CNAME or SOA records.
            - I(name) is the queried name, I(record) is the record description and I(value) is the record data.
            type: list
            elements: dict
            sample: [{"name": "ibm.com", "record": "mail exchanger", "value": "10 mx0a-001b2d01.pphosted.com."}]
        authoritative_servers:
            description: The lines listing the authoritative servers, returned when the name server provides them.
            type: list
            elements: str
"""

import re

from ansible.module_utils.basic import AnsibleModule

# Characters allowed in host names, domain names, IPv4 and IPv6 addresses.
NAME_PATTERN = re.compile(r"^[A-Za-z0-9_.:*-]+$")

# Matches lines like "ibm.com	mail exchanger = 10 mx.ibm.com."
RECORD_PATTERN = re.compile(r"^(\S+)\s+(.+?)\s*=\s*(.+)$")


####################################################################################
# Helper Functions
####################################################################################


def validate_name(module, param, value):
    """
    Utility function to make sure that a host/domain name can be safely passed to the command.

    arguments:
        module  (dict): Ansible module argument spec.
        param    (str): Name of the parameter being validated.
        value    (str): Value of the parameter.

    note:
        - In case the value is not valid, module exits with fail_json.
    """
    if value is None:
        return

    if (not value or len(value) > 255 or value.startswith("-")
            or not NAME_PATTERN.match(value)):
        module.fail_json(
            changed=False,
            msg=f"Invalid value '{value}' for '{param}'. It must be a valid host name, domain name"
                " or IP address, and must not start with '-'.",
        )


def validate_params(module):
    """
    Validates all the provided parameters before building the command.

    arguments:
        module  (dict): Ansible module argument spec.

    note:
        - In case any parameter is not valid, module exits with fail_json.
    """
    for param in ("name", "server", "domain"):
        validate_name(module, param, module.params[param])

    port = module.params["port"]
    if port is not None and not 1 <= port <= 65535:
        module.fail_json(changed=False, msg=f"Value of 'port' should be between 1-65535. Provided value - {port}")

    timeout = module.params["timeout"]
    if timeout is not None and timeout < 1:
        module.fail_json(changed=False, msg=f"Value of 'timeout' should be greater than 0. Provided value - {timeout}")

    retry = module.params["retry"]
    if retry is not None and retry < 0:
        module.fail_json(changed=False, msg=f"Value of 'retry' should not be negative. Provided value - {retry}")


def build_nslookup_command(module, nslookup_path):
    """
    Generates the nslookup command as per the provided attributes.

    arguments:
        module          (dict): Ansible module argument spec.
        nslookup_path    (str): Path of the nslookup binary.

    returns:
        cmd (list): The command along with its arguments.
    """
    params = module.params
    cmd = [nslookup_path]

    if params["query_type"]:
        cmd.append(f"-querytype={params['query_type']}")

    if params["query_class"]:
        cmd.append(f"-class={params['query_class']}")

    if params["domain"]:
        cmd.append(f"-domain={params['domain']}")

    if params["port"] is not None:
        cmd.append(f"-port={params['port']}")

    if params["timeout"] is not None:
        cmd.append(f"-timeout={params['timeout']}")

    if params["retry"] is not None:
        cmd.append(f"-retry={params['retry']}")

    # Toggle options, only added when explicitly provided, otherwise nslookup defaults are used
    for option in ("recurse", "search", "vc", "fail"):
        if params[option] is not None:
            cmd.append(f"-{option}" if params[option] else f"-no{option}")

    if params["debug"]:
        cmd.append("-debug")

    if params["d2"]:
        cmd.append("-d2")

    cmd.append(params["name"])

    if params["server"]:
        cmd.append(params["server"])

    return cmd


def parse_nslookup_output(stdout):
    """
    Parses the output of nslookup command.

    arguments:
        stdout  (str): Standard output of the nslookup command.

    returns:
        info (dict): Parsed information about the lookup.
    """
    info = {
        "server": "",
        "server_address": "",
        "authoritative": True,
        "addresses": [],
        "records": [],
        "authoritative_servers": [],
    }

    # Some lookups, like a reverse lookup with the default name server, print no
    # "Server:" header, so only expect the header block when it is present
    in_server_block = stdout.lstrip().startswith("Server:")
    in_auth_servers = False
    current_name = ""
    owner_name = ""

    for raw_line in stdout.splitlines():
        line = raw_line.strip()

        if not line:
            # The first blank line ends the block describing the queried server
            if info["server"]:
                in_server_block = False
            continue

        if in_server_block:
            if line.startswith("Server:"):
                info["server"] = line.split(":", 1)[1].strip()
            elif line.startswith("Address:") and info["server"]:
                info["server_address"] = line.split(":", 1)[1].strip()
                in_server_block = False
            continue

        if line.startswith("Non-authoritative answer"):
            info["authoritative"] = False
            continue

        if line.startswith("Authoritative answers can be found from"):
            in_auth_servers = True
            continue

        if in_auth_servers:
            info["authoritative_servers"].append(line)
            continue

        if line.startswith("Name:"):
            current_name = line.split(":", 1)[1].strip()
            continue

        if line.startswith("Address:") and current_name:
            info["addresses"].append({"name": current_name, "address": line.split(":", 1)[1].strip()})
            continue

        # SOA records are printed as the owner name on its own line, followed by
        # indented "field = value" lines, like "\torigin = ns1.ibm.com"
        if raw_line[:1] in (" ", "\t") and "=" in line and owner_name:
            field, value = line.split("=", 1)
            info["records"].append({
                "name": owner_name,
                "record": field.strip(),
                "value": value.strip(),
            })
            continue

        match = RECORD_PATTERN.match(line)
        if match:
            info["records"].append({
                "name": match.group(1),
                "record": match.group(2),
                "value": match.group(3),
            })
        elif "=" not in line and ":" not in line:
            owner_name = line

    return info


####################################################################################
# Main Function
####################################################################################


def main():
    module = AnsibleModule(
        supports_check_mode=True,
        argument_spec=dict(
            name=dict(type="str", required=True),
            server=dict(type="str"),
            query_type=dict(
                type="str",
                choices=["A", "AAAA", "ANY", "CNAME", "HINFO", "MINFO", "MX", "NS",
                         "PTR", "SOA", "SRV", "TXT", "UINFO", "WKS"],
            ),
            query_class=dict(type="str", choices=["IN", "CH", "HESIOD", "ANY"]),
            domain=dict(type="str"),
            port=dict(type="int"),
            timeout=dict(type="int"),
            retry=dict(type="int"),
            recurse=dict(type="bool"),
            search=dict(type="bool"),
            vc=dict(type="bool"),
            fail=dict(type="bool"),
            debug=dict(type="bool", default=False),
            d2=dict(type="bool", default=False),
        ),
    )

    results = dict(
        changed=False,
        cmd="",
        msg="",
        rc=0,
        stdout="",
        stderr="",
    )

    validate_params(module)

    nslookup_path = module.get_bin_path("nslookup", required=True, opt_dirs=["/opt/freeware/bin"])
    cmd = build_nslookup_command(module, nslookup_path)

    # The command is passed as a list, so no shell is involved while running it
    rc, stdout, stderr = module.run_command(cmd)

    results["cmd"] = " ".join(cmd)
    results["rc"] = rc
    results["stdout"] = stdout
    results["stderr"] = stderr

    if rc != 0:
        results["msg"] = f"Following command failed: {results['cmd']} ; Please see stdout and stderr for more information."
        module.fail_json(**results)

    results["msg"] = f"Successfully ran the following command: {results['cmd']}"
    results["nslookup_info"] = parse_nslookup_output(stdout)

    module.exit_json(**results)


if __name__ == "__main__":
    main()
