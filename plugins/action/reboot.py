#!/usr/bin/env python
# -*- coding: utf-8 -*-

# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

ANSIBLE_METADATA = {'metadata_version': '1.1',
                    'status': ['preview'],
                    'supported_by': 'community'}


import time

from datetime import datetime, timedelta

from ansible.errors import AnsibleConnectionFailure
from ansible.plugins.action import ActionBase


class TimedOutException(Exception):
    pass


class ShutdownTimedOutException(TimedOutException):
    """The system never went down: its boot time did not change within reboot_timeout."""
    pass


class ActionModule(ActionBase):
    TRANSFERS_FILES = False
    _VALID_ARGS = frozenset(('post_reboot_delay', 'pre_reboot_delay', 'test_command', 'reboot_timeout'))

    boot_time_command = 'who -b'
    # The shutdown is started in the background so that the SSH command returns at once.
    # Run in the foreground, 'shutdown -r' keeps the SSH channel open while /etc/rc.shutdown
    # and the subsystem stops run; if one of them hangs, sshd stays alive and the call never
    # returns, so reboot_timeout is never applied. -F skips the default 60 second warning period.
    reboot_command = "nohup sh -c 'sleep 2; /usr/sbin/shutdown -Fr' >/dev/null 2>&1 &"
    DEFAULT_PRE_REBOOT_DELAY = 0
    DEFAULT_POST_REBOOT_DELAY = 0

    def __init__(self, *args, **kwargs):
        super(ActionModule, self).__init__(*args, **kwargs)

    @property
    def pre_reboot_delay(self):
        return self._check_delay('pre_reboot_delay', self.DEFAULT_PRE_REBOOT_DELAY)

    @property
    def post_reboot_delay(self):
        return self._check_delay('post_reboot_delay', self.DEFAULT_POST_REBOOT_DELAY)

    def _check_delay(self, key, default):
        """Ensure that the value is positive or zero"""
        value = int(self._task.args.get(key, self._task.args.get(key + '_sec', default)))
        if value < 0:
            value = 0
        return value

    def get_boot_time(self):
        """Return the output of 'who -b', used to detect that the system has really rebooted."""
        result = self._low_level_execute_command(self.boot_time_command, sudoable=True)
        boot_time = result.get('stdout', '').strip()
        if result.get('rc') != 0 or not boot_time:
            raise RuntimeError(f"'{self.boot_time_command}' failed: rc={result.get('rc')}, "
                               f"stderr={result.get('stderr', '').strip()}")
        return boot_time

    def perform_reboot(self, pre_reboot_delay):
        reboot_result = {}

        if pre_reboot_delay != 0:
            self._display.vvv("Waiting for pre reboot delay")
            time.sleep(pre_reboot_delay)

        try:
            self._display.vvv("System reboot process has started....")
            reboot_result = self._low_level_execute_command(self.reboot_command, sudoable=True)
        except AnsibleConnectionFailure:
            # Whether the reboot really happened is decided by the boot time check that follows
            self._display.vvv('AnsibleConnectionFailure has been caught and handled')
            reboot_result['rc'] = 0

        return reboot_result

    def validate_reboot(self, test_command, old_boot_time, reboot_timeout=None, action_kwargs=None):
        self._display.vvv('Validating reboot....')
        result = {}

        try:
            if reboot_timeout is None:
                reboot_timeout = 300

            self.do_until_success_or_timeout(
                reboot_timeout=reboot_timeout,
                test_command=test_command,
                old_boot_time=old_boot_time,
                action_kwargs=action_kwargs)

            result['rebooted'] = True
            result['changed'] = True
            result['msg'] = "System has been rebooted SUCCESSFULLY"

        except ShutdownTimedOutException:
            result['failed'] = True
            result['rebooted'] = False
            result['msg'] = (f"System did not go down within reboot_timeout ({reboot_timeout} sec): "
                             f"boot time is unchanged ({old_boot_time}). The shutdown may be hung "
                             "or may have been stopped by /etc/rc.shutdown; check errpt and /etc/rc.shutdown.")
            return result

        except TimedOutException:
            result['failed'] = True
            result['rebooted'] = True
            result['msg'] = "Reboot Validation failed due to timeout"
            return result

        return result

    def do_until_success_or_timeout(self, reboot_timeout, test_command, old_boot_time, action_kwargs=None):
        max_end_time = datetime.utcnow() + timedelta(seconds=reboot_timeout)
        if action_kwargs is None:
            action_kwargs = {}
        if test_command is None:
            test_command = 'whoami'

        # First wait for the boot time to change, then for test_command to succeed
        boot_time_changed = False
        host_went_down = False

        while datetime.utcnow() < max_end_time:
            try:
                if not boot_time_changed:
                    result = self._low_level_execute_command(self.boot_time_command, sudoable=True)
                    new_boot_time = result.get('stdout', '').strip()
                    if result['rc'] == 0 and new_boot_time and new_boot_time != old_boot_time:
                        self._display.vvv(f"Boot time changed from '{old_boot_time}' to '{new_boot_time}'")
                        boot_time_changed = True
                        continue
                else:
                    result = self._low_level_execute_command(test_command, sudoable=True)
                    if result['rc'] == 0:
                        return
            except Exception as e:
                if isinstance(e, AnsibleConnectionFailure):
                    host_went_down = True
                    try:
                        self._connection.reset()
                    except AttributeError:
                        pass
                    # Added sleep so that the connection gets time to reset
                    time.sleep(10)
                else:
                    raise
            else:
                # Added sleep so that the connection gets time to reset
                time.sleep(5)

        if not boot_time_changed and not host_went_down:
            raise ShutdownTimedOutException("System did not go down while validating the reboot.")
        raise TimedOutException("Connection reset failed while validating the reboot.")

    def run(self, tmp=None, task_vars=None):
        self._supports_async = True

        test_command = self._task.args.get('test_command', None)
        reboot_timeout = self._task.args.get('reboot_timeout', None)

        start = datetime.utcnow()

        if self._connection.transport == 'local':
            msg = 'Cannot reboot the control node. Running with local connection.'
            return {'changed': False, 'elapsed': 0, 'rebooted': False, 'failed': True, 'msg': msg}

        if task_vars is None:
            task_vars = {}

        result = super(ActionModule, self).run(tmp, task_vars)

        if result.get('skipped', False) or result.get('failed', False):
            return result

        try:
            old_boot_time = self.get_boot_time()
        except Exception as e:
            result['failed'] = True
            result['rebooted'] = False
            result['msg'] = f"Unable to read the current boot time, reboot not attempted. Error was {e}"
            elapsed = datetime.utcnow() - start
            result['elapsed'] = str(elapsed.seconds) + ' sec'
            return result

        reboot_result = self.perform_reboot(self.pre_reboot_delay)

        if reboot_result['rc'] != 0:
            self._display.vvv("Reboot command has failed. System still running")
            result['failed'] = True
            result['rebooted'] = False
            reboot_res_stdout = reboot_result.get('stdout', '')
            reboot_res_stderr = reboot_result.get('stderr', '')
            result['msg'] = f"Reboot command failed. Error was {reboot_res_stdout}, {reboot_res_stderr}"
            elapsed = datetime.utcnow() - start
            result['elapsed'] = str(elapsed.seconds) + ' sec'
            return result

        if self.post_reboot_delay != 0:
            reboot_delay = self.post_reboot_delay
            self._display.vvv(f"waiting for post reboot delay of {reboot_delay} seconds")
            time.sleep(self.post_reboot_delay)

        result = self.validate_reboot(test_command, old_boot_time, reboot_timeout, action_kwargs=None)

        elapsed = datetime.utcnow() - start
        result['elapsed'] = str(elapsed.seconds) + ' sec'

        return result
