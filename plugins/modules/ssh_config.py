#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

ANSIBLE_METADATA = {'metadata_version': '1.1',
                    'status': ['preview'],
                    'supported_by': 'community'}

DOCUMENTATION = r'''
---
author:
- AIX Development Team (@vivekpandeyibm)
module: ssh_config
short_description: Manage the OpenSSH client configuration file on AIX.
description:
- Reads, sets and removes directives in the system-wide OpenSSH client configuration file C(/etc/ssh/ssh_config).
- A directive is managed in the global part of the file, in a C(Host) block selected with I(host),
  or in a C(Match) block selected with I(match).
- Every change is checked with C(ssh -G) on a temporary copy before the real file is replaced,
  so an invalid directive or an invalid value never reaches the configuration file.
- The changes are used by the next ssh connection, no service has to be restarted.
version_added: '2.4.0'
requirements:
- AIX >= 7.1 TL3
- Python >= 3.6
- OpenSSH (openssh.base.client)
- Root user
options:
  action:
    description:
    - Specifies the operation to perform.
    - C(get) to return the value in the file and the effective value of the directives in I(names).
    - C(list) to list the active directives. Without I(host) and I(match), the global part, all the C(Host) blocks
      and all the C(Match) blocks are listed. With I(host) or I(match), only this block is listed.
    - C(set) to set the directives of I(directives).
    - C(remove) to remove the directives of I(names) from the global part, or from the block of I(host) or I(match).
    - C(remove_host) to remove the full C(Host) block of I(host), the C(Host) line and all its directives.
    - C(remove_match) to remove the full C(Match) block of I(match), the C(Match) line and all its directives.
    type: str
    choices: [ get, list, set, remove, remove_host, remove_match ]
    required: true
  host:
    description:
    - Selects the C(Host) block to read or to change, with the patterns written after the C(Host) keyword,
      for example C(bastion.example.com) or C(*.example.com).
    - The pattern C(*) is the C(Host *) block, it is not the global part.
    - With I(action=set) the block is added if it does not exist.
    - Required when I(action=remove_host).
    - The patterns must be written as in the file, only the spaces are not taken into account.
      For example C(web1 web2) and C(web2 web1) are two different blocks.
    - Mutually exclusive with I(match).
    type: str
  match:
    description:
    - Selects the C(Match) block to read or to change, with the conditions written after the C(Match) keyword,
      for example C(user oracle) or C(host *.prod.example.com localuser root).
    - With I(action=set) the block is added if it does not exist.
    - Required when I(action=remove_match).
    - The conditions must be written as in the file, only the spaces are not taken into account.
      For example C(user oracle host web1) and C(host web1 user oracle) are two different blocks.
    - Mutually exclusive with I(host).
    type: str
  directives:
    description:
    - Directives to set, as pairs of directive name and value, for example C(ServerAliveInterval) with the value C(60).
    - Required when I(action=set).
    - Always quote the values, otherwise YAML turns C(no) into a boolean. A boolean is converted
      to C(yes) or C(no).
    type: dict
  names:
    description:
    - Names of the directives to read or to remove.
    - Required when I(action=get) or I(action=remove).
    - The names are not case sensitive.
    type: list
    elements: str
  path:
    description:
    - Configuration file to use.
    - Useful to test a change on a copy of the file.
    type: path
    default: /etc/ssh/ssh_config
  backup:
    description:
    - Creates a backup copy of the configuration file before changing it.
    type: bool
    default: true
notes:
  - If neither I(host) nor I(match) is specified, the global part of the file is used. It is the part before
    the first C(Host) or C(Match) line, its directives apply to all the connections.
  - A C(Host) block applies when the host name matches one of its patterns. A C(Match) block applies when all
    its conditions are true, for example the remote user with C(user), the local user with C(localuser),
    or the result of a command with C(exec). A block has no end keyword, it goes up to the next C(Host)
    or C(Match) line, or to the end of the file.
  - ssh uses the first value it finds for a directive. It reads the command line, then the file C(~/.ssh/config)
    of the user, then this file. In this file, the global part is read first, then the blocks from the top to the
    bottom. So the values of this file are defaults that a user can override.
  - A value set in the global part is used for all the connections, and no block can change it.
    To set a default that a block can change, set it in the C(Host *) block with I(host=*).
  - When a value is ignored because of this order, the message says it. Only the global part and the C(Host *)
    blocks are checked, the other patterns and conditions are not compared. Directives that ssh uses with all their
    values, such as C(IdentityFile), are not checked.
  - A new C(Host) or C(Match) block is added just before the first C(Host *) block, so that C(Host *) keeps the
    defaults for the other connections. If there is no C(Host *) block, or if I(host=*), it is added at the end of
    the file.
  - Directive names are not case sensitive. The case used in the file is kept when a directive is updated.
  - Values are compared without taking the spaces into account, so the module is idempotent.
    The quotes are part of the value, so C("/root/key") and C(/root/key) are two different values.
  - In the global part, a new directive is added after the last directive of the global part, or before the first
    C(Host) or C(Match) line. In a block, it is added after the last directive of the block.
  - I(action=remove) deletes the active line. If it was the last directive of a block, the C(Host) or C(Match)
    line is kept. Use I(action=remove_host) or I(action=remove_match) to remove it.
  - I(action=remove_host) and I(action=remove_match) remove the lines from the C(Host) or C(Match) line to the last
    directive of the block. The comments and blank lines after the last directive are kept, because they can belong
    to the next part of the file. I(names) cannot be used with these actions.
  - All the actions are idempotent. A directive that is already set, a directive or a block that is
    already removed, gives C(changed=false) and the file is not written.
  - I(action=set) and I(action=remove) fail if the directive has more than one active line in the selected part
    of the file (for example C(IdentityFile)), or if I(host) or I(match) selects more than one block.
    Edit the file manually. I(action=get) and I(action=list) return all the lines.
  - I(action=get) returns the effective values from C(ssh -G). Without I(host) and I(match), they are the values for
    C(localhost), so they also include the blocks that match C(localhost), for example C(Host *).
    With I(host), they are not available if I(host) is a pattern such as C(*.example.com) or has several names.
    With I(match), they are not available, because they depend on the connection.
  - A C(Match exec) block runs its command each time ssh reads the file, also during the C(ssh -G) check.
  - C(Include) directives are not followed.
  - In check mode a temporary file is created in the directory of the configuration file to run C(ssh -G),
    then it is removed.
  - You can refer to the IBM documentation for additional information on OpenSSH on AIX at
    U(https://www.ibm.com/docs/en/aix/7.3.0?topic=openssh-using-aix).
'''

