# -*- coding: utf-8 -*-
# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import json
import os
import shutil
import tempfile
import time
import unittest
from collections import namedtuple
from unittest import mock

from ansible.module_utils import basic
from ansible.module_utils.common.text.converters import to_bytes

from ansible_collections.ibm.power_aix.plugins.modules import aix_orphaned_account

MODULE = "ansible_collections.ibm.power_aix.plugins.modules.aix_orphaned_account"

PwEntry = namedtuple("PwEntry", "pw_name pw_uid pw_dir pw_shell")
GrEntry = namedtuple("GrEntry", "gr_gid")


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


class TestParseLsuserText(unittest.TestCase):
    def test_single_header(self):
        out = "#name:time_last_login:account_locked\nalice:1700000000:false\nbob::true"
        data = aix_orphaned_account.parse_lsuser_text(out)
        self.assertEqual(data["alice"], {"time_last_login": 1700000000, "account_locked": False})
        self.assertEqual(data["bob"], {"time_last_login": None, "account_locked": True})

    def test_header_changes_between_users(self):
        # Real AIX behaviour: a user that never logged in has no time_last_login column
        out = "\n".join([
            "#name:time_last_login:account_locked",
            "alice:1700000000:false",
            "#name:account_locked",
            "bob:true",
        ])
        data = aix_orphaned_account.parse_lsuser_text(out)
        self.assertEqual(data["alice"]["time_last_login"], 1700000000)
        self.assertIsNone(data["bob"]["time_last_login"])
        self.assertTrue(data["bob"]["account_locked"])

    def test_invalid_time_and_blank_lines(self):
        out = "\n#name:time_last_login:account_locked\n\nalice:notanumber:false\n"
        data = aix_orphaned_account.parse_lsuser_text(out)
        self.assertIsNone(data["alice"]["time_last_login"])

    def test_empty_and_headerless_output(self):
        self.assertEqual(aix_orphaned_account.parse_lsuser_text(""), {})
        self.assertEqual(aix_orphaned_account.parse_lsuser_text("alice:1:false"), {})


class TestGetLsuserData(unittest.TestCase):
    def test_runs_lsuser_through_run_command(self):
        module = mock.MagicMock()
        module.run_command.return_value = (0, "#name:time_last_login:account_locked\nalice:1700000000:false", "")
        with mock.patch(MODULE + ".os.path.exists", return_value=True):
            data = aix_orphaned_account.get_lsuser_data(module)
        module.run_command.assert_called_once_with(
            ["/usr/sbin/lsuser", "-C", "-a", "time_last_login account_locked", "ALL"])
        self.assertEqual(data["alice"]["time_last_login"], 1700000000)

    def test_lsuser_failure_returns_empty(self):
        module = mock.MagicMock()
        module.run_command.return_value = (2, "", "error")
        with mock.patch(MODULE + ".os.path.exists", return_value=True):
            self.assertEqual(aix_orphaned_account.get_lsuser_data(module), {})

    def test_lsuser_missing_returns_empty(self):
        module = mock.MagicMock()
        with mock.patch(MODULE + ".os.path.exists", return_value=False):
            self.assertEqual(aix_orphaned_account.get_lsuser_data(module), {})
        module.run_command.assert_not_called()


class TestScanForOrphanedFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        open(os.path.join(self.tmp, "a.txt"), "w").close()
        os.mkdir(os.path.join(self.tmp, "sub"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_unmapped_uid_and_gid(self):
        st = os.lstat(self.tmp)
        result = aix_orphaned_account.scan_for_orphaned_files([self.tmp], set(), set())
        self.assertEqual(sorted(os.path.basename(r["path"]) for r in result), ["a.txt", "sub"])
        by_name = {os.path.basename(r["path"]): r for r in result}
        self.assertEqual(by_name["sub"]["type"], "directory")
        self.assertEqual(by_name["a.txt"]["type"], "file")
        self.assertEqual(by_name["a.txt"]["reason"], "unmapped_uid and unmapped_gid")
        self.assertEqual(by_name["a.txt"]["uid"], st.st_uid)

    def test_only_gid_unmapped(self):
        uid = os.lstat(self.tmp).st_uid
        result = aix_orphaned_account.scan_for_orphaned_files([self.tmp], {uid}, set())
        self.assertTrue(all(r["reason"] == "unmapped_gid" for r in result))

    def test_all_mapped(self):
        st = os.lstat(self.tmp)
        result = aix_orphaned_account.scan_for_orphaned_files([self.tmp], {st.st_uid}, {st.st_gid})
        self.assertEqual(result, [])

    def test_missing_path_is_ignored(self):
        self.assertEqual(aix_orphaned_account.scan_for_orphaned_files(["/no/such/dir"], set(), set()), [])


class TestRunModule(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.multiple(basic.AnsibleModule, exit_json=exit_json, fail_json=fail_json)
        patcher.start()
        self.addCleanup(patcher.stop)

        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home_ok = os.path.join(self.tmp, "ok")
        os.mkdir(self.home_ok)

        now = int(time.time())
        self.users = [
            PwEntry("root", 0, "/", "/bin/ksh"),
            PwEntry("daemon", 1, "/etc", "/bin/ksh"),
            PwEntry("good", os.getuid(), self.home_ok, "/bin/sh"),
            PwEntry("stale", os.getuid(), self.home_ok, "/bin/sh"),
            PwEntry("nohome", 501, os.path.join(self.tmp, "gone"), "/bin/sh"),
            PwEntry("badshell", os.getuid(), self.home_ok, "/no/such/shell"),
            PwEntry("skipme", 502, "/nonexistent", "/bin/sh"),
        ]
        self.lsuser = {
            "good": {"time_last_login": now - 86400, "account_locked": False},
            "stale": {"time_last_login": now - 200 * 86400, "account_locked": False},
            "nohome": {"time_last_login": now - 86400, "account_locked": True},
            "badshell": {"time_last_login": now - 86400, "account_locked": False},
            "skipme": {"time_last_login": None, "account_locked": False},
        }

    def run_module(self, args):
        set_module_args(args)
        with mock.patch(MODULE + ".pwd.getpwall", return_value=self.users), \
                mock.patch(MODULE + ".grp.getgrall", return_value=[GrEntry(0)]), \
                mock.patch(MODULE + ".get_lsuser_data", return_value=self.lsuser):
            with self.assertRaises(AnsibleExitJson) as ctx:
                aix_orphaned_account.run_module()
        return ctx.exception.args[0]

    def flagged(self, result):
        return {a["username"]: a["reasons"] for a in result["orphaned_accounts"]}

    def test_detection(self):
        result = self.run_module({"exclude_users": ["skipme"], "check_invalid_shell": True})
        flagged = self.flagged(result)
        self.assertFalse(result["changed"])
        self.assertNotIn("root", flagged)
        self.assertNotIn("daemon", flagged)
        self.assertNotIn("good", flagged)
        self.assertNotIn("skipme", flagged)
        self.assertEqual(flagged["stale"], ["inactive_account"])
        self.assertEqual(flagged["nohome"], ["missing_home_dir"])
        self.assertEqual(flagged["badshell"], ["invalid_shell"])
        self.assertEqual(result["summary"]["total_users_checked"], 4)
        self.assertEqual(result["summary"]["flagged_users"], 3)
        self.assertEqual(result["summary"]["flagged_orphaned_files"], 0)

    def test_never_logged_in(self):
        result = self.run_module({})
        self.assertIn("never_logged_in", self.flagged(result)["skipme"])
        self.assertEqual(
            [a for a in result["orphaned_accounts"] if a["username"] == "skipme"][0]["last_login_date"], "Never")

    def test_checks_can_be_disabled(self):
        result = self.run_module({
            "exclude_users": ["skipme"],
            "check_missing_home": False,
            "check_invalid_shell": False,
            "inactive_days": 1000,
        })
        self.assertEqual(result["orphaned_accounts"], [])

    def test_unowned_home(self):
        self.users.append(PwEntry("other", os.getuid() + 1000, self.home_ok, "/bin/sh"))
        self.lsuser["other"] = {"time_last_login": int(time.time()), "account_locked": False}
        result = self.run_module({"exclude_users": ["skipme"]})
        self.assertIn("unowned_home_dir", self.flagged(result)["other"])

    def test_system_users_included_when_not_excluded(self):
        result = self.run_module({"exclude_system_users": False, "check_missing_home": False, "check_invalid_shell": False})
        self.assertIn("root", self.flagged(result))

    def test_orphaned_file_scan(self):
        result = self.run_module({"check_orphaned_files": [self.tmp]})
        self.assertGreater(result["summary"]["flagged_orphaned_files"], 0)
        self.assertEqual(len(result["orphaned_files"]), result["summary"]["flagged_orphaned_files"])


if __name__ == "__main__":
    unittest.main()
