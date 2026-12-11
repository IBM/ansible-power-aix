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
module: ssh_keys
short_description: SSH public key distribution, rotation and audit for AIX users.
description:
- Collects OpenSSH server information on a logical partition (LPAR).
- Lists the public keys authorized for AIX users and reports permission problems.
- Adds, removes or rotates public keys in the authorized keys file of AIX users.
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
    - C(info) to collect the OpenSSH version, the supported key types, the sshd status and settings.
    - C(list) to list the authorized keys of I(users) and report permission problems.
    - C(add) to add the I(keys) to the authorized keys file of I(users) (key distribution).
    - C(remove) to remove the I(keys) or I(fingerprints) from the authorized keys file of I(users).
    - C(rotate) to add the new I(keys) and remove the old keys given by I(fingerprints) or
      I(old_keys) in a single write.
    type: str
    choices: [ info, list, add, remove, rotate ]
    required: true
  users:
    description:
    - Specifies the AIX users whose keys are listed or managed.
    - Required for all actions except I(action=info).
    - C(ALL) lists the keys of all users. It is only allowed with I(action=list).
    type: list
    elements: str
  keys:
    description:
    - Public keys in OpenSSH format, for example the content of C(id_ed25519.pub).
    - When I(action=add) or I(action=rotate), keys to add.
    - When I(action=remove), keys to remove.
    - Always give a YAML list. A single string is split on commas by Ansible.
    type: list
    elements: str
  fingerprints:
    description:
    - SHA256 fingerprints of the keys to remove, as shown by C(ssh-keygen -lf) or by I(action=list).
    - When I(action=rotate), fingerprints of the old keys to retire.
    type: list
    elements: str
  old_keys:
    description:
    - When I(action=rotate), public keys of the old keys to retire.
    - Can be used instead of, or together with, I(fingerprints).
    type: list
    elements: str
  path:
    description:
    - Authorized keys file to use instead of the files of C(AuthorizedKeysFile) in the
      sshd configuration.
    - The tokens C(%h) (home directory) and C(%u) (user name) are supported.
    - A relative path is relative to the home directory of the user.
    type: str
  backup:
    description:
    - Creates a backup copy of the authorized keys file before changing it.
    type: bool
    default: true
  allow_empty:
    description:
    - Allows I(action=remove) to remove the last key of a user.
    - By default the module fails instead, to avoid locking the user out.
    type: bool
    default: false

