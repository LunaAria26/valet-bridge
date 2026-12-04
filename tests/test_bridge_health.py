import unittest

from bridge import EventHub


class EventHubHealthTests(unittest.TestCase):
    def test_snapshot_reports_clients_last_call_and_bounded_error(self):
        hub = EventHub()
        hub.set_active_clients(2)
        hub.begin("call-1", "git_status")
        hub.end("call-1", ok=True, chars=20)
        hub.begin("call-2", "read_file")
        hub.end("call-2", ok=False, error="  missing\nfile  " + ("x" * 250))

        snapshot = hub.snapshot()

        self.assertEqual(snapshot["active_clients"], 2)
        self.assertEqual(snapshot["last_call"], {
            "tool": "read_file",
            "ok": False,
            "duration_ms": snapshot["last_call"]["duration_ms"],
        })
        self.assertEqual(snapshot["recent_error"]["tool"], "read_file")
        self.assertEqual(snapshot["recent_error"]["summary"], "missing file " + ("x" * 187))
        self.assertLessEqual(len(snapshot["recent_error"]["summary"]), 200)


if __name__ == "__main__":
    unittest.main()