EXAMPLES = r'''
- name: List the global part, all the Host blocks and all the Match blocks of ssh_config
  ibm.power_aix.ssh_config:
    action: list

- name: List the directives of one Host block
  ibm.power_aix.ssh_config:
    action: list
    host: bastion.example.com

- name: Get the value in the file and the effective value of two directives
  ibm.power_aix.ssh_config:
    action: get
    names:
      - StrictHostKeyChecking
      - ServerAliveInterval
  register: ssh_values

- name: Set the defaults for all the hosts, a block can change them
  ibm.power_aix.ssh_config:
    action: set
    host: '*'
    directives:
      StrictHostKeyChecking: 'ask'
      ServerAliveInterval: '60'

- name: Set the options of a jump host, the Host block is added if needed
  ibm.power_aix.ssh_config:
    action: set
    host: bastion.example.com
    directives:
      User: 'admin'
      ForwardAgent: 'yes'

- name: Use another key when the remote user is oracle, the Match block is added if needed
  ibm.power_aix.ssh_config:
    action: set
    match: 'user oracle'
    directives:
      IdentityFile: '/root/.ssh/oracle_key'

- name: Set a value for all the connections in the global part, no block can change it
  ibm.power_aix.ssh_config:
    action: set
    directives:
      HashKnownHosts: 'yes'

- name: Remove a directive from a Host block
  ibm.power_aix.ssh_config:
    action: remove
    host: bastion.example.com
    names:
      - ForwardAgent

- name: Remove the full Host block of the jump host
  ibm.power_aix.ssh_config:
    action: remove_host
    host: bastion.example.com

- name: Remove the full Match block of the oracle user
  ibm.power_aix.ssh_config:
    action: remove_match
    match: 'user oracle'

- name: Test a change on a copy of the file
  ibm.power_aix.ssh_config:
    action: set
    path: /tmp/ssh_config.test
    directives:
      ConnectTimeout: '30'
    backup: false
'''

RETURN = r'''
msg:
    description: The execution message.
    returned: always
    type: str
    sample: "StrictHostKeyChecking changed from 'no' to 'ask' in the Host * block"
stdout:
    description: The standard output of the command that failed.
    returned: always
    type: str
stderr:
    description: The standard error of the command that failed.
    returned: always
    type: str
backup_file:
    description: Path of the backup file, empty if no backup was made.
    returned: always
    type: str
    sample: '/etc/ssh/ssh_config.4981.2026-10-20@10:30:15~'
directives:
    description:
    - When I(action=get), the values in the file (I(file_value)) and the effective values from C(ssh -G)
      (I(effective)) of each name. They are lists, because some directives can be given several times.
      I(effective) is empty if C(ssh -G) failed, if I(host) is a pattern or if I(match) is specified,
      then the reason is in I(msg).
    - When I(action=list), the values of each active directive of the global part, or of the block of I(host)
      or I(match).
    - When I(action=set) or I(action=remove), the value before (I(previous)) and after (I(current))
      the operation of each directive. An empty value means that the directive is not in the file.
    - When I(action=remove_host) or I(action=remove_match), the values of the directives of the removed block.
    returned: always
    type: dict
    sample:
        StrictHostKeyChecking:
            previous: 'no'
            current: 'ask'
host_blocks:
    description: The C(Host) blocks of the file, with their patterns and the values of their active directives.
    returned: when I(action=list) and neither I(host) nor I(match) is specified
    type: list
    elements: dict
    sample:
        - pattern: 'bastion.example.com'
          directives:
              ForwardAgent: ['yes']
match_blocks:
    description: The C(Match) blocks of the file, with their conditions and the values of their active directives.
    returned: when I(action=list) and neither I(host) nor I(match) is specified
    type: list
    elements: dict
    sample:
        - condition: 'user oracle'
          directives:
              IdentityFile: ['/root/.ssh/oracle_key']
'''
import os
import re
import tempfile

from ansible.module_utils.basic import AnsibleModule
__metaclass__ = type

results = None

SSH = '/usr/bin/ssh'

