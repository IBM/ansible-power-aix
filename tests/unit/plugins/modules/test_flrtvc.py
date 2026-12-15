# -*- coding: utf-8 -*-
# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import io
import os
import shutil
import tarfile
import tempfile
import unittest
from unittest import mock
import re

from ansible_collections.ibm.power_aix.plugins.modules import flrtvc

from .common.utils import (
    mock_ftp_report, mock_http_report, mock_https_report
)

params = {
    'apar': None,
    'filesets': None,
    'csv': None,
    'path': '/var/adm/ansible',
    'save_report': False,
    'verbose': False,
    'force': False,
    'force_scope': 'all',
    'clean': False,
    'check_only': False,
    'download_only': False,
    'extend_fs': True,
    'protocol': None,
}

init_results = {
    'changed': False,
    'msg': '',
    'meta': {'messages': []}
    # meta structure will be updated as follow:
    # meta={'messages': [],     detail execution messages
    #       'report': [],     run_flrtvc reports the vulnerabilities
    #       'parse': [],      run_parser builds the list of URLs
    #       'discover': [],   run_downloader builds the list of epkgs found in URLs
    #       'download': [],   run_downloader builds the list of downloaded epkgs
    #       'reject': [],   check_epkgs builds the list of rejected epkgs
    #       'check': [],    check_epkgs builds the list of epkgs checking prerequisites
    #       'install': []}    run_installer builds the list of installed epkgs
}

module = None
results = None
mock_https = []
mock_http = []
mock_ftp = []


# this function will check that each entry in the list of urls has the correct protocol
# it is used to check the "parse" part of "meta" in the report for a protocol.
# this will determine whether the changes to the code worked as intended.
def _check_protocol(subs, s_lst):
    for url in s_lst:
        # the colon is important as to not match http in https
        pattern = r"^%s:" % subs
        found = re.search(pattern, url)
        if not found:
            # return false if even one of the urls does not have the correct protocol
            return False
        # return true if all urls in the list use the specified protocol
        return True


# emgr -dXv3 output of an efix with the requisite type on the prerequisite line
# (IJ60218s3b from aix_vios_advisory2, trimmed)
EMGR_PREREQ_TYPE = """LABEL:            IJ60218s3b
PACKAGING DATE:   Fri Nov 06 10:00:00 CST 2026

PREREQ FILE:
+-----------------------------------------------------------------------------+
Fileset                        Min Level       Max Level       Type
-------------------------------------------------------------------------------
{prereq}
"""


class TestCheckEpkgsPrereqType(unittest.TestCase):
    """Prerequisite lines with a requisite type (PREREQ, IFREQ) or NONE levels"""

    def setUp(self):
        self.module = mock.Mock()
        flrtvc.module = self.module
        flrtvc.results = {'changed': False, 'msg': '', 'meta': {'messages': []}}

    def _check(self, prereq_line, lpps):
        self.module.run_command.return_value = (0, EMGR_PREREQ_TYPE.format(prereq=prereq_line), '')
        lpps = {name: {'str': lvl, 'int': list(map(int, lvl.split('.')))} for name, lvl in lpps.items()}
        return flrtvc.check_epkgs(['/tmp/IJ60218s3b.261106.epkg.Z'], lpps, {})

    def test_prereq_type_fileset_missing(self):
        install, reject = self._check('bos.esagent 7.3.4.2 7.3.4.2 PREREQ', {'bos.rte': '7.2.5.210'})
        self.assertEqual(install, [])
        self.assertEqual(reject, ['IJ60218s3b.261106.epkg.Z: prerequisite missing: bos.esagent'])

    def test_prereq_type_level_ok(self):
        install, reject = self._check('bos.esagent 7.3.4.2 7.3.4.2 PREREQ', {'bos.esagent': '7.3.4.2'})
        self.assertEqual(install, ['/tmp/IJ60218s3b.261106.epkg.Z'])
        self.assertEqual(reject, [])

    def test_prereq_type_wrong_level(self):
        install, reject = self._check('bos.esagent 7.3.4.2 7.3.4.2 PREREQ', {'bos.esagent': '7.3.4.1'})
        self.assertEqual(install, [])
        self.assertEqual(len(reject), 1)
        self.assertIn('prerequisite bos.esagent levels do not satisfy', reject[0])

    def test_without_type_still_parsed(self):
        install, reject = self._check('bos.esagent 7.3.4.2 7.3.4.2', {'bos.rte': '7.2.5.210'})
        self.assertEqual(install, [])
        self.assertEqual(reject, ['IJ60218s3b.261106.epkg.Z: prerequisite missing: bos.esagent'])

    def test_ifreq_fileset_missing(self):
        install, reject = self._check('bos.esagent 7.3.4.2 7.3.4.2 IFREQ', {'bos.rte': '7.2.5.210'})
        self.assertEqual(install, ['/tmp/IJ60218s3b.261106.epkg.Z'])
        self.assertEqual(reject, [])

    def test_ifreq_wrong_level(self):
        install, reject = self._check('bos.esagent 7.3.4.2 7.3.4.2 IFREQ', {'bos.esagent': '7.3.4.1'})
        self.assertEqual(install, [])
        self.assertEqual(len(reject), 1)

    def test_none_levels(self):
        install, reject = self._check('bos.esagent 7.3.4.2 NONE', {'bos.esagent': '7.3.5.0'})
        self.assertEqual(install, ['/tmp/IJ60218s3b.261106.epkg.Z'])
        install, reject = self._check('bos.esagent 7.3.4.2 NONE', {'bos.esagent': '7.3.4.1'})
        self.assertEqual(install, [])
        self.assertIn('prerequisite bos.esagent levels do not satisfy', reject[0])

    def test_none_none_fileset_missing(self):
        install, reject = self._check('bos.esagent NONE NONE', {'bos.rte': '7.2.5.210'})
        self.assertEqual(install, [])
        self.assertEqual(reject, ['IJ60218s3b.261106.epkg.Z: prerequisite missing: bos.esagent'])


