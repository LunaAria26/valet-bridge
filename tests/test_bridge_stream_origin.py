import unittest
from unittest.mock import patch

import bridge
from bridge import EventHub


try:
    from aiohttp.test_utils import TestClient, TestServer
    import aiohttp
    HAS_AIOHTTP = True
except ImportError:  # pragma: no cover - aiohttp is a hard runtime dependency
    HAS_AIOHTTP = False


ALLOWED_ID = "a" * 32


@unittest.skipUnless(HAS_AIOHTTP, "aiohttp is required for stream origin tests")
class StreamOriginGateTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.hub = EventHub()
        self.app = bridge._build_stream_app(self.hub)
        self.server = TestServer(self.app)
        self.client = TestClient(self.server)
        await self.client.start_server()
        self.stream_port_patch = patch.object(bridge, "STREAM_PORT", self.server.port)
        self.stream_port_patch.start()

    async def asyncTearDown(self):
        await self.client.close()
        self.stream_port_patch.stop()

    def _patch_allowlist(self):
        return patch.object(bridge, "ALLOWED_EXTENSION_IDS", frozenset({ALLOWED_ID}))

    async def test_status_allows_no_origin_and_omits_cors(self):
        resp = await self.client.get("/status")
        self.assertEqual(resp.status, 200)
        self.assertNotIn("Access-Control-Allow-Origin", resp.headers)
        body = await resp.json()
        self.assertIn("version", body)

    async def test_status_allows_listed_extension_origin_and_echoes_it(self):
        origin = f"chrome-extension://{ALLOWED_ID}"
        with self._patch_allowlist():
            resp = await self.client.get("/status", headers={"Origin": origin})
        self.assertEqual(resp.status, 200)
        self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), origin)
        self.assertEqual(resp.headers.get("Vary"), "Origin")

    async def test_status_rejects_foreign_origin(self):
        with self._patch_allowlist():
            resp = await self.client.get("/status", headers={"Origin": "https://evil.example"})
        self.assertEqual(resp.status, 403)
        self.assertNotIn("Access-Control-Allow-Origin", resp.headers)

    async def test_status_rejects_unlisted_extension_origin(self):
        origin = "chrome-extension://" + ("b" * 32)
        with self._patch_allowlist():
            resp = await self.client.get("/status", headers={"Origin": origin})
        self.assertEqual(resp.status, 403)

    async def test_index_rejects_foreign_origin(self):
        with self._patch_allowlist():
            resp = await self.client.get("/", headers={"Origin": "https://evil.example"})
        self.assertEqual(resp.status, 403)

    async def test_index_allows_no_origin(self):
        resp = await self.client.get("/")
        self.assertEqual(resp.status, 200)

    async def test_status_rejects_non_loopback_or_wrong_port_host(self):
        for host in ("evil.example", f"127.0.0.1:{self.server.port + 1}"):
            with self.subTest(host=host):
                resp = await self.client.get("/status", headers={"Host": host})
                self.assertEqual(resp.status, 403)

    async def test_status_allows_localhost_with_expected_port(self):
        resp = await self.client.get(
            "/status",
            headers={"Host": f"localhost:{self.server.port}"},
        )
        self.assertEqual(resp.status, 200)

    async def test_events_rejects_foreign_origin_before_streaming(self):
        with self._patch_allowlist():
            resp = await self.client.get("/events", headers={"Origin": "https://evil.example"})
        self.assertEqual(resp.status, 403)


if __name__ == "__main__":
    unittest.main()