# A directive name starts with a letter, then letters or digits. Example: ServerAliveInterval
NAME_PATTERN = re.compile(r'^[A-Za-z][A-Za-z0-9]*$')

# A directive looks like:   Name value   or   Name=value   or   Name = value
# Example:  StrictHostKeyChecking ask
DIRECTIVE_PATTERN = re.compile(r'''
    ^\s*                        # optional spaces at the start
    ([A-Za-z][A-Za-z0-9]*)      # group 1: the name, starts with a letter (so # comments never match)
    (?:\s*=\s*|\s+)             # separator: = with optional spaces, or spaces
    (\S.*?)                     # group 2: the value
    \s*$                        # optional spaces at the end
''', re.VERBOSE)

# Host and Match start a block of directives that apply only to some connections.
# A block has no end keyword: it goes up to the next Host or Match line, or to the end of the file.
HOST_KEYWORD = 'host'
MATCH_KEYWORD = 'match'
BLOCK_KEYWORDS = (HOST_KEYWORD, MATCH_KEYWORD)

# Directives that ssh uses with all their values, not only with the first one
DIRECTIVES_WITH_SEVERAL_VALUES = ('identityfile', 'certificatefile', 'localforward', 'remoteforward',
                                  'dynamicforward', 'sendenv', 'setenv')

# Characters that make a Host pattern. ssh -G needs one host name, it cannot read the values of a pattern.
# Examples of patterns:  *.example.com   web?   !test   web1 web2   web1,web2
PATTERN_CHARACTERS = re.compile(r'[\s*?!,]')

# Spaces written in front of the directives of a new block
BLOCK_INDENT = '    '


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def parse_line(line):
    '''
    Parse one line of the ssh configuration file.
    arguments:
        line (str): line to parse
    return:
        tuple (name, value), None if the line is empty, a comment or not a directive
    '''
    directive_match = DIRECTIVE_PATTERN.match(line)
    if not directive_match:
        return None
    return directive_match.group(1), directive_match.group(2)


def normalize(value):
    '''
    Remove the extra spaces of a value, so that two values can be compared.
    arguments:
        value (str): value of a directive
    return:
        value with one space between the words
    '''
    return ' '.join(value.split())


def format_value(value):
    '''
    Convert a value given in the playbook to the text written in the file.
    A boolean is converted to yes or no, because YAML turns an unquoted no into False.
    arguments:
        value: value of a directive
    return:
        value as a string
    '''
    if isinstance(value, bool):
        return 'yes' if value else 'no'
    return str(value).strip()


def get_indent(line):
    '''
    Get the spaces at the start of a line.
    arguments:
        line (str): line of the file
    return:
        spaces and tabs in front of the text
    '''
    return line[:len(line) - len(line.lstrip())]


def make_line(name, value, indent):
    '''
    Build one line of the configuration file.
    arguments:
        name   (str): directive name
        value  (str): directive value
        indent (str): spaces in front of the directive
    return:
        line ending with a new line
    '''
    return f'{indent}{name} {value}\n'


def describe_part(target_block):
    '''
    Describe the part of the file in which a directive is managed, for the messages.
    arguments:
        target_block (dict): keyword (host, match, None for the global part) and value of the selected block
    return:
        text describing the part of the file, for example: global part, Host web01 block, Match user oracle block
    '''
    if target_block['keyword'] is None:
        return 'global part'
    return f"{target_block['keyword'].capitalize()} {target_block['value']} block"


# ---------------------------------------------------------------------------
# Parts of the file: the global part, the Host blocks and the Match blocks
# ---------------------------------------------------------------------------

def get_sections(config_lines):
    '''
    Split the file in parts. The global part is the part before the first Host or Match line,
    then each Host block and each Match block goes up to the next Host or Match line, or to the end of the file.
    arguments:
        config_lines (list): lines of the file
    return:
        list of dictionaries, the first one is the global part:
            type         (str): global, host or match
            value        (str): patterns after Host or conditions after Match, empty for the global part
            header_index (int): index of the Host or Match line, -1 for the global part
            start_index  (int): index of the first line of the part
            end_index    (int): index after the last line of the part
    '''
    sections = [{'type': 'global', 'value': '', 'header_index': -1,
                 'start_index': 0, 'end_index': len(config_lines)}]

    for line_index, line in enumerate(config_lines):
        parsed_line = parse_line(line)

        # Skip the comments and the blank lines
        if parsed_line is None:
            continue

        name_in_file, value_in_file = parsed_line
        block_keyword = name_in_file.lower()
        if block_keyword not in BLOCK_KEYWORDS:
            continue

        # The previous part ends on this Host or Match line, a new block starts after it
        sections[-1]['end_index'] = line_index
        sections.append({'type': block_keyword, 'value': normalize(value_in_file), 'header_index': line_index,
                         'start_index': line_index + 1, 'end_index': len(config_lines)})
    return sections


