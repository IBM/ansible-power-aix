# -*- coding: utf-8 -*-
# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
from __future__ import absolute_import, division, print_function
__metaclass__ = type

import unittest
from datetime import datetime, timedelta
from unittest import mock

from ansible.errors import AnsibleConnectionFailure
from ansible.plugins.action import ActionBase

from ansible_collections.ibm.power_aix.plugins.action import reboot

OLD_BOOT = "   .        system boot  Dec 14 10:00"
NEW_BOOT = "   .        system boot  Dec 14 10:07"


class FakeClock(object):
    """Stands in for datetime (utcnow) and time.sleep, so time only moves when the plugin sleeps."""

    def __init__(self):
        self.now = datetime(2026, 1, 1)

    def utcnow(self):
        return self.now

    def sleep(self, seconds):
        self.now += timedelta(seconds=seconds)


def ok(stdout=""):
    return {'rc': 0, 'stdout': stdout, 'stderr': ''}


class TestRebootAction(unittest.TestCase):

    def setUp(self):
        self.clock = FakeClock()
        patches = [
            mock.patch.object(reboot, 'datetime', self.clock),
            mock.patch.object(reboot.time, 'sleep', self.clock.sleep),
            mock.patch.object(ActionBase, 'run', return_value={}),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

        self.action = reboot.ActionModule.__new__(reboot.ActionModule)
        self.action._task = mock.MagicMock()
        self.action._task.args = {'reboot_timeout': 900}
        self.action._connection = mock.MagicMock()
        self.action._connection.transport = 'ssh'
        self.action._display = mock.MagicMock()
        self.commands = []

    def run_with(self, responder):
        """responder(cmd, call_index_for_that_cmd) -> result dict, or raises."""
        counts = {}

        def execute(cmd, sudoable=True):
            self.commands.append(cmd)
            counts[cmd] = counts.get(cmd, 0) + 1
            return responder(cmd, counts[cmd])

        self.action._low_level_execute_command = mock.MagicMock(side_effect=execute)
        return self.action.run(task_vars={})

    def test_shutdown_is_started_in_background(self):
        self.assertIn('nohup', reboot.ActionModule.reboot_command)
        self.assertIn('shutdown -Fr', reboot.ActionModule.reboot_command)
        self.assertTrue(reboot.ActionModule.reboot_command.rstrip().endswith('&'))

    def test_success_when_boot_time_changes(self):
        def responder(cmd, n):
            if cmd == 'who -b':
                # 1: before reboot, 2: still the old system, 3: down, 4: rebooted
                if n == 3:
                    raise AnsibleConnectionFailure('down')
                return ok(OLD_BOOT if n <= 2 else NEW_BOOT)
            return ok('root')

        result = self.run_with(responder)

        self.assertTrue(result['rebooted'])
        self.assertTrue(result['changed'])
        self.assertNotIn('failed', result)
        self.assertEqual(self.commands[1], reboot.ActionModule.reboot_command)
        self.assertEqual(self.commands[-1], 'whoami')

    def test_hung_shutdown_fails_at_reboot_timeout(self):
        # Issue 776: shutdown hangs, the system stays up with the old boot time
        def responder(cmd, n):
            if cmd == 'who -b':
                return ok(OLD_BOOT)
            return ok('root')

        result = self.run_with(responder)

        self.assertTrue(result['failed'])
        self.assertFalse(result['rebooted'])
        self.assertIn('did not go down', result['msg'])
        # Failed within reboot_timeout plus one polling interval, not hours later
        self.assertLessEqual(int(result['elapsed'].split()[0]), 900 + 10)
        # whoami alone must not be taken as proof of a reboot
        self.assertNotIn('whoami', self.commands)

    def test_system_never_comes_back(self):
        def responder(cmd, n):
            if cmd == 'who -b':
                if n == 1:
                    return ok(OLD_BOOT)
                raise AnsibleConnectionFailure('down')
            return ok('root')

        result = self.run_with(responder)

        self.assertTrue(result['failed'])
        self.assertTrue(result['rebooted'])
        self.assertEqual(result['msg'], "Reboot Validation failed due to timeout")

    def test_reboot_command_dropping_connection_is_handled(self):
        def responder(cmd, n):
            if cmd == reboot.ActionModule.reboot_command:
                raise AnsibleConnectionFailure('closed')
            if cmd == 'who -b':
                return ok(OLD_BOOT if n == 1 else NEW_BOOT)
            return ok('root')

        result = self.run_with(responder)

        self.assertTrue(result['rebooted'])
        self.assertNotIn('failed', result)

    def test_no_reboot_when_boot_time_unreadable(self):
        def responder(cmd, n):
            if cmd == 'who -b':
                return {'rc': 1, 'stdout': '', 'stderr': 'who: error'}
            return ok()

        result = self.run_with(responder)

        self.assertTrue(result['failed'])
        self.assertFalse(result['rebooted'])
        self.assertIn('reboot not attempted', result['msg'])
        self.assertNotIn(reboot.ActionModule.reboot_command, self.commands)

    def test_reboot_command_failure(self):
        def responder(cmd, n):
            if cmd == 'who -b':
                return ok(OLD_BOOT)
            return {'rc': 1, 'stdout': '', 'stderr': 'not authorized'}

        result = self.run_with(responder)

        self.assertTrue(result['failed'])
        self.assertFalse(result['rebooted'])
        self.assertIn('not authorized', result['msg'])


if __name__ == '__main__':
    unittest.main()
