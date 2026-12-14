# -*- coding: utf-8 -*-
# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import unittest
from unittest import mock
from unittest.mock import patch
import copy

from ansible_collections.ibm.power_aix.plugins.modules import dig

from .common.utils import (
    AnsibleExitJson, AnsibleFailJson, exit_json, fail_json, rootdir
)

DIG_PATH = "/usr/bin/dig"

# Base params template used in setUp (copied per-test to avoid bleed)
base_params = {
    "name": "ibm.com",
    "reverse_lookup": None,
    "server": None,
    "query_type": None,
    "query_class": None,
    "source_address": None,
    "port": None,
    "key_file": None,
    "ip_version": None,
    "timeout": None,
    "tries": None,
    "retry": None,
    "bufsize": None,
    "edns": None,
    "domain": None,
    "ndots": None,
    "query_options": None,
}

sample_dig_output = """
; <<>> DiG 9.18.19 <<>> -q ibm.com
;; global options: +cmd
;; Got answer:
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 40425
;; flags: qr rd ra; QUERY: 1, ANSWER: 2, AUTHORITY: 1, ADDITIONAL: 1

;; OPT PSEUDOSECTION:
; EDNS: version: 0, flags:; udp: 1232

;; QUESTION SECTION:
;ibm.com.\t\t\tIN\tA

;; ANSWER SECTION:
ibm.com.\t\t300\tIN\tA\t104.67.152.5
ibm.com.\t\t300\tIN\tA\t104.67.152.6

;; AUTHORITY SECTION:
ibm.com.\t\t3600\tIN\tNS\tns1-99.akam.net.

;; ADDITIONAL SECTION:
ns1-99.akam.net.\t3600\tIN\tA\t193.108.91.99

;; Query time: 23 msec
;; SERVER: 9.0.0.1#53(9.0.0.1) (UDP)
;; WHEN: Tue Nov 03 10:00:00 UTC 2026
;; MSG SIZE  rcvd: 98
"""

sample_nxdomain_output = """
; <<>> DiG 9.18.19 <<>> -q doesnotexist.invalid
;; Got answer:
;; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN, id: 1234
;; flags: qr rd ra; QUERY: 1, ANSWER: 0, AUTHORITY: 1, ADDITIONAL: 1

;; AUTHORITY SECTION:
.\t\t\t86400\tIN\tSOA\ta.root-servers.net. nstld.verisign-grs.com. 2026110300 1800 900 604800 86400

;; Query time: 5 msec
;; SERVER: 9.0.0.1#53(9.0.0.1)
;; MSG SIZE  rcvd: 104
"""


class TestValidateParams(unittest.TestCase):
    def setUp(self):
        self.module = mock.Mock()
        self.module.params = copy.deepcopy(base_params)
        self.module.fail_json = fail_json

    def test_valid_params(self):
        self.module.params.update({
            "server": "ns1.example.com",
            "source_address": "::",
            "query_type": "ixfr=2026110300",
            "port": 65535,
            "timeout": 1,
            "tries": 1,
            "retry": 0,
            "bufsize": 0,
            "edns": 255,
            "ndots": 0,
            "domain": "example.com",
        })
        dig.validate_params(self.module)

    def test_root_zone_name(self):
        self.module.params["name"] = "."
        dig.validate_params(self.module)

    def test_name_option_injection(self):
        for value in ["-y", "+trace", "@8.8.8.8", "ibm.com;id", "$(id)", "a b", ""]:
            self.module.params["name"] = value
            with self.assertRaises(AnsibleFailJson):
                dig.validate_params(self.module)

    def test_invalid_server(self):
        self.module.params["server"] = "8.8.8.8 -y hmac:key"
        with self.assertRaises(AnsibleFailJson) as cm:
            dig.validate_params(self.module)
        self.assertIn("'server'", cm.exception.args[0]["msg"])

    def test_invalid_domain(self):
        self.module.params["domain"] = "-example.com"
        with self.assertRaises(AnsibleFailJson) as cm:
            dig.validate_params(self.module)
        self.assertIn("'domain'", cm.exception.args[0]["msg"])

    def test_invalid_reverse_lookup(self):
        self.module.params.update({"name": None, "reverse_lookup": "999.1.1.1"})
        with self.assertRaises(AnsibleFailJson) as cm:
            dig.validate_params(self.module)
        self.assertIn("'reverse_lookup'", cm.exception.args[0]["msg"])

    def test_invalid_source_address(self):
        self.module.params["source_address"] = "myhost"
        with self.assertRaises(AnsibleFailJson) as cm:
            dig.validate_params(self.module)
        self.assertIn("'source_address'", cm.exception.args[0]["msg"])

    def test_invalid_query_type(self):
        for value in ["-x", "MX;id", "ixfr=abc", "A B", "+short"]:
            self.module.params["query_type"] = value
            with self.assertRaises(AnsibleFailJson) as cm:
                dig.validate_params(self.module)
            self.assertIn("'query_type'", cm.exception.args[0]["msg"])

    def test_missing_key_file(self):
        self.module.params["key_file"] = "/nonexistent/tsig.key"
        with patch("os.path.isfile") as mock_isfile:
            mock_isfile.return_value = False
            with self.assertRaises(AnsibleFailJson) as cm:
                dig.validate_params(self.module)
        self.assertIn("does not exist", cm.exception.args[0]["msg"])

    def test_existing_key_file(self):
        self.module.params["key_file"] = "/etc/tsig.key"
        with patch("os.path.isfile") as mock_isfile:
            mock_isfile.return_value = True
            dig.validate_params(self.module)

    def test_out_of_range_values(self):
        cases = [
            ("port", 0, "between 1-65535"),
            ("port", 65536, "between 1-65535"),
            ("timeout", 0, "greater than or equal to 1"),
            ("tries", 0, "greater than or equal to 1"),
            ("retry", -1, "greater than or equal to 0"),
            ("bufsize", 65536, "between 0-65535"),
            ("edns", 256, "between 0-255"),
            ("ndots", -1, "greater than or equal to 0"),
        ]
        for param, value, expected in cases:
            self.module.params = copy.deepcopy(base_params)
            self.module.params[param] = value
            with self.assertRaises(AnsibleFailJson) as cm:
                dig.validate_params(self.module)
            self.assertIn(f"Value of '{param}' should be {expected}", cm.exception.args[0]["msg"])


