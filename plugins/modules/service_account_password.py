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
module: service_account_password
short_description: Rotate the password of a service account on AIX.
description:
- Reads the password status of a local user, and sets a new password given as an encrypted string.
- The password is changed only if the new encrypted string is different from the current one,
  so the module is idempotent.
- The C(ADMCHG) flag, which forces the user to change the password at the next login, is set or cleared
  with I(change_passwd_on_login). The other password flags (C(ADMIN), C(NOCHECK)) are kept.
- The failed login count can be reset, for example when an application locked the account with the old password.
- The password is never written in the messages or in the returned values.
version_added: '2.5.0'
requirements:
- AIX >= 7.1 TL3
- Python >= 3.6
- Root user
options:
  action:
    description:
    - Specifies the operation to perform.
    - C(get) to return the password status of the user. The password is not returned.
    - C(rotate) to set the new password I(password), the C(ADMCHG) flag and the failed login count.
    type: str
    choices: [ get, rotate ]
    required: true
  name:
    description:
    - Specifies the user name. The user must exist in the local files of the system.
    type: str
    aliases: [ user ]
    required: true
  password:
    description:
    - Specifies the encrypted string of the new password, as written in C(/etc/security/passwd).
    - Required when I(action=rotate).
    - The value is compared with the current encrypted string. If they are the same, the password is not changed.
    - Do not give a clear text password. The value must start with C({) (for example C({ssha512})) or C($)
      (for example C($6$)), or be an old crypt string of 13 characters.
    type: str
  change_passwd_on_login:
    description:
    - Specifies if the user must change the password at the next login (C(ADMCHG) flag).
    - Keep it C(false) for a service account, because nobody logs in to change the password.
    - Can be used when I(action=rotate).
    type: bool
    default: false
  reset_failed_logins:
    description:
    - Specifies if the failed login count (C(unsuccessful_login_count)) is set to 0.
    - Nothing is done if the count is already 0.
    - Can be used when I(action=rotate).
    type: bool
    default: false
  max_age_days:
    description:
    - Specifies the maximum age of the password in days.
    - Only used to compute I(rotation_due) in I(password_status). It does not decide if the password is changed.
    type: int
notes:
  - Only the local files (C(-R files)) are supported.
  - The file C(/etc/security/passwd) is only read. The changes are made with C(chpasswd), C(pwdadm) and C(chsec).
  - The password is given to C(chpasswd) on its standard input, so it is not visible in the process list.
  - For idempotency, the encrypted string must be the same at each run. With the C(password_hash) filter,
    give a fixed salt, for example C({{ svc_password | password_hash('sha512', svc_salt) }}). Without it,
    a new salt gives a new encrypted string and the password is changed at each run.
  - For using the C(password_hash) filter, the Loadable Password Algorithm (LPA) module must be installed on
    the target nodes. See the notes of the M(ibm.power_aix.user) module.
  - After a password change, C(chpasswd) sets the C(ADMCHG) flag. The module then sets the flags again,
    so the C(ADMCHG) flag follows I(change_passwd_on_login).
  - In check mode the changes are computed and returned, but no command is run.
  - You can refer to the IBM documentation for additional information on the commands used at
    U(https://www.ibm.com/docs/en/aix/7.3.0?topic=c-chpasswd-command),
    U(https://www.ibm.com/docs/en/aix/7.3.0?topic=p-pwdadm-command),
    U(https://www.ibm.com/docs/en/aix/7.3.0?topic=c-chsec-command).
'''

EXAMPLES = r'''
- name: Read the password status of a service account
  ibm.power_aix.service_account_password:
    action: get
    name: svc_app
    max_age_days: 90

- name: Set the password of the vault, nothing is changed if it is already set
  ibm.power_aix.service_account_password:
    action: rotate
    name: svc_app
    password: "{{ svc_app_password | password_hash('sha512', svc_app_salt) }}"

- name: Set the password and reset the failed logins made with the old password
  ibm.power_aix.service_account_password:
    action: rotate
    name: svc_app
    password: "{{ svc_app_hash }}"
    reset_failed_logins: true

- name: Set a temporary password that the user must change at the next login
  ibm.power_aix.service_account_password:
    action: rotate
    name: aixguest1010
    password: "{{ temp_hash }}"
    change_passwd_on_login: true
'''

RETURN = r'''
msg:
    description: The execution message.
    returned: always
    type: str
    sample: 'Password of svc_app changed; Failed login count of svc_app reset from 3 to 0'
stdout:
    description: The standard output of the command that failed.
    returned: always
    type: str
stderr:
    description: The standard error of the command that failed.
    returned: always
    type: str
password_status:
    description:
    - The password status of the user, after the operation. The password is not returned.
    - In check mode, the status before the operation.
    returned: always
    type: dict
    contains:
        name:
            description: The user name.
            type: str
        password_set:
            description: C(false) if the user has no password, or if the password is C(*).
            type: bool
        last_update:
            description: Time of the last password change, in seconds since 1970. C(0) if never changed.
            type: int
        last_update_date:
            description: Time of the last password change, as a date. Empty if never changed.
            type: str
        password_age_days:
            description: Number of days since the last password change. C(null) if never changed.
            type: int
        flags:
            description: The password flags, for example C(ADMCHG) or C(NOCHECK).
            type: list
            elements: str
        account_locked:
            description: C(true) if the account is locked.
            type: bool
        failed_logins:
            description: The number of failed logins (C(unsuccessful_login_count)).
            type: int
        rotation_due:
            description:
            - C(true) if the password is older than I(max_age_days), or was never changed.
            - C(null) if I(max_age_days) is not specified.
            type: bool
    sample:
        name: 'svc_app'
        password_set: true
        last_update: 1731400000
        last_update_date: '2026-11-12 10:30:15'
        password_age_days: 1
        flags: ['NOCHECK']
        account_locked: false
        failed_logins: 0
        rotation_due: false
'''
import os
import time

from ansible.module_utils.basic import AnsibleModule
__metaclass__ = type

results = None

CHPASSWD = '/usr/bin/chpasswd'
PWDADM = '/usr/bin/pwdadm'
CHSEC = '/usr/bin/chsec'
LSUSER = '/usr/sbin/lsuser'

PASSWD_FILE = '/etc/security/passwd'
LASTLOG_FILE = '/etc/security/lastlog'

# This flag forces the user to change the password at the next login
ADMCHG_FLAG = 'ADMCHG'

SECONDS_IN_A_DAY = 86400

# Characters allowed in an old crypt string of 13 characters
CRYPT_CHARACTERS = './0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'


# ---------------------------------------------------------------------------
# Checks of the parameters
# ---------------------------------------------------------------------------

def check_commands(module):
    '''
    Check that the AIX commands used by the module are installed.
    arguments:
        module (dict): The Ansible module
    note:
        Exits with fail_json in case of error
    '''
    for command in (CHPASSWD, PWDADM, CHSEC, LSUSER):
        if not os.path.isfile(command):
            results['msg'] = f'{command} is not found.'
            module.fail_json(**results)


def check_user_name(module, user_name):
    '''
    Check the user name given in the playbook.
    arguments:
        module    (dict): The Ansible module
        user_name (str):  user name
    note:
        Exits with fail_json in case of error
    '''
    if not user_name or user_name.startswith('-') or ' ' in user_name or ':' in user_name:
        results['msg'] = f"Invalid user name: '{user_name}'. It must not be empty, not contain spaces or ':', " \
                         f"and not start with -."
        module.fail_json(**results)


def check_password(module, password):
    '''
    Check that the password is an encrypted string, and not a clear text password.
    The password itself is never written in the message.
    arguments:
        module   (dict): The Ansible module
        password (str):  encrypted password
    note:
        Exits with fail_json in case of error
    '''
    # chpasswd reads "user:password", so the password cannot contain ':' or spaces
    has_bad_character = ':' in password or ' ' in password or '\t' in password or '\n' in password

    # An encrypted password looks like {ssha512}06$... or $6$...
    is_new_format = (password.startswith('{') and '}' in password) or password.startswith('$')

    # or like an old crypt string: 13 characters, only letters, digits, '.' and '/'
    is_old_format = len(password) == 13
    for character in password:
        if character not in CRYPT_CHARACTERS:
            is_old_format = False

    if has_bad_character or not (is_new_format or is_old_format):
        results['msg'] = 'Invalid password: it must be an encrypted string, starting with { (for example ' \
                         '{ssha512}) or $ (for example $6$), or an old crypt string of 13 characters, ' \
                         'without spaces and without ":". Do not give a clear text password.'
        module.fail_json(**results)


def check_max_age(module, max_age_days):
    '''
    Check the maximum age given in the playbook.
    arguments:
        module       (dict): The Ansible module
        max_age_days (int):  maximum age in days, None if not given
    note:
        Exits with fail_json in case of error
    '''
    if max_age_days is not None and max_age_days < 1:
        results['msg'] = f'Invalid max_age_days: {max_age_days}. It must be 1 or more.'
        module.fail_json(**results)


# ---------------------------------------------------------------------------
# Read the state of the user
# ---------------------------------------------------------------------------

def user_exists(module, user_name):
    '''
    Check if the user exists in the local files.
    arguments:
        module    (dict): The Ansible module
        user_name (str):  user name
    return:
        True if the user exists, False otherwise
    '''
    command = [LSUSER, '-R', 'files', '-a', 'id', user_name]
    return_code = module.run_command(command)[0]
    return return_code == 0


def split_flags(flags_text):
    '''
    Convert the flags written in /etc/security/passwd to a list.
    arguments:
        flags_text (str): flags separated by commas, for example: ADMCHG,NOCHECK
    return:
        list of flags, for example: ['ADMCHG', 'NOCHECK']
    '''
    flags = []
    for flag in flags_text.split(','):
        flag = flag.strip()
        if flag:
            flags.append(flag)
    return flags


def read_passwd_file(module, user_name):
    '''
    Read the password, the last update time and the flags of the user in /etc/security/passwd.
    The file is only read, it is never written by this module.
    The part of the user in the file looks like:
        svc_app:
                password = {ssha512}06$...
                lastupdate = 1731400000
                flags = NOCHECK
    arguments:
        module    (dict): The Ansible module
        user_name (str):  user name
    note:
        Exits with fail_json in case of error
    return:
        dictionary:
            password    (str):  current encrypted password, empty if the user has no password
            last_update (int):  time of the last password change, 0 if never changed
            flags       (list): password flags
    '''
    passwd_info = {'password': '', 'last_update': 0, 'flags': []}

    try:
        with open(PASSWD_FILE, 'r') as passwd_file:
            lines = passwd_file.readlines()
    except OSError as error:
        results['msg'] = f'Cannot read {PASSWD_FILE}: {error}'
        module.fail_json(**results)

    is_user_part = False
    for line in lines:
        # Skip the blank lines and the comments (they start with *)
        if not line.strip() or line.strip().startswith('*'):
            continue

        # A line that does not start with a space is a user name, for example "svc_app:"
        if not line[0].isspace():
            is_user_part = line.strip() == f'{user_name}:'
            continue

        # Skip the lines of the other users
        if not is_user_part or '=' not in line:
            continue

        # A line of the user, for example "password = {ssha512}06$..."
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip()
        if key == 'password':
            passwd_info['password'] = value
        elif key == 'lastupdate' and value.isdigit():
            passwd_info['last_update'] = int(value)
        elif key == 'flags':
            passwd_info['flags'] = split_flags(value)

    return passwd_info


def read_login_info(module, user_name):
    '''
    Read the lock status and the failed login count of the user with lsuser.
    The output of lsuser looks like:
        svc_app account_locked=false unsuccessful_login_count=3
    arguments:
        module    (dict): The Ansible module
        user_name (str):  user name
    note:
        Exits with fail_json in case of error
    return:
        dictionary:
            account_locked (bool): True if the account is locked
            failed_logins  (int):  number of failed logins
    '''
    command = [LSUSER, '-R', 'files', '-a', 'account_locked', 'unsuccessful_login_count', user_name]
    return_code, stdout, stderr = module.run_command(command)
    if return_code != 0:
        results['stdout'] = stdout
        results['stderr'] = stderr
        results['msg'] = f'Failed to read the attributes of the user {user_name}: ' \
                         f'command \'{" ".join(command)}\' failed with return code {return_code}.'
        module.fail_json(**results)

    # Default values, lsuser does not print an attribute that was never set
    login_info = {'account_locked': False, 'failed_logins': 0}

    # The first word is the user name, the other words are key=value
    for word in stdout.split()[1:]:
        if '=' not in word:
            continue
        key, value = word.split('=', 1)
        if key == 'account_locked':
            login_info['account_locked'] = value.lower() in ('true', 'yes', 'always')
        elif key == 'unsuccessful_login_count' and value.isdigit():
            login_info['failed_logins'] = int(value)

    return login_info


def read_user_state(module, user_name):
    '''
    Read the full state of the user: password, last update, flags, lock status and failed logins.
    This dictionary contains the encrypted password, so it is never returned to the user.
    Use make_status() to build the values returned to the user.
    arguments:
        module    (dict): The Ansible module
        user_name (str):  user name
    note:
        Exits with fail_json in case of error
    return:
        dictionary with password, last_update, flags, account_locked, failed_logins
    '''
    user_state = read_passwd_file(module, user_name)
    user_state.update(read_login_info(module, user_name))
    return user_state


# ---------------------------------------------------------------------------
# Build the status returned to the user
# ---------------------------------------------------------------------------

def get_password_age(last_update):
    '''
    Get the number of days since the last password change.
    arguments:
        last_update (int): time of the last password change, 0 if never changed
    return:
        number of days, None if the password was never changed
    '''
    if last_update == 0:
        return None
    return int((time.time() - last_update) // SECONDS_IN_A_DAY)


def is_rotation_due(password_age, max_age_days):
    '''
    Check if the password is too old and must be rotated.
    arguments:
        password_age (int): number of days since the last change, None if never changed
        max_age_days (int): maximum age given in the playbook, None if not given
    return:
        True or False, None if max_age_days is not given
    '''
    if max_age_days is None:
        return None
    if password_age is None:
        return True
    return password_age >= max_age_days


def make_status(user_name, user_state, max_age_days):
    '''
    Build the password status returned to the user. The encrypted password is not part of it.
    arguments:
        user_name    (str):  user name
        user_state   (dict): state of the user, from read_user_state()
        max_age_days (int):  maximum age given in the playbook, None if not given
    return:
        dictionary of the password status
    '''
    last_update_date = ''
    if user_state['last_update'] != 0:
        last_update_date = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(user_state['last_update']))

    password_age = get_password_age(user_state['last_update'])

    return {
        'name': user_name,
        'password_set': user_state['password'] not in ('', '*'),
        'last_update': user_state['last_update'],
        'last_update_date': last_update_date,
        'password_age_days': password_age,
        'flags': user_state['flags'],
        'account_locked': user_state['account_locked'],
        'failed_logins': user_state['failed_logins'],
        'rotation_due': is_rotation_due(password_age, max_age_days),
    }


# ---------------------------------------------------------------------------
# Change the password, the flags and the failed login count
# ---------------------------------------------------------------------------

def run_or_fail(module, command, error_msg, input_data=None):
    '''
    Run a command that changes the system, and fail if it does not succeed.
    arguments:
        module     (dict): The Ansible module
        command    (list): command and its arguments
        error_msg  (str):  message if the command fails
        input_data (str):  data given on the standard input of the command, None if no data
    note:
        Exits with fail_json in case of error
    '''
    return_code, stdout, stderr = module.run_command(command, data=input_data)
    if return_code != 0:
        results['stdout'] = stdout
        results['stderr'] = stderr
        results['msg'] = f'{error_msg}: command \'{" ".join(command)}\' failed with return code {return_code}.'
        module.fail_json(**results)


def set_password(module, user_name, password):
    '''
    Set the encrypted password of the user with chpasswd.
    The password is given on the standard input, so it is not visible in the process list.
    No shell is used.
    arguments:
        module    (dict): The Ansible module
        user_name (str):  user name
        password  (str):  encrypted password
    note:
        Exits with fail_json in case of error
    '''
    command = [CHPASSWD, '-R', 'files', '-e']
    run_or_fail(module, command, f'Failed to set the password of the user {user_name}',
                input_data=f'{user_name}:{password}')


def set_flags(module, user_name, flags):
    '''
    Set the password flags of the user with pwdadm.
    arguments:
        module    (dict): The Ansible module
        user_name (str):  user name
        flags     (list): flags to set, an empty list clears all the flags
    note:
        Exits with fail_json in case of error
    '''
    if flags:
        command = [PWDADM, '-R', 'files', '-f', ','.join(flags), user_name]
    else:
        command = [PWDADM, '-R', 'files', '-c', user_name]
    run_or_fail(module, command, f'Failed to set the password flags of the user {user_name}')


def reset_failed_logins(module, user_name):
    '''
    Set the failed login count of the user to 0 with chsec.
    arguments:
        module    (dict): The Ansible module
        user_name (str):  user name
    note:
        Exits with fail_json in case of error
    '''
    command = [CHSEC, '-f', LASTLOG_FILE, '-s', user_name, '-a', 'unsuccessful_login_count=0']
    run_or_fail(module, command, f'Failed to reset the failed login count of the user {user_name}')


def get_new_flags(old_flags, change_passwd_on_login):
    '''
    Get the flags the user must have. Only the ADMCHG flag is added or removed, the other flags are kept.
    arguments:
        old_flags              (list): current password flags
        change_passwd_on_login (bool): True if the user must change the password at the next login
    return:
        list of flags
    '''
    new_flags = []
    for flag in old_flags:
        if flag != ADMCHG_FLAG:
            new_flags.append(flag)

    if change_passwd_on_login:
        new_flags.append(ADMCHG_FLAG)
    return new_flags


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------

def get_status(module, user_name):
    '''
    get operation

    - return the password status of the user, without the password
    '''
    user_state = read_user_state(module, user_name)
    results['password_status'] = make_status(user_name, user_state, module.params['max_age_days'])
    results['msg'] = f'Password status of the user {user_name} read'


def rotate_password(module, user_name):
    '''
    rotate operation

    - set the new password only if it is different from the current one
    - make sure the ADMCHG flag follows change_passwd_on_login, the other flags are kept
    - reset the failed login count if reset_failed_logins is true and the count is not 0
    - read the state again to check that the changes are applied
    '''
    new_password = module.params['password']
    max_age_days = module.params['max_age_days']
    check_password(module, new_password)

    old_state = read_user_state(module, user_name)
    new_flags = get_new_flags(old_state['flags'], module.params['change_passwd_on_login'])
    messages = []

    # Step 1: find what must change. No command is run in this step.
    password_must_change = old_state['password'] != new_password
    if password_must_change:
        messages.append(f'Password of {user_name} changed')

    flags_are_different = sorted(new_flags) != sorted(old_state['flags'])
    if flags_are_different:
        messages.append(f"Password flags of {user_name} changed from '{','.join(old_state['flags'])}' "
                        f"to '{','.join(new_flags)}'")

    # chpasswd sets the ADMCHG flag itself, so the flags are set again after a password change
    flags_must_change = flags_are_different or password_must_change

    count_must_reset = module.params['reset_failed_logins'] and old_state['failed_logins'] > 0
    if count_must_reset:
        messages.append(f"Failed login count of {user_name} reset from {old_state['failed_logins']} to 0")

    # Step 2: nothing to change, changed stays False and no command is run
    if not messages:
        results['password_status'] = make_status(user_name, old_state, max_age_days)
        results['msg'] = f'The password of {user_name} is already up to date, nothing to change'
        return

    results['changed'] = True

    # In check mode, return what would change and the status before the change
    if module.check_mode:
        results['password_status'] = make_status(user_name, old_state, max_age_days)
        results['msg'] = '; '.join(messages)
        return

    # Step 3: make the changes, in this order: password, flags, failed login count
    if password_must_change:
        set_password(module, user_name, new_password)
    if flags_must_change:
        set_flags(module, user_name, new_flags)
    if count_must_reset:
        reset_failed_logins(module, user_name)

    # Step 4: read the state again and check that the changes are applied
    new_state = read_user_state(module, user_name)
    results['password_status'] = make_status(user_name, new_state, max_age_days)

    if new_state['password'] != new_password:
        results['msg'] = f'The password of {user_name} is not the expected one after chpasswd.'
        module.fail_json(**results)
    if sorted(new_state['flags']) != sorted(new_flags):
        results['msg'] = f"The password flags of {user_name} are '{','.join(new_state['flags'])}' " \
                         f"after the change, '{','.join(new_flags)}' was expected."
        module.fail_json(**results)
    if count_must_reset and new_state['failed_logins'] != 0:
        results['msg'] = f'The failed login count of {user_name} is not 0 after the reset.'
        module.fail_json(**results)

    results['msg'] = '; '.join(messages)


def main():
    global results

    module = AnsibleModule(
        argument_spec=dict(
            action=dict(type='str', required=True, choices=['get', 'rotate']),
            name=dict(type='str', required=True, aliases=['user']),
            password=dict(type='str', no_log=True),
            change_passwd_on_login=dict(type='bool', default=False, no_log=False),
            reset_failed_logins=dict(type='bool', default=False),
            max_age_days=dict(type='int'),
        ),
        required_if=[
            ['action', 'rotate', ['password']],
        ],
        supports_check_mode=True,
    )

    results = dict(
        changed=False,
        msg='',
        stdout='',
        stderr='',
        password_status={},
    )

    action = module.params['action']
    user_name = module.params['name']

    check_commands(module)
    check_user_name(module, user_name)
    check_max_age(module, module.params['max_age_days'])

    if not user_exists(module, user_name):
        results['msg'] = f'The user {user_name} does not exist in the local files.'
        module.fail_json(**results)

    if action == 'get':
        get_status(module, user_name)
    else:
        rotate_password(module, user_name)

    if module.check_mode and results['changed']:
        results['msg'] += ' (check mode: no change was made)'
    module.exit_json(**results)


if __name__ == '__main__':
    main()
