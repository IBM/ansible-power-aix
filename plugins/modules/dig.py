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
module: dig
short_description: Query Domain Name System (DNS) servers using dig on AIX.
description:
- This module interrogates DNS name servers using the AIX C(dig) (domain information groper) command.
- It performs DNS lookups and returns the answers from the queried name servers.
- The module only reads information, it never makes any change on the system.
- Along with the raw output, the module returns a parsed version of the response in I(dig_info).
version_added: '2.4.0'
requirements:
- AIX >= 7.1
- Python >= 3.8
options:
  name:
    description:
    - Specifies the name of the resource record that needs to be looked up.
    - Use C(.) to query the root zone.
    - Only letters, digits, and the characters C(.), C(-), C(_), C(:) and C(*) are allowed,
      and the value cannot start with C(-).
    - Exactly one of I(name) or I(reverse_lookup) is required.
    type: str
  reverse_lookup:
    description:
    - Specifies an IPv4 or IPv6 address for which a reverse lookup needs to be performed, it maps to the C(-x) flag.
    - The query type is automatically set to C(PTR) and the class to C(IN).
    - Exactly one of I(name) or I(reverse_lookup) is required.
    type: str
  server:
    description:
    - Specifies the host name or IP address of the name server that needs to be queried, it maps to C(@server).
    - If not provided, the name servers from C(/etc/resolv.conf) are used.
    type: str
  query_type:
    description:
    - Specifies the type of the DNS record to be queried, it maps to the C(-t) flag. For example C(A), C(MX), C(NS) or C(SOA).
    - Use C(AXFR) for a zone transfer, or C(ixfr=N) for an incremental zone transfer from SOA serial number N.
    - If not provided, C(dig) queries C(A) records.
    type: str
  query_class:
    description:
    - Specifies the query class, it maps to the C(-c) flag.
    - If not provided, C(dig) uses the C(IN) class.
    type: str
    choices: [ IN, CH, HS, NONE, ANY ]
  source_address:
    description:
    - Specifies the source IP address of the query, it maps to the C(-b) flag.
    - It must be an address of one of the network interfaces of the host, C(0.0.0.0) or C(::).
    type: str
  port:
    description:
    - Specifies the port of the name server that needs to be queried, it maps to the C(-p) flag.
    - The value must be between 1 and 65535. C(dig) uses port 53 by default.
    type: int
  key_file:
    description:
    - Specifies the file containing the TSIG key that is used to sign the DNS queries, it maps to the C(-k) flag.
    type: path
  ip_version:
    description:
    - Forces C(dig) to use only the specified IP transport.
      C(ipv4) maps to the C(-4) flag;
      C(ipv6) maps to the C(-6) flag.
    type: str
    choices: [ ipv4, ipv6 ]
  timeout:
    description:
    - Specifies the timeout of a query in seconds, it maps to the C(+time) query option.
    - The value must be greater than 0.
    type: int
  tries:
    description:
    - Specifies the number of times UDP queries are tried, it maps to the C(+tries) query option.
    - The value must be greater than 0.
    type: int
  retry:
    description:
    - Specifies the number of times UDP queries are retried, after the initial query, it maps to the C(+retry) query option.
    - The value must be greater than or equal to 0.
    type: int
  bufsize:
    description:
    - Specifies the UDP message buffer size advertised using EDNS0 in bytes, it maps to the C(+bufsize) query option.
    - The value must be between 0 and 65535.
    type: int
  edns:
    description:
    - Specifies the EDNS version to query with, it maps to the C(+edns) query option.
    - The value must be between 0 and 255.
    type: int
  domain:
    description:
    - Sets the search list to contain the single provided domain, it maps to the C(+domain) query option.
    - Search list processing is enabled, as if I(search=true) was provided.
    type: str
  ndots:
    description:
    - Specifies the number of dots that must appear in I(name) for it to be considered absolute,
      it maps to the C(+ndots) query option.
    - The value must be greater than or equal to 0.
    type: int
  query_options:
    description:
    - Specifies the boolean query options of C(dig).
    - For every option that is set to C(true), C(+option) is added to the command,
      and for every option that is set to C(false), C(+nooption) is added to the command.
    - Options that are not provided are not added, so the C(dig) defaults are used for them.
    type: dict
    suboptions:
      tcp:
        description:
        - Use TCP instead of UDP when querying the name servers.
        type: bool
      ignore:
        description:
        - Ignore truncation in UDP responses, instead of retrying with TCP.
        type: bool
      fail:
        description:
        - Do not try the next server if a SERVFAIL response is received.
        type: bool
      search:
        description:
        - Use the search list defined by the searchlist or domain directive in C(/etc/resolv.conf).
        type: bool
      aaonly:
        description:
        - Sets the C(aa) flag in the query.
        type: bool
      adflag:
        description:
        - Sets the AD (authentic data) bit in the query.
        type: bool
      cdflag:
        description:
        - Sets the CD (checking disabled) bit in the query, requesting the server to not perform DNSSEC validation.
        type: bool
      recursive:
        description:
        - Toggles the setting of the RD (recursion desired) bit in the query.
        type: bool
      dnssec:
        description:
        - Requests DNSSEC records to be sent, by setting the DNSSEC OK (DO) bit.
        type: bool
      nssearch:
        description:
        - Finds the authoritative name servers of the zone containing I(name) and displays their SOA records.
        type: bool
      trace:
        description:
        - Traces the delegation path from the root name servers for I(name).
        type: bool
      cmd:
        description:
        - Prints the initial comment in the output, identifying the version of C(dig) and the applied query options.
        type: bool
      short:
        description:
        - Provides a terse answer.
        type: bool
      identify:
        description:
        - Shows the IP address and port number that supplied the answer, when I(short=true).
        type: bool
      comments:
        description:
        - Displays the comment lines in the output.
        type: bool
      stats:
        description:
        - Prints the query statistics, like the time when the query was made and the size of the reply.
        type: bool
      qr:
        description:
        - Prints the query as it is sent.
        type: bool
      question:
        description:
        - Prints the question section of the query.
        type: bool
      answer:
        description:
        - Displays the answer section of the reply.
        type: bool
      authority:
        description:
        - Displays the authority section of the reply.
        type: bool
      additional:
        description:
        - Displays the additional section of the reply.
        type: bool
      all:
        description:
        - Sets or clears all the display flags.
        type: bool
      multiline:
        description:
        - Prints records like the SOA records in a verbose multi-line format with human-readable comments.
        type: bool
      cl:
        description:
        - Displays the CLASS of the records.
        type: bool
      ttlid:
        description:
        - Displays the TTL of the records.
        type: bool
      besteffort:
        description:
        - Attempts to display the contents of messages that are malformed.
        type: bool
