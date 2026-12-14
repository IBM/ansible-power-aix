# -*- coding: utf-8 -*-
# Copyright: (c) 2026- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import os
import shutil
import tempfile
import threading
import time
import unittest
from unittest import mock

from ansible_collections.ibm.power_aix.plugins.modules import nim_flrtvc

HEADER = ("Fileset|Current Version|Type|EFix Installed|Abstract|Unsafe Versions|APARs"
          "|Bulletin URL|Download URL|CVSS Base Score|Reboot Required|Last Update|Fixed In")
COMPACT_REPORT = (
    "some banner line\n"
    + HEADER + "\n"
    + "bos.net.tcp.client|7.3.1.0|sec||NOT FIXED - test|7.3.1.0|IJ00001"
    + "|https://aix.software.ibm.com/aix/efixes/security/x_advisory.asc"
    + "|https://aix.software.ibm.com/aix/efixes/security/x_fix.tar|5.0|NO|01/01/2026|7300-03\n"
)
VERBOSE_REPORT = "Fileset: bos.net.tcp.client\nVulnerable Filesets: 1\nTotal Vulnerabilities: 1\n"
LSLPP_OUTPUT = "#Package Name:Fileset:Level\nbos.rte:bos.rte:7.3.1.0:::C:F:Base OS:::::::\n"
EMGR_OUTPUT = "There is no efix data on this system.\n"
MACHINE = 'client1'


def base_params(**overrides):
    params = {
        'apar_type': 'all',
        'apar_csv': None,
        'filesets': None,
        'save_report': False,
        'dst_path': None,
        'verbose': False,
    }
    params.update(overrides)
    return params


