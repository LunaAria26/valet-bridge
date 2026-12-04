import unittest
from unittest.mock import patch

import bridge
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


class BridgeOriginPolicyTests(unittest.TestCase):
    def test_allowed_chrome_extension_origin_is_accepted(self):
        with patch.object(bridge, "ALLOWED_EXTENSION_IDS", frozenset({"a" * 32})):
            self.assertTrue(bridge._origin_allowed(f"chrome-extension://{'a' * 32}"))

    def test_unlisted_chrome_extension_origin_is_rejected(self):
        with patch.object(bridge, "ALLOWED_EXTENSION_IDS", frozenset({"a" * 32})):
            self.assertFalse(bridge._origin_allowed(f"chrome-extension://{'b' * 32}"))

    def test_allowlist_rejects_other_extension_schemes_unless_exactly_exempted(self):
        extra_chrome_origin = f"chrome-extension://{'b' * 32}"
        extra_moz_origin = "moz-extension://explicit-addon"
        with patch.object(bridge, "ALLOWED_EXTENSION_IDS", frozenset({"a" * 32})), patch.object(
            bridge,
            "EXTRA_ORIGINS",
            (extra_chrome_origin, extra_moz_origin),
        ):
            self.assertTrue(bridge._origin_allowed(extra_chrome_origin))
            self.assertTrue(bridge._origin_allowed(extra_moz_origin))
            self.assertFalse(bridge._origin_allowed("moz-extension://unlisted-addon"))
            self.assertFalse(bridge._origin_allowed("safari-web-extension://unlisted-addon"))

    def test_missing_origin_and_empty_allowlist_preserve_legacy_behavior(self):
        with patch.object(bridge, "ALLOWED_EXTENSION_IDS", frozenset()):
            self.assertTrue(bridge._origin_allowed(None))
            self.assertTrue(bridge._origin_allowed("chrome-extension://any-extension-id"))
            self.assertTrue(bridge._origin_allowed("moz-extension://any-addon"))
            self.assertTrue(bridge._origin_allowed("safari-web-extension://any-addon"))

    def test_chrome_extension_origin_with_path_is_rejected(self):
        with patch.object(bridge, "ALLOWED_EXTENSION_IDS", frozenset()):
            self.assertFalse(bridge._origin_allowed("chrome-extension://extension-id/path"))


if __name__ == "__main__":
    unittest.main()
