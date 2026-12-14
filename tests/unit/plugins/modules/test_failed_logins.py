# -*- coding: utf-8 -*-
# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import json
import unittest
from unittest import mock

from ansible.module_utils import basic
from ansible.module_utils.common.text.converters import to_bytes

from ansible_collections.ibm.power_aix.plugins.modules import failed_logins

HEADER = "#name:unsuccessful_login_count:time_last_unsuccessful_login:tty_last_unsuccessful_login:" \
         "host_last_unsuccessful_login:loginretries:account_locked"

LSUSER_OUTPUT = "\n".join([
    HEADER,
    "root:0:::::0:false",
    "alice:4:1794464411:/dev/pts/3:10.1.2.3:5:false",
    "bob:5:1794378100:ssh:fe80#!:#!:1:5:true",
    "carol:2:1794378200:/dev/pts/4:10.9.9.9:0:false",
    "dave:3::::3:false",
])


class AnsibleExitJson(Exception):
    pass


class AnsibleFailJson(Exception):
    pass


def exit_json(*args, **kwargs):
    kwargs.setdefault("changed", False)
    raise AnsibleExitJson(kwargs)


def fail_json(*args, **kwargs):
    kwargs["failed"] = True
    raise AnsibleFailJson(kwargs)


def set_module_args(args):
    basic._ANSIBLE_ARGS = to_bytes(json.dumps({"ANSIBLE_MODULE_ARGS": args}))
    # ansible-core >= 2.19 also requires a serialization profile; older versions ignore it
    basic._ANSIBLE_PROFILE = "legacy"


