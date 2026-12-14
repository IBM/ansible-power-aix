# -*- coding: utf-8 -*-
import signal
import time
import unittest
from unittest import mock

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.ibm.power_aix.plugins.modules import tcpdump
from .common.utils import AnsibleFailJson


def default_params():
    return {
        'interface': None, 'count': None, 'timeout': None, 'snaplen': None, 'buffer_size': None,
        'write_file': None, 'read_file': None, 'filter_file': None, 'file_size': None,
        'rotate_seconds': None, 'post_rotate_command': None, 'packet_buffered': False,
        'expression': None, 'list_interfaces': False, 'list_data_link_types': False,
        'dump_filter_code': None, 'convert_to_names': False, 'ascii': False,
        'link_level_header': False, 'foreign_numeric': False, 'skip_tcp_checksum': False,
        'no_name_resolution': False, 'strip_domain': False, 'no_optimizer': False,
        'no_promiscuous': False, 'quick': False, 'absolute_sequence': False,
        'undecoded_nfs': False, 'verbosity': None, 'timestamp': None, 'hex_dump': None,
        'packet_type': None, 'data_link_type': None, 'run_as_user': None, 'mib_modules': None,
        'tcp_md5_secret': None, 'esp_secret': None, 'old_esp_ah': False, 'roce_capture': False,
        'system_trace': False, 'socket_debug': False,
    }


class TcpdumpTestBase(unittest.TestCase):

    def setUp(self):
        self.module = mock.Mock(spec=AnsibleModule)
        self.module.fail_json.side_effect = AnsibleFailJson
        self.module.params = default_params()

    def set_params(self, **kwargs):
        self.module.params.update(kwargs)

    def build(self, **kwargs):
        self.set_params(**kwargs)
        return tcpdump.build_tcpdump_command(self.module, '/usr/sbin/tcpdump')

    def assert_invalid(self, **kwargs):
        self.set_params(**kwargs)
        with self.assertRaises(AnsibleFailJson):
            tcpdump.validate_params(self.module)

    def assert_valid(self, **kwargs):
        self.set_params(**kwargs)
        tcpdump.validate_params(self.module)


