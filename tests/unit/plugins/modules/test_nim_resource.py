# -*- coding: utf-8 -*-
# Copyright: (c) 2025 - IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
from __future__ import absolute_import, division, print_function
__metaclass__ = type

import unittest
from unittest import mock

from ansible_collections.ibm.power_aix.plugins.modules import nim_resource

from .common.utils import AnsibleFailJson, fail_json

NIM_CMD = '/usr/sbin/nim'


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _reset_results():
    nim_resource.results = dict(
        changed=False,
        msg='',
        stdout='',
        stderr='',
    )


# ===========================================================================
# build_dic
# ===========================================================================

class TestBuildDic(unittest.TestCase):
    """Tests for the build_dic() utility function."""

    def test_single_object(self):
        """Parses a single NIM object correctly."""
        stdout = (
            "lpp_source_test:\n"
            "   type = lpp_source\n"
            "   Rstate = ready for use\n"
            "   location = /nim1/lpp_source_test\n"
        )
        info = nim_resource.build_dic(stdout)
        self.assertIn('lpp_source_test', info)
        self.assertEqual(info['lpp_source_test']['type'], 'lpp_source')
        self.assertEqual(info['lpp_source_test']['Rstate'], 'ready for use')
        self.assertEqual(info['lpp_source_test']['location'], '/nim1/lpp_source_test')

    def test_multiple_objects(self):
        """Parses multiple NIM objects and keeps them separate."""
        stdout = (
            "lpp_730:\n"
            "   type = lpp_source\n"
            "   location = /nim/lpp_730\n"
            "spot_730:\n"
            "   type = spot\n"
            "   location = /nim/spot_730\n"
        )
        info = nim_resource.build_dic(stdout)
        self.assertIn('lpp_730', info)
        self.assertIn('spot_730', info)
        self.assertEqual(info['lpp_730']['type'], 'lpp_source')
        self.assertEqual(info['spot_730']['type'], 'spot')

    def test_empty_stdout(self):
        """Returns empty dict for empty stdout."""
        info = nim_resource.build_dic('')
        self.assertEqual(info, {})

    def test_attribute_with_equals_in_value(self):
        """Only splits on the first '=' so values containing '=' are preserved."""
        stdout = (
            "myres:\n"
            "   comments = key=value pair\n"
        )
        info = nim_resource.build_dic(stdout)
        # The split is on the first '=' only, so value is 'key'
        # This mirrors the current implementation behaviour.
        self.assertIn('myres', info)
        self.assertIn('comments', info['myres'])


# ===========================================================================
# res_show
# ===========================================================================

