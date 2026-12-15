# -*- coding: utf-8 -*-
import unittest
from unittest import mock

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.ibm.power_aix.plugins.modules import mpio
from .common.utils import AnsibleFailJson, AnsibleExitJson

LSPATH_OUTPUT = (
    "hdisk1:scsi0:5,0:0:Available:Enabled\n"
    "hdisk1:scsi0:6,0:1:Available:Enabled\n"
    "hdisk1:scsi1:5,0:2:Defined:Enabled\n"
)


def default_params():
    return {
        'device': None, 'parent': None, 'state': 'query',
        'connection': None, 'path_id': None, 'force': False,
    }


class MpioTestBase(unittest.TestCase):

    def setUp(self):
        self.module = mock.Mock(spec=AnsibleModule)
        self.module.fail_json.side_effect = AnsibleFailJson
        self.module.exit_json.side_effect = lambda **kwargs: (_ for _ in ()).throw(AnsibleExitJson(kwargs))
        self.module.check_mode = False
        self.module.get_bin_path.side_effect = lambda name, required=False: '/usr/sbin/' + name
        self.module.params = default_params()
        self.commands = []
        self.rmpath_result = (0, "path defined\n", "")
        self.lspath_result = (0, LSPATH_OUTPUT, "")
        self.module.run_command.side_effect = self.run_command
        mpio.results = dict(changed=False, rc=0, msg='', cmd='', stdout='', stderr='', mpio_facts={})

    def run_command(self, cmd, *args, **kwargs):
        self.commands.append(cmd)
        if cmd[0].endswith('rmpath'):
            return self.rmpath_result
        rc, stdout, stderr = self.lspath_result
        if rc == 0 and '-p' in cmd:
            parent = cmd[cmd.index('-p') + 1]
            stdout = ''.join(line + '\n' for line in stdout.splitlines() if line.split(':')[1] == parent)
        return rc, stdout, stderr

    def set_params(self, **kwargs):
        self.module.params.update(kwargs)

    def rmpath_commands(self):
        return [cmd for cmd in self.commands if cmd[0].endswith('rmpath')]

    def remove(self, **kwargs):
        self.set_params(**kwargs)
        mpio.remove_paths(self.module)
        return mpio.results


class TestFindPaths(MpioTestBase):

    def test_lspath_command_with_parent(self):
        self.set_params(device='hdisk1', parent='scsi0')
        mpio.find_paths(self.module)
        self.assertEqual(self.commands[0], ['/usr/sbin/lspath', '-F', 'name:parent:connection:path_id:path_status:status',
                                            '-l', 'hdisk1', '-p', 'scsi0'])

    def test_all_paths_of_parent(self):
        self.set_params(device='hdisk1', parent='scsi0')
        paths = mpio.find_paths(self.module)
        self.assertEqual([p['path_id'] for p in paths], [0, 1])

    def test_filter_by_connection(self):
        self.set_params(device='hdisk1', connection='6,0')
        paths = mpio.find_paths(self.module)
        self.assertEqual([p['path_id'] for p in paths], [1])

    def test_filter_by_path_id_zero(self):
        self.set_params(device='hdisk1', path_id=0)
        paths = mpio.find_paths(self.module)
        self.assertEqual([p['path_id'] for p in paths], [0])

    def test_filter_by_connection_and_path_id(self):
        self.set_params(device='hdisk1', connection='5,0', path_id=2)
        paths = mpio.find_paths(self.module)
        self.assertEqual([(p['parent'], p['path_id']) for p in paths], [('scsi1', 2)])

    def test_lspath_failure(self):
        self.set_params(device='bad')
        self.lspath_result = (1, "", "lspath: 0514-546 Invalid parameter - bad.")
        with self.assertRaises(AnsibleFailJson):
            mpio.find_paths(self.module)
        self.assertIn("Invalid device provided", mpio.results['msg'])


class TestRemoveValidation(MpioTestBase):

    def test_device_required(self):
        with self.assertRaises(AnsibleFailJson):
            self.remove(state='defined', parent='scsi0')
        self.assertEqual(self.commands, [])

    def test_qualifier_required(self):
        with self.assertRaises(AnsibleFailJson):
            self.remove(state='absent', device='hdisk1')
        self.assertEqual(self.commands, [])
        self.assertIn("All paths to a device cannot be removed", mpio.results['msg'])


class TestRemoveDefined(MpioTestBase):

    def test_unconfigure_all_paths_from_parent(self):
        results = self.remove(state='defined', device='hdisk1', parent='scsi0')
        self.assertEqual(self.rmpath_commands(), [['/usr/sbin/rmpath', '-l', 'hdisk1', '-p', 'scsi0']])
        self.assertTrue(results['changed'])
        self.assertEqual(results['cmd'], '/usr/sbin/rmpath -l hdisk1 -p scsi0')
        self.assertEqual(len(results['matched_paths']), 2)

    def test_unconfigure_single_path_with_connection(self):
        self.remove(state='defined', device='hdisk1', parent='scsi0', connection='5,0')
        self.assertEqual(self.rmpath_commands(), [['/usr/sbin/rmpath', '-l', 'hdisk1', '-p', 'scsi0', '-w', '5,0']])

    def test_unconfigure_by_path_id_and_force(self):
        self.remove(state='defined', device='hdisk1', path_id=0, force=True)
        self.assertEqual(self.rmpath_commands(), [['/usr/sbin/rmpath', '-g', '-l', 'hdisk1', '-i', '0']])

    def test_already_defined_is_not_changed(self):
        results = self.remove(state='defined', device='hdisk1', parent='scsi1')
        self.assertEqual(self.rmpath_commands(), [])
        self.assertFalse(results['changed'])
        self.assertIn("already in the Defined state", results['msg'])

    def test_no_matching_path_fails(self):
        with self.assertRaises(AnsibleFailJson):
            self.remove(state='defined', device='hdisk1', connection='9,9')
        self.assertEqual(self.rmpath_commands(), [])
        self.assertIn("No path matches", mpio.results['msg'])


