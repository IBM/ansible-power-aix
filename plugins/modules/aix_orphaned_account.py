#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = r'''
---
module: aix_orphaned_account
short_description: Detect orphaned and inactive user accounts on AIX systems.
description:
  - This module analyzes the local user database on IBM AIX systems to identify potential orphaned, inactive, or misconfigured accounts.
  - It checks for accounts with missing home directories, invalid or unowned home directories, invalid/non-existent login shells, and inactivity thresholds.
  - It also scans specified file paths for orphaned files (files owned by non-existent UIDs or GIDs).
requirements:
  - Python >= 3.6
  - AIX >= 7.1
  - Privilege escalation (become=true) is required to parse system logs and query lsuser.
options:
  inactive_days:
    description:
      - The number of days of inactivity (since last login) after which an account is considered stale.
    type: int
    default: 90
  check_missing_home:
    description:
      - Whether to flag users whose home directories do not exist on the system.
    type: bool
    default: true
  check_unowned_home:
    description:
      - Whether to flag users whose home directories exist but are owned by a different UID.
    type: bool
    default: true
  check_invalid_shell:
    description:
      - Whether to check if a user's login shell is valid and exists on the system.
    type: bool
    default: true
  check_orphaned_files:
    description:
      - A list of directories to scan for orphaned files (files with unmapped owner UIDs or group GIDs).
    type: list
    elements: str
    default: []
  exclude_system_users:
    description:
      - Whether to exclude standard AIX system accounts (e.g. root, daemon, bin, etc.) and accounts with UID < 100.
    type: bool
    default: true
  exclude_users:
    description:
      - A custom list of usernames to exclude from the orphaned and inactive checks.
    type: list
    elements: str
    default: []
author:
  - AIX Development team (@nitismis)
'''

EXAMPLES = r'''
- name: Detect orphaned accounts and report on inactive users using FQCN
  ibm.power_aix.aix_orphaned_account:
    inactive_days: 120
    check_orphaned_files:
      - /home
    exclude_users:
      - special_svc_acct
  register: audit_results
'''

RETURN = r'''
orphaned_accounts:
  description: List of detected orphaned, inactive, or misconfigured user accounts.
  returned: always
  type: list
  elements: dict
  contains:
    username:
      description: The user account name.
      type: str
    uid:
      description: The numerical User ID.
      type: int
    home:
      description: The configured home directory path.
      type: str
    shell:
      description: The configured login shell.
      type: str
    time_last_login:
      description: Epoch timestamp of the last login, or null.
      type: int
    last_login_date:
      description: Human-readable last login date, or "Never".
      type: str
    account_locked:
      description: Whether the account is currently locked on AIX.
      type: bool
    reasons:
      description: List of security reasons why this account is flagged.
      type: list
      elements: str
    days_inactive:
      description: Number of days since the last login, or null.
      type: int
orphaned_files:
  description: List of files owned by UIDs or GIDs not defined in the local user/group database.
  returned: when check_orphaned_files is specified
  type: list
  elements: dict
  contains:
    path:
      description: Absolute path of the orphaned file.
      type: str
    uid:
      description: The numerical UID of the file owner, or null.
      type: int
    gid:
      description: The numerical GID of the file group, or null.
      type: int
    type:
      description: File type (file, directory, symlink, etc.).
      type: str
    reason:
      description: Why the file is flagged (unmapped_uid, unmapped_gid, or both).
      type: str
summary:
  description: High-level counts of checked and flagged resources.
  returned: always
  type: dict