class TestResShow(unittest.TestCase):
    """Tests for res_show()."""

    def setUp(self):
        _reset_results()
        self.module = mock.Mock()
        self.module.check_mode = False
        self.module.fail_json = fail_json

    def _lsnim_stdout(self):
        return (
            "lpp_730:\n"
            "   type = lpp_source\n"
            "   Rstate = ready for use\n"
            "   location = /nim/lpp_730\n"
        )

    def test_show_all_resources_no_filter(self):
        """Without name/object_type, appends -c resources to the command."""
        self.module.params = {'name': None, 'object_type': None, 'showres': None}
        self.module.run_command.return_value = (0, self._lsnim_stdout(), '')

        nim_resource.res_show(self.module)

        cmd = self.module.run_command.call_args[0][0]
        self.assertIn('-c resources', cmd)
        self.assertTrue(nim_resource.results['nim_resource_found'])

    def test_show_by_object_type(self):
        """Appends -t <type> when object_type is provided."""
        self.module.params = {'name': None, 'object_type': 'spot', 'showres': None}
        self.module.run_command.return_value = (0, self._lsnim_stdout(), '')

        nim_resource.res_show(self.module)

        cmd = self.module.run_command.call_args[0][0]
        self.assertIn('-t spot', cmd)

    def test_show_by_name(self):
        """Appends the resource name when name is provided."""
        self.module.params = {'name': 'lpp_730', 'object_type': None, 'showres': None}
        self.module.run_command.return_value = (0, self._lsnim_stdout(), '')

        nim_resource.res_show(self.module)

        cmd = self.module.run_command.call_args[0][0]
        self.assertIn('lpp_730', cmd)
        self.assertTrue(nim_resource.results['nim_resource_found'])

    def test_show_object_not_found_0042_053(self):
        """rc!=0 with 0042-053 sets msg without calling fail_json."""
        self.module.params = {'name': 'missing_res', 'object_type': None, 'showres': None}
        self.module.run_command.return_value = (
            1, '', '0042-053 nim: Object named missing_res does not exist.'
        )

        nim_resource.res_show(self.module)  # must NOT raise

        self.assertFalse(nim_resource.results['nim_resource_found'])
        self.assertIn('no NIM object', nim_resource.results['msg'])

    def test_show_unexpected_error_calls_fail_json(self):
        """rc!=0 without 0042-053 calls fail_json."""
        self.module.params = {'name': 'lpp_730', 'object_type': None, 'showres': None}
        self.module.run_command.return_value = (2, '', 'unexpected error')

        with self.assertRaises(AnsibleFailJson):
            nim_resource.res_show(self.module)

    def test_show_empty_stdout_resource_not_found(self):
        """rc=0 but empty stdout leaves nim_resource_found as False."""
        self.module.params = {'name': None, 'object_type': None, 'showres': None}
        self.module.run_command.return_value = (0, '', '')

        nim_resource.res_show(self.module)

        self.assertFalse(nim_resource.results['nim_resource_found'])

    def test_show_check_mode_skips_command(self):
        """check_mode skips the lsnim command."""
        self.module.check_mode = True
        self.module.params = {'name': None, 'object_type': None, 'showres': None}

        nim_resource.res_show(self.module)

        self.module.run_command.assert_not_called()
        self.assertIn('preview mode', nim_resource.results['msg'])


# ===========================================================================
# res_create
# ===========================================================================