class TestRunParser(unittest.TestCase):
    def setUp(self):
        global params, init_results, mock_https, mock_http, mock_ftp
        self.module = mock.Mock()
        self.module.params = params
        self.localpatchserver = ""
        self.localpatchpath = ""
        self.module.debug.return_value = None
        self.results = init_results

        # mocks of what the flrtvc script returns
        with open(mock_https_report, "r") as mock_file:
            mock_https = mock_file.read()
            mock_https = mock_https.split(",")

        with open(mock_http_report, "r") as mock_file:
            mock_http = mock_file.read()
            mock_http = mock_http.split(",")

        with open(mock_ftp_report, "r") as mock_file:
            mock_ftp = mock_file.read()
            mock_ftp = mock_ftp.split(",")

    def test_http_to_ftp(self):
        self.module.params['protocol'] = "ftp"
        flrtvc.module = self.module
        flrtvc.results = self.results
        flrtvc.results['meta'].update({'report': mock_http})
        flrtvc.run_parser(flrtvc.results['meta']['report'], self.localpatchserver, self.localpatchpath)
        self.assertTrue(_check_protocol('ftp', flrtvc.results['meta']['parse']))

    def test_http_to_https(self):
        self.module.params['protocol'] = "https"
        flrtvc.module = self.module
        flrtvc.results = self.results
        flrtvc.results['meta'].update({'report': mock_http})
        flrtvc.run_parser(flrtvc.results['meta']['report'], self.localpatchserver, self.localpatchpath)
        self.assertTrue(_check_protocol('https', flrtvc.results['meta']['parse']))

    def test_ftp_to_http(self):
        self.module.params['protocol'] = "http"
        flrtvc.module = self.module
        flrtvc.results = self.results
        flrtvc.results['meta'].update({'report': mock_ftp})
        flrtvc.run_parser(flrtvc.results['meta']['report'], self.localpatchserver, self.localpatchpath)
        self.assertTrue(_check_protocol('http', flrtvc.results['meta']['parse']))

    def test_ftp_to_https(self):
        self.module.params['protocol'] = "https"
        flrtvc.module = self.module
        flrtvc.results = self.results
        flrtvc.results['meta'].update({'report': mock_ftp})
        flrtvc.run_parser(flrtvc.results['meta']['report'], self.localpatchserver, self.localpatchpath)
        self.assertTrue(_check_protocol('https', flrtvc.results['meta']['parse']))

    def test_https_to_ftp(self):
        self.module.params['protocol'] = "ftp"
        flrtvc.module = self.module
        flrtvc.results = self.results
        flrtvc.results['meta'].update({'report': mock_https})
        flrtvc.run_parser(flrtvc.results['meta']['report'], self.localpatchserver, self.localpatchpath)
        self.assertTrue(_check_protocol('ftp', flrtvc.results['meta']['parse']))

    def test_https_to_http(self):
        self.module.params['protocol'] = "http"
        flrtvc.module = self.module
        flrtvc.results = self.results
        flrtvc.results['meta'].update({'report': mock_https})
        flrtvc.run_parser(flrtvc.results['meta']['report'], self.localpatchserver, self.localpatchpath)
        self.assertTrue(_check_protocol('http', flrtvc.results['meta']['parse']))


