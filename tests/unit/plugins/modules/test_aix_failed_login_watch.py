# -*- coding: utf-8 -*-
# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

import asyncio
import importlib.util
import os
import sys
import unittest
from unittest import mock

try:
    import paramiko
except ImportError:
    paramiko = mock.MagicMock()

    class SSHException(Exception):
        pass

    class AuthenticationException(SSHException):
        pass

    paramiko.SSHException = SSHException
    paramiko.AuthenticationException = AuthenticationException
    sys.modules["paramiko"] = paramiko

PLUGIN_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "..", "extensions", "eda", "plugins", "event_source", "aix_failed_login_watch.py"
)
spec = importlib.util.spec_from_file_location("aix_failed_login_watch", PLUGIN_PATH)
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

HEADER = "#name:unsuccessful_login_count:time_last_unsuccessful_login:tty_last_unsuccessful_login:" \
         "host_last_unsuccessful_login:loginretries:account_locked"

# Captured on AIX with: lsuser -R files -C -a <attrs> root,nitish123,daemon
OUTPUT_QUIET = "\n".join([
    HEADER,
    "root:0:1785836115:ssh:172.22.11.3:5:false",
    "nitish123:0:1794468657:ssh:127.0.0.1:3:false",
    "daemon:::::5:true",
])
OUTPUT_ONE_FAILURE = OUTPUT_QUIET.replace("nitish123:0:1794468657:ssh:127.0.0.1", "nitish123:1:1794468700:ssh:10.1.1.1")
OUTPUT_LOCKED_OUT = OUTPUT_QUIET.replace("nitish123:0:1794468657:ssh:127.0.0.1", "nitish123:3:1794468800:ssh:#!:#!:1")


def entries(output):
    return [plugin.build_entry(r) for r in plugin.parse_lsuser(output)]


def run(coro):
    return asyncio.run(coro)


class TestParsing(unittest.TestCase):
    def test_parse_real_output(self):
        records = plugin.parse_lsuser(OUTPUT_QUIET)
        self.assertEqual([r["name"] for r in records], ["root", "nitish123", "daemon"])

    def test_ipv6_host(self):
        e = entries(OUTPUT_LOCKED_OUT)[1]
        self.assertEqual(e["remote_host"], "::1")
        self.assertEqual(e["loginretries"], 3)
        self.assertEqual(e["count"], 3)
        self.assertTrue(e["retries_exceeded"])
        self.assertFalse(e["locked"])

    def test_user_without_failures(self):
        daemon = entries(OUTPUT_QUIET)[2]
        self.assertEqual(daemon["count"], 0)
        self.assertEqual(daemon["last_attempt"], "")
        self.assertTrue(daemon["locked"])
        self.assertFalse(daemon["retries_exceeded"])

    def test_last_attempt(self):
        self.assertEqual(entries(OUTPUT_QUIET)[1]["last_attempt"], "2026-11-12T07:30:57+00:00")

    def test_empty(self):
        self.assertEqual(plugin.parse_lsuser(""), [])


class TestBuildCommand(unittest.TestCase):
    def test_all(self):
        cmd = plugin.build_command(None, "files")
        self.assertTrue(cmd.startswith("/usr/sbin/lsuser -R files -C -a unsuccessful_login_count "))
        self.assertTrue(cmd.endswith(" ALL"))

    def test_users(self):
        self.assertTrue(plugin.build_command(["alice", "bob"], "LDAP").endswith(" alice,bob"))
        self.assertIn("-R LDAP", plugin.build_command(["alice"], "LDAP"))

    def test_rejects_injection(self):
        for bad in ("a;reboot", "a b", "$(id)", "a`id`", "a|b", ""):
            with self.assertRaises(ValueError, msg=bad):
                plugin.build_command([bad], "files")