def get_section(module, config_path, config_lines, target_block):
    '''
    Get the part of the file selected by the host or the match option.
    arguments:
        module       (dict): The Ansible module
        config_path  (str):  configuration file
        config_lines (list): lines of the file
        target_block (dict): keyword (host, match, None for the global part) and value of the selected block
    note:
        Exits with fail_json in case of error
    return:
        dictionary describing the part, None if the block is not in the file
    '''
    all_sections = get_sections(config_lines)
    if target_block['keyword'] is None:
        return all_sections[0]

    matching_sections = []
    for section in all_sections:
        if section['type'] == target_block['keyword'] and section['value'] == target_block['value']:
            matching_sections.append(section)

    if len(matching_sections) > 1:
        results['msg'] = f'The {describe_part(target_block)} is {len(matching_sections)} times in {config_path}, ' \
                         f'this module changes only one block. Edit the file manually.'
        module.fail_json(**results)
    if matching_sections:
        return matching_sections[0]
    return None


def get_active_directives(config_lines, section):
    '''
    Get the active directives of one part of the file.
    arguments:
        config_lines (list): lines of the file
        section      (dict): part of the file, None if it is not in the file
    return:
        list of tuples (index of the line, name in the file, value)
    '''
    active_directives = []
    if section is None:
        return active_directives

    for line_index in range(section['start_index'], section['end_index']):
        parsed_line = parse_line(config_lines[line_index])

        # Skip the comments and the blank lines
        if parsed_line is None:
            continue

        name_in_file, value_in_file = parsed_line
        active_directives.append((line_index, name_in_file, value_in_file))
    return active_directives


def find_directive(config_lines, section, name):
    '''
    Find the active lines of one directive in one part of the file. The name is not case sensitive.
    arguments:
        config_lines (list): lines of the file
        section      (dict): part of the file, None if it is not in the file
        name         (str):  directive name given in the playbook
    return:
        list of tuples (index of the line, name in the file, value)
    '''
    found_lines = []
    for line_index, name_in_file, value_in_file in get_active_directives(config_lines, section):
        if name_in_file.lower() == name.lower():
            found_lines.append((line_index, name_in_file, value_in_file))
    return found_lines


def get_directive_values(config_lines, section):
    '''
    Get the values of all the active directives of one part of the file.
    A directive given on several lines (for example IdentityFile) has several values.
    arguments:
        config_lines (list): lines of the file
        section      (dict): part of the file
    return:
        dictionary name in the file -> list of values
    '''
    directive_values = {}

    # Keep the case of the first line, so that IdentityFile and identityfile are one entry
    first_name_by_lower_name = {}

    for _line_index, name_in_file, value_in_file in get_active_directives(config_lines, section):
        first_name = first_name_by_lower_name.setdefault(name_in_file.lower(), name_in_file)
        directive_values.setdefault(first_name, []).append(value_in_file)
    return directive_values


# ---------------------------------------------------------------------------
# Add a directive to the lines of the file
# ---------------------------------------------------------------------------

def insert_line(config_lines, line_index, new_line):
    '''
    Insert a line in the file.
    arguments:
        config_lines (list): lines of the file, changed by this function
        line_index   (int):  position of the new line
        new_line     (str):  line to insert
    '''
    # Make sure the previous line ends with a new line, or the directive would be part of it
    if line_index > 0 and not config_lines[line_index - 1].endswith('\n'):
        config_lines[line_index - 1] += '\n'
    config_lines.insert(line_index, new_line)


def get_new_block_index(config_lines, target_block):
    '''
    Get the position of a new Host or Match block.
    ssh uses the first value it finds, so the Host * block, which gives the defaults of all the connections,
    must stay after the other blocks. A new block is added just before the first Host * block.
    arguments:
        config_lines (list): lines of the file
        target_block (dict): keyword (host or match) and value of the new block
    return:
        index of the first Host * line, the number of lines (end of the file) if there is none
        or if the new block is the Host * block
    '''
    new_block_is_host_star = target_block['keyword'] == HOST_KEYWORD and target_block['value'] == '*'
    if new_block_is_host_star:
        return len(config_lines)

    for section in get_sections(config_lines):
        if section['type'] == HOST_KEYWORD and section['value'] == '*':
            return section['header_index']
    return len(config_lines)


def add_block(config_lines, target_block, name, value):
    '''
    Add a Host or Match block with one directive.
    arguments:
        config_lines (list): lines of the file, changed by this function
        target_block (dict): keyword (host or match) and value of the new block
        name         (str):  directive name
        value        (str):  directive value
    '''
    header_line = f"{target_block['keyword'].capitalize()} {target_block['value']}\n"
    directive_line = make_line(name, value, BLOCK_INDENT)
    new_block_index = get_new_block_index(config_lines, target_block)

    # Before the Host * block: add the new block and a blank line to separate it from Host *
    if new_block_index < len(config_lines):
        config_lines[new_block_index:new_block_index] = [header_line, directive_line, '\n']
        return

    # At the end of the file
    if config_lines and not config_lines[-1].endswith('\n'):
        config_lines[-1] += '\n'

    # Separate the new block from the previous lines with a blank line
    if config_lines and config_lines[-1].strip():
        config_lines.append('\n')
    config_lines.append(header_line)
    config_lines.append(directive_line)