EMGR_LV3 = """EFIX ID:            1
EFIX LABEL:         IJ1
   LOCATION:          /usr/sbin/tcpdump
   PACKAGE:           bos.net.tcp.client
EFIX ID:            2
EFIX LABEL:         IJ2
   LOCATION:          /usr/bin/other
   PACKAGE:           bos.other
"""

LSLPP = """bos.net:bos.net.tcp.client:7.3.1.0: : :C: :TCP client
bos.other:bos.other:7.3.0.0: : :C: :Other
"""


def epkg_info(label, location, prereq_min='7.3.1.0', prereq_max='7.3.1.9'):
    return (f"LABEL:            {label}\n"
            "PACKAGING DATE:   Mon Oct  9 09:35:09 CDT 2017\n"
            "   PACKAGE:       bos.net.tcp.client\n"
            f"   LOCATION:      {location}\n"
            f"bos.net.tcp.client {prereq_min} {prereq_max}\n")


class TestBlockingEfix(unittest.TestCase):
    def setUp(self):
        self.module = mock.Mock()
        self.module.debug.return_value = None
        flrtvc.module = self.module
        flrtvc.results = {'changed': False, 'msg': '', 'meta': {'messages': []}}
        flrtvc.THRDS.clear()
        self.tmp = tempfile.mkdtemp()
        flrtvc.workdir = self.tmp
        with open(os.path.join(self.tmp, 'lslpp.txt'), 'w') as f:
            f.write(LSLPP)
        with open(os.path.join(self.tmp, 'emgr.txt'), 'w') as f:
            f.write(EMGR_LV3)
        self.efixes = flrtvc.parse_emgr()
        self.lpps = flrtvc.parse_lpps_info()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_remove_efix_labels(self):
        out = "ID  LABEL  OPERATION  RESULT\n1   IJ1    REMOVE     SUCCESS\n"
        self.module.run_command.return_value = (0, out, '')
        self.assertTrue(flrtvc.remove_efix_labels(['IJ1']))
        self.assertEqual(flrtvc.results['meta']['removed_efixes'], ['IJ1'])
        self.assertTrue(flrtvc.results['changed'])

    def test_remove_efix_labels_failure(self):
        self.module.run_command.return_value = (0, "1   IJ1    REMOVE     FAILURE\n", '')
        self.assertFalse(flrtvc.remove_efix_labels(['IJ1']))
        self.assertNotIn('removed_efixes', flrtvc.results['meta'])
        self.assertFalse(flrtvc.results['changed'])

    def test_get_installp_filesets(self):
        out = "#Package:Fileset:Level\nbos.net:bos.net.tcp.client:7.3.1.2:x\n"
        self.module.run_command.return_value = (0, out, '')
        self.assertEqual(flrtvc.get_installp_filesets('/d'), {'bos.net.tcp.client': '7.3.1.2'})

    def test_installp_blocker_newer_level(self):
        with mock.patch.object(flrtvc, 'get_installp_filesets', return_value={'bos.net.tcp.client': '7.3.1.2'}):
            self.assertEqual(flrtvc.find_installp_blockers(['/d'], self.efixes, self.lpps), {'IJ1'})

    def test_installp_no_blocker_same_level(self):
        # update already applied: efix on that fileset does not block anything
        with mock.patch.object(flrtvc, 'get_installp_filesets', return_value={'bos.net.tcp.client': '7.3.1.0'}):
            self.assertEqual(flrtvc.find_installp_blockers(['/d'], self.efixes, self.lpps), set())

    def test_installp_no_blocker_fileset_not_installed(self):
        with mock.patch.object(flrtvc, 'get_installp_filesets', return_value={'x.y': '9.9.9.9'}):
            self.assertEqual(flrtvc.find_installp_blockers(['/d'], self.efixes, self.lpps), set())

    def test_check_epkgs_collects_only_locking_efix(self):
        self.module.run_command.return_value = (0, epkg_info('IJ9', '/usr/sbin/tcpdump'), '')
        blockers = set()
        check, reject = flrtvc.check_epkgs(['/x/IJ9.epkg.Z'], self.lpps, self.efixes, blockers)
        self.assertEqual(blockers, {'IJ1'})
        self.assertEqual(check, [])
        self.assertEqual(len(reject), 1)

    def test_check_epkgs_prereq_failure_not_blocker(self):
        # epkg not installable anyway: its locking efix must not be removed
        self.module.run_command.return_value = (0, epkg_info('IJ9', '/usr/sbin/tcpdump', '7.3.2.0', '7.3.2.9'), '')
        blockers = set()
        flrtvc.check_epkgs(['/x/IJ9.epkg.Z'], self.lpps, self.efixes, blockers)
        self.assertEqual(blockers, set())

    def test_check_epkgs_unlocked_no_blocker(self):
        self.module.run_command.return_value = (0, epkg_info('IJ9', '/usr/lib/free'), '')
        blockers = set()
        check, reject = flrtvc.check_epkgs(['/x/IJ9.epkg.Z'], self.lpps, self.efixes, blockers)
        self.assertEqual(blockers, set())
        self.assertEqual(check, ['/x/IJ9.epkg.Z'])

    def test_remove_blocking_efix_nothing(self):
        self.assertTrue(flrtvc.remove_blocking_efix(set()))
        self.module.run_command.assert_not_called()

    def test_remove_blocking_efix_end_to_end(self):
        """IJ1 blocks IJ9: only IJ1 is removed, IJ2 kept, IJ9 accepted after recheck."""
        state = {'emgr': EMGR_LV3}
        calls = []

        def run_command(cmd, **kwargs):
            calls.append(cmd)
            if isinstance(cmd, list) and cmd[:2] == ['/usr/sbin/emgr', '-r']:
                # IJ1 is gone, only IJ2 remains installed
                state['emgr'] = 'EFIX ID:            2' + EMGR_LV3.split('EFIX ID:            2')[1]
                return (0, f"1   {cmd[-1]}    REMOVE     SUCCESS\n", '')
            if isinstance(cmd, list) and cmd == ['/usr/sbin/emgr', '-lv3']:
                return (0, state['emgr'], '')
            return (0, epkg_info('IJ9', '/usr/sbin/tcpdump'), '')

        self.module.run_command.side_effect = run_command
        flrtvc.results['meta']['download'] = ['/x/IJ9.epkg.Z']
        flrtvc.results['meta']['check'] = []
        flrtvc.results['meta']['reject'] = ['IJ9.epkg.Z: installed efix IJ1 is locking /usr/sbin/tcpdump']

        self.assertTrue(flrtvc.remove_blocking_efix({'IJ1'}))
        removes = [c for c in calls if isinstance(c, list) and c[:2] == ['/usr/sbin/emgr', '-r']]
        self.assertEqual(removes, [['/usr/sbin/emgr', '-r', '-L', 'IJ1']])
        self.assertEqual(flrtvc.results['meta']['removed_efixes'], ['IJ1'])
        self.assertEqual(flrtvc.results['meta']['check'], ['/x/IJ9.epkg.Z'])
        self.assertEqual(flrtvc.results['meta']['reject'], [])


