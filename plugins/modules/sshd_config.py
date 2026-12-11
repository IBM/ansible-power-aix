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
module: sshd_config
short_description: Manage the OpenSSH server configuration file on AIX.
description:
- Reads, sets and removes directives in the OpenSSH server configuration file C(/etc/ssh/sshd_config).
- A directive is managed in the global part of the file, or in a C(Match) block selected with I(match).
- Every change is checked with C(sshd -t) on a temporary copy before the real file is replaced,
  so an invalid value never reaches the configuration file.
- The module does not restart the sshd subsystem.
version_added: '2.4.0'
requirements:
- AIX >= 7.1 TL3
- Python >= 3.6
- OpenSSH (openssh.base.server)
- Root user
options:
  action:
    description:
    - Specifies the operation to perform.
    - C(get) to return the value in the file of the directives in I(names). For the global part,
      the effective value is also returned.
    - C(list) to list the active directives. Without I(match), the global part and all the C(Match) blocks
      are listed. With I(match), only this C(Match) block is listed.
    - C(set) to set the directives of I(directives).
    - C(remove) to remove the directives of I(names) from the global part, or from the C(Match) block of I(match).
    - C(remove_match) to remove the full C(Match) block of I(match), the C(Match) line and all its directives.
    type: str
    choices: [ get, list, set, remove, remove_match ]
    required: true
  match:
    description:
    - Selects the C(Match) block to read or to change, with the condition written after the C(Match) keyword,
      for example C(User backup) or C(Address 10.1.0.0/16).
    - If not specified, the global part of the file is used. It is the part before the first C(Match) line,
      its directives apply to all the connections.
    - With I(action=set) the block is added at the end of the file if it does not exist.
    - Required when I(action=remove_match).
    - The condition must be written as in the file, only the spaces are not taken into account.
      For example C(User backup,oracle) and C(User oracle,backup) are two different blocks.
    type: str
  directives:
    description:
    - Directives to set, as pairs of directive name and value, for example C(PermitRootLogin) with the value C(no).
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
    default: /etc/ssh/sshd_config
  backup:
    description:
    - Creates a backup copy of the configuration file before changing it.
    type: bool
    default: true