class NimFlrtvcTestCase(unittest.TestCase):
    """Common setup: a mocked AnsibleModule and a temporary workdir."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.module = mock.Mock()
        self.module.run_command.return_value = (0, COMPACT_REPORT, '')
        self.output = {'messages': []}
        # start_threaded() and the file helpers use the module globals
        patcher_module = mock.patch.object(nim_flrtvc, 'module', self.module)
        patcher_workdir = mock.patch.object(nim_flrtvc, 'workdir', self.tmpdir)
        patcher_module.start()
        patcher_workdir.start()
        self.addCleanup(patcher_module.stop)
        self.addCleanup(patcher_workdir.stop)
        self.addCleanup(shutil.rmtree, self.tmpdir, ignore_errors=True)

    def run_flrtvc(self, params, force=False):
        return nim_flrtvc.run_flrtvc(self.module, self.output, MACHINE,
                                     '/usr/bin/flrtvc.ksh', params, force)


class TestInventorySerialization(NimFlrtvcTestCase):
    """
    lslpp and emgr must not run concurrently against the same NIM client:
    concurrent c_rsh calls over nimsh fail with rc=-5 (issue #792).
    """

    def test_lslpp_and_emgr_never_overlap(self):
        lock = threading.Lock()
        state = {'active': 0, 'max_active': 0, 'order': []}

        def fake_nim_exec(module, node, command):
            with lock:
                state['active'] += 1
                state['max_active'] = max(state['max_active'], state['active'])
                state['order'].append(('start', command[0]))
            # give a concurrently started thread a chance to overlap
            time.sleep(0.2)
            with lock:
                state['active'] -= 1
                state['order'].append(('end', command[0]))
            if command[0] == '/bin/lslpp':
                return (0, LSLPP_OUTPUT, '')
            return (0, EMGR_OUTPUT, '')

        with mock.patch.object(nim_flrtvc, 'nim_exec', side_effect=fake_nim_exec):
            self.assertTrue(self.run_flrtvc(base_params()))

        self.assertEqual(state['max_active'], 1)
        self.assertEqual(state['order'], [
            ('start', '/bin/lslpp'), ('end', '/bin/lslpp'),
            ('start', '/usr/sbin/emgr'), ('end', '/usr/sbin/emgr'),
        ])
        self.assertTrue(os.path.exists(os.path.join(self.tmpdir, f'lslpp_{MACHINE}.txt')))
        self.assertTrue(os.path.exists(os.path.join(self.tmpdir, f'emgr_{MACHINE}.txt')))

    def test_emgr_failure_reports_missing_file(self):
        def fake_nim_exec(module, node, command):
            if command[0] == '/bin/lslpp':
                return (0, LSLPP_OUTPUT, '')
            return (-5, '', '')

        with mock.patch.object(nim_flrtvc, 'nim_exec', side_effect=fake_nim_exec):
            self.assertFalse(self.run_flrtvc(base_params()))

        self.assertIn('Failed to list interim fix information', self.output['messages'])
        self.assertTrue(any('Failed to list fixes (emgr)' in m for m in self.output['messages']))
        self.module.run_command.assert_not_called()

    def test_lslpp_failure_reports_missing_file(self):
        def fake_nim_exec(module, node, command):
            if command[0] == '/bin/lslpp':
                return (1, '', 'lslpp error')
            return (0, EMGR_OUTPUT, '')

        with mock.patch.object(nim_flrtvc, 'nim_exec', side_effect=fake_nim_exec):
            self.assertFalse(self.run_flrtvc(base_params()))

        self.assertIn('Failed to list fileset', self.output['messages'])
        self.assertTrue(any('Failed to list filsets (lslpp)' in m for m in self.output['messages']))


class TestSaveReport(NimFlrtvcTestCase):
    """save_report together with verbose must not raise TypeError (issue #792)."""

    def setUp(self):
        super(TestSaveReport, self).setUp()
        self.dst_path = os.path.join(self.tmpdir, 'reports')
        os.makedirs(self.dst_path)
        self.report_file = os.path.join(self.dst_path, f'flrtvc_{MACHINE}.txt')
        patcher = mock.patch.object(nim_flrtvc, 'nim_exec', side_effect=self._fake_nim_exec)
        patcher.start()
        self.addCleanup(patcher.stop)

    @staticmethod
    def _fake_nim_exec(module, node, command):
        if command[0] == '/bin/lslpp':
            return (0, LSLPP_OUTPUT, '')
        return (0, EMGR_OUTPUT, '')

    def _read_report(self):
        with open(self.report_file, encoding='utf-8') as f:
            return f.read()

    def test_save_report_verbose(self):
        self.module.run_command.side_effect = [
            (2, COMPACT_REPORT, ''),
            (2, VERBOSE_REPORT, ''),
        ]
        params = base_params(save_report=True, verbose=True, dst_path=self.dst_path)

        self.assertTrue(self.run_flrtvc(params))

        self.assertEqual(self.module.run_command.call_count, 2)
        compact_cmd = self.module.run_command.call_args_list[0][0][0]
        verbose_cmd = self.module.run_command.call_args_list[1][0][0]
        self.assertIsInstance(verbose_cmd, str)
        self.assertEqual(verbose_cmd, compact_cmd + ' -v')
        self.assertTrue(verbose_cmd.endswith(' -v'))
        self.assertEqual(self._read_report(), VERBOSE_REPORT)
        self.assertEqual(self.output['report'][0], HEADER)

    def test_save_report_verbose_with_options(self):
        self.module.run_command.side_effect = [
            (0, COMPACT_REPORT, ''),
            (0, VERBOSE_REPORT, ''),
        ]
        params = base_params(save_report=True, verbose=True, dst_path=self.dst_path,
                             apar_type='sec', filesets='bos.net')

        self.assertTrue(self.run_flrtvc(params))

        verbose_cmd = self.module.run_command.call_args_list[1][0][0]
        self.assertIn(' -t sec', verbose_cmd)
        self.assertIn(' -g bos.net', verbose_cmd)
        self.assertTrue(verbose_cmd.endswith(' -v'))

    def test_save_report_verbose_failure_logs_message(self):
        self.module.run_command.side_effect = [
            (0, COMPACT_REPORT, ''),
            (1, '', 'flrtvc error'),
        ]
        params = base_params(save_report=True, verbose=True, dst_path=self.dst_path)

        self.assertTrue(self.run_flrtvc(params))

        self.assertIn('Failed to save flrtvc report in file, rc=1', self.output['messages'])

    def test_save_report_compact(self):
        params = base_params(save_report=True, verbose=False, dst_path=self.dst_path)

        self.assertTrue(self.run_flrtvc(params))

        self.module.run_command.assert_called_once()
        self.assertEqual(self._read_report(), COMPACT_REPORT)

    def test_verbose_without_save_report_runs_once(self):
        params = base_params(save_report=False, verbose=True, dst_path=self.dst_path)

        self.assertTrue(self.run_flrtvc(params))

        self.module.run_command.assert_called_once()
        self.assertNotIn('-v', self.module.run_command.call_args[0][0].split())
        self.assertFalse(os.path.exists(self.report_file))

    def test_flrtvc_failure_returns_false(self):
        self.module.run_command.return_value = (1, '', 'boom')
        params = base_params(save_report=True, verbose=True, dst_path=self.dst_path)

        self.assertFalse(self.run_flrtvc(params))

        self.module.run_command.assert_called_once()
        self.assertFalse(os.path.exists(self.report_file))


if __name__ == '__main__':
    unittest.main()