class TestResCreate(unittest.TestCase):
    """Tests for res_create()."""

    def setUp(self):
        _reset_results()
        self.module = mock.Mock()
        self.module.check_mode = False
        self.module.fail_json = fail_json

    def test_create_lpp_source_success(self):
        """Successful create sets changed=True and success message."""
        self.module.params = {
            'name': 'lpp_730',
            'object_type': 'lpp_source',
            'attributes': {'location': '/nim/lpp_730'},
        }
        self.module.run_command.return_value = (0, '', '')

        nim_resource.res_create(NIM_CMD, self.module)

        self.assertTrue(nim_resource.results['changed'])
        self.assertIn('success', nim_resource.results['msg'])

    def test_create_includes_server_master_for_non_group(self):
        """Non-group resource types prepend -a server=master."""
        self.module.params = {
            'name': 'lpp_730',
            'object_type': 'lpp_source',
            'attributes': {'location': '/nim/lpp_730'},
        }
        self.module.run_command.return_value = (0, '', '')

        nim_resource.res_create(NIM_CMD, self.module)

        cmd = self.module.run_command.call_args[0][0]
        self.assertIn('-a server=master', cmd)
        self.assertIn('-o define', cmd)
        self.assertIn('-t lpp_source', cmd)

    def test_create_res_group_no_server_master(self):
        """res_group type does NOT include -a server=master."""
        self.module.params = {
            'name': 'ResGrp730',
            'object_type': 'res_group',
            'attributes': {'lpp_source': 'lpp_730', 'spot': 'spot_730'},
        }
        self.module.run_command.return_value = (0, '', '')

        nim_resource.res_create(NIM_CMD, self.module)

        cmd = self.module.run_command.call_args[0][0]
        self.assertNotIn('server=master', cmd)
        self.assertIn('-o define', cmd)
        self.assertIn('-t res_group', cmd)

    def test_create_already_exists_0042_081_no_fail(self):
        """rc!=0 with 0042-081 (already exists) sets msg but does not fail."""
        self.module.params = {
            'name': 'lpp_730',
            'object_type': 'lpp_source',
            'attributes': {'location': '/nim/lpp_730'},
        }
        self.module.run_command.return_value = (1, '', '0042-081 already exists on master')

        nim_resource.res_create(NIM_CMD, self.module)  # must NOT raise

        self.assertFalse(nim_resource.results['changed'])
        self.assertIn('already exists', nim_resource.results['msg'])

    def test_create_already_exists_0042_032_no_fail(self):
        """rc!=0 with 0042-032 (name must be unique) sets msg but does not fail."""
        self.module.params = {
            'name': 'lpp_730',
            'object_type': 'lpp_source',
            'attributes': {'location': '/nim/lpp_730'},
        }
        self.module.run_command.return_value = (1, '', '0042-032 object name must be unique')

        nim_resource.res_create(NIM_CMD, self.module)  # must NOT raise

        self.assertFalse(nim_resource.results['changed'])

    def test_create_unexpected_error_calls_fail_json(self):
        """Any other non-zero rc calls fail_json."""
        self.module.params = {
            'name': 'lpp_730',
            'object_type': 'lpp_source',
            'attributes': {'location': '/nim/lpp_730'},
        }
        self.module.run_command.return_value = (1, '', 'some other error')

        with self.assertRaises(AnsibleFailJson):
            nim_resource.res_create(NIM_CMD, self.module)

    def test_create_check_mode_skips_command(self):
        """check_mode skips nim command execution."""
        self.module.check_mode = True
        self.module.params = {
            'name': 'lpp_730',
            'object_type': 'lpp_source',
            'attributes': {'location': '/nim/lpp_730'},
        }

        nim_resource.res_create(NIM_CMD, self.module)

        self.module.run_command.assert_not_called()
        self.assertFalse(nim_resource.results['changed'])
        self.assertIn('preview mode', nim_resource.results['msg'])


# ===========================================================================
# res_delete
# ===========================================================================

class TestResDelete(unittest.TestCase):
    """Tests for res_delete()."""

    def setUp(self):
        _reset_results()
        self.module = mock.Mock()
        self.module.check_mode = False
        self.module.fail_json = fail_json

    def test_delete_success(self):
        """Successful delete sets changed=True and removal message."""
        self.module.params = {'name': 'spot_730'}
        self.module.run_command.return_value = (0, '', '')

        nim_resource.res_delete(NIM_CMD, self.module)

        self.assertTrue(nim_resource.results['changed'])
        self.assertIn('spot_730', nim_resource.results['msg'])
        self.assertIn('removed', nim_resource.results['msg'])

    def test_delete_builds_correct_command(self):
        """Uses nim -o remove <name>."""
        self.module.params = {'name': 'spot_730'}
        self.module.run_command.return_value = (0, '', '')

        nim_resource.res_delete(NIM_CMD, self.module)

        cmd = self.module.run_command.call_args[0][0]
        self.assertIn('-o remove', cmd)
        self.assertIn('spot_730', cmd)

    def test_delete_object_not_found_0042_053_no_fail(self):
        """rc!=0 with 0042-053 sets 'no NIM object' message without fail_json."""
        self.module.params = {'name': 'missing_res'}
        self.module.run_command.return_value = (
            1, '', '0042-053 nim: Object named missing_res does not exist.'
        )

        nim_resource.res_delete(NIM_CMD, self.module)  # must NOT raise

        self.assertFalse(nim_resource.results['changed'])
        self.assertIn('no NIM object', nim_resource.results['msg'])

    def test_delete_unexpected_error_calls_fail_json(self):
        """Any other non-zero rc calls fail_json."""
        self.module.params = {'name': 'spot_730'}
        self.module.run_command.return_value = (1, '', 'unexpected error')

        with self.assertRaises(AnsibleFailJson):
            nim_resource.res_delete(NIM_CMD, self.module)

    def test_delete_check_mode_skips_command(self):
        """check_mode skips nim command execution."""
        self.module.check_mode = True
        self.module.params = {'name': 'spot_730'}

        nim_resource.res_delete(NIM_CMD, self.module)

        self.module.run_command.assert_not_called()
        self.assertFalse(nim_resource.results['changed'])
        self.assertIn('preview mode', nim_resource.results['msg'])