notes:
  - Directive names are not case sensitive. The case used in the file is kept when a directive is updated.
  - Values are compared without taking the spaces into account, so the module is idempotent.
  - A C(Match) block has no end keyword, it goes up to the next C(Match) line or to the end of the file.
  - A directive of a C(Match) block overrides the global value for the connections that match the condition.
    If several C(Match) blocks match a connection, the first one is used. The module does not check this.
  - In the global part, a new directive is added right after its commented default line, for example after
    C(#MaxAuthTries 6). If there is none, it is added before the first C(Match) line, or at the end of the file.
  - In a C(Match) block, a new directive is added after the last directive of the block.
  - I(action=remove) deletes the active line. In the global part, sshd then uses its default value, which can
    be different from the value shown in the comments of the file. In a C(Match) block, the global value is used again.
    If it was the last directive of a C(Match) block, the C(Match) line is kept. Use I(action=remove_match) to remove it.
  - I(action=remove_match) removes the lines from the C(Match) line to the last directive of the block.
    The comments and blank lines after the last directive are kept, because they can belong to the next part of the file.
    I(names) cannot be used with I(action=remove_match).
  - All the actions are idempotent. A directive that is already set, a directive or a C(Match) block that is
    already removed, gives C(changed=false) and the file is not written.
  - I(action=set) and I(action=remove) fail if the directive has more than one active line in the selected part
    of the file (for example C(ListenAddress)), or if I(match) selects more than one C(Match) block.
    Edit the file manually. I(action=get) and I(action=list) return all the lines.
  - Some directives are not allowed in a C(Match) block, for example C(Port). C(sshd -t) refuses them
    and the file is not changed.
  - I(action=get) returns the effective values from C(sshd -T) only for the global part.
  - C(Include) directives are not followed.
  - Aliases are not kept in sync, for example C(ChallengeResponseAuthentication) and C(KbdInteractiveAuthentication).
  - In check mode a temporary file is created in the directory of the configuration file to run C(sshd -t),
    then it is removed.
  - The changes are used by new connections once sshd has read the file again, for example with C(refresh -s sshd).
    See the examples.
  - You can refer to the IBM documentation for additional information on OpenSSH on AIX at
    U(https://www.ibm.com/docs/en/aix/7.3.0?topic=openssh-using-aix).
'''

EXAMPLES = r'''
- name: List the global part and all the Match blocks of sshd_config
  ibm.power_aix.sshd_config:
    action: list

- name: List the directives of one Match block
  ibm.power_aix.sshd_config:
    action: list
    match: 'User backup'

- name: Get the value in the file and the effective value of two global directives
  ibm.power_aix.sshd_config:
    action: get
    names:
      - PermitRootLogin
      - MaxAuthTries
  register: sshd_values

- name: Harden the SSH server
  ibm.power_aix.sshd_config:
    action: set
    directives:
      PermitRootLogin: 'no'
      MaxAuthTries: '3'
      PasswordAuthentication: 'no'
  notify: Refresh sshd

- name: Allow password login only for the backup user, the Match block is added if needed
  ibm.power_aix.sshd_config:
    action: set
    match: 'User backup'
    directives:
      PasswordAuthentication: 'yes'
  notify: Refresh sshd

- name: Remove a global override, sshd uses its default value
  ibm.power_aix.sshd_config:
    action: remove
    names:
      - X11Forwarding
  notify: Refresh sshd

- name: Remove a directive from a Match block, the global value is used again
  ibm.power_aix.sshd_config:
    action: remove
    match: 'User backup'
    names:
      - PasswordAuthentication
  notify: Refresh sshd

- name: Remove the full Match block of the backup user
  ibm.power_aix.sshd_config:
    action: remove_match
    match: 'User backup'
  notify: Refresh sshd

- name: Test a change on a copy of the file
  ibm.power_aix.sshd_config:
    action: set
    path: /tmp/sshd_config.test
    directives:
      MaxAuthTries: '4'
    backup: false

# handlers:
- name: Refresh sshd
  ansible.builtin.command: refresh -s sshd
'''

RETURN = r'''
msg:
    description: The execution message.
    returned: always
    type: str
    sample: "PermitRootLogin changed from 'yes' to 'no' in the global part"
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
    sample: '/etc/ssh/sshd_config.4981.2026-10-20@10:30:15~'
directives:
    description:
    - When I(action=get), the values in the file (I(file_value)) and the effective values from C(sshd -T)
      (I(effective)) of each name. They are lists, because some directives can be given several times.
      I(effective) is empty for a C(Match) block, or if C(sshd -T) failed, then the reason is in I(msg) and I(stderr).
    - When I(action=list), the values of each active directive of the global part, or of the C(Match) block of I(match).
    - When I(action=set) or I(action=remove), the value before (I(previous)) and after (I(current))
      the operation of each directive. An empty value means that the directive is not in the file.
    - When I(action=remove_match), the values of the directives of the removed C(Match) block.
    returned: always
    type: dict
    sample:
        PermitRootLogin:
            previous: 'yes'
            current: 'no'
match_blocks:
    description: The C(Match) blocks of the file, with their condition and the values of their active directives.
    returned: when I(action=list) and I(match) is not specified
    type: list
    elements: dict
    sample:
        - condition: 'User backup'
          directives:
              PasswordAuthentication: ['yes']
'''
import os
import re
import tempfile

from ansible.module_utils.basic import AnsibleModule
__metaclass__ = type

results = None

SSHD = '/usr/sbin/sshd'

# A directive name starts with a letter, then letters or digits. Example: X11Forwarding
NAME_PATTERN = re.compile(r'^[A-Za-z][A-Za-z0-9]*$')

# A directive looks like:   Name value   or   Name=value   or   Name = value
# Example:  AuthorizedKeysFile      .ssh/authorized_keys
DIRECTIVE_PATTERN = re.compile(r'''
    ^\s*                        # optional spaces at the start
    ([A-Za-z][A-Za-z0-9]*)      # group 1: the name, starts with a letter (so # comments never match)
    (?:\s*=\s*|\s+)             # separator: = with optional spaces, or spaces
    (\S.*?)                     # group 2: the value
    \s*$                        # optional spaces at the end
''', re.VERBOSE)

# Match starts a block of directives that apply only to some connections.
# A Match block has no end keyword: it goes up to the next Match line or to the end of the file.
MATCH_KEYWORD = 'match'

# Spaces written in front of the directives of a new Match block
MATCH_BLOCK_INDENT = '    '


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def parse_line(line):
    '''
    Parse one line of the sshd configuration file.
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


def describe_part(match_condition):
    '''
    Describe the part of the file in which a directive is managed, for the messages.
    arguments:
        match_condition (str): condition of the Match block, None for the global part
    return:
        text describing the part of the file
    '''
    if match_condition is None:
        return 'global part'
    return f'Match {match_condition} block'


# ---------------------------------------------------------------------------
# Parts of the file: the global part and the Match blocks
# ---------------------------------------------------------------------------

def get_sections(config_lines):
    '''
    Split the file in parts. The global part is the part before the first Match line,
    then each Match block goes up to the next Match line or to the end of the file.
    arguments:
        config_lines (list): lines of the file
    return:
        list of dictionaries, the first one is the global part:
            type         (str): global or match
            condition    (str): text after Match, empty for the global part
            header_index (int): index of the Match line, -1 for the global part
            start_index  (int): index of the first line of the part
            end_index    (int): index after the last line of the part
    '''
    sections = [{'type': 'global', 'condition': '', 'header_index': -1,
                 'start_index': 0, 'end_index': len(config_lines)}]

    for line_index, line in enumerate(config_lines):
        parsed_line = parse_line(line)

        # Skip the comments and the blank lines
        if parsed_line is None:
            continue

        name_in_file, value_in_file = parsed_line
        if name_in_file.lower() != MATCH_KEYWORD:
            continue

        # The previous part ends on this Match line, a new Match block starts after it
        sections[-1]['end_index'] = line_index
        sections.append({'type': 'match', 'condition': normalize(value_in_file), 'header_index': line_index,
                         'start_index': line_index + 1, 'end_index': len(config_lines)})
    return sections


def get_section(module, config_path, config_lines, match_condition):
    '''
    Get the part of the file selected by the match option.
    arguments:
        module          (dict): The Ansible module
        config_path     (str):  configuration file
        config_lines    (list): lines of the file
        match_condition (str):  condition of the Match block, None for the global part
    note:
        Exits with fail_json in case of error
    return:
        dictionary describing the part, None if the Match block is not in the file
    '''
    all_sections = get_sections(config_lines)
    if match_condition is None:
        return all_sections[0]

    matching_sections = []
    for section in all_sections:
        if section['type'] == 'match' and section['condition'] == match_condition:
            matching_sections.append(section)

    if len(matching_sections) > 1:
        results['msg'] = f'Match {match_condition} has {len(matching_sections)} blocks in {config_path}, ' \
                         f'this module changes only one. Edit the file manually.'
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
    A directive given on several lines (for example ListenAddress) has several values.
    arguments:
        config_lines (list): lines of the file
        section      (dict): part of the file
    return:
        dictionary name in the file -> list of values
    '''
    directive_values = {}

    # Keep the case of the first line, so that ListenAddress and listenaddress are one entry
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


def find_commented_default(config_lines, section, name):
    '''
    Find the commented default line of a directive in one part of the file, for example #MaxAuthTries 6.
    arguments:
        config_lines (list): lines of the file
        section      (dict): part of the file
        name         (str):  directive name
    return:
        index of the line, None if there is none
    '''
    comment_pattern = re.compile(r'^#' + re.escape(name) + r'(\s|=)', re.IGNORECASE)
    for line_index in range(section['start_index'], section['end_index']):
        if comment_pattern.match(config_lines[line_index]):
            return line_index
    return None


def add_match_block(config_lines, match_condition, name, value):
    '''
    Add a Match block with one directive at the end of the file.
    arguments:
        config_lines    (list): lines of the file, changed by this function
        match_condition (str):  condition of the Match block
        name            (str):  directive name
        value           (str):  directive value
    '''
    if config_lines and not config_lines[-1].endswith('\n'):
        config_lines[-1] += '\n'

    # Separate the new block from the previous lines with a blank line
    if config_lines and config_lines[-1].strip():
        config_lines.append('\n')
    config_lines.append(f'Match {match_condition}\n')
    config_lines.append(make_line(name, value, MATCH_BLOCK_INDENT))


def add_directive(config_lines, section, match_condition, name, value):
    '''
    Add a directive that is not in the selected part of the file.
    arguments:
        config_lines    (list): lines of the file, changed by this function
        section         (dict): part of the file, None if the Match block is not in the file
        match_condition (str):  condition of the Match block, None for the global part
        name            (str):  directive name
        value           (str):  directive value
    '''
    # The Match block is not in the file: add it at the end of the file
    if section is None:
        add_match_block(config_lines, match_condition, name, value)
        return

    # Global part: after the commented default line, or at the end of the global part.
    # The end of the global part is the first Match line, so the directive never goes into a Match block.
    if section['type'] == 'global':
        new_line = make_line(name, value, '')
        comment_index = find_commented_default(config_lines, section, name)
        if comment_index is None:
            insert_line(config_lines, section['end_index'], new_line)
        else:
            insert_line(config_lines, comment_index + 1, new_line)
        return

    # Match block: after the last directive of the block, or right after the Match line
    active_directives = get_active_directives(config_lines, section)
    if active_directives:
        last_directive_index = active_directives[-1][0]
        indent = get_indent(config_lines[last_directive_index])
        insert_line(config_lines, last_directive_index + 1, make_line(name, value, indent))
    else:
        insert_line(config_lines, section['start_index'], make_line(name, value, MATCH_BLOCK_INDENT))


# ---------------------------------------------------------------------------
# Checks of the parameters and of the file
# ---------------------------------------------------------------------------

def check_match_condition(module, match_condition):
    '''
    Check the match option.
    arguments:
        module          (dict): The Ansible module
        match_condition (str):  condition of the Match block, None if not specified
    note:
        Exits with fail_json in case of error
    return:
        condition with one space between the words, None if not specified
    '''
    if match_condition is None:
        return None
    if not match_condition.strip() or '\n' in match_condition or '\r' in match_condition:
        results['msg'] = f"Invalid match: '{match_condition}'. It must be on one line and not empty."
        module.fail_json(**results)
    return normalize(match_condition)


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
        if not NAME_PATTERN.match(name) or name.lower() == MATCH_KEYWORD:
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
        if not NAME_PATTERN.match(name) or name.lower() == MATCH_KEYWORD:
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


def check_one_line(module, config_path, name, found_lines, match_condition):
    '''
    Fail if a directive has more than one active line in the selected part (for example ListenAddress).
    arguments:
        module          (dict): The Ansible module
        config_path     (str):  configuration file
        name            (str):  directive name
        found_lines     (list): active lines of the directive
        match_condition (str):  condition of the Match block, None for the global part
    note:
        Exits with fail_json in case of error
    '''
    if len(found_lines) > 1:
        results['msg'] = f'{name} has {len(found_lines)} active lines in the {describe_part(match_condition)} ' \
                         f'of {config_path}, this module changes a directive that has only one. Edit the file manually.'
        module.fail_json(**results)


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


def get_effective_config(module, config_path):
    '''
    Get the effective global configuration with sshd -T, it includes the default values of sshd.
    If the command fails the result is empty and the error is returned in stdout and stderr.
    arguments:
        module      (dict): The Ansible module
        config_path (str):  configuration file
    return:
        tuple (dictionary name in lower case -> list of values, error message),
        the error message is empty if the command succeeded
    '''
    effective_values = {}
    command = [SSHD, '-T', '-f', config_path]
    return_code, stdout, stderr = module.run_command(command)
    if return_code != 0:
        results['stdout'] = stdout
        results['stderr'] = stderr
        error_message = f'The effective values are not available: ' \
                        f'command \'{" ".join(command)}\' failed with return code {return_code}.'
        return effective_values, error_message

    # Each line of the output is:   name value
    # Example:  permitrootlogin yes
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
    The content is written to a temporary file in the same directory and checked with sshd -t.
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
        file_descriptor, temp_file_path = tempfile.mkstemp(prefix='.sshd_config.', dir=os.path.dirname(config_path))
        with os.fdopen(file_descriptor, 'w') as temp_file:
            temp_file.writelines(new_lines)
    except OSError as error:
        if temp_file_path:
            remove_temp_file(temp_file_path)
        results['msg'] = f'Failed to prepare the new {config_path}: {error}'
        module.fail_json(**results)

    command = [SSHD, '-t', '-f', temp_file_path]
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

def set_directive_in_lines(module, config_path, config_lines, match_condition, name, value):
    '''
    Set one directive: update its line, or add it if it is not in the selected part of the file.
    arguments:
        module          (dict): The Ansible module
        config_path     (str):  configuration file
        config_lines    (list): lines of the file, changed by this function
        match_condition (str):  condition of the Match block, None for the global part
        name            (str):  directive name
        value           (str):  directive value
    note:
        Exits with fail_json in case of error
    return:
        message for this directive
    '''
    part_name = describe_part(match_condition)
    section = get_section(module, config_path, config_lines, match_condition)
    found_lines = find_directive(config_lines, section, name)
    check_one_line(module, config_path, name, found_lines, match_condition)

    if not found_lines:
        add_directive(config_lines, section, match_condition, name, value)
        results['directives'][name] = {'previous': '', 'current': value}
        return f"{name} added with value '{value}' in the {part_name}"

    line_index, name_in_file, old_value = found_lines[0]
    if normalize(old_value) == normalize(value):
        results['directives'][name] = {'previous': old_value, 'current': old_value}
        return f"{name} is already set to '{old_value}' in the {part_name}"

    # Keep the case of the name and the indentation used in the file
    config_lines[line_index] = make_line(name_in_file, value, get_indent(config_lines[line_index]))
    results['directives'][name] = {'previous': old_value, 'current': value}
    return f"{name} changed from '{old_value}' to '{value}' in the {part_name}"


def remove_directive_from_lines(module, config_path, config_lines, match_condition, name):
    '''
    Remove one directive from the selected part of the file.
    arguments:
        module          (dict): The Ansible module
        config_path     (str):  configuration file
        config_lines    (list): lines of the file, changed by this function
        match_condition (str):  condition of the Match block, None for the global part
        name            (str):  directive name
    note:
        Exits with fail_json in case of error
    return:
        message for this directive
    '''
    part_name = describe_part(match_condition)
    section = get_section(module, config_path, config_lines, match_condition)
    if section is None:
        results['directives'][name] = {'previous': '', 'current': ''}
        return f'{name} is not removed, the Match {match_condition} block is not in {config_path}'

    found_lines = find_directive(config_lines, section, name)
    check_one_line(module, config_path, name, found_lines, match_condition)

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

def get_directives(module, config_path, config_lines, match_condition):
    '''
    get operation

    - return the values in the file of the directives of the selected part
    - for the global part, also return the effective values of sshd -T
    '''
    names = check_names(module, module.params['names'])
    section = get_section(module, config_path, config_lines, match_condition)
    if section is None:
        for name in names:
            results['directives'][name] = {'file_value': [], 'effective': []}
        results['msg'] = f'The Match {match_condition} block is not in {config_path}'
        return

    # sshd -T gives the global values, a Match block needs the details of a connection
    effective_values = {}
    error_message = ''
    if match_condition is None:
        effective_values, error_message = get_effective_config(module, config_path)

    for name in names:
        file_values = []
        for _line_index, _name_in_file, value_in_file in find_directive(config_lines, section, name):
            file_values.append(value_in_file)

        results['directives'][name] = {
            'file_value': file_values,
            'effective': effective_values.get(name.lower(), []),
        }

    results['msg'] = f"Values of {', '.join(names)} read from the {describe_part(match_condition)} of {config_path}"
    if error_message:
        results['msg'] += f'. {error_message}'


def list_directives(module, config_path, config_lines, match_condition):
    '''
    list operation

    - with the match option, return the directives of this Match block
    - without the match option, return the directives of the global part and of all the Match blocks
    '''
    if match_condition is not None:
        section = get_section(module, config_path, config_lines, match_condition)
        if section is None:
            results['msg'] = f'The Match {match_condition} block is not in {config_path}'
            return
        results['directives'] = get_directive_values(config_lines, section)
        directive_count = len(results['directives'])
        results['msg'] = f'{directive_count} active directives found in the {describe_part(match_condition)} ' \
                         f'of {config_path}'
        return

    all_sections = get_sections(config_lines)
    global_section = all_sections[0]
    match_sections = all_sections[1:]

    results['directives'] = get_directive_values(config_lines, global_section)
    results['match_blocks'] = []
    for section in match_sections:
        results['match_blocks'].append({
            'condition': section['condition'],
            'directives': get_directive_values(config_lines, section),
        })

    directive_count = len(results['directives'])
    block_count = len(results['match_blocks'])
    results['msg'] = f'{directive_count} active directives found in the global part ' \
                     f'and {block_count} Match blocks in {config_path}'


def set_directives(module, config_path, config_lines, match_condition):
    '''
    set operation

    - update the directives that have a different value, add the ones that are not in the selected part
    - add the Match block at the end of the file if it does not exist
    - check the new file with sshd -t before replacing the old one
    '''
    directives = check_directives(module, module.params['directives'])

    new_lines = list(config_lines)
    messages = []
    for name, value in directives.items():
        messages.append(set_directive_in_lines(module, config_path, new_lines, match_condition, name, value))
    save_changes(module, config_path, config_lines, new_lines, messages)


def remove_directives(module, config_path, config_lines, match_condition):
    '''
    remove operation

    - remove the active line of the directives from the selected part
    - check the new file with sshd -t before replacing the old one
    '''
    names = check_names(module, module.params['names'])

    new_lines = list(config_lines)
    messages = []
    for name in names:
        messages.append(remove_directive_from_lines(module, config_path, new_lines, match_condition, name))
    save_changes(module, config_path, config_lines, new_lines, messages)


def remove_full_match_block(module, config_path, config_lines, match_condition):
    '''
    remove_match operation

    - remove the full Match block of the match option: the Match line and all its directives
    - nothing is done if the block is not in the file
    - check the new file with sshd -t before replacing the old one
    '''
    if module.params['names']:
        results['msg'] = 'names cannot be used with action=remove_match, the full Match block is removed. ' \
                         'Use action=remove to remove some directives of the block.'
        module.fail_json(**results)

    section = get_section(module, config_path, config_lines, match_condition)
    if section is None:
        results['msg'] = f'The Match {match_condition} block is not in {config_path}, nothing to remove'
        return

    # Return the directives of the block, so that the user knows what was removed
    results['directives'] = get_directive_values(config_lines, section)

    # Remove from the Match line to the last directive of the block.
    # The comments and blank lines after the last directive are kept, they can belong to the next part.
    first_index_to_remove = section['header_index']
    last_index_to_remove = section['header_index']
    active_directives = get_active_directives(config_lines, section)
    if active_directives:
        last_index_to_remove = active_directives[-1][0]

    new_lines = list(config_lines)
    del new_lines[first_index_to_remove:last_index_to_remove + 1]

    directive_count = len(results['directives'])
    message = f'Match {match_condition} block removed, number of directives removed with it: {directive_count}'
    save_changes(module, config_path, config_lines, new_lines, [message])


def main():
    global results

    module = AnsibleModule(
        argument_spec=dict(
            action=dict(type='str', required=True,
                        choices=['get', 'list', 'set', 'remove', 'remove_match']),
            match=dict(type='str'),
            directives=dict(type='dict'),
            names=dict(type='list', elements='str'),
            path=dict(type='path', default='/etc/ssh/sshd_config'),
            backup=dict(type='bool', default=True),
        ),
        required_if=[
            ['action', 'get', ['names']],
            ['action', 'set', ['directives']],
            ['action', 'remove', ['names']],
            ['action', 'remove_match', ['match']],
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

    if not os.path.isfile(SSHD):
        results['msg'] = f'{SSHD} is not found. Install OpenSSH (openssh.base.server).'
        module.fail_json(**results)

    action = module.params['action']
    config_path = os.path.realpath(module.params['path'])
    match_condition = check_match_condition(module, module.params['match'])
    config_lines = read_config(module, config_path)

    if action == 'get':
        get_directives(module, config_path, config_lines, match_condition)
    elif action == 'list':
        list_directives(module, config_path, config_lines, match_condition)
    elif action == 'set':
        set_directives(module, config_path, config_lines, match_condition)
    elif action == 'remove':
        remove_directives(module, config_path, config_lines, match_condition)
    else:
        remove_full_match_block(module, config_path, config_lines, match_condition)

    if module.check_mode and results['changed']:
        results['msg'] += ' (check mode: no change was made)'
    module.exit_json(**results)


if __name__ == '__main__':
    main()