'''

import os
import pwd
import grp
import time
import subprocess
from datetime import datetime
from ansible.module_utils.basic import AnsibleModule


def get_aix_system_users():
    """Returns a set of standard AIX system accounts to exclude."""
    return {
        'root', 'daemon', 'bin', 'sys', 'adm', 'uucp', 'guest', 'nobody',
        'lpd', 'invscout', 'snapp', 'ipsec', 'nuucp', 'esaadmin', 'sshd',
        'installp', 'loop', 'mobile', 'pconsole', 'perfstat', 'security',
        'cron', 'audit', 'asyncd', 'printq', 'sysadm', 'hscpe'
    }


def parse_lsuser_text(stdout):
    """Parses 'lsuser -C' output into {username: {time_last_login, account_locked}}.

    AIX may print a new '#name:...' header whenever the set of attributes
    returned for a user differs (e.g. a user who never logged in has no
    time_last_login), so the header is re-read every time it appears.
    """
    lsuser_data = {}
    header = None

    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith('#'):
            header = line.lstrip('#').split(':')
            continue
        if header is None:
            continue

        parts = line.split(':')
        record = dict(zip(header, parts))
        username = record.get('name', parts[0])

        user_info = {'time_last_login': None, 'account_locked': False}
        if record.get('time_last_login'):
            try:
                user_info['time_last_login'] = int(record['time_last_login'])
            except ValueError:
                pass
        if record.get('account_locked'):
            user_info['account_locked'] = record['account_locked'].lower() in ('true', 'yes', '1')

        lsuser_data[username] = user_info

    return lsuser_data


def parse_lsuser_output():
    """Runs lsuser -C -a time_last_login account_locked ALL and parses it."""
    lsuser_path = '/usr/sbin/lsuser'
    if not os.path.exists(lsuser_path):
        return {}

    try:
        proc = subprocess.Popen(
            [lsuser_path, '-C', '-a', 'time_last_login account_locked', 'ALL'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True
        )
        stdout, dummy = proc.communicate()
    except Exception:
        return {}

    if proc.returncode != 0:
        return {}

    return parse_lsuser_text(stdout)


def scan_for_orphaned_files(paths, passwd_uids, group_gids):
    """Scans specific directories for files with unmapped UIDs/GIDs."""
    orphaned_files = []

    for base_path in paths:
        if not os.path.exists(base_path) or not os.path.isdir(base_path):
            continue

        try:
            for root, dirs, files in os.walk(base_path, followlinks=False):
                # We check both directories and files
                for item in dirs + files:
                    full_path = os.path.join(root, item)
                    try:
                        st = os.lstat(full_path)
                        uid = st.st_uid
                        gid = st.st_gid

                        uid_orphaned = uid not in passwd_uids
                        gid_orphaned = gid not in group_gids

                        if uid_orphaned or gid_orphaned:
                            reason = []
                            if uid_orphaned:
                                reason.append('unmapped_uid')
                            if gid_orphaned:
                                reason.append('unmapped_gid')

                            item_type = 'file'
                            if os.path.islink(full_path):
                                item_type = 'symlink'
                            elif os.path.isdir(full_path):
                                item_type = 'directory'

                            orphaned_files.append({
                                'path': full_path,
                                'uid': uid,
                                'gid': gid,
                                'type': item_type,
                                'reason': ' and '.join(reason)
                            })
                    except Exception:
                        # Skip files we cannot stat (permission or broken symlinks)
                        continue
        except Exception:
            continue

    return orphaned_files


def run_module():
    module_args = dict(
        inactive_days=dict(type='int', default=90),
        check_missing_home=dict(type='bool', default=True),
        check_unowned_home=dict(type='bool', default=True),
        check_invalid_shell=dict(type='bool', default=True),
        check_orphaned_files=dict(type='list', elements='str', default=[]),
        exclude_system_users=dict(type='bool', default=True),
        exclude_users=dict(type='list', elements='str', default=[])
    )

    module = AnsibleModule(
        argument_spec=module_args,
        supports_check_mode=True
    )

    inactive_days = module.params['inactive_days']
    check_missing_home = module.params['check_missing_home']
    check_unowned_home = module.params['check_unowned_home']
    check_invalid_shell = module.params['check_invalid_shell']
    check_orphaned_files = module.params['check_orphaned_files']
    exclude_system_users = module.params['exclude_system_users']
    exclude_users = set(module.params['exclude_users'])

    current_time = int(time.time())
    system_users = get_aix_system_users()
    lsuser_data = parse_lsuser_output()

    # Get local accounts database
    local_accounts = []
    passwd_uids = set()
    try:
        for pwd_entry in pwd.getpwall():
            passwd_uids.add(pwd_entry.pw_uid)
            local_accounts.append(pwd_entry)
    except Exception as e:
        module.fail_json(msg="Failed to read passwd database: %s" % str(e))

    # Get local groups database
    group_gids = set()
    try:
        for grp_entry in grp.getgrall():
            group_gids.add(grp_entry.gr_gid)
    except Exception as e:
        module.fail_json(msg="Failed to read group database: %s" % str(e))

    orphaned_accounts = []
    total_users_checked = 0

    valid_shells = {
        '/bin/sh', '/bin/ksh', '/bin/csh', '/bin/bash', '/bin/tcsh',
        '/usr/bin/sh', '/usr/bin/ksh', '/usr/bin/csh', '/usr/bin/bash',
        '/usr/bin/tcsh', '/usr/sbin/cli'
    }

    for user in local_accounts:
        username = user.pw_name
        uid = user.pw_uid
        home = user.pw_dir
        shell = user.pw_shell

        # Apply exclusions
        if exclude_system_users:
            if uid < 100 or username in system_users:
                continue

        if username in exclude_users:
            continue

        total_users_checked += 1
        reasons = []
        days_inactive = None
        last_login_date = "Never"
        time_last_login = None
        account_locked = False

        # Retrieve AIX lsuser login attributes
        if username in lsuser_data:
            time_last_login = lsuser_data[username]['time_last_login']
            account_locked = lsuser_data[username]['account_locked']

        # 1. Inactivity checks
        if time_last_login:
            last_login_dt = datetime.fromtimestamp(time_last_login)
            last_login_date = last_login_dt.strftime('%Y-%m-%d %H:%M:%S')

            seconds_inactive = current_time - time_last_login
            days_inactive = int(seconds_inactive / 86400)

            if days_inactive > inactive_days:
                reasons.append("inactive_account")
        else:
            # Never logged in
            reasons.append("never_logged_in")

        # 2. Home directory existence check
        if check_missing_home:
            if not os.path.exists(home):
                reasons.append("missing_home_dir")
            elif check_unowned_home:
                # Home exists, check owner
                try:
                    st = os.stat(home)
                    owner_uid = st.st_uid
                    if owner_uid != uid:
                        reasons.append("unowned_home_dir")
                        if owner_uid not in passwd_uids:
                            reasons.append("non_existent_owner")
                except Exception:
                    pass

        # 3. Shell checks
        if check_invalid_shell:
            # If shell doesn't exist on disk
            if shell and not os.path.exists(shell):
                reasons.append("invalid_shell")
            # Or if it is a standard non-login helper like /bin/false or /sbin/nologin
            elif shell in ('/bin/false', '/usr/bin/false', '/usr/sbin/nologin', '/sbin/nologin', '/dev/null'):
                pass  # It's intended to be locked, so we don't flag as active orphan, but it's not a normal login shell.
            # If they have a login-capable shell name but are inactive
            elif shell not in valid_shells:
                reasons.append("invalid_shell")

        # If any anomalies detected, record them
        if reasons:
            orphaned_accounts.append({
                'username': username,
                'uid': uid,
                'home': home,
                'shell': shell,
                'time_last_login': time_last_login,
                'last_login_date': last_login_date,
                'account_locked': account_locked,
                'reasons': reasons,
                'days_inactive': days_inactive
            })

    # Orphaned files scanning
    orphaned_files = []
    if check_orphaned_files:
        orphaned_files = scan_for_orphaned_files(check_orphaned_files, passwd_uids, group_gids)

    summary = {
        'total_users_checked': total_users_checked,
        'flagged_users': len(orphaned_accounts),
        'flagged_orphaned_files': len(orphaned_files)
    }

    # Since this module only queries status, it never changes the state itself
    module.exit_json(
        changed=False,
        orphaned_accounts=orphaned_accounts,
        orphaned_files=orphaned_files,
        summary=summary
    )


if __name__ == '__main__':
    run_module()