class TestRemoveAbsent(MpioTestBase):

    def test_delete_path(self):
        self.rmpath_result = (0, "path deleted\n", "")
        results = self.remove(state='absent', device='hdisk1', parent='scsi0', connection='5,0')
        self.assertEqual(self.rmpath_commands(), [['/usr/sbin/rmpath', '-d', '-l', 'hdisk1', '-p', 'scsi0', '-w', '5,0']])
        self.assertTrue(results['changed'])
        self.assertIn("deleted", results['msg'])

    def test_delete_defined_path_still_runs(self):
        self.rmpath_result = (0, "path deleted\n", "")
        results = self.remove(state='absent', device='hdisk1', parent='scsi1')
        self.assertEqual(len(self.rmpath_commands()), 1)
        self.assertTrue(results['changed'])

    def test_delete_with_force_and_path_id(self):
        self.remove(state='absent', device='hdisk1', path_id=1, force=True)
        self.assertEqual(self.rmpath_commands(), [['/usr/sbin/rmpath', '-d', '-g', '-l', 'hdisk1', '-i', '1']])

    def test_nothing_to_delete_is_not_changed(self):
        results = self.remove(state='absent', device='hdisk1', connection='9,9')
        self.assertEqual(self.rmpath_commands(), [])
        self.assertFalse(results['changed'])
        self.assertIn("nothing to remove", results['msg'])


class TestRmpathResult(MpioTestBase):

    def test_rmpath_error_is_reported(self):
        self.rmpath_result = (1, "", "rmpath: 0514-029 Cannot perform the requested function because the last path would be removed.")
        with self.assertRaises(AnsibleFailJson):
            self.remove(state='defined', device='hdisk1', parent='scsi0')
        self.assertFalse(mpio.results['changed'])
        self.assertEqual(mpio.results['rc'], 1)
        self.assertIn("0514-029", mpio.results['stderr'])

    def test_some_paths_fails_and_reports_change(self):
        self.rmpath_result = (0, "some paths defined\n", "")
        with self.assertRaises(AnsibleFailJson):
            self.remove(state='defined', device='hdisk1', parent='scsi0')
        self.assertTrue(mpio.results['changed'])
        self.assertIn("Not all paths were processed", mpio.results['msg'])

    def test_no_paths_processed_fails(self):
        self.rmpath_result = (0, "no paths processed\n", "")
        with self.assertRaises(AnsibleFailJson):
            self.remove(state='absent', device='hdisk1', parent='scsi0')
        self.assertFalse(mpio.results['changed'])

    def test_paths_deleted_is_success(self):
        self.rmpath_result = (0, "paths deleted\n", "")
        results = self.remove(state='absent', device='hdisk1', parent='scsi0')
        self.assertTrue(results['changed'])


class TestCheckMode(MpioTestBase):

    def test_check_mode_does_not_run_rmpath(self):
        self.module.check_mode = True
        results = self.remove(state='defined', device='hdisk1', parent='scsi0')
        self.assertEqual(self.rmpath_commands(), [])
        self.assertTrue(results['changed'])
        self.assertIn("would be run", results['msg'])
        self.assertEqual(results['cmd'], '/usr/sbin/rmpath -l hdisk1 -p scsi0')

    def test_check_mode_no_change_when_already_defined(self):
        self.module.check_mode = True
        results = self.remove(state='defined', device='hdisk1', parent='scsi1')
        self.assertFalse(results['changed'])


class TestMain(MpioTestBase):

    def run_main(self, **params):
        merged = default_params()
        merged.update(params)
        with mock.patch.object(mpio, 'AnsibleModule', return_value=self.module):
            self.module.params = merged
            return mpio.main()

    def test_query_rejects_removal_options(self):
        for option, value in (('connection', '5,0'), ('path_id', 0), ('force', True)):
            with self.subTest(option=option):
                with self.assertRaises(AnsibleFailJson):
                    self.run_main(**{option: value})
                self.assertIn("only valid when state is defined or absent", mpio.results['msg'])

    def test_query_does_not_call_rmpath(self):
        self.lspath_result = (0, LSPATH_OUTPUT, "")
        with self.assertRaises(AnsibleExitJson):
            self.run_main(device='hdisk1')
        self.assertEqual(self.rmpath_commands(), [])
        self.assertIn('hdisk1', mpio.results['mpio_facts']['paths'])

    def test_state_defined_runs_removal(self):
        with self.assertRaises(AnsibleExitJson) as ctx:
            self.run_main(state='defined', device='hdisk1', parent='scsi0')
        self.assertTrue(ctx.exception.args[0]['changed'])
        self.assertEqual(len(self.rmpath_commands()), 1)


if __name__ == '__main__':
    unittest.main()