class TestBuildCommand(TcpdumpTestBase):

    def test_default_command(self):
        self.assertEqual(self.build(), ['/usr/sbin/tcpdump'])

    def test_interface_and_count(self):
        self.assertEqual(self.build(interface='en0', count=20), ['/usr/sbin/tcpdump', '-i', 'en0', '-c', '20'])

    def test_snaplen_zero_is_passed(self):
        self.assertEqual(self.build(snaplen=0), ['/usr/sbin/tcpdump', '-s', '0'])

    def test_buffer_size(self):
        self.assertEqual(self.build(buffer_size=4096), ['/usr/sbin/tcpdump', '-B', '4096'])

    def test_list_interfaces(self):
        self.assertEqual(self.build(list_interfaces=True), ['/usr/sbin/tcpdump', '-D'])

    def test_list_data_link_types(self):
        self.assertEqual(self.build(list_data_link_types=True, interface='en0'),
                         ['/usr/sbin/tcpdump', '-L', '-i', 'en0'])

    def test_dump_filter_code(self):
        for value in ('d', 'dd', 'ddd'):
            self.assertEqual(self.build(dump_filter_code=value, expression='tcp'),
                             ['/usr/sbin/tcpdump', '-' + value, 'tcp'])

    def test_write_file_rotation(self):
        cmd = self.build(write_file='/tmp/a.pcap', file_size=10, rotate_seconds=60, post_rotate_command='gzip',
                         packet_buffered=True)
        self.assertEqual(cmd, ['/usr/sbin/tcpdump', '-w', '/tmp/a.pcap', '-C', '10', '-G', '60', '-z', 'gzip', '-U'])

    def test_read_file_and_filter_file(self):
        self.assertEqual(self.build(read_file='/tmp/a.pcap', filter_file='/tmp/f.txt'),
                         ['/usr/sbin/tcpdump', '-r', '/tmp/a.pcap', '-F', '/tmp/f.txt'])

    def test_boolean_flags(self):
        cmd = self.build(convert_to_names=True, ascii=True, link_level_header=True, foreign_numeric=True,
                         skip_tcp_checksum=True, no_name_resolution=True, strip_domain=True, no_optimizer=True,
                         no_promiscuous=True, quick=True, absolute_sequence=True, undecoded_nfs=True)
        self.assertEqual(cmd, ['/usr/sbin/tcpdump', '-a', '-A', '-e', '-f', '-K', '-n', '-N', '-O', '-p', '-q',
                               '-S', '-u'])

    def test_verbosity(self):
        self.assertEqual(self.build(verbosity=0), ['/usr/sbin/tcpdump'])
        for level, flag in ((1, '-v'), (2, '-vv'), (3, '-vvv')):
            self.assertEqual(self.build(verbosity=level), ['/usr/sbin/tcpdump', flag])

    def test_timestamp(self):
        expected = {'none': '-t', 'unformatted': '-tt', 'delta': '-ttt', 'date': '-tttt', 'delta_first': '-ttttt'}
        for value, flag in expected.items():
            self.assertEqual(self.build(timestamp=value), ['/usr/sbin/tcpdump', flag])

    def test_hex_dump(self):
        expected = {'hex': '-x', 'hex_link': '-xx', 'hex_ascii': '-X'}
        for value, flag in expected.items():
            self.assertEqual(self.build(hex_dump=value), ['/usr/sbin/tcpdump', flag])

    def test_misc_value_flags(self):
        cmd = self.build(packet_type='snmp', data_link_type='EN10MB', run_as_user='nobody',
                         mib_modules=['/tmp/a.mib', '/tmp/b.mib'], tcp_md5_secret='s3', esp_secret='1@h des-cbc:k')
        self.assertEqual(cmd, ['/usr/sbin/tcpdump', '-T', 'snmp', '-y', 'EN10MB', '-Z', 'nobody',
                               '-m', '/tmp/a.mib', '-m', '/tmp/b.mib', '-M', 's3', '-E', '1@h des-cbc:k'])

    def test_system_trace_and_socket_debug(self):
        self.assertEqual(self.build(system_trace=True, socket_debug=True), ['/usr/sbin/tcpdump', '-Q', '-V'])

    def test_old_esp_ah_and_roce_are_distinct_flags(self):
        self.assertEqual(self.build(old_esp_ah=True), ['/usr/sbin/tcpdump', '-R'])
        self.assertEqual(self.build(old_esp_ah=False, roce_capture=True), ['/usr/sbin/tcpdump', '-RR'])

    def test_expression_is_single_unquoted_argument(self):
        cmd = self.build(count=5, expression='host helios and ( hot or ace )')
        self.assertEqual(cmd, ['/usr/sbin/tcpdump', '-c', '5', 'host helios and ( hot or ace )'])

    def test_expression_is_last(self):
        cmd = self.build(count=5, expression='tcp', write_file='/tmp/a.pcap')
        self.assertEqual(cmd[-1], 'tcp')


class TestValidateParams(TcpdumpTestBase):

    def test_live_capture_requires_bound(self):
        self.assert_invalid(interface='en0')

    def test_live_capture_with_count_or_timeout_is_valid(self):
        self.assert_valid(count=1)
        self.assert_valid(timeout=5)

    def test_non_live_modes_do_not_need_bound(self):
        for mode in ({'list_interfaces': True}, {'list_data_link_types': True},
                     {'dump_filter_code': 'd'}, {'read_file': '/tmp/a.pcap'}):
            self.setUp()
            self.assert_valid(**mode)

    def test_multiple_modes_invalid(self):
        self.assert_invalid(list_interfaces=True, list_data_link_types=True)
        self.assert_invalid(read_file='/tmp/a.pcap', write_file='/tmp/b.pcap', count=1)
        self.assert_invalid(dump_filter_code='d', write_file='/tmp/b.pcap', count=1)

    def test_expression_and_filter_file_exclusive(self):
        self.assert_invalid(count=1, expression='tcp', filter_file='/tmp/f.txt')

    def test_non_positive_values_invalid(self):
        for name in ('count', 'timeout', 'buffer_size', 'file_size', 'rotate_seconds'):
            self.setUp()
            self.assert_invalid(**{'count': 1, 'write_file': '/tmp/a.pcap', name: 0})

    def test_negative_snaplen_invalid(self):
        self.assert_invalid(count=1, snaplen=-1)

    def test_stdio_file_names_invalid(self):
        self.assert_invalid(count=1, write_file='-')
        self.assert_invalid(read_file='-')

    def test_interface_with_read_file_invalid(self):
        self.assert_invalid(read_file='/tmp/a.pcap', interface='en0')

    def test_rotation_requires_write_file(self):
        self.assert_invalid(count=1, file_size=10)
        self.assert_invalid(count=1, rotate_seconds=10)

    def test_post_rotate_command_requires_rotation(self):
        self.assert_invalid(count=1, write_file='/tmp/a.pcap', post_rotate_command='gzip')
        self.assert_valid(count=1, write_file='/tmp/a.pcap', file_size=1, post_rotate_command='gzip')

    def test_socket_debug_requires_system_trace(self):
        self.assert_invalid(count=1, socket_debug=True)
        self.assert_valid(count=1, socket_debug=True, system_trace=True)

    def test_old_esp_and_roce_exclusive(self):
        self.assert_invalid(count=1, old_esp_ah=True, roce_capture=True)