class TestRunFlrtvcForceScope(unittest.TestCase):
    def setUp(self):
        flrtvc.module = mock.Mock()
        flrtvc.results = {'changed': False, 'msg': '', 'meta': {'messages': []}}
        flrtvc.workdir = '/nonexistent_dir_for_test'

    def _run(self, force, scope):
        with mock.patch.object(flrtvc, 'remove_efix') as rm, \
                mock.patch.object(flrtvc, 'run_lslpp'), \
                mock.patch.object(flrtvc, 'run_emgr'), \
                mock.patch.object(flrtvc, 'wait_all'), \
                mock.patch.object(flrtvc.time, 'sleep'):
            flrtvc.run_flrtvc('/bin/flrtvc.ksh', {}, force, scope)
        return rm

    def test_force_all_removes_everything_up_front(self):
        self.assertTrue(self._run(True, 'all').called)

    def test_force_blocking_does_not_remove_up_front(self):
        self.assertFalse(self._run(True, 'blocking').called)

    def test_no_force_never_removes(self):
        self.assertFalse(self._run(False, 'all').called)


def _tar_bytes(files):
    """Build an uncompressed tar archive in memory from a {name: bytes} dict"""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w') as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def _installp_ld(cmd, use_unsafe_shell=False):
    """run_command mock: installp -ld lists filesets for a directory holding a file that is not a tar"""
    if cmd[0] == '/usr/bin/oslevel':
        return 0, '7300-04-01-2546\n', ''
    if cmd[:2] == ['/usr/sbin/installp', '-ld']:
        images = [f for f in os.listdir(cmd[2])
                  if os.path.isfile(os.path.join(cmd[2], f)) and not f.endswith(('.tar', '.tar.Z', '.asc', '.sig'))]
        if images:
            return 0, '  Fileset Name                Level\n', ''
    return 1, '', ''


