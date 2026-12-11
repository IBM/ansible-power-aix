# -*- coding: utf-8 -*-
# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import unittest
from unittest import mock
from unittest.mock import patch
import copy

from ansible_collections.ibm.power_aix.plugins.modules import nslookup

from .common.utils import (
    AnsibleExitJson, AnsibleFailJson, exit_json, fail_json, rootdir
)

NSLOOKUP_PATH = "/usr/bin/nslookup"

# Base params template used in setUp (copied per-test to avoid bleed)
base_params = {
    "name": "ibm.com",
    "server": None,
    "query_type": None,
    "query_class": None,
    "domain": None,
    "port": None,
    "timeout": None,
    "retry": None,
    "recurse": None,
    "search": None,
    "vc": None,
    "fail": None,
    "debug": False,
    "d2": False,
}

sample_a_output = (
    "Server:\t\t9.0.0.1\n"
    "Address:\t9.0.0.1#53\n"
    "\n"
    "Non-authoritative answer:\n"
    "Name:\tibm.com\n"
    "Address: 104.67.152.5\n"
    "Name:\tibm.com\n"
    "Address: 2600:1406:3a00::b81f\n"
    "\n"
)

sample_mx_output = (
    "Server:\t\t9.0.0.1\n"
    "Address:\t9.0.0.1#53\n"
    "\n"
    "ibm.com\tmail exchanger = 10 mx0a-001b2d01.pphosted.com.\n"
    "ibm.com\tmail exchanger = 10 mx0b-001b2d01.pphosted.com.\n"
    "\n"
    "Authoritative answers can be found from:\n"
    "ibm.com\tnameserver = ns1-99.akam.net.\n"
    "ns1-99.akam.net\tinternet address = 193.108.91.99\n"
)


class TestValidateParams(unittest.TestCase):
    def setUp(self):
        self.module = mock.Mock()
        self.module.params = copy.deepcopy(base_params)
        self.module.fail_json = fail_json

    def test_valid_params(self):
        self.module.params.update({
            "server": "2001:db8::1",
            "domain": "_ldap._tcp.example.com.",
            "port": 53,
            "timeout": 1,
            "retry": 0,
        })
        nslookup.validate_params(self.module)

    def test_name_starting_with_hyphen(self):
        self.module.params["name"] = "-debug"
        with self.assertRaises(AnsibleFailJson) as cm:
            nslookup.validate_params(self.module)
        self.assertIn("Invalid value '-debug' for 'name'", cm.exception.args[0]["msg"])

    def test_name_with_shell_characters(self):
        for value in ["ibm.com; rm -rf /", "ibm.com && id", "$(id)", "a b", "ibm.com|cat", ""]:
            self.module.params["name"] = value
            with self.assertRaises(AnsibleFailJson):
                nslookup.validate_params(self.module)

    def test_name_too_long(self):
        self.module.params["name"] = "a" * 256
        with self.assertRaises(AnsibleFailJson):
            nslookup.validate_params(self.module)

    def test_invalid_server(self):
        self.module.params["server"] = "-port=99"
        with self.assertRaises(AnsibleFailJson) as cm:
            nslookup.validate_params(self.module)
        self.assertIn("'server'", cm.exception.args[0]["msg"])

    def test_invalid_domain(self):
        self.module.params["domain"] = "ex ample.com"
        with self.assertRaises(AnsibleFailJson) as cm:
            nslookup.validate_params(self.module)
        self.assertIn("'domain'", cm.exception.args[0]["msg"])

    def test_invalid_port(self):
        for port in [0, 65536, -1]:
            self.module.params["port"] = port
            with self.assertRaises(AnsibleFailJson) as cm:
                nslookup.validate_params(self.module)
            self.assertIn("Value of 'port' should be between 1-65535", cm.exception.args[0]["msg"])

    def test_invalid_timeout(self):
        self.module.params["timeout"] = 0
        with self.assertRaises(AnsibleFailJson) as cm:
            nslookup.validate_params(self.module)
        self.assertIn("Value of 'timeout' should be greater than 0", cm.exception.args[0]["msg"])

    def test_invalid_retry(self):
        self.module.params["retry"] = -1
        with self.assertRaises(AnsibleFailJson) as cm:
            nslookup.validate_params(self.module)
        self.assertIn("Value of 'retry' should not be negative", cm.exception.args[0]["msg"])