class TestVersionHandling(TcpdumpTestBase):

    def oslevel(self, out, rc=0):
        self.module.get_bin_path.return_value = '/usr/bin/oslevel'
        self.module.run_command.return_value = (rc, out, '')

    def test_get_aix_version(self):
        self.oslevel('7.2.0.0\n')
        self.assertEqual(tcpdump.get_aix_version(self.module), (7, 2))

    def test_get_aix_version_unavailable(self):
        self.module.get_bin_path.return_value = None
        self.assertIsNone(tcpdump.get_aix_version(self.module))
        self.oslevel('garbage', rc=0)
        self.module.get_bin_path.return_value = '/usr/bin/oslevel'
        self.assertIsNone(tcpdump.get_aix_version(self.module))
        self.oslevel('7.2.0.0', rc=1)
        self.assertIsNone(tcpdump.get_aix_version(self.module))

    def test_roce_rejected_on_71(self):
        self.oslevel('7.1.0.0')
        with self.assertRaises(AnsibleFailJson):
            tcpdump.check_roce_support(self.module)

    def test_roce_allowed_on_72_without_warning(self):
        self.oslevel('7.2.0.0')
        tcpdump.check_roce_support(self.module)
        self.module.warn.assert_not_called()

    def test_roce_warns_on_73(self):
        self.oslevel('7.3.0.0')
        tcpdump.check_roce_support(self.module)
        self.module.warn.assert_called_once()

    def test_roce_warns_when_version_unknown(self):
        self.module.get_bin_path.return_value = None
        tcpdump.check_roce_support(self.module)
        self.module.warn.assert_called_once()


class TestHelpers(TcpdumpTestBase):

    def test_parse_summary(self):
        stderr = ('tcpdump: listening on en0\n'
                  '20 packets captured\n25 packets received by filter\n5 packets dropped by kernel\n')
        self.assertEqual(tcpdump.parse_summary(stderr), {
            'packets_captured': 20, 'packets_received_by_filter': 25, 'packets_dropped_by_kernel': 5})

    def test_parse_summary_singular_and_empty(self):
        self.assertEqual(tcpdump.parse_summary('1 packet captured'), {'packets_captured': 1})
        self.assertEqual(tcpdump.parse_summary(''), {})
        self.assertEqual(tcpdump.parse_summary(None), {})

    def test_environ_update_adds_libpath_only_for_esp_secret(self):
        with mock.patch.dict('os.environ', {'LIBPATH': '/usr/lib'}, clear=True):
            self.assertEqual(tcpdump.build_environ_update(self.module), {})
            self.set_params(esp_secret='1@h des-cbc:k')
            self.assertEqual(tcpdump.build_environ_update(self.module), {'LIBPATH': '/usr/lib:/opt/freeware/lib'})
        with mock.patch.dict('os.environ', {}, clear=True):
            self.assertEqual(tcpdump.build_environ_update(self.module), {'LIBPATH': '/opt/freeware/lib'})
        with mock.patch.dict('os.environ', {'LIBPATH': '/opt/freeware/lib:/usr/lib'}, clear=True):
            self.assertEqual(tcpdump.build_environ_update(self.module), {'LIBPATH': '/opt/freeware/lib:/usr/lib'})


