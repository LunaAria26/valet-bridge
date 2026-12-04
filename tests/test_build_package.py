import tempfile
import unittest
import zipfile
from pathlib import Path

from build import REQUIRED_PACKAGE_FILES, create_archive


class WindowsPackageArchiveTests(unittest.TestCase):
    def test_archive_includes_app_and_extension_but_not_local_runtime_data(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "Valet Bridge"
            for relative in REQUIRED_PACKAGE_FILES:
                path = package / Path(relative)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("package file", encoding="utf-8")

            (package / "config.json").write_text(
                '{"private": "local"}', encoding="utf-8"
            )
            (package / "logs").mkdir()
            (package / "logs" / "bridge_debug.log").write_text(
                "local log", encoding="utf-8"
            )
            archive_path = root / "Valet-Bridge-Windows-x64.zip"

            create_archive(package, archive_path)

            with zipfile.ZipFile(archive_path) as archive:
                names = set(archive.namelist())
            self.assertIn("Valet Bridge/Valet Bridge.exe", names)
            self.assertIn("Valet Bridge/valet-extension/manifest.json", names)
            self.assertIn("Valet Bridge/config.example.json", names)
            self.assertFalse(any(name.endswith("/config.json") for name in names))
            self.assertFalse(any("/logs/" in name for name in names))

    def test_archive_refuses_an_incomplete_package(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "Valet Bridge"
            package.mkdir()
            with self.assertRaises(SystemExit):
                create_archive(package, root / "package.zip")


if __name__ == "__main__":
    unittest.main()