class TestRunDownloaderNestedTar(unittest.TestCase):
    """Efixes inside nested tars (e.g. aix_vios_advisory2.tar) must be found"""

    def setUp(self):
        self.work = tempfile.mkdtemp()

        def run_command(cmd, use_unsafe_shell=False):
            if cmd[0] == '/usr/bin/oslevel':
                return 0, '7200-05-10-2520\n', ''
            return 1, '', ''  # installp -ld: no installp filesets

        self.module = mock.Mock()
        self.module.run_command.side_effect = run_command
        flrtvc.module = self.module
        flrtvc.results = {'changed': False, 'msg': '', 'meta': {'messages': []}}

    def tearDown(self):
        shutil.rmtree(self.work)

    def _run(self, urls):
        # download() keeps files that already exist, so no network access is done
        with mock.patch.object(flrtvc, 'parse_lpps_info', return_value={}), \
                mock.patch.object(flrtvc, 'parse_emgr', return_value={}), \
                mock.patch.object(flrtvc, 'check_epkgs', side_effect=lambda epkgs, lpps, efixes, blockers=None: (list(epkgs), [])):
            flrtvc.run_downloader(urls, self.work, resize_fs=False)
        return flrtvc.results['meta']

    def test_nested_tar_epkgs(self):
        nested = {
            'advisory/Advisory.asc': b'advisory',
            'advisory/esagent.tar': _tar_bytes({'esagent/IJ00001s3a.261106.epkg.Z': b'efix',
                                                'esagent/IJ00001s3a.261106.epkg.Z.sig': b'sig'}),
            'advisory/nfs4.tar': _tar_bytes({'nfs4/IJ00002s3a.261106.epkg.Z': b'efix'}),
        }
        with open(os.path.join(self.work, 'advisory.tar'), 'wb') as f:
            f.write(_tar_bytes(nested))
        with open(os.path.join(self.work, 'lib_fix1.tar'), 'wb') as f:
            f.write(_tar_bytes({'lib_fix1/IJ00003m1a.261028.epkg.Z': b'efix'}))

        meta = self._run(['https://aix.software.ibm.com/aix/efixes/security/advisory.tar',
                          'https://aix.software.ibm.com/aix/efixes/security/lib_fix1.tar'])

        tar_dir = os.path.join(self.work, 'tardir')
        self.assertEqual(sorted(meta['discover']), ['advisory/esagent/IJ00001s3a.261106.epkg.Z',
                                                    'advisory/nfs4/IJ00002s3a.261106.epkg.Z',
                                                    'lib_fix1/IJ00003m1a.261028.epkg.Z'])
        self.assertEqual(sorted(meta['download']), [
            os.path.join(tar_dir, 'advisory', 'esagent', 'IJ00001s3a.261106.epkg.Z'),
            os.path.join(tar_dir, 'advisory', 'nfs4', 'IJ00002s3a.261106.epkg.Z'),
            os.path.join(tar_dir, 'lib_fix1', 'IJ00003m1a.261028.epkg.Z')])
        self.assertEqual(meta['installp'], [])

    def test_epkg_listed_once(self):
        # an efix that the top-level tar already lists must not be added twice
        with open(os.path.join(self.work, 'deep_fix1.tar'), 'wb') as f:
            f.write(_tar_bytes({'deep_fix1/sub/IJ00004m1a.261028.epkg.Z': b'efix'}))

        meta = self._run(['https://aix.software.ibm.com/aix/efixes/security/deep_fix1.tar'])

        self.assertEqual(meta['discover'], ['deep_fix1/sub/IJ00004m1a.261028.epkg.Z'])
        self.assertEqual(len(meta['download']), 1)


def _emgr_d(label, pkg_date, fileset, prereq_lines, files=None):
    """Build the 'emgr -dXv3 | grep -p -e PREREQ -e PACKAG' output of an efix"""
    files = files or [f'/usr/{label}/file']
    return (f"LABEL:            {label}\n"
            f"PACKAGING DATE:   {pkg_date}\n"
            "PRE-REQUISITES:   yes\n"
            + ''.join(f"   LOCATION:      {f}\n   PACKAGE:       {fileset}\n" for f in files)
            + "\n"
            "+-----------------------------------------------------------------------------+\n"
            'Displaying Configuration File "PREREQ"\n'
            "+-----------------------------------------------------------------------------+\n"
            + ''.join(f"{line}\n" for line in prereq_lines))


def _lpps(**levels):
    """{fileset: level} -> the dict returned by parse_lpps_info()"""
    return {fs.replace('_', '.'): {'str': lvl, 'int': [int(x) for x in lvl.split('.')]} for fs, lvl in levels.items()}