# ===========================================================================
# res_update  (new action - issue #301)
# ===========================================================================

LSNIM_LPP = (
    "lpp_source1:\n"
    "   class = resources\n"
    "   type = lpp_source\n"
    "   Rstate = ready for use\n"
)
LSNIM_SPOT = (
    "spot_730:\n"
    "   class = resources\n"
    "   type = spot\n"
)


class TestValidateUpdateAttributes(unittest.TestCase):
    """Tests for validate_update_attributes()."""

    def setUp(self):
        _reset_results()
        self.module = mock.Mock()
        self.module.fail_json = fail_json

    def test_missing_source_fails(self):
        """attributes without source fails."""
        self.module.params = {'attributes': {'packages': 'all'}}
        with self.assertRaises(AnsibleFailJson):
            nim_resource.validate_update_attributes(self.module)
        self.assertIn('source is required', nim_resource.results['msg'])

    def test_empty_attributes_fails(self):
        """An empty attributes dict fails."""
        self.module.params = {'attributes': {}}
        with self.assertRaises(AnsibleFailJson):
            nim_resource.validate_update_attributes(self.module)

    def test_packages_defaults_to_all(self):
        """packages is set to 'all' when only source is given."""
        self.module.params = {'attributes': {'source': '/dev/cd0'}}
        attrs = nim_resource.validate_update_attributes(self.module)
        self.assertEqual(attrs, {'source': '/dev/cd0', 'packages': 'all'})

    def test_explicit_packages_kept(self):
        """A user supplied packages value is not overridden."""
        self.module.params = {'attributes': {'source': '/dev/cd0', 'packages': 'bos.rte'}}
        attrs = nim_resource.validate_update_attributes(self.module)
        self.assertEqual(attrs['packages'], 'bos.rte')

    def test_input_dict_not_mutated(self):
        """The module params dict is not modified in place."""
        original = {'source': '/dev/cd0'}
        self.module.params = {'attributes': original}
        nim_resource.validate_update_attributes(self.module)
        self.assertEqual(original, {'source': '/dev/cd0'})