class TestRunTcpdump(unittest.TestCase):

    def setUp(self):
        self.module = mock.Mock()
        self.proc = mock.Mock()

    def run_command_that_lasts(self, seconds, result):
        """run_command stand-in: starts the timer through the callback, then 'runs' for a while."""
        def run_command(cmd, **kwargs):
            kwargs['before_communicate_callback'](self.proc)
            time.sleep(seconds)
            return result
        self.module.run_command.side_effect = run_command

    def test_normal_run(self):
        self.module.run_command.return_value = (0, 'out', 'err')
        result = tcpdump.run_tcpdump(self.module, ['tcpdump', '-n'], {'LIBPATH': '/x'}, 5)
        self.assertEqual(result, (0, 'out', 'err', False))
        args, kwargs = self.module.run_command.call_args
        self.assertEqual(args[0], ['tcpdump', '-n'])
        self.assertEqual(kwargs['environ_update'], {'LIBPATH': '/x'})
        self.assertFalse(kwargs['expand_user_and_vars'])

    def test_timer_is_cancelled_when_capture_finishes(self):
        self.run_command_that_lasts(0, (0, 'out', 'err'))
        self.assertEqual(tcpdump.run_tcpdump(self.module, ['tcpdump'], None, 0.2), (0, 'out', 'err', False))
        time.sleep(0.4)
        self.proc.send_signal.assert_not_called()

    def test_no_timeout_starts_no_timer(self):
        self.run_command_that_lasts(0.2, (0, 'out', 'err'))
        self.assertEqual(tcpdump.run_tcpdump(self.module, ['tcpdump'], None, None), (0, 'out', 'err', False))
        self.proc.send_signal.assert_not_called()

    def test_timeout_sends_sigint(self):
        self.run_command_that_lasts(0.4, (0, 'out', '3 packets captured'))
        result = tcpdump.run_tcpdump(self.module, ['tcpdump'], None, 0.1)
        self.assertEqual(result, (0, 'out', '3 packets captured', True))
        self.proc.send_signal.assert_called_once_with(signal.SIGINT)
        self.proc.kill.assert_not_called()

    def test_timeout_kills_unresponsive_process(self):
        self.run_command_that_lasts(0.5, (-9, '', ''))
        with mock.patch.object(tcpdump, 'KILL_GRACE_SECONDS', 0.1):
            result = tcpdump.run_tcpdump(self.module, ['tcpdump'], None, 0.1)
        self.assertEqual(result, (-9, '', '', True))
        self.proc.send_signal.assert_called_once_with(signal.SIGINT)
        self.proc.kill.assert_called_once()


class TestMain(TcpdumpTestBase):
    """Exercise main() end to end with the AnsibleModule and tcpdump execution mocked."""

    def run_main(self, run_result=None, **params):
        self.set_params(**params)
        module = mock.Mock()
        module.params = self.module.params
        module.check_mode = params.pop('check_mode', False)
        module.get_bin_path.return_value = '/usr/sbin/tcpdump'
        module.exit_json.side_effect = SystemExit
        module.fail_json.side_effect = AnsibleFailJson
        with mock.patch.object(tcpdump, 'AnsibleModule', return_value=module), \
                mock.patch.object(tcpdump, 'run_tcpdump', return_value=run_result) as run:
            try:
                tcpdump.main()
            except SystemExit:
                pass
        return module, run

    def test_success_with_summary(self):
        module, run = self.run_main((0, 'line', '3 packets captured\n', False), interface='en0', count=3)
        kwargs = module.exit_json.call_args.kwargs
        self.assertFalse(kwargs['changed'])
        self.assertEqual(kwargs['packets_captured'], 3)
        self.assertEqual(kwargs['cmd'], '/usr/sbin/tcpdump -i en0 -c 3')

    def test_write_file_reports_changed(self):
        module, run = self.run_main((0, '', '', False), count=1, write_file='/tmp/a.pcap')
        self.assertTrue(module.exit_json.call_args.kwargs['changed'])

    def test_timeout_by_sigint_is_success(self):
        module, run = self.run_main((-signal.SIGINT, '', '4 packets captured', True), timeout=2)
        kwargs = module.exit_json.call_args.kwargs
        self.assertTrue(kwargs['timed_out'])
        self.assertIn('stopped after 2 seconds', kwargs['msg'])

    def test_nonzero_rc_fails(self):
        with self.assertRaises(AnsibleFailJson):
            self.run_main((1, '', 'tcpdump: no suitable device', False), count=1)

    def test_sigint_without_timeout_fails(self):
        with self.assertRaises(AnsibleFailJson):
            self.run_main((-signal.SIGINT, '', '', False), count=1)

    def test_check_mode_does_not_run(self):
        self.set_params(count=1, write_file='/tmp/a.pcap')
        module = mock.Mock()
        module.params = self.module.params
        module.check_mode = True
        module.get_bin_path.return_value = '/usr/sbin/tcpdump'
        module.exit_json.side_effect = SystemExit
        with mock.patch.object(tcpdump, 'AnsibleModule', return_value=module), \
                mock.patch.object(tcpdump, 'run_tcpdump') as run:
            with self.assertRaises(SystemExit):
                tcpdump.main()
        run.assert_not_called()
        self.assertTrue(module.exit_json.call_args.kwargs['changed'])


if __name__ == '__main__':
    unittest.main()