class TestDetectEvents(unittest.TestCase):
    def detect(self, output, previous, threshold=1, emit_initial=False):
        return plugin.detect_events("aix1", entries(output), previous, threshold, emit_initial=emit_initial)

    def first_state(self):
        return self.detect(OUTPUT_QUIET, None)[1]

    def test_first_poll_is_silent(self):
        events, state = self.detect(OUTPUT_ONE_FAILURE, None)
        self.assertEqual(events, [])
        self.assertEqual(state["nitish123"], {"count": 1, "epoch": 1794468700})

    def test_first_poll_emit_initial(self):
        events, _ = self.detect(OUTPUT_ONE_FAILURE, None, emit_initial=True)
        self.assertEqual([(e["user"], e["action"]) for e in events], [("nitish123", "initial")])

    def test_first_poll_emit_initial_respects_threshold(self):
        events, _ = self.detect(OUTPUT_ONE_FAILURE, None, threshold=2, emit_initial=True)
        self.assertEqual(events, [])

    def test_no_change_no_event(self):
        events, _ = self.detect(OUTPUT_QUIET, self.first_state())
        self.assertEqual(events, [])

    def test_new_failure(self):
        events, _ = self.detect(OUTPUT_ONE_FAILURE, self.first_state())
        self.assertEqual(len(events), 1)
        e = events[0]
        self.assertEqual(e["user"], "nitish123")
        self.assertEqual(e["host"], "aix1")
        self.assertEqual(e["action"], "failed_login")
        self.assertEqual(e["source"], "aix_failed_login_watch")
        self.assertEqual(e["previous_count"], 0)
        self.assertEqual(e["new_failures"], 1)
        self.assertEqual(e["remote_host"], "10.1.1.1")
        self.assertFalse(e["retries_exceeded"])

    def test_lockout_event(self):
        events, _ = self.detect(OUTPUT_LOCKED_OUT, self.first_state())
        self.assertEqual(events[0]["new_failures"], 3)
        self.assertTrue(events[0]["retries_exceeded"])
        self.assertEqual(events[0]["remote_host"], "::1")

    def test_same_failure_is_not_reported_twice(self):
        _, state = self.detect(OUTPUT_ONE_FAILURE, self.first_state())
        events, _ = self.detect(OUTPUT_ONE_FAILURE, state)
        self.assertEqual(events, [])

    def test_count_below_threshold_is_not_reported_but_state_is_updated(self):
        events, state = self.detect(OUTPUT_ONE_FAILURE, self.first_state(), threshold=3)
        self.assertEqual(events, [])
        self.assertEqual(state["nitish123"]["count"], 1)

    def test_threshold_reached_later(self):
        _, state = self.detect(OUTPUT_ONE_FAILURE, self.first_state(), threshold=3)
        events, _ = self.detect(OUTPUT_LOCKED_OUT, state, threshold=3)
        self.assertEqual(events[0]["count"], 3)
        self.assertEqual(events[0]["new_failures"], 2)

    def test_counter_reset_and_new_failure_between_polls(self):
        # successful login reset the count to 0, then one new failure: count 1 < previous 3, but the time changed
        _, state = self.detect(OUTPUT_LOCKED_OUT, self.first_state())
        events, _ = self.detect(OUTPUT_ONE_FAILURE, state)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["new_failures"], 1)

    def test_counter_reset_alone_is_not_an_event(self):
        # administrator reset the counter: count drops to 0, time unchanged
        _, state = self.detect(OUTPUT_LOCKED_OUT, self.first_state())
        events, _ = self.detect(OUTPUT_LOCKED_OUT.replace("nitish123:3:", "nitish123:0:"), state)
        self.assertEqual(events, [])

    def test_new_user_is_reported(self):
        output = OUTPUT_QUIET + "\nnewuser:2:1794469000:ssh:10.2.2.2:5:false"
        events, _ = self.detect(output, self.first_state())
        self.assertEqual([(e["user"], e["count"], e["new_failures"]) for e in events], [("newuser", 2, 2)])


class TestPollHost(unittest.TestCase):
    HOST = {"host": "aix1", "username": "root"}

    def poll(self, outputs, states=None, **kwargs):
        queue = asyncio.Queue()
        states = {} if states is None else states
        seen = []

        async def go():
            for out in outputs:
                with mock.patch.object(plugin, "run_remote_command", side_effect=out if isinstance(out, Exception) else None,
                                       return_value=None if isinstance(out, Exception) else out):
                    await plugin.poll_host(self.HOST, "cmd", kwargs.get("threshold", 1), states, queue,
                                           emit_initial=kwargs.get("emit_initial", False))
                seen.append([queue.get_nowait() for _ in range(queue.qsize())])
        run(go())
        return seen, states

    def test_events_over_polls(self):
        seen, states = self.poll([OUTPUT_QUIET, OUTPUT_ONE_FAILURE, OUTPUT_ONE_FAILURE, OUTPUT_LOCKED_OUT])
        self.assertEqual([len(s) for s in seen], [0, 1, 0, 1])
        self.assertEqual(seen[3][0]["new_failures"], 2)
        self.assertEqual(states["aix1"]["nitish123"]["count"], 3)

    def test_connection_error_emits_error_event_and_keeps_state(self):
        seen, states = self.poll([OUTPUT_QUIET, OSError("boom"), OUTPUT_ONE_FAILURE])
        self.assertEqual(seen[1][0]["severity"], "error")
        self.assertEqual(seen[1][0]["host"], "aix1")
        self.assertIn("boom", seen[1][0]["error"])
        # the failure is still detected after the outage
        self.assertEqual(seen[2][0]["action"], "failed_login")

    def test_lsuser_failure_emits_error_event(self):
        seen, _ = self.poll([RuntimeError("lsuser failed with rc=2")])
        self.assertEqual(seen[0][0]["severity"], "error")

    def test_poll_host_returns_true_when_the_host_should_be_polled_again(self):
        for out in (OUTPUT_QUIET, OSError("boom"), RuntimeError("rc=2"), "", paramiko.SSHException("no route")):
            with mock.patch.object(plugin, "run_remote_command", side_effect=out if isinstance(out, Exception) else None,
                                   return_value=None if isinstance(out, Exception) else out):
                keep = run(plugin.poll_host(self.HOST, "cmd", 1, {}, asyncio.Queue(), emit_initial=False))
            self.assertTrue(keep, repr(out))

    def test_authentication_failure_stops_polling_the_host(self):
        queue = asyncio.Queue()
        with mock.patch.object(plugin, "run_remote_command", side_effect=paramiko.AuthenticationException("Authentication failed.")):
            keep = run(plugin.poll_host(self.HOST, "cmd", 1, {}, queue, emit_initial=False))
        self.assertFalse(keep)
        event = queue.get_nowait()
        self.assertEqual(event["severity"], "error")
        self.assertIn("Authentication failed.", event["error"])
        self.assertIn("stopped", event["error"])

    def test_empty_output_does_not_reset_state(self):
        seen, states = self.poll([OUTPUT_ONE_FAILURE, "", OUTPUT_ONE_FAILURE])
        self.assertEqual(seen[1][0]["severity"], "error")
        self.assertEqual(seen[2], [])
        self.assertEqual(states["aix1"]["nitish123"]["count"], 1)