def add_directive(config_lines, section, target_block, name, value):
    '''
    Add a directive that is not in the selected part of the file.
    arguments:
        config_lines (list): lines of the file, changed by this function
        section      (dict): part of the file, None if the block is not in the file
        target_block (dict): keyword (host, match, None for the global part) and value of the selected block
        name         (str):  directive name
        value        (str):  directive value
    '''
    # The block is not in the file: add it
    if section is None:
        add_block(config_lines, target_block, name, value)
        return

    # After the last directive of the part, with the same indentation
    active_directives = get_active_directives(config_lines, section)
    if active_directives:
        last_directive_index = active_directives[-1][0]
        indent = get_indent(config_lines[last_directive_index])
        insert_line(config_lines, last_directive_index + 1, make_line(name, value, indent))
        return

    # Empty Host or Match block: right after the Host or Match line
    if section['type'] in BLOCK_KEYWORDS:
        insert_line(config_lines, section['start_index'], make_line(name, value, BLOCK_INDENT))
        return

    # Empty global part: at the end of the global part.
    # The end of the global part is the first Host or Match line, so the directive never goes into a block.
    insert_line(config_lines, section['end_index'], make_line(name, value, ''))

    # Separate the directive from the Host or Match line that follows it, if there is one
    first_block_index = section['end_index'] + 1
    if first_block_index < len(config_lines):
        config_lines.insert(first_block_index, '\n')


# ---------------------------------------------------------------------------
# Checks of the parameters and of the file
# ---------------------------------------------------------------------------

def check_target_block(module):
    '''
    Check the host and the match options, and build the description of the selected block.
    arguments:
        module (dict): The Ansible module
    note:
        Exits with fail_json in case of error
    return:
        dictionary:
            keyword (str): host, match, or None for the global part
            value   (str): patterns or conditions with one space between them, None for the global part
    '''
    host_pattern = module.params['host']
    match_condition = module.params['match']

    if host_pattern is not None:
        # The host is given to ssh -G, a value starting with - would be read as an option
        if not host_pattern.strip() or host_pattern.strip().startswith('-') \
                or '\n' in host_pattern or '\r' in host_pattern:
            results['msg'] = f"Invalid host: '{host_pattern}'. It must be on one line, not empty and not start with -."
            module.fail_json(**results)
        return {'keyword': HOST_KEYWORD, 'value': normalize(host_pattern)}

    if match_condition is not None:
        if not match_condition.strip() or '\n' in match_condition or '\r' in match_condition:
            results['msg'] = f"Invalid match: '{match_condition}'. It must be on one line and not empty."
            module.fail_json(**results)
        return {'keyword': MATCH_KEYWORD, 'value': normalize(match_condition)}

    return {'keyword': None, 'value': None}


def check_names(module, names):
    '''
    Check the directive names given in the playbook.
    arguments:
        module (dict): The Ansible module
        names  (list): directive names
    note:
        Exits with fail_json in case of error
    return:
        list of names without spaces around
    '''
    checked_names = []
    for name in names:
        name = name.strip()
        if not NAME_PATTERN.match(name) or name.lower() in BLOCK_KEYWORDS:
            results['msg'] = f"Invalid directive name: '{name}'."
            module.fail_json(**results)
        checked_names.append(name)
    return checked_names


def check_directives(module, directives):
    '''
    Check the directives given in the playbook.
    arguments:
        module     (dict): The Ansible module
        directives (dict): name and value of the directives
    note:
        Exits with fail_json in case of error
    return:
        dictionary name -> value as a string
    '''
    checked_directives = {}
    seen_names = []
    for name, value in directives.items():
        name = name.strip()
        value = format_value(value)
        if not NAME_PATTERN.match(name) or name.lower() in BLOCK_KEYWORDS:
            results['msg'] = f"Invalid directive name: '{name}'."
            module.fail_json(**results)
        if name.lower() in seen_names:
            results['msg'] = f'Directive {name} is given more than once.'
            module.fail_json(**results)
        if not value or '\n' in value or '\r' in value:
            results['msg'] = f'Invalid value for {name}: it must be on one line and not empty.'
            module.fail_json(**results)
        seen_names.append(name.lower())
        checked_directives[name] = value
    return checked_directives


def check_one_line(module, config_path, name, found_lines, target_block):
    '''
    Fail if a directive has more than one active line in the selected part (for example IdentityFile).
    arguments:
        module       (dict): The Ansible module
        config_path  (str):  configuration file
        name         (str):  directive name
        found_lines  (list): active lines of the directive
        target_block (dict): keyword (host, match, None for the global part) and value of the selected block
    note:
        Exits with fail_json in case of error
    '''
    if len(found_lines) > 1:
        results['msg'] = f'{name} has {len(found_lines)} active lines in the {describe_part(target_block)} ' \
                         f'of {config_path}, this module changes a directive that has only one. Edit the file manually.'
        module.fail_json(**results)


