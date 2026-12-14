#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = r'''
---
module: failed_logins
short_description: Report repeated failed login attempts of AIX users
description:
  - Reports the failed login information AIX keeps for each user in C(/etc/security/lastlog).
  - AIX refuses logins of a user when the failed login count reaches C(loginretries). This does not set
    C(account_locked), which is only the administrative lock. Use C(retries_exceeded) in the result to find
    users that are locked out by failed logins.
  - Uses a single C(lsuser) call to read C(unsuccessful_login_count), C(time_last_unsuccessful_login),
    C(tty_last_unsuccessful_login), C(host_last_unsuccessful_login), C(loginretries) and C(account_locked).
  - This module is read-only. It never changes the system. Use the M(ibm.power_aix.user)
    module to lock or unlock accounts and the M(ibm.power_aix.chsec) module to reset the failed login counter.
  - Only the most recent failed attempt per user is available. AIX does not keep a history of earlier
    attempts in C(lastlog).
version_added: 2.4.0
author:
  - AIX Development Team (@nitimis)
requirements:
  - AIX >= 7.2
  - Python >= 3.6
  - Privileged user with authorization to run C(lsuser)
options:
  users:
    description:
      - List of user names to inspect.
      - If not specified, all users are inspected.
    type: list
    elements: str
    required: false
  threshold:
    description:
      - Report only the users whose number of consecutive failed logins is greater than or equal to this value.
      - The default of C(1) reports every user with at least one failed login.
      - Use C(0) to report every inspected user.
    type: int
    default: 1
  load_module:
    description:
      - Registry (C(lsuser -R)) the users are read from.
      - C(files) reads the local users only. It is the default because C(lsuser ALL) without C(-R) queries every
        configured registry and can hang when one of them does not respond.
      - C(LDAP) reads the LDAP users. This has not been tested with this module.
    type: str
    choices: [files, LDAP]
    default: files
notes:
  - The failed login count of a user is reset by AIX after a successful login.
  - A user whose C(loginretries) is C(0) (or not set) is never locked automatically by AIX.
  - C(check_mode) is supported. The module returns the same result in check mode.
seealso:
  - module: ibm.power_aix.user
  - module: ibm.power_aix.password_rules_policies
  - name: The lsuser command from the IBM Documentation
    description: Displays user account attributes.
    link: https://www.ibm.com/docs/en/aix/7.3?topic=l-lsuser-command
'''

EXAMPLES = r'''
- name: Report all users with at least one failed login
  ibm.power_aix.failed_logins:
  register: result

- name: Report users with 3 or more failed logins
  ibm.power_aix.failed_logins:
    threshold: 3
  register: result

- name: Inspect specific users only
  ibm.power_aix.failed_logins:
    users:
      - alice
      - bob
    threshold: 0
  register: result

- name: Fail the play if any user reached the limit set in loginretries
  ibm.power_aix.failed_logins:
    threshold: 1
  register: result
  failed_when: result.failed_logins | selectattr('retries_exceeded') | list | length > 0

- name: Reset the failed login counter of the users that reached loginretries
  ibm.power_aix.chsec:
    file: /etc/security/lastlog
    stanza: "{{ item.user }}"
    attrs:
      unsuccessful_login_count: "0"
  loop: "{{ result.failed_logins | selectattr('retries_exceeded') | list }}"
  loop_control:
    label: "{{ item.user }}"
'''

RETURN = r'''
failed_logins:
  description:
    - Users that match I(threshold), sorted by number of failed logins (highest first), then by name.
  returned: always
  type: list
  elements: dict
  contains:
    user:
      description: User name.
      type: str
      sample: alice
    count:
      description: Number of consecutive failed logins since the last successful login.
      type: int
      sample: 4
    loginretries:
      description: Number of failed logins allowed before AIX locks the account. C(0) means unlimited.
      type: int
      sample: 5
    locked:
      description:
        - Whether C(account_locked) is set for the user (administrative lock).
        - It is not set when AIX refuses logins because I(count) reached I(loginretries). See I(retries_exceeded).
      type: bool
      sample: false
    retries_exceeded:
      description: Whether C(loginretries) is greater than 0 and I(count) has reached it.
      type: bool
      sample: false
    last_attempt:
      description: Time of the last failed login as an ISO 8601 UTC timestamp. Empty if none.
      type: str
      sample: '2026-11-12T06:20:11+00:00'
    last_attempt_epoch:
      description: Time of the last failed login in seconds since the epoch. C(0) if none.
      type: int
      sample: 1794464411
    tty:
      description: Terminal of the last failed login. Empty if none.
      type: str
      sample: /dev/pts/3
    remote_host:
      description: Remote host of the last failed login. Empty if none.
      type: str
      sample: 10.1.2.3