class TestBuildCommand(unittest.TestCase):
    def setUp(self):
        self.module = mock.Mock()
        self.module.params = copy.deepcopy(base_params)

    def test_default_command(self):
        cmd = dig.build_dig_command(self.module, DIG_PATH)
        self.assertEqual(cmd, [DIG_PATH, "-q", "ibm.com"])

    def test_reverse_lookup(self):
        self.module.params.update({"name": None, "reverse_lookup": "8.8.8.8"})
        cmd = dig.build_dig_command(self.module, DIG_PATH)
        self.assertEqual(cmd, [DIG_PATH, "-x", "8.8.8.8"])

    def test_all_flags(self):
        self.module.params.update({
            "server": "8.8.8.8",
            "source_address": "10.0.0.5",
            "query_class": "IN",
            "key_file": "/etc/tsig.key",
            "port": 5353,
            "query_type": "MX",
            "ip_version": "ipv4",
        })
        cmd = dig.build_dig_command(self.module, DIG_PATH)
        self.assertEqual(cmd, [
            DIG_PATH, "@8.8.8.8", "-b", "10.0.0.5", "-c", "IN", "-k", "/etc/tsig.key",
            "-p", "5353", "-t", "MX", "-4", "-q", "ibm.com",
        ])

    def test_ipv6_transport(self):
        self.module.params["ip_version"] = "ipv6"
        cmd = dig.build_dig_command(self.module, DIG_PATH)
        self.assertEqual(cmd, [DIG_PATH, "-6", "-q", "ibm.com"])

    def test_value_query_options(self):
        self.module.params.update({
            "timeout": 3,
            "tries": 2,
            "retry": 0,
            "bufsize": 4096,
            "edns": 0,
            "ndots": 1,
            "domain": "example.com",
        })
        cmd = dig.build_dig_command(self.module, DIG_PATH)
        self.assertEqual(cmd, [
            DIG_PATH, "-q", "ibm.com", "+time=3", "+tries=2", "+retry=0",
            "+bufsize=4096", "+edns=0", "+ndots=1", "+domain=example.com",
        ])

    def test_bool_query_options(self):
        query_options = {option: None for option in dig.BOOL_QUERY_OPTIONS}
        query_options.update({"tcp": True, "short": True, "recursive": False, "stats": False})
        self.module.params["query_options"] = query_options
        cmd = dig.build_dig_command(self.module, DIG_PATH)
        self.assertEqual(cmd, [DIG_PATH, "-q", "ibm.com", "+tcp", "+norecursive", "+short", "+nostats"])

    def test_all_bool_query_options(self):
        self.module.params["query_options"] = {option: True for option in dig.BOOL_QUERY_OPTIONS}
        cmd = dig.build_dig_command(self.module, DIG_PATH)
        self.assertEqual(cmd[3:], [f"+{option}" for option in dig.BOOL_QUERY_OPTIONS])