def get_ignored_value_note(module, config_path, config_lines, target_block, name):
    '''
    Build a note for the message when a value is ignored by ssh.
    ssh uses the first value it finds: the global part is read first, then the blocks from the top to the bottom.
    - Directive in the global part: the value of the blocks that set the same directive is ignored.
    - Directive in a block: its value is ignored if the global part, or a Host * block placed before, sets it.
    Only these cases are checked, the other patterns and conditions are not compared.
    arguments:
        module       (dict): The Ansible module
        config_path  (str):  configuration file
        config_lines (list): lines of the file, after the change
        target_block (dict): keyword (host, match, None for the global part) and value of the selected block
        name         (str):  directive name
    return:
        note to add to the message, empty if no value is ignored
    '''
    if name.lower() in DIRECTIVES_WITH_SEVERAL_VALUES:
        return ''

    all_sections = get_sections(config_lines)
    global_section = all_sections[0]
    block_sections = all_sections[1:]

    # Directive in the global part
    if target_block['keyword'] is None:
        ignored_blocks = []
        for section in block_sections:
            block_name = f"{section['type'].capitalize()} {section['value']}"
            if block_name in ignored_blocks:
                continue
            if find_directive(config_lines, section, name):
                ignored_blocks.append(block_name)
        if ignored_blocks:
            return f", the value set in these blocks is ignored because ssh reads the global part first: " \
                   f"{', '.join(ignored_blocks)}"
        return ''

    # Directive in a block
    if find_directive(config_lines, global_section, name):
        return f', but this value is ignored because {name} is also set in the global part, which ssh reads first'

    target_section = get_section(module, config_path, config_lines, target_block)
    for section in block_sections:
        if section['type'] != HOST_KEYWORD or section['value'] != '*':
            continue
        if section['header_index'] >= target_section['header_index']:
            continue
        if find_directive(config_lines, section, name):
            return f', but this value is ignored because {name} is also set in the Host * block placed before it'
    return ''


# ---------------------------------------------------------------------------
# Read and write the configuration file
# ---------------------------------------------------------------------------

def read_config(module, config_path):
    '''
    Read the configuration file.
    arguments:
        module      (dict): The Ansible module
        config_path (str):  configuration file
    note:
        Exits with fail_json in case of error
    return:
        list of lines
    '''
    if not os.path.isfile(config_path):
        results['msg'] = f'The file {config_path} does not exist.'
        module.fail_json(**results)
    try:
        with open(config_path, 'r') as config_file:
            return config_file.readlines()
    except (OSError, UnicodeDecodeError) as error:
        results['msg'] = f'Cannot read {config_path}: {error}'
        module.fail_json(**results)


def get_effective_config(module, config_path, target_block):
    '''
    Get the effective configuration with ssh -G, it includes the default values of ssh.
    The host is localhost for the global part, and the name of the host option for a Host block.
    If the command fails the result is empty and the error is returned in stdout and stderr.
    arguments:
        module       (dict): The Ansible module
        config_path  (str):  configuration file
        target_block (dict): keyword (host, match, None for the global part) and value of the selected block
    return:
        tuple (dictionary name in lower case -> list of values, error message),
        the error message is empty if the command succeeded
    '''
    effective_values = {}

    # A Match block depends on the connection (user, local user, command...), ssh -G cannot read it alone
    if target_block['keyword'] == MATCH_KEYWORD:
        return effective_values, 'The effective values are not available for a Match block, ' \
                                 'they depend on the connection.'

    target_host = 'localhost'
    if target_block['keyword'] == HOST_KEYWORD:
        if PATTERN_CHARACTERS.search(target_block['value']):
            return effective_values, f"The effective values are not available for the pattern '{target_block['value']}'."
        target_host = target_block['value']

    command = [SSH, '-G', '-F', config_path, target_host]
    return_code, stdout, stderr = module.run_command(command)
    if return_code != 0:
        results['stdout'] = stdout
        results['stderr'] = stderr
        error_message = f'The effective values are not available: ' \
                        f'command \'{" ".join(command)}\' failed with return code {return_code}.'
        return effective_values, error_message

    # Each line of the output is:   name value
    # Example:  stricthostkeychecking ask
    for output_line in stdout.splitlines():
        line_parts = output_line.split(None, 1)
        if len(line_parts) == 2:
            effective_name, effective_value = line_parts
            effective_values.setdefault(effective_name, []).append(effective_value)
    return effective_values, ''


def remove_temp_file(temp_file_path):
    '''
    Remove the temporary file, if it exists.
    arguments:
        temp_file_path (str): path of the temporary file
    '''
    try:
        os.remove(temp_file_path)
    except OSError:
        pass


def write_config(module, config_path, new_lines):
    '''
    Write the configuration file.
    The content is written to a temporary file in the same directory and checked with ssh -G.
    Only if it is valid, the temporary file replaces the configuration file, so an invalid
    configuration never replaces the real file. The owner, the group and the mode are kept.
    arguments:
        module      (dict): The Ansible module
        config_path (str):  configuration file
        new_lines   (list): new content
    note:
        Exits with fail_json in case of error
        In check mode the file is checked but not replaced.
    return:
        path of the backup file, empty if no backup was made
    '''
    temp_file_path = None
    try:
        file_descriptor, temp_file_path = tempfile.mkstemp(prefix='.ssh_config.', dir=os.path.dirname(config_path))
        with os.fdopen(file_descriptor, 'w') as temp_file:
            temp_file.writelines(new_lines)
    except OSError as error:
        if temp_file_path:
            remove_temp_file(temp_file_path)
        results['msg'] = f'Failed to prepare the new {config_path}: {error}'
        module.fail_json(**results)

    command = [SSH, '-G', '-F', temp_file_path, 'localhost']
    return_code, stdout, stderr = module.run_command(command)
    if return_code != 0:
        remove_temp_file(temp_file_path)
        # The file is not changed, so the planned values must not be returned
        results['directives'] = {}
        results['stdout'] = stdout
        results['stderr'] = stderr
        results['msg'] = f'The new configuration is not valid, {config_path} is not changed. ' \
                         f'Command \'{" ".join(command)}\' failed with return code {return_code}.'
        module.fail_json(**results)

    if module.check_mode:
        remove_temp_file(temp_file_path)
        return ''

    backup_file_path = ''
    if module.params['backup']:
        backup_file_path = module.backup_local(config_path)

    # atomic_move keeps the owner, the group and the mode of the old file
    module.atomic_move(temp_file_path, config_path)
    return backup_file_path