exceeding_threshold:
  description: Names of the users in I(failed_logins).
  returned: always
  type: list
  elements: str
  sample: ['alice']
total_users_checked:
  description: Number of users inspected.
  returned: always
  type: int
  sample: 25
changed:
  description: Always C(false). The module does not modify the system.
  returned: always
  type: bool
msg:
  description: Summary message.
  returned: always
  type: str
  sample: '1 of 25 users have 3 or more failed logins.'
'''

import re
from datetime import datetime, timezone

from ansible.module_utils.basic import AnsibleModule

ATTRIBUTES = [
    'unsuccessful_login_count',
    'time_last_unsuccessful_login',
    'tty_last_unsuccessful_login',
    'host_last_unsuccessful_login',
    'loginretries',
    'account_locked',
]

# 'lsuser -C' writes each colon inside a value as '#!:' (so the IPv6 host '::1' is '#!:#!:1').
# A separator colon is therefore any colon that is not preceded by '#!'.
COLON_ESCAPE = '#!:'
FIELD_SEPARATOR = re.compile(r'(?<!#!):')
TRUE_VALUES = ('true', 'yes', 'always')


def to_int(value):
    """Return value as int, or 0 if it is empty or not numeric."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def to_iso(epoch):
    """Return an ISO 8601 UTC timestamp for epoch seconds, or '' if epoch is 0."""
    if not epoch:
        return ''
    return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat()


def parse_lsuser(stdout):
    """Parse 'lsuser -C' output into a list of dicts {attribute: value}, one per user.

    A header line such as '#name:loginretries:account_locked' applies to the user lines that follow it.
    'lsuser -C' prints one header and keeps empty values as empty fields. 'lsuser -c' omits empty attributes
    and prints a different header per user, so every header line replaces the previous one.
    """
    header = None
    users = []
    for line in stdout.splitlines():
        if not line.strip():
            continue
        if line.startswith('#'):
            header = line.lstrip('#').split(':')
        elif header:
            values = [v.replace(COLON_ESCAPE, ':') for v in FIELD_SEPARATOR.split(line)]
            # pad so that a short line cannot raise IndexError
            values += [''] * (len(header) - len(values))
            users.append(dict(zip(header, values)))
    return users


def build_entry(record):
    """Build the result entry of one user from a parsed lsuser record."""
    count = to_int(record.get('unsuccessful_login_count'))
    retries = to_int(record.get('loginretries'))
    epoch = to_int(record.get('time_last_unsuccessful_login'))
    return {
        'user': record['name'],
        'count': count,
        'loginretries': retries,
        'locked': record.get('account_locked', '').strip().lower() in TRUE_VALUES,
        'retries_exceeded': retries > 0 and count >= retries,
        'last_attempt': to_iso(epoch),
        'last_attempt_epoch': epoch,
        'tty': record.get('tty_last_unsuccessful_login', ''),
        'remote_host': record.get('host_last_unsuccessful_login', ''),
    }


def get_records(module, users):
    """Run lsuser and return the parsed records. Fails the module on error."""
    lsuser = module.get_bin_path('lsuser', required=True)
    cmd = [lsuser, '-R', module.params['load_module'], '-C', '-a'] + ATTRIBUTES + [','.join(users) if users else 'ALL']
    rc, stdout, stderr = module.run_command(cmd)
    if rc != 0:
        module.fail_json(
            msg='Failed to run lsuser command: ' + ' '.join(cmd),
            rc=rc, stdout=stdout, stderr=stderr,
        )
    return parse_lsuser(stdout)


def run_failed_logins(module):
    """Collect the failed login information and return the module result."""
    users = module.params['users']
    threshold = module.params['threshold']

    records = get_records(module, users)
    entries = [build_entry(r) for r in records]
    selected = [e for e in entries if e['count'] >= threshold]
    selected.sort(key=lambda e: (-e['count'], e['user']))

    return {
        'changed': False,
        'msg': '%d of %d users have %d or more failed logins.' % (len(selected), len(entries), threshold),
        'failed_logins': selected,
        'exceeding_threshold': [e['user'] for e in selected],
        'total_users_checked': len(entries),
    }


def main():
    module = AnsibleModule(
        argument_spec=dict(
            users=dict(type='list', elements='str', required=False),
            threshold=dict(type='int', default=1),
            load_module=dict(type='str', default='files', choices=['files', 'LDAP']),
        ),
        supports_check_mode=True,
    )

    if module.params['threshold'] < 0:
        module.fail_json(msg='threshold must be 0 or greater.')

    module.exit_json(**run_failed_logins(module))


if __name__ == '__main__':
    main()