class TestCheckEpkgsInstalled(unittest.TestCase):
    """Second run of aix_vios_advisory2: efixes installed by the first run are found again"""

    ESA_FILES = ['/usr/esa/bin/fileupload', '/usr/esa/sbin/sa_snap']
    OS_FILES = ['/usr/bin/awk', '/usr/bin/ftp']

    def setUp(self):
        self.emgr = {}
        flrtvc.results = {'changed': False, 'msg': '', 'meta': {'messages': []}}
        self.module = mock.Mock()
        self.module.run_command.side_effect = lambda cmd, use_unsafe_shell=False: \
            (0, self.emgr[cmd.split(' -e ')[1].split(' ')[0]], '')
        flrtvc.module = self.module
        self.lpps = _lpps(bos_esagent='7.3.4.2', bos_net_tcp_ftp='7.3.4.1')
        # what emgr -l reports after the first run
        self.installed = {
            'IJ60218s3b': {'files': {f: f for f in self.ESA_FILES}, 'packages': {'bos.esagent': 'bos.esagent'}},
            'IJ60818s2a': {'files': {f: f for f in self.OS_FILES}, 'packages': {'bos.net.tcp.ftp': 'bos.net.tcp.ftp'}},
        }
        esa = {'IJ60218s3b': ('Fri Nov  6 12:05:30 CST 2026', '7.3.4.2', self.ESA_FILES),
               'IJ60222seb': ('Fri Nov  6 11:39:38 CST 2026', '7.2.5.201', self.ESA_FILES),
               'IJ60875s5b': ('Fri Nov  6 10:47:03 CST 2026', '7.3.2.1', self.ESA_FILES[1:]),
               'IJ60876s3b': ('Fri Nov  6 10:54:19 CST 2026', '7.3.3.1', self.ESA_FILES[1:])}
        for label, (date, lvl, files) in esa.items():
            self.emgr[label] = _emgr_d(label, date, 'bos.esagent', [f'bos.esagent {lvl} {lvl} PREREQ'], files)
        self.emgr['IJ60818s2a'] = _emgr_d('IJ60818s2a', 'Mon Nov  9 05:10:09 CST 2026', 'bos.net.tcp.ftp',
                                          ['bos.net.tcp.ftp 7.3.4.1 7.3.4.1'], self.OS_FILES)

    def test_installed_efixes_not_blockers(self):
        blockers = set()
        check, reject = flrtvc.check_epkgs(list(self.emgr), self.lpps, self.installed, blockers)
        self.assertEqual(check, [])
        self.assertEqual(blockers, set())
        self.assertIn('IJ60218s3b: efix IJ60218s3b is already installed', reject)
        self.assertIn('IJ60818s2a: efix IJ60818s2a is already installed', reject)
        self.assertFalse(any('is locking' in m for m in flrtvc.results['meta']['messages']))

    def test_first_run_unchanged(self):
        # nothing installed yet: same result as before the fix
        blockers = set()
        check, reject = flrtvc.check_epkgs(list(self.emgr), self.lpps, {}, blockers)
        self.assertEqual(sorted(check), ['IJ60218s3b', 'IJ60818s2a'])
        self.assertEqual(blockers, set())

    def test_real_blocker_still_found(self):
        # an older efix on the same files, under another label, still blocks and is reported
        older = {'IJ59999s1a': {'files': {'/usr/bin/awk': '/usr/bin/awk'}, 'packages': {'bos.rte.shell': 'bos.rte.shell'}}}
        blockers = set()
        check, reject = flrtvc.check_epkgs(['IJ60818s2a'], self.lpps, older, blockers)
        self.assertEqual(check, [])
        self.assertEqual(blockers, {'IJ59999s1a'})