class TestMain(unittest.TestCase):
    def test_hosts_required(self):
        with self.assertRaises(ValueError):
            run(plugin.main(asyncio.Queue(), {}))

    def test_threshold_must_be_positive(self):
        with self.assertRaises(ValueError):
            run(plugin.main(asyncio.Queue(), {"hosts": [{"host": "a"}], "threshold": 0}))

    def test_invalid_load_module(self):
        with self.assertRaises(ValueError):
            run(plugin.main(asyncio.Queue(), {"hosts": [{"host": "a"}], "load_module": "nis"}))

    def test_invalid_user(self):
        with self.assertRaises(ValueError):
            run(plugin.main(asyncio.Queue(), {"hosts": [{"host": "a"}], "users": ["a;b"]}))

    def test_authentication_failure_does_not_retry(self):
        # a rejected login counts against loginretries of the SSH user, so it must be tried only once
        queue = asyncio.Queue()
        with mock.patch.object(plugin, "run_remote_command",
                               side_effect=paramiko.AuthenticationException("Authentication failed.")) as remote:
            run(asyncio.wait_for(plugin.main(queue, {"hosts": [{"host": "aix1"}], "interval": 0.01}), timeout=5))
            self.assertEqual(remote.call_count, 1)
        self.assertEqual(queue.qsize(), 1)

    def test_other_hosts_keep_being_polled_after_an_authentication_failure(self):
        queue = asyncio.Queue()

        def remote(host_info, _command):
            if host_info["host"] == "bad":
                raise paramiko.AuthenticationException("Authentication failed.")
            return OUTPUT_QUIET

        async def go():
            with mock.patch.object(plugin, "run_remote_command", side_effect=remote) as patched:
                task = asyncio.create_task(plugin.main(queue, {"hosts": [{"host": "bad"}, {"host": "good"}], "interval": 0.01}))
                await asyncio.sleep(0.2)
                task.cancel()
                return [c.args[0]["host"] for c in patched.call_args_list]
        calls = run(go())
        self.assertEqual(calls.count("bad"), 1)
        self.assertGreater(calls.count("good"), 2)

    def test_connection_errors_are_retried(self):
        calls = []

        def remote(*_args):
            calls.append(1)
            if len(calls) < 3:
                raise OSError("down")
            return OUTPUT_QUIET

        async def go():
            with mock.patch.object(plugin, "run_remote_command", side_effect=remote):
                task = asyncio.create_task(plugin.main(asyncio.Queue(), {"hosts": [{"host": "aix1"}], "interval": 0.01}))
                await asyncio.sleep(0.2)
                task.cancel()
        run(go())
        self.assertGreaterEqual(len(calls), 3)

    def test_polls_repeatedly(self):
        queue = asyncio.Queue()
        outputs = iter([OUTPUT_QUIET, OUTPUT_ONE_FAILURE, OUTPUT_ONE_FAILURE])

        async def go():
            with mock.patch.object(plugin, "run_remote_command", side_effect=lambda *a: next(outputs)):
                task = asyncio.create_task(plugin.main(queue, {"hosts": [{"host": "aix1"}], "interval": 0.01}))
                event = await asyncio.wait_for(queue.get(), timeout=5)
                task.cancel()
            return event
        event = run(go())
        self.assertEqual(event["user"], "nitish123")
        self.assertEqual(event["action"], "failed_login")


if __name__ == "__main__":
    unittest.main()