def save_changes(module, config_path, old_lines, new_lines, messages):
    '''
    Write the file if something changed, and build the message.
    arguments:
        module      (dict): The Ansible module
        config_path (str):  configuration file
        old_lines   (list): lines before the operation
        new_lines   (list): lines after the operation
        messages    (list): message of each directive
    '''
    if new_lines != old_lines:
        results['backup_file'] = write_config(module, config_path, new_lines)
        results['changed'] = True
    results['msg'] = '; '.join(messages)


# ---------------------------------------------------------------------------
# Set and remove one directive
# ---------------------------------------------------------------------------

def set_directive_in_lines(module, config_path, config_lines, target_block, name, value):
    '''
    Set one directive: update its line, or add it if it is not in the selected part of the file.
    arguments:
        module       (dict): The Ansible module
        config_path  (str):  configuration file
        config_lines (list): lines of the file, changed by this function
        target_block (dict): keyword (host, match, None for the global part) and value of the selected block
        name         (str):  directive name
        value        (str):  directive value
    note:
        Exits with fail_json in case of error
    return:
        message for this directive
    '''
    part_name = describe_part(target_block)
    section = get_section(module, config_path, config_lines, target_block)
    found_lines = find_directive(config_lines, section, name)
    check_one_line(module, config_path, name, found_lines, target_block)

    if not found_lines:
        add_directive(config_lines, section, target_block, name, value)
        results['directives'][name] = {'previous': '', 'current': value}
        message = f"{name} added with value '{value}' in the {part_name}"
    else:
        line_index, name_in_file, old_value = found_lines[0]
        if normalize(old_value) == normalize(value):
            results['directives'][name] = {'previous': old_value, 'current': old_value}
            message = f"{name} is already set to '{old_value}' in the {part_name}"
        else:
            # Keep the case of the name and the indentation used in the file
            config_lines[line_index] = make_line(name_in_file, value, get_indent(config_lines[line_index]))
            results['directives'][name] = {'previous': old_value, 'current': value}
            message = f"{name} changed from '{old_value}' to '{value}' in the {part_name}"

    message += get_ignored_value_note(module, config_path, config_lines, target_block, name)
    return message


def remove_directive_from_lines(module, config_path, config_lines, target_block, name):
    '''
    Remove one directive from the selected part of the file.
    arguments:
        module       (dict): The Ansible module
        config_path  (str):  configuration file
        config_lines (list): lines of the file, changed by this function
        target_block (dict): keyword (host, match, None for the global part) and value of the selected block
        name         (str):  directive name
    note:
        Exits with fail_json in case of error
    return:
        message for this directive
    '''
    part_name = describe_part(target_block)
    section = get_section(module, config_path, config_lines, target_block)
    if section is None:
        results['directives'][name] = {'previous': '', 'current': ''}
        return f'{name} is not removed, the {part_name} is not in {config_path}'

    found_lines = find_directive(config_lines, section, name)
    check_one_line(module, config_path, name, found_lines, target_block)

    if not found_lines:
        results['directives'][name] = {'previous': '', 'current': ''}
        return f'{name} is not in the {part_name}, nothing to remove'

    line_index, _name_in_file, old_value = found_lines[0]
    del config_lines[line_index]
    results['directives'][name] = {'previous': old_value, 'current': ''}
    return f"{name} removed from the {part_name}, it was set to '{old_value}'"


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------

def get_directives(module, config_path, config_lines, target_block):
    '''
    get operation

    - return the values in the file of the directives of the selected part
    - return the effective values of ssh -G
    '''
    names = check_names(module, module.params['names'])
    section = get_section(module, config_path, config_lines, target_block)
    if section is None:
        for name in names:
            results['directives'][name] = {'file_value': [], 'effective': []}
        results['msg'] = f'The {describe_part(target_block)} is not in {config_path}'
        return

    effective_values, error_message = get_effective_config(module, config_path, target_block)

    for name in names:
        file_values = []
        for _line_index, _name_in_file, value_in_file in find_directive(config_lines, section, name):
            file_values.append(value_in_file)

        results['directives'][name] = {
            'file_value': file_values,
            'effective': effective_values.get(name.lower(), []),
        }

    results['msg'] = f"Values of {', '.join(names)} read from the {describe_part(target_block)} of {config_path}"
    if error_message:
        results['msg'] += f'. {error_message}'