class TestRunDownloaderStaleTardir(TestRunDownloaderNestedTar):
    """tardir is kept between runs (clean: false): only the content of this run's tars is used"""

    # reuse the setUp and helpers only, the parent tests run once in their own class
    test_nested_tar_epkgs = None
    test_epkg_listed_once = None

    def _write_tar(self, name, files):
        with open(os.path.join(self.work, name), 'wb') as f:
            f.write(_tar_bytes(files))

    def _new_run(self):
        flrtvc.results = {'changed': False, 'msg': '', 'meta': {'messages': []}}

    def test_stale_nested_efix_ignored(self):
        self._write_tar('advA.tar', {'advA/Advisory.asc': b'a',
                                     'advA/nfs4.tar': _tar_bytes({'nfs4/IJ00111s3a.261106.epkg.Z': b'e'})})
        meta = self._run(['https://aix.software.ibm.com/aix/efixes/security/advA.tar'])
        self.assertEqual(meta['discover'], ['advA/nfs4/IJ00111s3a.261106.epkg.Z'])

        # second run: the report only lists fixB, advA is left in tardir
        self._new_run()
        self._write_tar('fixB.tar', {'fixB/IJ00222m1a.261028.epkg.Z': b'e'})
        meta = self._run(['https://aix.software.ibm.com/aix/efixes/security/fixB.tar'])
        self.assertEqual(meta['discover'], ['fixB/IJ00222m1a.261028.epkg.Z'])
        self.assertEqual(meta['download'], [os.path.join(self.work, 'tardir', 'fixB', 'IJ00222m1a.261028.epkg.Z')])

    def test_stale_installp_dir_ignored(self):
        self.module.run_command.side_effect = _installp_ld

        self._write_tar('perl_fix15.tar', {'perl_fix15/perl_53829.tar': _tar_bytes({'perl_53829/perl.rte': b'i'})})
        meta = self._run(['https://aix.software.ibm.com/aix/efixes/security/perl_fix15.tar'])
        self.assertEqual(meta['installp'], [os.path.join(self.work, 'tardir', 'perl_fix15', 'perl_53829')])

        self._new_run()
        self._write_tar('perl_fix16.tar', {'perl_fix16/perl_538210.tar': _tar_bytes({'perl_538210/perl.rte': b'i'})})
        meta = self._run(['https://aix.software.ibm.com/aix/efixes/security/perl_fix16.tar'])
        self.assertEqual(meta['installp'], [os.path.join(self.work, 'tardir', 'perl_fix16', 'perl_538210')])

    def test_several_tars_same_run(self):
        # all the tars of one run are still processed
        self._write_tar('fixA.tar', {'fixA/IJ00001m1a.261028.epkg.Z': b'e'})
        self._write_tar('advB.tar', {'advB/x.tar': _tar_bytes({'x/IJ00002s3a.261106.epkg.Z': b'e'})})
        meta = self._run(['https://aix.software.ibm.com/aix/efixes/security/fixA.tar',
                          'https://aix.software.ibm.com/aix/efixes/security/advB.tar'])
        self.assertEqual(sorted(meta['discover']), ['advB/x/IJ00002s3a.261106.epkg.Z', 'fixA/IJ00001m1a.261028.epkg.Z'])

    def test_tar_with_dot_prefix(self):
        # members stored as ./name/... are mapped to the same top level directory
        self._write_tar('advC.tar', {'./advC/n.tar': _tar_bytes({'n/IJ00003s3a.261106.epkg.Z': b'e'})})
        meta = self._run(['https://aix.software.ibm.com/aix/efixes/security/advC.tar'])
        self.assertEqual(meta['discover'], ['advC/n/IJ00003s3a.261106.epkg.Z'])


class TestRunDownloaderTopLevelInstallp(TestRunDownloaderNestedTar):
    """installp images directly in the fix tar, without nested tar (e.g. ntp_tmux_fix15.tar)"""

    test_nested_tar_epkgs = None
    test_epkg_listed_once = None

    def test_top_level_installp(self):
        self.module.run_command.side_effect = _installp_ld
        with open(os.path.join(self.work, 'ntp_tmux_fix15.tar'), 'wb') as f:
            f.write(_tar_bytes({'ntp_tmux_fix15/Advisory.asc': b'a',
                                'ntp_tmux_fix15/Advisory.asc.sig': b's',
                                'ntp_tmux_fix15/ntp.rte.7.2': b'i',
                                'ntp_tmux_fix15/ntp.rte.7.3': b'i',
                                'ntp_tmux_fix15/tmux.rte.3.5.1.1': b'i'}))

        meta = self._run(['https://aix.software.ibm.com/aix/efixes/security/ntp_tmux_fix15.tar'])

        self.assertEqual(meta['discover'], [])
        self.assertEqual(meta['installp'], [os.path.join(self.work, 'tardir', 'ntp_tmux_fix15')])

    def test_efix_only_tar_not_installp(self):
        self.module.run_command.side_effect = _installp_ld
        with open(os.path.join(self.work, 'lib_fix1.tar'), 'wb') as f:
            f.write(_tar_bytes({'lib_fix1/IJ00003m1a.261028.epkg.Z': b'efix'}))
        # an efix is not an installp image
        with mock.patch.object(flrtvc, 'has_installp', return_value=False) as has_installp:
            meta = self._run(['https://aix.software.ibm.com/aix/efixes/security/lib_fix1.tar'])
        has_installp.assert_called_once_with(os.path.join(self.work, 'tardir', 'lib_fix1'))
        self.assertEqual(meta['installp'], [])