class TestParseLsuser(unittest.TestCase):
    def test_parse_header_and_rows(self):
        records = failed_logins.parse_lsuser(LSUSER_OUTPUT)
        self.assertEqual([r["name"] for r in records], ["root", "alice", "bob", "carol", "dave"])
        self.assertEqual(records[1]["unsuccessful_login_count"], "4")
        self.assertEqual(records[1]["tty_last_unsuccessful_login"], "/dev/pts/3")

    def test_colon_escape_is_restored(self):
        records = failed_logins.parse_lsuser(LSUSER_OUTPUT)
        self.assertEqual(records[2]["host_last_unsuccessful_login"], "fe80::1")
        self.assertEqual(records[2]["loginretries"], "5")

    def test_real_lsuser_capital_c_output(self):
        # Captured on AIX: 'lsuser -R files -C -a <attrs> root,nitish123,daemon'. One header, empty values stay empty.
        output = "\n".join([
            "#name:unsuccessful_login_count:time_last_unsuccessful_login:tty_last_unsuccessful_login:"
            "host_last_unsuccessful_login:loginretries:account_locked",
            "root:0:1785836115:ssh:172.22.11.3:5:false",
            "nitish123:0:1794468657:ssh:127.0.0.1:3:false",
            "daemon:::::5:true",
        ])
        entries = [failed_logins.build_entry(r) for r in failed_logins.parse_lsuser(output)]
        self.assertEqual([e["user"] for e in entries], ["root", "nitish123", "daemon"])
        self.assertEqual(entries[0]["remote_host"], "172.22.11.3")
        self.assertEqual(entries[0]["loginretries"], 5)
        self.assertEqual(entries[1]["last_attempt_epoch"], 1794468657)
        daemon = entries[2]
        self.assertEqual(daemon["count"], 0)
        self.assertEqual(daemon["loginretries"], 5)
        self.assertTrue(daemon["locked"])
        self.assertEqual(daemon["last_attempt"], "")
        self.assertEqual(daemon["tty"], "")

    def test_real_ipv6_host_capital_c_output(self):
        # Captured on AIX: 'lsuser -R files -C -a host_last_unsuccessful_login nitish123' after a failed 'ssh nitish123@::1'
        output = "#name:host_last_unsuccessful_login\nnitish123:#!:#!:1"
        records = failed_logins.parse_lsuser(output)
        self.assertEqual(records[0]["host_last_unsuccessful_login"], "::1")

    def test_real_ipv6_host_from_aix(self):
        # Captured on AIX after a failed 'ssh nitish123@::1': the host '::1' is printed as '#!:#!:1'
        output = "\n".join([
            "#name:time_last_unsuccessful_login:tty_last_unsuccessful_login:host_last_unsuccessful_login",
            "nitish123:1794468053:ssh:#!:#!:1",
        ])
        records = failed_logins.parse_lsuser(output)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["host_last_unsuccessful_login"], "::1")
        self.assertEqual(records[0]["tty_last_unsuccessful_login"], "ssh")

    def test_ipv6_host_is_not_last_field(self):
        output = "#name:host_last_unsuccessful_login:loginretries\nnitish123:#!:#!:1:3"
        records = failed_logins.parse_lsuser(output)
        self.assertEqual(records[0]["host_last_unsuccessful_login"], "::1")
        self.assertEqual(records[0]["loginretries"], "3")

    def test_empty_output(self):
        self.assertEqual(failed_logins.parse_lsuser(""), [])

    def test_output_without_header(self):
        self.assertEqual(failed_logins.parse_lsuser("alice:1:2"), [])

    def test_blank_lines_are_ignored(self):
        records = failed_logins.parse_lsuser("\n" + HEADER + "\n\nalice:3\n\n")
        self.assertEqual([r["name"] for r in records], ["alice"])

    def test_short_line_is_padded(self):
        records = failed_logins.parse_lsuser(HEADER + "\nalice:3")
        self.assertEqual(records[0]["account_locked"], "")

    def test_header_can_differ_between_users(self):
        # Real AIX output: a user that never logged in has no lastlog columns in its header
        output = "\n".join([
            "#name:loginretries:account_locked:time_last_unsuccessful_login:tty_last_unsuccessful_login:"
            "host_last_unsuccessful_login:unsuccessful_login_count",
            "root:5:false:1785836115:ssh:172.22.11.3:0",
            "#name:loginretries:account_locked",
            "nitish123:5:false",
        ])
        records = failed_logins.parse_lsuser(output)
        self.assertEqual([r["name"] for r in records], ["root", "nitish123"])
        self.assertEqual(records[0]["host_last_unsuccessful_login"], "172.22.11.3")
        self.assertNotIn("unsuccessful_login_count", records[1])
        entry = failed_logins.build_entry(records[1])
        self.assertEqual(entry["count"], 0)
        self.assertEqual(entry["last_attempt"], "")
        self.assertEqual(entry["remote_host"], "")

    def test_real_lsuser_full_output(self):
        # Trimmed from real 'lsuser -c' output on AIX: values such as 'compat OR LDAP' must not break parsing
        output = "\n".join([
            "#name:id:loginretries:account_locked:time_last_unsuccessful_login:unsuccessful_login_count",
            "root:0:5:false:1785836115:0",
            "#name:id:SYSTEM:loginretries:account_locked",
            "nitish123:271:compat OR LDAP:5:false",
        ])
        records = failed_logins.parse_lsuser(output)
        self.assertEqual(records[1]["SYSTEM"], "compat OR LDAP")
        self.assertEqual(failed_logins.build_entry(records[0])["last_attempt_epoch"], 1785836115)

    def test_real_lsuser_with_attributes_after_ssh_failures(self):
        # Captured on AIX: 'lsuser -c -a <attrs> nitish123' after 2 failed ssh logins, loginretries=3
        output = "\n".join([
            "#name:unsuccessful_login_count:time_last_unsuccessful_login:tty_last_unsuccessful_login:"
            "host_last_unsuccessful_login:loginretries:account_locked",
            "nitish123:2:1794467669:ssh:127.0.0.1:3:false",
        ])
        entry = failed_logins.build_entry(failed_logins.parse_lsuser(output)[0])
        self.assertEqual(entry["count"], 2)
        self.assertEqual(entry["loginretries"], 3)
        self.assertFalse(entry["locked"])
        self.assertFalse(entry["retries_exceeded"])
        self.assertEqual(entry["last_attempt"], "2026-11-12T07:14:29+00:00")
        self.assertEqual(entry["tty"], "ssh")
        self.assertEqual(entry["remote_host"], "127.0.0.1")