class TestParseOutput(unittest.TestCase):
    def test_parse_full_output(self):
        info = dig.parse_dig_output(sample_dig_output)
        self.assertEqual(info["status"], "NOERROR")
        self.assertEqual(info["flags"], ["qr", "rd", "ra"])
        self.assertEqual(info["answer"], [
            {"name": "ibm.com.", "ttl": 300, "class": "IN", "type": "A", "data": "104.67.152.5"},
            {"name": "ibm.com.", "ttl": 300, "class": "IN", "type": "A", "data": "104.67.152.6"},
        ])
        self.assertEqual(info["authority"], [
            {"name": "ibm.com.", "ttl": 3600, "class": "IN", "type": "NS", "data": "ns1-99.akam.net."},
        ])
        self.assertEqual(info["additional"][0]["data"], "193.108.91.99")
        self.assertEqual(info["query_time_msec"], 23)
        self.assertEqual(info["server"], "9.0.0.1#53(9.0.0.1)")
        self.assertEqual(info["msg_size"], 98)
        self.assertEqual(info["short_answer"], [])

    def test_parse_nxdomain_output(self):
        info = dig.parse_dig_output(sample_nxdomain_output)
        self.assertEqual(info["status"], "NXDOMAIN")
        self.assertEqual(info["answer"], [])
        self.assertEqual(info["authority"][0]["type"], "SOA")
        self.assertEqual(
            info["authority"][0]["data"],
            "a.root-servers.net. nstld.verisign-grs.com. 2026110300 1800 900 604800 86400",
        )

    def test_parse_short_output(self):
        info = dig.parse_dig_output("104.67.152.5\n104.67.152.6\n\n", short=True)
        self.assertEqual(info["short_answer"], ["104.67.152.5", "104.67.152.6"])
        self.assertEqual(info["answer"], [])

    def test_parse_record_invalid_line(self):
        self.assertIsNone(dig.parse_record("not a record"))
        self.assertIsNone(dig.parse_record("ibm.com. abc IN A 1.2.3.4"))


class TestMain(unittest.TestCase):
    def setUp(self):
        self.module = mock.Mock()
        self.module.params = copy.deepcopy(base_params)
        self.module.fail_json = fail_json
        self.module.exit_json = exit_json
        self.module.get_bin_path.return_value = DIG_PATH
        self.module.run_command.return_value = (0, sample_dig_output, "")

    @patch(rootdir + "dig.AnsibleModule")
    def test_main_success(self, mocked_module):
        mocked_module.return_value = self.module
        with self.assertRaises(AnsibleExitJson) as cm:
            dig.main()
        result = cm.exception.args[0]
        self.assertFalse(result["changed"])
        self.assertEqual(result["cmd"], f"{DIG_PATH} -q ibm.com")
        self.assertIn("Successfully ran the following command", result["msg"])
        self.assertEqual(result["dig_info"]["status"], "NOERROR")
        self.assertEqual(len(result["dig_info"]["answer"]), 2)
        # The command must be passed as a list, so that no shell is used
        self.module.run_command.assert_called_once_with([DIG_PATH, "-q", "ibm.com"])
        self.module.get_bin_path.assert_called_once_with(
            "dig", required=True, opt_dirs=["/opt/freeware/bin"]
        )

    @patch(rootdir + "dig.AnsibleModule")
    def test_main_short_output(self, mocked_module):
        mocked_module.return_value = self.module
        self.module.params["query_options"] = {"short": True}
        self.module.run_command.return_value = (0, "104.67.152.5\n", "")
        with self.assertRaises(AnsibleExitJson) as cm:
            dig.main()
        result = cm.exception.args[0]
        self.assertEqual(result["dig_info"]["short_answer"], ["104.67.152.5"])

    @patch(rootdir + "dig.AnsibleModule")
    def test_main_no_reply(self, mocked_module):
        mocked_module.return_value = self.module
        self.module.run_command.return_value = (9, ";; connection timed out; no servers could be reached", "")
        with self.assertRaises(AnsibleFailJson) as cm:
            dig.main()
        result = cm.exception.args[0]
        self.assertTrue(result["failed"])
        self.assertEqual(result["rc"], 9)
        self.assertIn("No reply from server.", result["msg"])
        self.assertNotIn("dig_info", result)

    @patch(rootdir + "dig.AnsibleModule")
    def test_main_unknown_failure(self, mocked_module):
        mocked_module.return_value = self.module
        self.module.run_command.return_value = (2, "", "error")
        with self.assertRaises(AnsibleFailJson) as cm:
            dig.main()
        result = cm.exception.args[0]
        self.assertIn("Following command failed", result["msg"])
        self.assertEqual(result["stderr"], "error")

    @patch(rootdir + "dig.AnsibleModule")
    def test_main_invalid_param_does_not_run_command(self, mocked_module):
        mocked_module.return_value = self.module
        self.module.params["name"] = "+trace"
        with self.assertRaises(AnsibleFailJson):
            dig.main()
        self.module.run_command.assert_not_called()


if __name__ == '__main__':
    unittest.main()