INSTALLP_L_FIX15 = """#Package Name:Fileset Name:Level:I/U Q:Content:...
ntp:ntp.rte:7.4.2.8173::I:C:::::N:NTP Network Time Protocol::::0::
ntp:ntp.rte:73.4.2.8173::I:C:::::N:NTP Network Time Protocol::::0::
tmux:tmux.rte:3.5.1.1::I:C:::::N:A terminal multiplexer::::0::
"""

PREVIEW_OK = """SUCCESSES
---------
  ntp.rte 73.4.2.8173

  1 Total to be installed
"""

PREVIEW_FAIL = """FAILURES
--------
  Filesets listed in this section failed pre-installation verification
  ntp.rte 73.4.2.8173                       # NTP Network Time Protocol
    Requisite failure: bos.net.tcp.client_core 7.3.0.0
"""


class TestRunInstallp(unittest.TestCase):
    """Only installed filesets are updated, with the highest level that passes the preview"""

    DIR = '/w/tardir/ntp_tmux_fix15'

    def setUp(self):
        self.module = mock.Mock()
        flrtvc.module = self.module
        flrtvc.results = {'changed': False, 'msg': '', 'meta': {'messages': []}}
        self.failing = set()  # levels whose preview fails
        self.calls = []

        def run_command(cmd, use_unsafe_shell=False):
            self.calls.append(cmd)
            if cmd[:3] == ['/usr/sbin/installp', '-L', '-d']:
                return 0, INSTALLP_L_FIX15, ''
            if '-p' in cmd:
                if cmd[-1] in self.failing:
                    return 1, PREVIEW_FAIL, ''
                return 0, PREVIEW_OK, ''
            return 0, 'Installation Summary\n', ''
        self.module.run_command.side_effect = run_command

    def _installs(self):
        return [c for c in self.calls if c[:2] == ['/usr/sbin/installp', '-acgXY'] and '-p' not in c]

    def test_list_installp_levels(self):
        self.assertEqual(flrtvc.list_installp_levels(self.DIR),
                         {'ntp.rte': ['73.4.2.8173', '7.4.2.8173'], 'tmux.rte': ['3.5.1.1']})
        self.assertEqual(flrtvc.get_installp_filesets(self.DIR),
                         {'ntp.rte': '73.4.2.8173', 'tmux.rte': '3.5.1.1'})

    def test_aix73_without_tmux(self):
        flrtvc.run_installp(self.DIR, _lpps(ntp_rte='7.4.2.8172'))
        self.assertEqual(self._installs(), [['/usr/sbin/installp', '-acgXY', '-d', self.DIR, 'ntp.rte', '73.4.2.8173']])
        self.assertTrue(flrtvc.results['changed'])

    def test_aix73_with_tmux(self):
        flrtvc.run_installp(self.DIR, _lpps(ntp_rte='73.4.2.8172', tmux_rte='3.5.1.0'))
        self.assertEqual(self._installs(), [['/usr/sbin/installp', '-acgXY', '-d', self.DIR,
                                             'ntp.rte', '73.4.2.8173', 'tmux.rte', '3.5.1.1']])

    def test_aix72_falls_back_to_lower_level(self):
        self.failing = {'73.4.2.8173'}
        flrtvc.run_installp(self.DIR, _lpps(ntp_rte='7.4.2.8172'))
        self.assertEqual(self._installs(), [['/usr/sbin/installp', '-acgXY', '-d', self.DIR, 'ntp.rte', '7.4.2.8173']])
        self.assertEqual(flrtvc.results['meta']['messages'], [])

    def test_up_to_date(self):
        flrtvc.run_installp(self.DIR, _lpps(ntp_rte='73.4.2.8173'))
        self.assertEqual(self._installs(), [])
        self.assertFalse(flrtvc.results['changed'])

    def test_all_levels_fail(self):
        self.failing = {'73.4.2.8173', '3.5.1.1'}
        flrtvc.run_installp(self.DIR, _lpps(ntp_rte='73.4.2.8172', tmux_rte='3.5.1.0'))
        # ntp.rte 7.4.2.8173 is lower than the installed 73.4.2.8172: never tried
        self.assertNotIn('7.4.2.8173', [c[-1] for c in self.calls])
        self.assertEqual(self._installs(), [])
        self.assertEqual(len(flrtvc.results['meta']['messages']), 2)
        self.assertFalse(flrtvc.results['changed'])