class TestBuildEntry(unittest.TestCase):
    def entry(self, line):
        return failed_logins.build_entry(failed_logins.parse_lsuser(HEADER + "\n" + line)[0])

    def test_full_entry(self):
        e = self.entry("alice:4:1794464411:/dev/pts/3:10.1.2.3:5:false")
        self.assertEqual(e["user"], "alice")
        self.assertEqual(e["count"], 4)
        self.assertEqual(e["loginretries"], 5)
        self.assertFalse(e["locked"])
        self.assertFalse(e["retries_exceeded"])
        self.assertEqual(e["last_attempt_epoch"], 1794464411)
        self.assertEqual(e["last_attempt"], "2026-11-12T06:20:11+00:00")
        self.assertEqual(e["tty"], "/dev/pts/3")
        self.assertEqual(e["remote_host"], "10.1.2.3")

    def test_retries_exceeded_and_locked(self):
        e = self.entry("bob:5:1794378100:ssh:h:5:true")
        self.assertTrue(e["retries_exceeded"])
        self.assertTrue(e["locked"])

    def test_loginretries_zero_never_exceeded(self):
        e = self.entry("carol:50:1794378200:tty:h:0:false")
        self.assertFalse(e["retries_exceeded"])

    def test_no_failures(self):
        e = self.entry("root:0:::::0:false")
        self.assertEqual(e["count"], 0)
        self.assertEqual(e["last_attempt"], "")
        self.assertEqual(e["last_attempt_epoch"], 0)

    def test_empty_and_non_numeric_values_are_zero(self):
        e = self.entry("dave:::::abc:false")
        self.assertEqual(e["count"], 0)
        self.assertEqual(e["loginretries"], 0)

    def test_locked_values(self):
        for value, expected in (("true", True), ("yes", True), ("always", True),
                                ("false", False), ("no", False), ("never", False), ("", False)):
            self.assertEqual(self.entry("u:1:1:t:h:3:" + value)["locked"], expected, value)


class TestFailedLoginsModule(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.multiple(basic.AnsibleModule, exit_json=exit_json, fail_json=fail_json)
        patcher.start()
        self.addCleanup(patcher.stop)

        patcher = mock.patch.object(basic.AnsibleModule, "get_bin_path", return_value="/usr/sbin/lsuser")
        patcher.start()
        self.addCleanup(patcher.stop)

        patcher = mock.patch.object(basic.AnsibleModule, "run_command", return_value=(0, LSUSER_OUTPUT, ""))
        self.run_command = patcher.start()
        self.addCleanup(patcher.stop)

    def run_module(self, args):
        set_module_args(args)
        with self.assertRaises(AnsibleExitJson) as result:
            failed_logins.main()
        return result.exception.args[0]

    def test_default_threshold_reports_users_with_failures(self):
        result = self.run_module({})
        self.assertFalse(result["changed"])
        self.assertEqual(result["exceeding_threshold"], ["bob", "alice", "dave", "carol"])
        self.assertEqual(result["total_users_checked"], 5)
        self.assertEqual(result["msg"], "4 of 5 users have 1 or more failed logins.")

    def test_results_sorted_by_count_then_name(self):
        result = self.run_module({"threshold": 0})
        self.assertEqual([e["user"] for e in result["failed_logins"]],
                         ["bob", "alice", "dave", "carol", "root"])

    def test_threshold_filters(self):
        result = self.run_module({"threshold": 4})
        self.assertEqual(result["exceeding_threshold"], ["bob", "alice"])

    def test_threshold_above_all(self):
        result = self.run_module({"threshold": 99})
        self.assertEqual(result["failed_logins"], [])
        self.assertEqual(result["exceeding_threshold"], [])

    def test_users_option_builds_command(self):
        self.run_module({"users": ["alice", "bob"]})
        cmd = self.run_command.call_args[0][0]
        self.assertEqual(cmd[0], "/usr/sbin/lsuser")
        self.assertEqual(cmd[1:5], ["-R", "files", "-C", "-a"])
        self.assertEqual(cmd[-1], "alice,bob")

    def test_load_module_ldap(self):
        self.run_module({"load_module": "LDAP"})
        self.assertEqual(self.run_command.call_args[0][0][1:3], ["-R", "LDAP"])

    def test_invalid_load_module(self):
        set_module_args({"load_module": "nis"})
        with self.assertRaises(AnsibleFailJson):
            failed_logins.main()

    def test_default_command_uses_all(self):
        self.run_module({})
        self.assertEqual(self.run_command.call_args[0][0][-1], "ALL")

    def test_check_mode(self):
        result = self.run_module({"_ansible_check_mode": True})
        self.assertFalse(result["changed"])
        self.assertEqual(result["total_users_checked"], 5)

    def test_lsuser_failure(self):
        self.run_command.return_value = (2, "", "3004-687 User \"zed\" does not exist.")
        set_module_args({"users": ["zed"]})
        with self.assertRaises(AnsibleFailJson) as result:
            failed_logins.main()
        self.assertTrue(result.exception.args[0]["failed"])
        self.assertEqual(result.exception.args[0]["rc"], 2)

    def test_negative_threshold(self):
        set_module_args({"threshold": -1})
        with self.assertRaises(AnsibleFailJson) as result:
            failed_logins.main()
        self.assertIn("threshold", result.exception.args[0]["msg"])


if __name__ == "__main__":
    unittest.main()
