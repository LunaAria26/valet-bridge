import json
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


class StreamFrameValidationTests(unittest.IsolatedAsyncioTestCase):
    async def test_client_progress_event_is_whitelisted_and_internal_fields_are_reserved(self):
        instance = bridge.Bridge()
        await instance._handle_request(None, {
            "type": "stream",
            "event": "stream\nforged: yes",
            "seq": -1,
        })
        self.assertEqual(instance.hub._recent, [])

        await instance._handle_request(None, {
            "type": "stream",
            "event": "stream",
            "seq": -1,
            "at": -1,
            "self": "invalid keyword",
            "message": "safe",
        })
        frame = instance.hub._recent[-1]
        self.assertEqual(frame["seq"], 1)
        self.assertNotEqual(frame["at"], -1)
        self.assertEqual(frame["event"], "stream")
        self.assertNotIn("self", frame)

    async def test_oversized_progress_frame_is_reduced_to_bounded_metadata(self):
        hub = EventHub()
        frame = hub.publish("stream", message="x" * bridge.MAX_STREAM_FRAME_BYTES)

        self.assertTrue(frame["truncated"])
        self.assertNotIn("message", frame)
        self.assertLess(
            len(json.dumps(frame).encode("utf-8")),
            bridge.MAX_STREAM_FRAME_BYTES,
        )

    async def test_event_hub_rejects_unknown_event_names(self):
        with self.assertRaisesRegex(ValueError, "Unsupported progress event"):
            EventHub().publish("invalid\nevent")


class EventHubResourceBoundTests(unittest.TestCase):
    def test_backlog_and_subscriber_queue_are_bounded_by_bytes(self):
        sample = EventHub().publish("progress", message="x" * 40)
        frame_size = bridge._stream_frame_size(sample)
        backlog_cap = frame_size + 1
        queue_cap = frame_size + 1
        with patch.object(bridge, "MAX_STREAM_BACKLOG_BYTES", backlog_cap), patch.object(
            bridge, "MAX_STREAM_SUBSCRIBER_BYTES", queue_cap
        ):
            hub = EventHub(backlog=100)
            with self.subTest(subscriber_queue=True):
                queue = bridge._ByteBoundedEventQueue(maxsize=1024, max_bytes=queue_cap)
                hub._subs.add(queue)
                hub.publish("progress", message="x" * 40)
                hub.publish("progress", message="y" * 40)
                self.assertLessEqual(hub._recent_bytes, backlog_cap)
                self.assertLessEqual(queue.queued_bytes, queue_cap)
                self.assertEqual(len(hub._recent), 1)
                self.assertEqual(queue.qsize(), 1)
                hub._subs.discard(queue)

    def test_progress_token_bucket_enforces_rate_and_refills(self):
        bucket = bridge._ProgressTokenBucket(capacity=2, refill_per_second=1)
        bucket.updated_at = 10
        self.assertTrue(bucket.consume(now=10))
        self.assertTrue(bucket.consume(now=10))
        self.assertFalse(bucket.consume(now=10))
        self.assertTrue(bucket.consume(now=11))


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