class TestBuildCommand(unittest.TestCase):
    def setUp(self):
        self.module = mock.Mock()
        self.module.params = copy.deepcopy(base_params)

    def test_default_command(self):
        cmd = nslookup.build_nslookup_command(self.module, NSLOOKUP_PATH)
        self.assertEqual(cmd, [NSLOOKUP_PATH, "ibm.com"])

    def test_server_is_last_argument(self):
        self.module.params["server"] = "8.8.8.8"
        cmd = nslookup.build_nslookup_command(self.module, NSLOOKUP_PATH)
        self.assertEqual(cmd, [NSLOOKUP_PATH, "ibm.com", "8.8.8.8"])

    def test_all_options(self):
        self.module.params.update({
            "server": "8.8.8.8",
            "query_type": "MX",
            "query_class": "IN",
            "domain": "example.com",
            "port": 5353,
            "timeout": 10,
            "retry": 3,
            "recurse": True,
            "search": True,
            "vc": True,
            "fail": True,
            "debug": True,
            "d2": True,
        })
        cmd = nslookup.build_nslookup_command(self.module, NSLOOKUP_PATH)
        self.assertEqual(cmd, [
            NSLOOKUP_PATH, "-querytype=MX", "-class=IN", "-domain=example.com",
            "-port=5353", "-timeout=10", "-retry=3", "-recurse", "-search",
            "-vc", "-fail", "-debug", "-d2", "ibm.com", "8.8.8.8",
        ])

    def test_negated_toggle_options(self):
        self.module.params.update({"recurse": False, "search": False, "vc": False, "fail": False})
        cmd = nslookup.build_nslookup_command(self.module, NSLOOKUP_PATH)
        self.assertEqual(cmd, [NSLOOKUP_PATH, "-norecurse", "-nosearch", "-novc", "-nofail", "ibm.com"])

    def test_zero_values_are_added(self):
        self.module.params["retry"] = 0
        cmd = nslookup.build_nslookup_command(self.module, NSLOOKUP_PATH)
        self.assertEqual(cmd, [NSLOOKUP_PATH, "-retry=0", "ibm.com"])


class TestParseOutput(unittest.TestCase):
    def test_parse_a_records(self):
        info = nslookup.parse_nslookup_output(sample_a_output)
        self.assertEqual(info["server"], "9.0.0.1")
        self.assertEqual(info["server_address"], "9.0.0.1#53")
        self.assertFalse(info["authoritative"])
        self.assertEqual(info["addresses"], [
            {"name": "ibm.com", "address": "104.67.152.5"},
            {"name": "ibm.com", "address": "2600:1406:3a00::b81f"},
        ])
        self.assertEqual(info["records"], [])

    def test_parse_mx_records(self):
        info = nslookup.parse_nslookup_output(sample_mx_output)
        self.assertTrue(info["authoritative"])
        self.assertEqual(info["addresses"], [])
        self.assertEqual(len(info["records"]), 2)
        self.assertEqual(info["records"][0], {
            "name": "ibm.com",
            "record": "mail exchanger",
            "value": "10 mx0a-001b2d01.pphosted.com.",
        })
        self.assertEqual(info["authoritative_servers"], [
            "ibm.com\tnameserver = ns1-99.akam.net.",
            "ns1-99.akam.net\tinternet address = 193.108.91.99",
        ])

    def test_parse_ptr_record(self):
        stdout = (
            "Server:\t\t9.0.0.1\n"
            "Address:\t9.0.0.1#53\n"
            "\n"
            "Non-authoritative answer:\n"
            "8.8.8.8.in-addr.arpa\tname = dns.google.\n"
        )
        info = nslookup.parse_nslookup_output(stdout)
        self.assertEqual(info["records"], [
            {"name": "8.8.8.8.in-addr.arpa", "record": "name", "value": "dns.google."},
        ])

    def test_parse_ptr_record_without_server_header(self):
        # A reverse lookup with the default name server prints no "Server:" header
        stdout = (
            "8.8.8.8.in-addr.arpa\tname = dns.google.\n"
            "\n"
            "Authoritative answers can be found from:\n"
            "in-addr.arpa\tnameserver = a.in-addr-servers.arpa.\n"
        )
        info = nslookup.parse_nslookup_output(stdout)
        self.assertEqual(info["records"], [
            {"name": "8.8.8.8.in-addr.arpa", "record": "name", "value": "dns.google."},
        ])
        self.assertEqual(info["authoritative_servers"], [
            "in-addr.arpa\tnameserver = a.in-addr-servers.arpa.",
        ])

    def test_parse_soa_record(self):
        stdout = (
            "Server:\t\t8.8.8.8\n"
            "Address:\t8.8.8.8#53\n"
            "\n"
            "Non-authoritative answer:\n"
            "ibm.com\n"
            "\torigin = asia3.akam.net\n"
            "\tmail addr = usdnsadm.us.ibm.com\n"
            "\tserial = 2024010101\n"
            "\trefresh = 3600\n"
            "\tretry = 900\n"
            "\texpire = 604800\n"
            "\tminimum = 300\n"
            "\n"
            "Authoritative answers can be found from:\n"
        )
        info = nslookup.parse_nslookup_output(stdout)
        self.assertFalse(info["authoritative"])
        self.assertEqual(info["records"], [
            {"name": "ibm.com", "record": "origin", "value": "asia3.akam.net"},
            {"name": "ibm.com", "record": "mail addr", "value": "usdnsadm.us.ibm.com"},
            {"name": "ibm.com", "record": "serial", "value": "2024010101"},
            {"name": "ibm.com", "record": "refresh", "value": "3600"},
            {"name": "ibm.com", "record": "retry", "value": "900"},
            {"name": "ibm.com", "record": "expire", "value": "604800"},
            {"name": "ibm.com", "record": "minimum", "value": "300"},
        ])

    def test_parse_empty_output(self):
        info = nslookup.parse_nslookup_output("")
        self.assertEqual(info["server"], "")
        self.assertEqual(info["addresses"], [])
        self.assertEqual(info["records"], [])