notes:
  - Specifying the TSIG key on the command line (C(-y) flag) is intentionally not supported,
    as the key would be visible in the process listing. Use I(key_file) instead.
  - Batch mode (C(-f) flag) and C(.digrc) handling are not managed by the module.
  - The module does not change anything on the system, so it always runs, even in check mode.
  - You can refer to the IBM documentation for additional information on the command used at
    U(https://www.ibm.com/docs/en/aix/7.1.0?topic=d-dig-command).
"""

EXAMPLES = r"""
- name: Look up the A records of a host
  ibm.power_aix.dig:
    name: ibm.com

- name: Look up the MX records of a domain using a specific name server
  ibm.power_aix.dig:
    name: ibm.com
    query_type: MX
    server: 8.8.8.8

- name: Perform a reverse lookup of an IP address and get a terse answer
  ibm.power_aix.dig:
    reverse_lookup: 8.8.8.8
    query_options:
      short: true

- name: Look up the name servers of a domain over TCP, with timeout and tries
  ibm.power_aix.dig:
    name: ibm.com
    query_type: NS
    timeout: 3
    tries: 2
    query_options:
      tcp: true
  register: dig_result

- name: Trace the delegation path of a domain from the root name servers
  ibm.power_aix.dig:
    name: ibm.com
    query_options:
      trace: true
"""

RETURN = r"""
msg:
    description: The execution message.
    returned: always
    type: str
    sample: "Successfully ran the following command: /usr/bin/dig ibm.com"
cmd:
    description: The command executed.
    returned: always
    type: str
    sample: "/usr/bin/dig @8.8.8.8 -t MX ibm.com"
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
dig_info:
    description: Parsed response of the query.
    returned: If the command ran successfully.
    type: dict
    contains:
        status:
            description: The response status, like C(NOERROR), C(NXDOMAIN) or C(SERVFAIL).
            type: str
            sample: "NOERROR"
        flags:
            description: The flags set in the response header.
            type: list
            elements: str
            sample: ["qr", "rd", "ra"]
        answer:
            description: The records of the answer section.
            type: list
            elements: dict
            sample: [{"name": "ibm.com.", "ttl": 300, "class": "IN", "type": "A", "data": "104.67.152.5"}]
        authority:
            description: The records of the authority section.
            type: list
            elements: dict
        additional:
            description: The records of the additional section.
            type: list
            elements: dict
        short_answer:
            description: The lines of the output, when I(query_options.short=true) is provided.
            type: list
            elements: str
        query_time_msec:
            description: The time taken by the query in milliseconds.
            type: int
            sample: 23
        server:
            description: The name server that answered the query.
            type: str
            sample: "8.8.8.8#53(8.8.8.8)"
        msg_size:
            description: The size of the received message in bytes.
            type: int
            sample: 55
"""

import ipaddress
import os
import re

from ansible.module_utils.basic import AnsibleModule

# Characters allowed in host names, domain names, IPv4 and IPv6 addresses.
NAME_PATTERN = re.compile(r"^[A-Za-z0-9_.:*-]+$")

# Record types like "MX", "TYPE65" or "NSEC3PARAM", and "ixfr=N" for incremental zone transfers.
QUERY_TYPE_PATTERN = re.compile(r"^([A-Za-z][A-Za-z0-9-]{0,15}|[Ii][Xx][Ff][Rr]=[0-9]{1,10})$")

BOOL_QUERY_OPTIONS = [
    "tcp", "ignore", "fail", "search", "aaonly", "adflag", "cdflag", "recursive",
    "dnssec", "nssearch", "trace", "cmd", "short", "identify", "comments", "stats",
    "qr", "question", "answer", "authority", "additional", "all", "multiline",
    "cl", "ttlid", "besteffort",
]

# Exit codes of dig, as per the BIND 9 documentation
EXIT_CODES = {
    1: "Usage error.",
    8: "Couldn't open batch file.",
    9: "No reply from server.",
    10: "Internal error.",
}

SECTIONS = {
    "ANSWER SECTION:": "answer",
    "AUTHORITY SECTION:": "authority",
    "ADDITIONAL SECTION:": "additional",
}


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


def validate_ip(module, param, value):
    """
    Utility function to make sure that the provided value is a valid IPv4 or IPv6 address.

    arguments:
        module  (dict): Ansible module argument spec.
        param    (str): Name of the parameter being validated.
        value    (str): Value of the parameter.

    note:
        - In case the value is not valid, module exits with fail_json.
    """
    if value is None:
        return

    try:
        ipaddress.ip_address(value)
    except ValueError:
        module.fail_json(changed=False, msg=f"Invalid value '{value}' for '{param}'. It must be a valid IPv4 or IPv6 address.")


def validate_range(module, param, minimum, maximum=None):
    """
    Utility function to make sure that an integer parameter is in the accepted range.

    arguments:
        module  (dict): Ansible module argument spec.
        param    (str): Name of the parameter being validated.
        minimum  (int): Minimum accepted value.
        maximum  (int): Maximum accepted value, None if there is no upper limit.

    note:
        - In case the value is not valid, module exits with fail_json.
    """
    value = module.params[param]
    if value is None:
        return

    if value < minimum or (maximum is not None and value > maximum):
        if maximum is None:
            limit = f"greater than or equal to {minimum}"
        else:
            limit = f"between {minimum}-{maximum}"
        module.fail_json(changed=False, msg=f"Value of '{param}' should be {limit}. Provided value - {value}")


def validate_params(module):
    """
    Validates all the provided parameters before building the command.

    arguments:
        module  (dict): Ansible module argument spec.

    note:
        - In case any parameter is not valid, module exits with fail_json.
    """
    params = module.params

    for param in ("name", "server", "domain"):
        validate_name(module, param, params[param])

    validate_ip(module, "reverse_lookup", params["reverse_lookup"])
    validate_ip(module, "source_address", params["source_address"])

    if params["query_type"] is not None and not QUERY_TYPE_PATTERN.match(params["query_type"]):
        module.fail_json(changed=False, msg=f"Invalid value '{params['query_type']}' for 'query_type'.")

    if params["key_file"] is not None and not os.path.isfile(params["key_file"]):
        module.fail_json(changed=False, msg=f"The provided key file '{params['key_file']}' does not exist, please check and re-run.")

    validate_range(module, "port", 1, 65535)
    validate_range(module, "timeout", 1)
    validate_range(module, "tries", 1)
    validate_range(module, "retry", 0)
    validate_range(module, "bufsize", 0, 65535)
    validate_range(module, "edns", 0, 255)
    validate_range(module, "ndots", 0)


def build_dig_command(module, dig_path):
    """
    Generates the dig command as per the provided attributes.

    arguments:
        module  (dict): Ansible module argument spec.
        dig_path (str): Path of the dig binary.

    returns:
        cmd (list): The command along with its arguments.
    """
    params = module.params
    cmd = [dig_path]

    if params["server"]:
        cmd.append(f"@{params['server']}")

    if params["source_address"]:
        cmd += ["-b", params["source_address"]]

    if params["query_class"]:
        cmd += ["-c", params["query_class"]]

    if params["key_file"]:
        cmd += ["-k", params["key_file"]]

    if params["port"] is not None:
        cmd += ["-p", str(params["port"])]

    if params["query_type"]:
        cmd += ["-t", params["query_type"]]

    if params["ip_version"] == "ipv4":
        cmd.append("-4")
    elif params["ip_version"] == "ipv6":
        cmd.append("-6")

    if params["reverse_lookup"]:
        cmd += ["-x", params["reverse_lookup"]]
    else:
        # -q makes sure the name is never interpreted as a type, a class or an option
        cmd += ["-q", params["name"]]

    value_options = [
        ("timeout", "time"),
        ("tries", "tries"),
        ("retry", "retry"),
        ("bufsize", "bufsize"),
        ("edns", "edns"),
        ("ndots", "ndots"),
        ("domain", "domain"),
    ]
    for param, option in value_options:
        if params[param] is not None:
            cmd.append(f"+{option}={params[param]}")

    # Boolean query options, only added when explicitly provided, otherwise dig defaults are used
    query_options = params["query_options"] or {}
    for option in BOOL_QUERY_OPTIONS:
        if query_options.get(option) is not None:
            cmd.append(f"+{option}" if query_options[option] else f"+no{option}")

    return cmd


def parse_record(line):
    """
    Parses a resource record line of the dig output.

    arguments:
        line (str): Resource record line, like "ibm.com. 300 IN A 104.67.152.5".

    returns:
        record (dict): Parsed record, None if the line could not be parsed.
    """
    fields = line.split(None, 4)
    if len(fields) < 5 or not fields[1].isdigit():
        return None

    return {
        "name": fields[0],
        "ttl": int(fields[1]),
        "class": fields[2],
        "type": fields[3],
        "data": fields[4],
    }


def parse_dig_output(stdout, short=False):
    """
    Parses the output of dig command.

    arguments:
        stdout  (str): Standard output of the dig command.
        short  (bool): True if the output was generated using +short query option.

    returns:
        info (dict): Parsed information about the response.
    """
    info = {
        "status": "",
        "flags": [],
        "answer": [],
        "authority": [],
        "additional": [],
        "short_answer": [],
        "query_time_msec": None,
        "server": "",
        "msg_size": None,
    }

    if short:
        info["short_answer"] = [line.strip() for line in stdout.splitlines() if line.strip()]
        return info

    section = None

    for raw_line in stdout.splitlines():
        line = raw_line.strip()

        if not line:
            section = None
            continue

        if line.startswith(";"):
            comment = line.lstrip(";").strip()

            if comment in SECTIONS:
                section = SECTIONS[comment]
                continue

            status = re.search(r"status:\s*([A-Z]+)", comment)
            if status:
                info["status"] = status.group(1)

            flags = re.match(r"flags:\s*([a-z ]*);", comment)
            if flags:
                info["flags"] = flags.group(1).split()

            query_time = re.match(r"Query time:\s*(\d+)\s*msec", comment)
            if query_time:
                info["query_time_msec"] = int(query_time.group(1))

            server = re.match(r"SERVER:\s*(\S+)", comment)
            if server:
                info["server"] = server.group(1)

            msg_size = re.match(r"MSG SIZE\s+rcvd:\s*(\d+)", comment)
            if msg_size:
                info["msg_size"] = int(msg_size.group(1))

            continue

        if section:
            record = parse_record(line)
            if record:
                info[section].append(record)

    return info


####################################################################################
# Main Function
####################################################################################


def main():
    module = AnsibleModule(
        supports_check_mode=True,
        argument_spec=dict(
            name=dict(type="str"),
            reverse_lookup=dict(type="str"),
            server=dict(type="str"),
            query_type=dict(type="str"),
            query_class=dict(type="str", choices=["IN", "CH", "HS", "NONE", "ANY"]),
            source_address=dict(type="str"),
            port=dict(type="int"),
            key_file=dict(type="path"),
            ip_version=dict(type="str", choices=["ipv4", "ipv6"]),
            timeout=dict(type="int"),
            tries=dict(type="int"),
            retry=dict(type="int"),
            bufsize=dict(type="int"),
            edns=dict(type="int"),
            domain=dict(type="str"),
            ndots=dict(type="int"),
            query_options=dict(
                type="dict",
                options={option: dict(type="bool") for option in BOOL_QUERY_OPTIONS},
            ),
        ),
        mutually_exclusive=[["name", "reverse_lookup"]],
        required_one_of=[["name", "reverse_lookup"]],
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

    dig_path = module.get_bin_path("dig", required=True, opt_dirs=["/opt/freeware/bin"])
    cmd = build_dig_command(module, dig_path)

    # The command is passed as a list, so no shell is involved while running it
    rc, stdout, stderr = module.run_command(cmd)

    results["cmd"] = " ".join(cmd)
    results["rc"] = rc
    results["stdout"] = stdout
    results["stderr"] = stderr

    if rc != 0:
        results["msg"] = f"Following command failed: {results['cmd']} ; {EXIT_CODES.get(rc, '')}"
        results["msg"] += " Please see stdout and stderr for more information."
        module.fail_json(**results)

    query_options = module.params["query_options"] or {}

    results["msg"] = f"Successfully ran the following command: {results['cmd']}"
    results["dig_info"] = parse_dig_output(stdout, short=bool(query_options.get("short")))

    module.exit_json(**results)


if __name__ == "__main__":
    main()
