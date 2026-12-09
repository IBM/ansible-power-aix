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


def _tar_bytes(files):
    """Build an uncompressed tar archive in memory from a {name: bytes} dict"""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w') as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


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
                mock.patch.object(flrtvc, 'check_epkgs', side_effect=lambda epkgs, lpps, efixes: (list(epkgs), [])):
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