class TestMain(unittest.TestCase):
    def setUp(self):
        self.module = mock.Mock()
        self.module.params = copy.deepcopy(base_params)
        self.module.fail_json = fail_json
        self.module.exit_json = exit_json
        self.module.get_bin_path.return_value = NSLOOKUP_PATH
        self.module.run_command.return_value = (0, sample_a_output, "")

    @patch(rootdir + "nslookup.AnsibleModule")
    def test_main_success(self, mocked_module):
        mocked_module.return_value = self.module
        with self.assertRaises(AnsibleExitJson) as cm:
            nslookup.main()
        result = cm.exception.args[0]
        self.assertFalse(result["changed"])
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["cmd"], f"{NSLOOKUP_PATH} ibm.com")
        self.assertIn("Successfully ran the following command", result["msg"])
        self.assertEqual(result["nslookup_info"]["addresses"][0]["address"], "104.67.152.5")
        # The command must be passed as a list, so that no shell is used
        self.module.run_command.assert_called_once_with([NSLOOKUP_PATH, "ibm.com"])
        self.module.get_bin_path.assert_called_once_with(
            "nslookup", required=True, opt_dirs=["/opt/freeware/bin"]
        )

    @patch(rootdir + "nslookup.AnsibleModule")
    def test_main_command_failure(self, mocked_module):
        mocked_module.return_value = self.module
        self.module.params["name"] = "doesnotexist.invalid"
        self.module.run_command.return_value = (1, "** server can't find doesnotexist.invalid: NXDOMAIN", "")
        with self.assertRaises(AnsibleFailJson) as cm:
            nslookup.main()
        result = cm.exception.args[0]
        self.assertTrue(result["failed"])
        self.assertFalse(result["changed"])
        self.assertEqual(result["rc"], 1)
        self.assertIn("Following command failed", result["msg"])
        self.assertIn("NXDOMAIN", result["stdout"])
        self.assertNotIn("nslookup_info", result)

    @patch(rootdir + "nslookup.AnsibleModule")
    def test_main_invalid_param_does_not_run_command(self, mocked_module):
        mocked_module.return_value = self.module
        self.module.params["name"] = "-debug"
        with self.assertRaises(AnsibleFailJson):
            nslookup.main()
        self.module.run_command.assert_not_called()


if __name__ == '__main__':
    unittest.main()