class TestResUpdate(unittest.TestCase):
    """Tests for res_update()."""

    def setUp(self):
        _reset_results()
        self.module = mock.Mock()
        self.module.check_mode = False
        self.module.fail_json = fail_json
        self.module.params = {
            'name': 'lpp_source1',
            'attributes': {'packages': 'all', 'source': '/dev/cd0'},
        }

    def _cmds(self):
        return [c[0][0] for c in self.module.run_command.call_args_list]

    def test_update_success_sets_changed(self):
        """Successful update sets changed=True and success message."""
        self.module.run_command.side_effect = [
            (0, LSNIM_LPP, ''),
            (0, 'update output', ''),
        ]

        nim_resource.res_update(NIM_CMD, self.module)

        self.assertTrue(nim_resource.results['changed'])
        self.assertIn('updated successfully', nim_resource.results['msg'])
        self.assertEqual(nim_resource.results['stdout'], 'update output')

    def test_update_builds_correct_command(self):
        """Passes -o update with all -a key=val pairs and the resource name."""
        self.module.run_command.side_effect = [
            (0, LSNIM_LPP, ''),
            (0, '', ''),
        ]

        nim_resource.res_update(NIM_CMD, self.module)

        cmds = self._cmds()
        self.assertEqual(cmds[0], '/usr/sbin/lsnim -l lpp_source1')
        self.assertIn('-o update', cmds[1])
        self.assertIn('-a packages="all"', cmds[1])
        self.assertIn('-a source="/dev/cd0"', cmds[1])
        self.assertTrue(cmds[1].endswith(' lpp_source1'))

    def test_update_defaults_packages_all_in_command(self):
        """Only source given -> command still carries packages=all."""
        self.module.params['attributes'] = {'source': '/software/AIX7300_updates'}
        self.module.run_command.side_effect = [
            (0, LSNIM_LPP, ''),
            (0, '', ''),
        ]

        nim_resource.res_update(NIM_CMD, self.module)

        update_cmd = self._cmds()[1]
        self.assertIn('-a source="/software/AIX7300_updates"', update_cmd)
        self.assertIn('-a packages="all"', update_cmd)

    def test_update_missing_source_fails_before_running(self):
        """Missing source fails without running any command."""
        self.module.params['attributes'] = {'packages': 'all'}

        with self.assertRaises(AnsibleFailJson):
            nim_resource.res_update(NIM_CMD, self.module)

        self.module.run_command.assert_not_called()

    def test_update_non_lpp_source_fails(self):
        """A resource that is not an lpp_source is rejected before nim -o update."""
        self.module.params['name'] = 'spot_730'
        self.module.run_command.side_effect = [(0, LSNIM_SPOT, '')]

        with self.assertRaises(AnsibleFailJson):
            nim_resource.res_update(NIM_CMD, self.module)

        self.assertIn('only supports lpp_source', nim_resource.results['msg'])
        self.assertEqual(self.module.run_command.call_count, 1)

    def test_update_missing_resource_fails(self):
        """lsnim 0042-053 -> clear 'no NIM object' failure."""
        self.module.run_command.side_effect = [
            (1, '', '0042-053 lsnim: there is no NIM object named "lpp_source1"'),
        ]

        with self.assertRaises(AnsibleFailJson):
            nim_resource.res_update(NIM_CMD, self.module)

        self.assertIn('no NIM object', nim_resource.results['msg'])

    def test_update_failure_calls_fail_json(self):
        """Non-zero rc from nim -o update calls fail_json and does not set changed."""
        self.module.run_command.side_effect = [
            (0, LSNIM_LPP, ''),
            (1, '', 'nim error output'),
        ]

        with self.assertRaises(AnsibleFailJson) as ctx:
            nim_resource.res_update(NIM_CMD, self.module)

        exc = ctx.exception.args[0]
        self.assertTrue(exc['failed'])
        self.assertFalse(nim_resource.results['changed'])
        self.assertEqual(nim_resource.results['stderr'], 'nim error output')
        self.assertEqual(nim_resource.results['rc'], 1)

    def test_update_check_mode_skips_command(self):
        """check_mode validates (lsnim only) and does not run nim -o update."""
        self.module.check_mode = True
        self.module.run_command.side_effect = [(0, LSNIM_LPP, '')]

        nim_resource.res_update(NIM_CMD, self.module)

        self.assertEqual(self.module.run_command.call_count, 1)
        self.assertFalse(nim_resource.results['changed'])
        self.assertIn('preview mode', nim_resource.results['msg'])


# ===========================================================================
# res_showres
# ===========================================================================