def list_directives(module, config_path, config_lines, target_block):
    '''
    list operation

    - with the host or the match option, return the directives of this block
    - without them, return the directives of the global part, of all the Host blocks and of all the Match blocks
    '''
    if target_block['keyword'] is not None:
        section = get_section(module, config_path, config_lines, target_block)
        if section is None:
            results['msg'] = f'The {describe_part(target_block)} is not in {config_path}'
            return
        results['directives'] = get_directive_values(config_lines, section)
        directive_count = len(results['directives'])
        results['msg'] = f'{directive_count} active directives found in the {describe_part(target_block)} ' \
                         f'of {config_path}'
        return

    all_sections = get_sections(config_lines)
    global_section = all_sections[0]
    block_sections = all_sections[1:]

    results['directives'] = get_directive_values(config_lines, global_section)
    results['host_blocks'] = []
    results['match_blocks'] = []
    for section in block_sections:
        block_directives = get_directive_values(config_lines, section)
        if section['type'] == HOST_KEYWORD:
            results['host_blocks'].append({'pattern': section['value'], 'directives': block_directives})
        else:
            results['match_blocks'].append({'condition': section['value'], 'directives': block_directives})

    directive_count = len(results['directives'])
    host_block_count = len(results['host_blocks'])
    match_block_count = len(results['match_blocks'])
    results['msg'] = f'{directive_count} active directives found in the global part, ' \
                     f'{host_block_count} Host blocks and {match_block_count} Match blocks in {config_path}'


def set_directives(module, config_path, config_lines, target_block):
    '''
    set operation

    - update the directives that have a different value, add the ones that are not in the selected part
    - add the Host or Match block if it does not exist
    - check the new file with ssh -G before replacing the old one
    '''
    directives = check_directives(module, module.params['directives'])

    new_lines = list(config_lines)
    messages = []
    for name, value in directives.items():
        messages.append(set_directive_in_lines(module, config_path, new_lines, target_block, name, value))
    save_changes(module, config_path, config_lines, new_lines, messages)


def remove_directives(module, config_path, config_lines, target_block):
    '''
    remove operation

    - remove the active line of the directives from the selected part
    - check the new file with ssh -G before replacing the old one
    '''
    names = check_names(module, module.params['names'])

    new_lines = list(config_lines)
    messages = []
    for name in names:
        messages.append(remove_directive_from_lines(module, config_path, new_lines, target_block, name))
    save_changes(module, config_path, config_lines, new_lines, messages)


def remove_full_block(module, config_path, config_lines, target_block):
    '''
    remove_host and remove_match operations

    - remove the full block of the host or the match option: the Host or Match line and all its directives
    - nothing is done if the block is not in the file
    - check the new file with ssh -G before replacing the old one
    '''
    part_name = describe_part(target_block)
    if module.params['names']:
        results['msg'] = f"names cannot be used with action={module.params['action']}, the full {part_name} " \
                         f"is removed. Use action=remove to remove some directives of the block."
        module.fail_json(**results)

    section = get_section(module, config_path, config_lines, target_block)
    if section is None:
        results['msg'] = f'The {part_name} is not in {config_path}, nothing to remove'
        return

    # Return the directives of the block, so that the user knows what was removed
    results['directives'] = get_directive_values(config_lines, section)

    # Remove from the Host or Match line to the last directive of the block.
    # The comments and blank lines after the last directive are kept, they can belong to the next part.
    first_index_to_remove = section['header_index']
    last_index_to_remove = section['header_index']
    active_directives = get_active_directives(config_lines, section)
    if active_directives:
        last_index_to_remove = active_directives[-1][0]

    new_lines = list(config_lines)
    del new_lines[first_index_to_remove:last_index_to_remove + 1]

    # Do not leave two blank lines in a row where the block was
    if 0 < first_index_to_remove < len(new_lines):
        line_before_block = new_lines[first_index_to_remove - 1]
        line_after_block = new_lines[first_index_to_remove]
        if not line_before_block.strip() and not line_after_block.strip():
            del new_lines[first_index_to_remove]

    directive_count = len(results['directives'])
    message = f'{part_name} removed, number of directives removed with it: {directive_count}'
    save_changes(module, config_path, config_lines, new_lines, [message])


def main():
    global results

    module = AnsibleModule(
        argument_spec=dict(
            action=dict(type='str', required=True,
                        choices=['get', 'list', 'set', 'remove', 'remove_host', 'remove_match']),
            host=dict(type='str'),
            match=dict(type='str'),
            directives=dict(type='dict'),
            names=dict(type='list', elements='str'),
            path=dict(type='path', default='/etc/ssh/ssh_config'),
            backup=dict(type='bool', default=True),
        ),
        required_if=[
            ['action', 'get', ['names']],
            ['action', 'set', ['directives']],
            ['action', 'remove', ['names']],
            ['action', 'remove_host', ['host']],
            ['action', 'remove_match', ['match']],
        ],
        mutually_exclusive=[
            ['host', 'match'],
        ],
        supports_check_mode=True,
    )

    results = dict(
        changed=False,
        msg='',
        stdout='',
        stderr='',
        backup_file='',
        directives={},
    )

    if not os.path.isfile(SSH):
        results['msg'] = f'{SSH} is not found. Install OpenSSH (openssh.base.client).'
        module.fail_json(**results)

    action = module.params['action']
    config_path = os.path.realpath(module.params['path'])
    target_block = check_target_block(module)
    config_lines = read_config(module, config_path)

    if action == 'get':
        get_directives(module, config_path, config_lines, target_block)
    elif action == 'list':
        list_directives(module, config_path, config_lines, target_block)
    elif action == 'set':
        set_directives(module, config_path, config_lines, target_block)
    elif action == 'remove':
        remove_directives(module, config_path, config_lines, target_block)
    else:
        remove_full_block(module, config_path, config_lines, target_block)

    if module.check_mode and results['changed']:
        results['msg'] += ' (check mode: no change was made)'
    module.exit_json(**results)


if __name__ == '__main__':
    main()