notes:
  - Keys are matched by their SHA256 fingerprint. The same key with a different comment or
    different options is considered the same key.
  - Comment lines and lines that are not valid keys are never modified.
  - All the files of C(AuthorizedKeysFile) are read, because sshd checks all of them.
    Keys are added to and removed from the first file only, the user's own file
    (C(~/.ssh/authorized_keys) by default).
  - The other files of C(AuthorizedKeysFile) are never changed, because they can be shared
    by all users (for example a file with a C(cert-authority) line). When removing keys, only
    the user's own file is checked, so a key that is also in one of the other files still
    allows the user to log in.
  - The module is idempotent. Adding a key that is already present, or removing a key that is
    not in the file, changes nothing and I(msg) says so.
  - With I(action=rotate), a key given as new key and as old key is kept, it is not removed.
  - C(~/.ssh) is set to mode C(0700) and the authorized keys file to mode C(0600), owned by the user.
  - The home directory permissions are checked but never changed. If C(StrictModes) is enabled
    and the home directory is writable by group or others, or not owned by the user or root,
    sshd ignores the keys and the module fails.
  - For security, I(action=add), I(action=remove) and I(action=rotate) fail if the authorized keys file
    or its directory is a symbolic link. The module runs as root in a directory that the user can change,
    so following a link could change a system file. I(action=list) reports such links in I(permission_findings).
  - When rotating the key that Ansible itself uses to connect, do not use I(action=rotate).
    Use I(action=add), verify the connection with the new key, then use I(action=remove).
    See the examples.
  - You can refer to the IBM documentation for additional information on OpenSSH on AIX at
    U(https://www.ibm.com/docs/en/aix/7.3.0?topic=openssh-using-aix).
'''

EXAMPLES = r'''
- name: Collect OpenSSH server information
  ibm.power_aix.ssh_keys:
    action: info
  register: ssh_info

- name: List the authorized keys of all users (audit)
  ibm.power_aix.ssh_keys:
    action: list
    users:
      - ALL

- name: Distribute a public key to two users
  ibm.power_aix.ssh_keys:
    action: add
    users:
      - ansadmin
      - backup
    keys:
      - "{{ lookup('file', 'files/ansadmin_ed25519.pub') }}"

- name: Remove the key of a user who left the team
  ibm.power_aix.ssh_keys:
    action: remove
    users:
      - appuser
    fingerprints:
      - 'SHA256:4mSvVbJ7m7t6wG1ZkS1aT3jO0Yx9bQ6pX2cV8nL0rE4'

- name: Rotate the key of an application user in one step
  ibm.power_aix.ssh_keys:
    action: rotate
    users:
      - appuser
    keys:
      - "{{ lookup('file', 'files/appuser_new.pub') }}"
    old_keys:
      - "{{ lookup('file', 'files/appuser_old.pub') }}"

# Rotation of the key that Ansible itself connects with: add, verify, then remove.
- name: Add the new key (still connected with the old key)
  ibm.power_aix.ssh_keys:
    action: add
    users:
      - ansadmin
    keys:
      - "{{ lookup('file', new_key ~ '.pub') }}"

- name: Connect with the new key from now on
  ansible.builtin.set_fact:
    ansible_ssh_private_key_file: "{{ new_key }}"

- name: Close the connection opened with the old key
  ansible.builtin.meta: reset_connection

- name: Verify the new key works
  ansible.builtin.ping:

- name: Remove the old key (connected with the new key)
  ibm.power_aix.ssh_keys:
    action: remove
    users:
      - ansadmin
    keys:
      - "{{ lookup('file', old_key ~ '.pub') }}"
'''

RETURN = r'''
msg:
    description:
    - The execution message.
    - When I(action=add), I(action=remove) or I(action=rotate), it tells for each user
      what was added, removed or rotated (with the fingerprints), or that the user is
      already in the wanted state and nothing was changed (idempotent).
    returned: always
    type: str
    sample: 'Key added for user appuser: SHA256:4mSvVbJ7m7t6wG1ZkS1aT3jO0Yx9bQ6pX2cV8nL0rE4.'
stdout:
    description: The standard output of the command that failed.
    returned: on failure
    type: str
stderr:
    description: The standard error of the command that failed.
    returned: on failure
    type: str
sshd:
    description: OpenSSH server information.
    returned: when I(action=info)
    type: dict
    sample:
        version: 'OpenSSH_9.2p1'
        fileset_level: '9.2.112.2400'
        sshd_status: 'active'
        key_types: ['ssh-ed25519', 'ecdsa-sha2-nistp256', 'ssh-rsa']
        config:
            pubkeyauthentication: 'yes'
            strictmodes: 'yes'
            authorizedkeysfile: ['.ssh/authorized_keys', '/.ssh/step_ca']
            passwordauthentication: 'yes'
            permitrootlogin: 'yes'
users:
    description:
    - Result for each user.
    - When I(action=list), the keys found in all the authorized keys files (I(keys_files)),
      the file of each key, whether it is a certificate authority (C(cert_authority)), and the
      permission findings.
    - When I(action=add), I(action=remove) or I(action=rotate), the file changed (I(keys_file)),
      the fingerprints of the keys added and removed, the fingerprints that were not
      found in the file (I(not_found)), the backup file created, and the message of the user (I(msg)).
    returned: when I(action) is not C(info)
    type: dict
    sample:
        ansadmin:
            home: '/home/ansadmin'
            keys_files: ['/home/ansadmin/.ssh/authorized_keys', '/.ssh/step_ca']
            keys:
            - type: 'ssh-ed25519'
              bits: 256
              fingerprint: 'SHA256:4mSvVbJ7m7t6wG1ZkS1aT3jO0Yx9bQ6pX2cV8nL0rE4'
              options: ''
              comment: 'ansible rotation 20260924'
              file: '/home/ansadmin/.ssh/authorized_keys'
              cert_authority: false
            permission_findings: []
'''

import base64
import grp
import hashlib
import os
import re
import stat
import tempfile

from ansible.module_utils.basic import AnsibleModule
__metaclass__ = type

results = None

# A public key looks like:   [options] <type> <base64 data> [comment]
# Example:  from="10.1.1.10" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI... ansible key
KEY_PATTERN = re.compile(
    r'(^|\s)(ssh-rsa|ssh-dss|ssh-ed25519|ecdsa-sha2-nistp256|ecdsa-sha2-nistp384|ecdsa-sha2-nistp521|'
    r'sk-ssh-ed25519@openssh\.com|sk-ecdsa-sha2-nistp256@openssh\.com)'
    r'\s+([A-Za-z0-9+/]+={0,2})(\s+(.*))?$')


# ---------------------------------------------------------------------------
# Public key helpers
# ---------------------------------------------------------------------------

def get_fingerprint(key_data):
    '''
    Compute the SHA256 fingerprint of a key, same format as ssh-keygen -lf.
    arguments:
        key_data (str): base64 part of the public key
    return:
        fingerprint string, for example SHA256:4mSvVbJ7m7t6wG1ZkS1aT3jO0Yx9bQ6pX2cV8nL0rE4
    '''
    raw_key = base64.b64decode(key_data)
    digest = hashlib.sha256(raw_key).digest()
    return 'SHA256:' + base64.b64encode(digest).decode().rstrip('=')


def parse_key(line):
    '''
    Parse one line of an authorized keys file, or one public key string.
    arguments:
        line (str): line to parse
    return:
        dictionary with options, type, data, comment and fingerprint,
        or None if the line is empty, a comment or not a valid key
    '''
    line = line.strip()
    if not line or line.startswith('#'):
        return None

    match_key = KEY_PATTERN.search(line)
    if not match_key:
        return None

    key_type = match_key.group(2)
    key_data = match_key.group(3)

    # The base64 data starts with the key type: check it to reject broken keys
    try:
        raw_key = base64.b64decode(key_data)
    except ValueError:
        return None
    if raw_key[4:4 + len(key_type)] != key_type.encode():
        return None

    return {
        'options': line[:match_key.start()].strip(),
        'type': key_type,
        'data': key_data,
        'comment': (match_key.group(5) or '').strip(),
        'fingerprint': get_fingerprint(key_data),
    }


def make_key_line(key, options):
    '''
    Build one line for the authorized keys file.
    arguments:
        key     (dict): parsed key dictionary
        options (str):  options to put in front of the key, empty string for none
    return:
        line ending with a newline character
    '''
    line = f"{key['type']} {key['data']}"
    if options:
        line = f'{options} {line}'
    if key['comment']:
        line = f"{line} {key['comment']}"
    return line + '\n'


def count_keys(lines):
    '''
    Count the number of valid keys in a list of lines.
    arguments:
        lines (list): lines of an authorized keys file
    return:
        number of valid key lines
    '''
    count = 0
    for line in lines:
        if parse_key(line):
            count += 1
    return count


def parse_input_keys(module, keys, check_type):
    '''
    Parse and validate the public keys given in the playbook.
    arguments:
        module     (AnsibleModule): the Ansible module
        keys       (list): public key strings from the playbook
        check_type (bool): True to check that OpenSSH supports each key type
    note:
        Exits with fail_json if a key is invalid or the type is not supported.
    return:
        dictionary fingerprint -> parsed key
    '''
    supported_types = []
    if check_type:
        supported_types = get_supported_key_types(module)

    keys_dict = {}
    for key_text in keys or []:
        key = parse_key(key_text)
        if key is None:
            results['msg'] = f'Invalid public key: {key_text[:60]}'
            module.fail_json(**results)
        if supported_types and key['type'] not in supported_types:
            results['msg'] = (f"Key type {key['type']} is not supported by the OpenSSH "
                              f"installed on this LPAR. Supported types: {supported_types}")
            module.fail_json(**results)
        keys_dict[key['fingerprint']] = key
    return keys_dict


def get_fingerprints_to_remove(module, keys, fingerprints):
    '''
    Build the list of fingerprints to remove, from public key strings and from fingerprints.
    arguments:
        module       (AnsibleModule): the Ansible module
        keys         (list): public key strings to remove (can be None)
        fingerprints (list): SHA256 fingerprints to remove (can be None)
    return:
        list of fingerprints without duplicates
    '''
    fingerprint_list = []
    for fingerprint in fingerprints or []:
        fingerprint = fingerprint.strip()
        if not fingerprint.startswith('SHA256:'):
            fingerprint = 'SHA256:' + fingerprint
        fingerprint_list.append(fingerprint.rstrip('='))

    old_keys = parse_input_keys(module, keys, False)
    for fingerprint in old_keys.keys():
        fingerprint_list.append(fingerprint)

    # Remove duplicates while keeping the order
    return list(dict.fromkeys(fingerprint_list))


# ---------------------------------------------------------------------------
# OpenSSH information
# ---------------------------------------------------------------------------

def get_ssh_version(module):
    '''
    Get the OpenSSH version with ssh -V.
    return:
        version string, for example OpenSSH_9.2p1, or empty string if unknown
    '''
    cmd = ['ssh', '-V']
    ret, _stdout, stderr = module.run_command(cmd)
    if ret != 0:
        return ''
    # ssh -V prints on stderr:  OpenSSH_9.2p1, OpenSSL 3.0.13 30 Jan 2024
    return stderr.split(',')[0].strip()


def get_openssh_level(module):
    '''
    Get the level of the openssh.base.server fileset with lslpp.
    return:
        fileset level string, for example 9.2.112.2400, or empty string if not installed
    '''
    cmd = ['lslpp', '-Lc', 'openssh.base.server']
    ret, stdout, _stderr = module.run_command(cmd)
    if ret != 0:
        return ''
    # #Package Name:Fileset:Level:State:...
    # openssh.base.server:openssh.base.server:9.2.112.2400: : :C:F:Open Secure Shell Server:...
    for line in stdout.splitlines():
        if not line.startswith('#'):
            fields = line.split(':')
            if len(fields) > 2:
                return fields[2]
    return ''


def get_sshd_status(module):
    '''
    Get the status of the sshd subsystem with lssrc.
    return:
        status string: active, inoperative or unknown
    '''
    cmd = ['lssrc', '-s', 'sshd']
    ret, stdout, _stderr = module.run_command(cmd)
    if ret != 0:
        return 'unknown'
    # Subsystem         Group            PID          Status
    #  sshd             ssh              4981         active
    lines = stdout.strip().splitlines()
    if len(lines) < 2:
        return 'unknown'
    return lines[-1].split()[-1]


def get_supported_key_types(module):
    '''
    Get the key types supported by OpenSSH with ssh -Q key.
    return:
        list of key type strings, or empty list if the command is not supported
    '''
    cmd = ['ssh', '-Q', 'key']
    ret, stdout, _stderr = module.run_command(cmd)
    if ret != 0:
        return []
    return stdout.split()


def get_sshd_config(module):
    '''
    Get the sshd settings used by the module with sshd -T (effective configuration).
    If sshd -T fails, the OpenSSH default values are used.
    return:
        dictionary of setting name -> value
    '''
    # OpenSSH default values used when sshd -T fails
    sshd_conf = {
        'pubkeyauthentication': 'yes',
        'strictmodes': 'yes',
        'authorizedkeysfile': ['.ssh/authorized_keys'],
        'passwordauthentication': 'yes',
        'permitrootlogin': 'yes',
    }

    cmd = ['/usr/sbin/sshd', '-T']
    ret, stdout, _stderr = module.run_command(cmd)
    if ret != 0:
        # sshd -T failed: continue with the default values above
        return sshd_conf

    # pubkeyauthentication yes
    # authorizedkeysfile .ssh/authorized_keys /.ssh/step_ca
    for line in stdout.splitlines():
        fields = line.split()
        if len(fields) < 2 or fields[0] not in sshd_conf:
            continue
        if fields[0] == 'authorizedkeysfile':
            # sshd checks all the files: keep them all
            sshd_conf['authorizedkeysfile'] = fields[1:]
        else:
            sshd_conf[fields[0]] = fields[1]
    return sshd_conf


# ---------------------------------------------------------------------------
# AIX user helpers
# ---------------------------------------------------------------------------

def get_user_info(module, user):
    '''
    Get the id, primary group and home directory of an AIX user with lsuser.
    arguments:
        module (AnsibleModule): the Ansible module
        user   (str):           user name
    note:
        Exits with fail_json if the user does not exist or lsuser fails.
    return:
        dictionary with name, uid, gid and home
    '''
    cmd = ['lsuser', '-a', 'id', 'pgrp', 'home', user]
    ret, stdout, stderr = module.run_command(cmd)
    if ret != 0:
        results['stdout'] = stdout
        results['stderr'] = stderr
        results['msg'] = f'Cannot get the information of user {user}: lsuser failed.'
        module.fail_json(**results)

    # ansadmin id=204 pgrp=staff home=/home/ansadmin
    user_attrs = {}
    for field in stdout.split()[1:]:
        if '=' in field:
            name, value = field.split('=', 1)
            user_attrs[name] = value

    if 'id' not in user_attrs or 'pgrp' not in user_attrs or 'home' not in user_attrs:
        results['stdout'] = stdout
        results['msg'] = f'Cannot read the id, pgrp and home of user {user} from lsuser output.'
        module.fail_json(**results)

    try:
        gid = grp.getgrnam(user_attrs['pgrp']).gr_gid
    except KeyError:
        results['msg'] = f"Primary group {user_attrs['pgrp']} of user {user} was not found."
        module.fail_json(**results)

    try:
        uid = int(user_attrs['id'])
    except ValueError:
        results['msg'] = f"Cannot read the id of user {user}: {user_attrs['id']} is not a number."
        module.fail_json(**results)

    return {
        'name': user,
        'uid': uid,
        'gid': gid,
        'home': user_attrs['home'],
    }


def get_all_users(module):
    '''
    Get the list of all AIX users with lsuser.
    return:
        list of user name strings
    '''
    cmd = ['lsuser', '-a', 'id', 'ALL']
    ret, stdout, stderr = module.run_command(cmd)
    if ret != 0:
        results['stdout'] = stdout
        results['stderr'] = stderr
        results['msg'] = 'Cannot list all users: lsuser failed.'
        module.fail_json(**results)

    # root id=0
    # ansadmin id=204
    users = []
    for line in stdout.splitlines():
        if line.strip():
            users.append(line.split()[0])
    return users


def check_users(module):
    '''
    Check the users parameter for the actions that change keys.
    note:
        Exits with fail_json if ALL is given (only allowed with action=list).
    return:
        list of user name strings
    '''
    users = module.params['users']
    if 'ALL' in users:
        results['msg'] = (f"users: ALL is only allowed with action=list, "
                          f"not with action={module.params['action']}.")
        module.fail_json(**results)
    return users


# ---------------------------------------------------------------------------
# Authorized keys file helpers
# ---------------------------------------------------------------------------

def get_keys_files(module, user_info, sshd_conf):
    '''
    Get all the authorized keys files of a user, from the path option or AuthorizedKeysFile.
    sshd checks all these files when the user logs in.
    The first file is the user own file: the only one the module changes.
    The other files are read-only, because they can be shared by all users.
    arguments:
        module    (AnsibleModule): the Ansible module
        user_info (dict): user information
        sshd_conf (dict): sshd settings
    return:
        list of absolute path strings
    '''
    if module.params['path']:
        names = [module.params['path']]
    else:
        names = sshd_conf['authorizedkeysfile']

    keys_files = []
    for name in names:
        if name.lower() == 'none':
            continue
        name = name.replace('%h', user_info['home']).replace('%u', user_info['name'])
        # A relative path is relative to the home directory of the user
        if not name.startswith('/'):
            name = os.path.join(user_info['home'], name)
        keys_files.append(name)

    if not keys_files:
        results['msg'] = 'AuthorizedKeysFile is set to none in the sshd configuration, use the path option.'
        module.fail_json(**results)
    return keys_files


def check_not_symlink(module, keys_file):
    '''
    Refuse to work on an authorized keys file, or on its directory, that is a symbolic link.
    The module runs as root in a directory that the user can change (~/.ssh). If it followed a link,
    a user could make it read, overwrite, chmod or chown a system file, for example /etc/security/passwd.
    arguments:
        module    (AnsibleModule): the Ansible module
        keys_file (str):           path of the authorized keys file
    note:
        Exits with fail_json if the file or its directory is a symbolic link,
        or if the file exists and is not a regular file.
    '''
    for path in (os.path.dirname(keys_file), keys_file):
        if os.path.islink(path):
            results['msg'] = (f'{path} is a symbolic link. For security, the module does not follow '
                              f'symbolic links in the directory of the authorized keys file. '
                              f'Replace it with a regular file or directory.')
            module.fail_json(**results)
    if os.path.lexists(keys_file) and not os.path.isfile(keys_file):
        results['msg'] = f'{keys_file} is not a regular file.'
        module.fail_json(**results)


def read_keys_file(module, keys_file):
    '''
    Read an authorized keys file.
    return:
        list of lines, or empty list if the file does not exist
    '''
    if not os.path.exists(keys_file):
        return []
    try:
        with open(keys_file, 'r') as f:
            return f.readlines()
    except (OSError, UnicodeDecodeError) as err:
        results['msg'] = f'Cannot read {keys_file}: {err}'
        module.fail_json(**results)


def write_keys_file(module, user_info, keys_file, lines):
    '''
    Write an authorized keys file.
    The content is written to a temporary file which is then renamed,
    so the file is never left half-written if something goes wrong.
    arguments:
        module    (AnsibleModule): the Ansible module
        user_info (dict): user information
        keys_file (str):  path of the authorized keys file
        lines     (list): new content as a list of lines
    return:
        path of the backup file, or empty string if no backup was made
    '''
    keys_dir = os.path.dirname(keys_file)
    if not os.path.isdir(keys_dir):
        try:
            os.makedirs(keys_dir)
        except OSError as err:
            results['msg'] = f'Failed to create directory {keys_dir}: {err}'
            module.fail_json(**results)

    backup_file = ''
    if module.params['backup'] and os.path.exists(keys_file):
        backup_file = module.backup_local(keys_file)

    # mkstemp creates a new file with a random name and mode 0600, it never follows a link.
    # The owner and the mode are set on the open file, then the file is renamed:
    # rename replaces the directory entry and never writes through a link.
    tmp_file = None
    try:
        file_descriptor, tmp_file = tempfile.mkstemp(prefix='.authorized_keys.', dir=keys_dir)
        with os.fdopen(file_descriptor, 'w') as f:
            f.writelines(lines)
            f.flush()
            os.fchmod(f.fileno(), 0o600)
            os.fchown(f.fileno(), user_info['uid'], user_info['gid'])
        os.rename(tmp_file, keys_file)
    except OSError as err:
        if tmp_file and os.path.lexists(tmp_file):
            os.remove(tmp_file)
        results['msg'] = f'Failed to write {keys_file}: {err}'
        module.fail_json(**results)

    set_permissions(module, user_info, keys_file)
    return backup_file


def set_permissions(module, user_info, keys_file):
    '''
    Make sure ~/.ssh is mode 0700 and the authorized keys file is mode 0600,
    both owned by the user. sshd ignores the keys if the permissions are too open.
    arguments:
        module    (AnsibleModule): the Ansible module
        user_info (dict): user information
        keys_file (str):  path of the authorized keys file
    return:
        True if a permission or an owner was changed, False otherwise
    '''
    changed = False
    paths = [(keys_file, 0o600)]
    ssh_dir = os.path.join(user_info['home'], '.ssh')
    if os.path.dirname(keys_file) == ssh_dir:
        paths.append((ssh_dir, 0o700))

    for path, mode in paths:
        if not os.path.lexists(path):
            continue
        # Never change the mode or the owner through a link: it could be a system file
        if os.path.islink(path):
            results['msg'] = (f'{path} is a symbolic link. For security, the module does not change '
                              f'its permissions. Replace it with a regular file or directory.')
            module.fail_json(**results)
        path_stat = os.lstat(path)
        if stat.S_IMODE(path_stat.st_mode) == mode and path_stat.st_uid == user_info['uid']:
            continue

        changed = True
        if module.check_mode:
            continue
        try:
            # Change the open file, not the path, so a link created in the meantime is not followed
            path_fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
            try:
                os.fchmod(path_fd, mode)
                os.fchown(path_fd, user_info['uid'], user_info['gid'])
            finally:
                os.close(path_fd)
        except OSError as err:
            results['msg'] = f'Failed to set the permissions of {path}: {err}'
            module.fail_json(**results)
    return changed


def check_home_permissions(module, user_info, sshd_conf):
    '''
    Check the home directory of a user before adding keys.
    With StrictModes, sshd ignores the keys if the home directory is writable by group
    or others, or if it is not owned by the user or root.
    The module never changes the home directory: it fails instead.
    arguments:
        module    (AnsibleModule): the Ansible module
        user_info (dict): user information
        sshd_conf (dict): sshd settings
    note:
        Exits with fail_json if the home directory has bad permissions.
    '''
    home = user_info['home']
    if not os.path.isdir(home):
        results['msg'] = f"Home directory {home} of user {user_info['name']} does not exist."
        module.fail_json(**results)

    if sshd_conf['strictmodes'] != 'yes':
        return

    home_stat = os.stat(home)
    if home_stat.st_mode & 0o022:
        results['msg'] = (f"Home directory {home} is writable by group or others: sshd would "
                          f"ignore the keys of user {user_info['name']}. "
                          f"Fix the home directory permissions first.")
        module.fail_json(**results)

    if home_stat.st_uid not in (user_info['uid'], 0):
        results['msg'] = (f"Home directory {home} is not owned by {user_info['name']} or root: "
                          f"sshd would ignore the keys of this user. "
                          f"Fix the home directory owner first.")
        module.fail_json(**results)


def get_permission_findings(user_info, keys_file):
    '''
    Find the permission problems that make sshd ignore the keys.
    return:
        list of finding strings, or empty list if the permissions are correct
    '''
    findings = []
    for path in [os.path.dirname(keys_file), keys_file]:
        if os.path.islink(path):
            findings.append(f'{path} is a symbolic link, the module does not change it')
    for path in [user_info['home'], os.path.dirname(keys_file), keys_file]:
        if not os.path.exists(path):
            continue
        path_stat = os.stat(path)
        if path_stat.st_mode & 0o022:
            findings.append(f'{path} is writable by group or others')
        if path_stat.st_uid not in (user_info['uid'], 0):
            findings.append(f"{path} is not owned by {user_info['name']} or root")
    return findings


def get_key_sizes(module, keys_file):
    '''
    Get the size in bits of each key in a file with ssh-keygen -lf.
    return:
        dictionary fingerprint -> size in bits, or empty dict if the command fails
    '''
    key_sizes = {}
    cmd = ['ssh-keygen', '-l', '-f', keys_file]
    ret, stdout, _stderr = module.run_command(cmd)
    if ret != 0:
        return key_sizes
    # 256 SHA256:4mSvVbJ7m7t6wG1ZkS1aT3jO0Yx9bQ6pX2cV8nL0rE4 ansible key (ED25519)
    for line in stdout.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[0].isdigit():
            key_sizes[fields[1]] = int(fields[0])
    return key_sizes


# ---------------------------------------------------------------------------
# Add and remove keys
# ---------------------------------------------------------------------------

def add_keys_to_lines(lines, keys_to_add):
    '''
    Add keys to the lines of an authorized keys file.
    A key already present is not added again.
    arguments:
        lines       (list): current lines of the file
        keys_to_add (dict): fingerprint -> parsed key
    return:
        tuple (new lines, fingerprints added)
    '''
    new_lines = []
    found = []
    added = []

    for line in lines:
        key = parse_key(line)
        if key and key['fingerprint'] in keys_to_add:
            found.append(key['fingerprint'])
        new_lines.append(line)

    for fingerprint, key in keys_to_add.items():
        if fingerprint in found:
            continue
        # Make sure the last line ends with a newline before adding a key
        if new_lines and not new_lines[-1].endswith('\n'):
            new_lines[-1] += '\n'
        new_lines.append(make_key_line(key, key['options']))
        added.append(fingerprint)

    return new_lines, added


def remove_keys_from_lines(lines, fingerprints):
    '''
    Remove keys from the lines of an authorized keys file.
    arguments:
        lines        (list): current lines of the file
        fingerprints (list): fingerprints of the keys to remove
    return:
        tuple (new lines, fingerprints removed)
    '''
    new_lines = []
    removed = []

    for line in lines:
        key = parse_key(line)
        if key and key['fingerprint'] in fingerprints:
            removed.append(key['fingerprint'])
        else:
            new_lines.append(line)

    return new_lines, removed


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------

def build_add_msg(user, user_result, already_present):
    '''
    Build the message of one user for the add operation.
    arguments:
        user            (str):  user name
        user_result     (dict): result of the user (added)
        already_present (list): fingerprints that were already in the file
    return:
        message string
    '''
    sentences = []
    if user_result['added']:
        sentences.append(f"Key added for user {user}: {', '.join(user_result['added'])}.")
    if already_present and not user_result['added']:
        sentences.append(f"Key is already present for user {user}, "
                         f"nothing to add (idempotent): "
                         f"{', '.join(already_present)}.")
    elif already_present:
        sentences.append(f"Key already present, no change needed: "
                         f"{', '.join(already_present)}.")
    return ' '.join(sentences)


def build_remove_msg(user, user_result):
    '''
    Build the message of one user for the remove operation.
    arguments:
        user        (str):  user name
        user_result (dict): result of the user (removed, not_found, keys_file)
    return:
        message string
    '''
    sentences = []
    if user_result['removed']:
        sentences.append(f"Key removed for user {user}: "
                         f"{', '.join(user_result['removed'])}.")
    if user_result['not_found'] and not user_result['removed']:
        sentences.append(f"Key is already removed for user {user}, "
                         f"nothing to remove (idempotent): "
                         f"{', '.join(user_result['not_found'])} "
                         f"not found in {user_result['keys_file']} "
                         f"(already removed or wrong fingerprint).")
    elif user_result['not_found']:
        sentences.append(f"Key not found in {user_result['keys_file']}: "
                         f"{', '.join(user_result['not_found'])} "
                         f"(already removed or wrong fingerprint).")
    return ' '.join(sentences)


def build_rotate_msg(user, user_result, already_present):
    '''
    Build the message of one user for the rotate operation:
    which old key was removed and which new key was added.
    arguments:
        user            (str):  user name
        user_result     (dict): result of the user (added, removed, not_found, keys_file)
        already_present (list): fingerprints of the new keys that were already in the file
    return:
        message string
    '''
    sentences = []
    something_changed = bool(user_result['added'] or user_result['removed'])
    if something_changed:
        sentences.append(f'Key rotated for user {user}.')
    else:
        sentences.append(f'Key is already rotated for user {user}, '
                         f'nothing to change (idempotent).')

    if user_result['removed']:
        sentences.append(f"Old key removed: {', '.join(user_result['removed'])}.")
    if user_result['not_found']:
        sentences.append(f"Old key not found in {user_result['keys_file']} (already removed): "
                         f"{', '.join(user_result['not_found'])}.")
    if user_result['added']:
        sentences.append(f"New key added: {', '.join(user_result['added'])}.")
    if already_present:
        sentences.append(f"New key is already present: {', '.join(already_present)}.")
    return ' '.join(sentences)


def build_user_msg(action, user, user_result, keys_to_add, permissions_fixed):
    '''
    Build the message of one user for the add, remove or rotate operation.
    This is the main message function: it calls the right helper based on the action.
    arguments:
        action            (str):  add, remove or rotate
        user              (str):  user name
        user_result       (dict): result of the user
        keys_to_add       (dict): fingerprint -> parsed key, empty for remove
        permissions_fixed (bool): True if the permissions of the keys file were corrected
    return:
        message string
    '''
    # New keys that were already in the file and did not need to be added
    already_present = []
    for fingerprint in keys_to_add:
        if fingerprint not in user_result['added']:
            already_present.append(fingerprint)

    if action == 'add':
        msg = build_add_msg(user, user_result, already_present)
    elif action == 'remove':
        msg = build_remove_msg(user, user_result)
    else:
        msg = build_rotate_msg(user, user_result, already_present)

    if permissions_fixed:
        msg += f" Permissions of {user_result['keys_file']} were corrected."
    return msg


def add_text_to_user_messages(text):
    '''
    Add a text at the end of the message of every user.
    Used to append notes that apply to all users, such as PubkeyAuthentication disabled.
    arguments:
        text (str): text to append
    '''
    for user_result in results['users'].values():
        user_result['msg'] += text


def pubkey_disabled_note(sshd_conf):
    '''
    Append a note to every user message when sshd does not accept public keys.
    arguments:
        sshd_conf (dict): sshd settings
    '''
    if sshd_conf['pubkeyauthentication'] == 'no':
        add_text_to_user_messages(' PubkeyAuthentication is disabled in the sshd '
                                  'configuration: the keys cannot be used to log in '
                                  'until it is enabled.')


# ---------------------------------------------------------------------------
# Core: add and remove keys for one user
# ---------------------------------------------------------------------------

def update_user_keys(module, user, sshd_conf, keys_to_add, fingerprints_to_remove):
    '''
    Add and remove keys for one user, then write the file if something changed.
    Only the user own file (the first authorized keys file) is changed.
    arguments:
        module                 (AnsibleModule): the Ansible module
        user                   (str):  user name
        sshd_conf              (dict): sshd settings
        keys_to_add            (dict): fingerprint -> parsed key, empty for remove
        fingerprints_to_remove (list): fingerprints of the keys to remove, empty for add
    note:
        Exits with fail_json if removing the last key and allow_empty is False.
    return:
        dictionary with the result for this user
    '''
    user_info = get_user_info(module, user)
    keys_files = get_keys_files(module, user_info, sshd_conf)
    keys_file = keys_files[0]

    # Check before reading or writing anything, so a link is never followed
    check_not_symlink(module, keys_file)

    if keys_to_add:
        check_home_permissions(module, user_info, sshd_conf)

    old_lines = read_keys_file(module, keys_file)
    new_lines, removed = remove_keys_from_lines(old_lines, fingerprints_to_remove)
    new_lines, added = add_keys_to_lines(new_lines, keys_to_add)

    # Do not lock the user out by removing the last key
    if removed and count_keys(new_lines) == 0 and not module.params['allow_empty']:
        results['msg'] = (f"Removing {', '.join(removed)} would leave user {user} without any "
                          f"authorized key. Set allow_empty to true to allow it.")
        module.fail_json(**results)

    # Keys to remove that were not found in the file
    not_found = []
    for fingerprint in fingerprints_to_remove:
        if fingerprint not in removed:
            not_found.append(fingerprint)

    user_result = {
        'keys_file': keys_file,
        'added': added,
        'removed': removed,
        'not_found': not_found,
        'backup_file': '',
        'msg': '',
    }

    permissions_fixed = False
    if new_lines != old_lines:
        results['changed'] = True
        if not module.check_mode:
            user_result['backup_file'] = write_keys_file(module, user_info, keys_file, new_lines)
    elif keys_to_add:
        # The keys are already there: only make sure the permissions are correct
        if set_permissions(module, user_info, keys_file):
            results['changed'] = True
            permissions_fixed = True

    user_result['msg'] = build_user_msg(module.params['action'], user, user_result,
                                        keys_to_add, permissions_fixed)
    return user_result


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------

def ssh_info(module):
    '''
    info operation: collect the OpenSSH version, fileset level, key types,
    sshd status and sshd settings.
    '''
    results['sshd'] = {
        'version': get_ssh_version(module),
        'fileset_level': get_openssh_level(module),
        'sshd_status': get_sshd_status(module),
        'key_types': get_supported_key_types(module),
        'config': get_sshd_config(module),
    }


def list_keys(module):
    '''
    list operation: list the authorized keys of each user from all the authorized
    keys files, with their fingerprint, size and the file they are in.
    Flag the certificate authority (CA) entries and report permission problems.
    '''
    sshd_conf = get_sshd_config(module)
    users = module.params['users']
    if 'ALL' in users:
        users = get_all_users(module)

    for user in users:
        user_info = get_user_info(module, user)
        keys_files = get_keys_files(module, user_info, sshd_conf)
        keys = []
        findings = []

        for keys_file in keys_files:
            lines = read_keys_file(module, keys_file)

            key_sizes = {}
            if lines:
                key_sizes = get_key_sizes(module, keys_file)

            for line in lines:
                key = parse_key(line)
                if key is None:
                    continue
                keys.append({
                    'type': key['type'],
                    'bits': key_sizes.get(key['fingerprint'], 0),
                    'fingerprint': key['fingerprint'],
                    'options': key['options'],
                    'comment': key['comment'],
                    'file': keys_file,
                    # A CA line lets in anyone with a certificate signed by this CA
                    'cert_authority': 'cert-authority' in key['options'],
                })

            for finding in get_permission_findings(user_info, keys_file):
                if finding not in findings:
                    findings.append(finding)

        results['users'][user] = {
            'home': user_info['home'],
            'keys_files': keys_files,
            'keys': keys,
            'permission_findings': findings,
        }


def add_keys(module):
    '''
    add operation: add the keys that are not present yet.
    A key that is already present is not changed, even if its options or its comment are different.
    '''
    users = check_users(module)
    keys_to_add = parse_input_keys(module, module.params['keys'], True)
    sshd_conf = get_sshd_config(module)

    for user in users:
        results['users'][user] = update_user_keys(module, user, sshd_conf, keys_to_add, [])

    pubkey_disabled_note(sshd_conf)


def remove_keys(module):
    '''
    remove operation: remove the keys given by public key or by fingerprint.
    Refuses to remove the last key of a user unless allow_empty is set.
    '''
    users = check_users(module)
    fingerprints = get_fingerprints_to_remove(module, module.params['keys'],
                                              module.params['fingerprints'])
    sshd_conf = get_sshd_config(module)

    for user in users:
        results['users'][user] = update_user_keys(module, user, sshd_conf, {}, fingerprints)


def rotate_keys(module):
    '''
    rotate operation: add the new keys and remove the old keys in the same write,
    so the file always contains a valid key.
    If every new key is the same as an old key, nothing is done (idempotent).
    Must not be used for the key Ansible connects with (use add, verify, then remove).
    '''
    users = check_users(module)
    keys_to_add = parse_input_keys(module, module.params['keys'], True)
    fingerprints = get_fingerprints_to_remove(module, module.params['old_keys'],
                                              module.params['fingerprints'])

    # Find keys that appear as both new and old
    same_keys = []
    for fingerprint in list(keys_to_add.keys()):
        if fingerprint in fingerprints:
            same_keys.append(fingerprint)

    # A key given as new and as old is kept: remove it from the keys to retire.
    # The other old keys are still removed, and if nothing changes the message says it is idempotent.
    for fingerprint in same_keys:
        fingerprints.remove(fingerprint)

    sshd_conf = get_sshd_config(module)
    for user in users:
        results['users'][user] = update_user_keys(module, user, sshd_conf, keys_to_add, fingerprints)

    if same_keys:
        add_text_to_user_messages(f" Note: some keys appear as both new and old "
                                  f"({', '.join(same_keys)}): they are kept, not removed.")
    pubkey_disabled_note(sshd_conf)


def main():
    global results

    module = AnsibleModule(
        argument_spec=dict(
            action=dict(type='str', required=True,
                        choices=['info', 'list', 'add', 'remove', 'rotate']),
            users=dict(type='list', elements='str'),
            keys=dict(type='list', elements='str', no_log=False),
            fingerprints=dict(type='list', elements='str'),
            old_keys=dict(type='list', elements='str', no_log=False),
            path=dict(type='str'),
            backup=dict(type='bool', default=True),
            allow_empty=dict(type='bool', default=False),
        ),
        required_if=[
            ['action', 'list', ['users']],
            ['action', 'add', ['users', 'keys']],
            ['action', 'remove', ['users']],
            ['action', 'remove', ['keys', 'fingerprints'], True],
            ['action', 'rotate', ['users', 'keys']],
            ['action', 'rotate', ['fingerprints', 'old_keys'], True],
        ],
        supports_check_mode=True,
    )

    results = dict(
        changed=False,
        msg='',
        stdout='',
        stderr='',
        sshd={},
        users={},
    )

    action = module.params['action']

    if action == 'info':
        ssh_info(module)
    elif action == 'list':
        list_keys(module)
    elif action == 'add':
        add_keys(module)
    elif action == 'remove':
        remove_keys(module)
    else:
        rotate_keys(module)

    if action in ('info', 'list'):
        results['msg'] = f'ssh_keys {action} operation completed successfully'
    else:
        # For add, remove and rotate, collect the message of each user
        user_messages = []
        for user_result in results['users'].values():
            user_messages.append(user_result['msg'])
        results['msg'] = ' '.join(user_messages)

    if module.check_mode and results['changed']:
        results['msg'] += ' (check mode: no change was made)'

    module.exit_json(**results)


if __name__ == '__main__':
    main()
