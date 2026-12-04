import sys
import unittest
from unittest.mock import MagicMock, patch

import bridge
import tray_app
import valet_lifecycle as life


class IconStateTests(unittest.TestCase):
    def test_draw_icon_returns_rgba_image(self):
        img = tray_app.draw_icon("idle")
        self.assertEqual(img.mode, "RGBA")
        self.assertEqual(img.size, (64, 64))

    def test_draw_icon_uses_state_color(self):
        img = tray_app.draw_icon("idle")
        # Center pixel is the darker core of the idle (green) circle.
        r, g, b, a = img.getpixel((32, 32))
        self.assertEqual(a, 255)
        self.assertGreater(g, r)  # green dominates
        self.assertGreater(g, b)

    def test_unknown_state_falls_back_to_error(self):
        self.assertEqual(tray_app.state_from_status(None), "error")


class StatusMappingTests(unittest.TestCase):
    def test_idle_when_queue_zero(self):
        self.assertEqual(tray_app.state_from_status({"queue": 0}), "idle")

    def test_busy_when_queue_positive(self):
        self.assertEqual(tray_app.state_from_status({"queue": 2}), "busy")

    def test_missing_queue_is_idle(self):
        self.assertEqual(tray_app.state_from_status({}), "idle")

    def test_none_is_error(self):
        self.assertEqual(tray_app.state_from_status(None), "error")


class LiveViewTests(unittest.TestCase):
    def test_live_view_url(self):
        self.assertEqual(tray_app.live_view_url(18614), "http://127.0.0.1:18614/")


class SingleInstanceTests(unittest.TestCase):
    def test_second_instance_detected(self):
        settings = bridge.Settings(
            port=18613,
            stream_port=18614,
            allowed_extension_ids=frozenset({"abc"}),
            extra_origins=(),
        )
        app = tray_app.TrayApp(settings=settings)
        with patch.object(app.mutex, "acquire", return_value=False):
            self.assertTrue(app.already_running())

    def test_first_instance_proceeds(self):
        settings = bridge.Settings(
            port=18613,
            stream_port=18614,
            allowed_extension_ids=frozenset({"abc"}),
            extra_origins=(),
        )
        app = tray_app.TrayApp(settings=settings)
        with patch.object(app.mutex, "acquire", return_value=True):
            self.assertFalse(app.already_running())


class ChildHookTests(unittest.TestCase):
    def test_child_spawn_assigns_job(self):
        settings = bridge.Settings(
            port=0, stream_port=0,
            allowed_extension_ids=frozenset({"abc"}), extra_origins=(),
        )
        app = tray_app.TrayApp(settings=settings)
        app.job = MagicMock()
        app._on_child_spawn(4321)
        app.job.assign.assert_called_once_with(4321)

    def test_child_spawn_swallows_errors(self):
        settings = bridge.Settings(
            port=0, stream_port=0,
            allowed_extension_ids=frozenset({"abc"}), extra_origins=(),
        )
        app = tray_app.TrayApp(settings=settings)
        app.job = MagicMock()
        app.job.assign.side_effect = RuntimeError("no job")
        # Must not raise.
        app._on_child_spawn(1)


class MenuBuildTests(unittest.TestCase):
    def test_menu_builds_with_pystray(self):
        settings = bridge.Settings(
            port=0, stream_port=0,
            allowed_extension_ids=frozenset({"abc"}), extra_origins=(),
        )
        app = tray_app.TrayApp(settings=settings)
        menu = app.build_menu()
        self.assertIsNotNone(menu)

    def test_status_summary_idle_and_busy(self):
        idle = tray_app.TrayApp.status_summary(
            "idle", {"servers": [{"alive": True}, {"alive": False}], "active_clients": 1}
        )
        self.assertIn("1 server", idle)
        busy = tray_app.TrayApp.status_summary(
            "busy", {"busy": [{"tool": "edit_file", "elapsed_ms": 3000}]}
        )
        self.assertIn("edit_file", busy)
        self.assertIn("3.0s", busy)
        self.assertIn("unreachable", tray_app.TrayApp.status_summary("error", None))

    def test_autostart_reads_from_module(self):
        settings = bridge.Settings(
            port=0, stream_port=0,
            allowed_extension_ids=frozenset({"abc"}), extra_origins=(),
        )
        app = tray_app.TrayApp(settings=settings)
        with patch.object(tray_app.autostart, "is_enabled", return_value=True) as en, patch.object(
            tray_app.autostart, "toggle", return_value=False
        ) as tog:
            self.assertTrue(app.autostart_enabled())
            self.assertFalse(app.toggle_autostart())
        en.assert_called_once()
        tog.assert_called_once()

    def test_restart_bridge_runs_start_stop(self):
        settings = bridge.Settings(
            port=0, stream_port=0,
            allowed_extension_ids=frozenset({"abc"}), extra_origins=(),
        )
        app = tray_app.TrayApp(settings=settings)
        with patch.object(app, "stop_bridge") as stop, patch.object(app, "start_bridge") as start:
            app.restart_bridge()
        stop.assert_called_once()
        start.assert_called_once()


class PrepareConfigTests(unittest.TestCase):
    def _app(self):
        settings = bridge.Settings(
            port=0, stream_port=0,
            allowed_extension_ids=frozenset({"abc"}), extra_origins=(),
        )
        return tray_app.TrayApp(settings=settings)

    def test_returns_true_when_config_present(self):
        app = self._app()
        with patch.object(tray_app.valet_config, "ensure_config", return_value=(True, None)):
            self.assertTrue(app.prepare_config())

    def test_returns_false_when_missing(self):
        app = self._app()
        with patch.object(
            tray_app.valet_config, "ensure_config", return_value=(False, "config.json is missing")
        ), patch.object(app, "_notify") as note:
            self.assertFalse(app.prepare_config())
        note.assert_called_once()


if __name__ == "__main__":
    unittest.main()