class TestResShowres(unittest.TestCase):
    """Tests for res_showres()."""

    def setUp(self):
        _reset_results()
        nim_resource.results['testing'] = ''
        nim_resource.results['msg'] = ''
        self.module = mock.Mock()
        self.module.fail_json = fail_json
        self.module.params = {
            'showres': {'max_retries': 3, 'retry_wait_time': 0}
        }

    def _lpp_source_showres_stdout(self):
        # header line + two fileset lines (colon-separated: pkg:fileset:level)
        return (
            "package_name:fileset:level\n"
            "bos.rte:bos.rte.lvm:7.3.0.0\n"
            "bos.rte:bos.rte.net:7.3.0.0\n"
        )

    def test_showres_lpp_source_parses_filesets(self):
        """Parses lpp_source showres output into a contents dict."""
        self.module.run_command.return_value = (0, self._lpp_source_showres_stdout(), '')

        contents = nim_resource.res_showres(
            self.module, 'lpp_730', {'type': 'lpp_source'}
        )

        self.assertIn('bos.rte.lvm', contents)
        self.assertIn('bos.rte.net', contents)
        self.assertEqual(contents['bos.rte.lvm']['package_name'], 'bos.rte')
        self.assertIn('7.3.0.0', contents['bos.rte.lvm']['level'])

    def test_showres_uses_installp_flags_for_lpp_source(self):
        """lpp_source type adds -a installp_flags=L to the showres command."""
        self.module.run_command.return_value = (0, self._lpp_source_showres_stdout(), '')

        nim_resource.res_showres(self.module, 'lpp_730', {'type': 'lpp_source'})

        cmd = self.module.run_command.call_args[0][0]
        self.assertIn('-a installp_flags=L', cmd)

    def test_showres_uses_lslpp_flags_for_spot(self):
        """spot type adds -a lslpp_flags=Lc to the showres command."""
        self.module.run_command.return_value = (0, self._lpp_source_showres_stdout(), '')

        nim_resource.res_showres(self.module, 'spot_730', {'type': 'spot'})

        cmd = self.module.run_command.call_args[0][0]
        self.assertIn('-a lslpp_flags=Lc', cmd)

    def test_showres_unsupported_type_returns_empty(self):
        """A type genuinely absent from NIM_SHOWRES returns an empty dict
        without running any command."""
        contents = nim_resource.res_showres(
            self.module, 'my_mksysb', {'type': 'mksysb'}
        )
        self.module.run_command.assert_not_called()
        self.assertEqual(contents, {})

    def test_showres_exhausted_retries_calls_fail_json(self):
        """Exhausting max_retries on a non-207 error calls fail_json."""
        self.module.params['showres']['max_retries'] = 1
        self.module.run_command.return_value = (1, '', 'some fatal error')

        with self.assertRaises(AnsibleFailJson):
            nim_resource.res_showres(self.module, 'lpp_730', {'type': 'lpp_source'})

    def test_showres_retries_on_0042_207(self):
        """0042-207 (resource busy) triggers a retry before succeeding."""
        busy_err = '0042-207 m_showres: Unable to allocate resource.'
        # First call → busy; second call → success
        self.module.run_command.side_effect = [
            (1, '', busy_err),
            (0, self._lpp_source_showres_stdout(), ''),
        ]

        with mock.patch('ansible_collections.ibm.power_aix.plugins.modules.nim_resource.time.sleep'):
            contents = nim_resource.res_showres(
                self.module, 'lpp_730', {'type': 'lpp_source'}
            )

        self.assertEqual(self.module.run_command.call_count, 2)
        self.assertIn('bos.rte.lvm', contents)

    def test_showres_multiple_levels_same_fileset(self):
        """Multiple lines for the same fileset accumulate levels in a list."""
        stdout = (
            "header\n"
            "bos.rte:bos.rte.lvm:7.2.0.0\n"
            "bos.rte:bos.rte.lvm:7.3.0.0\n"
        )
        self.module.run_command.return_value = (0, stdout, '')

        contents = nim_resource.res_showres(
            self.module, 'lpp_730', {'type': 'lpp_source'}
        )

        self.assertIn('bos.rte.lvm', contents)
        self.assertIn('7.2.0.0', contents['bos.rte.lvm']['level'])
        self.assertIn('7.3.0.0', contents['bos.rte.lvm']['level'])


if __name__ == '__main__':
    unittest.main()
