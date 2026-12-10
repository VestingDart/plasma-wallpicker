"""Tests for the parts that do not need Qt: scanning, config and translations.

Run with:  python -m unittest discover -s tests
"""
import ast
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]

from plasma_wallpicker import config, i18n  # noqa: E402
from plasma_wallpicker.i18n.de import DE  # noqa: E402
from plasma_wallpicker.library import scan  # noqa: E402
from plasma_wallpicker import sync  # noqa: E402
from plasma_wallpicker.sync import is_cloud, rclone_cmd, split_remote  # noqa: E402


class ScanTest(unittest.TestCase):
    def test_finds_images_by_folder_and_skips_hidden_and_other_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for rel in ["a.jpg", "Nature/b.PNG", "Nature/Forest/c.webp",
                        "notes.txt", ".hidden.jpg", ".cache/d.jpg"]:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_bytes(b"x")
            found = {(e.folder, e.name) for e in scan(root)}
            self.assertEqual(found, {("", "a"), ("Nature", "b"), ("Nature/Forest", "c")})

    def test_missing_folder_gives_empty_list(self):
        self.assertEqual(scan(Path("/does/not/exist")), [])


class ConfigTest(unittest.TestCase):
    def load(self, raw):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "config.json"
            if raw is not None:
                f.write_text(json.dumps(raw))
            with mock.patch.object(config, "CONFIG_FILE", f), \
                 mock.patch.object(config, "xdg_pictures", return_value=Path("/pics")):
                return config.load_config()

    def test_fresh_install_shows_welcome(self):
        cfg = self.load(None)
        self.assertFalse(cfg["setup_done"])
        self.assertEqual(cfg["source"], "local")
        self.assertEqual(cfg["language"], "en")

    def test_old_config_with_remote_is_migrated_to_cloud_mode(self):
        cfg = self.load({"wallpaper_dir": "/w", "rclone_remote": "proton:Wallpapers"})
        self.assertEqual(cfg["source"], "rclone")
        self.assertTrue(cfg["setup_done"])
        self.assertTrue(is_cloud(cfg))

    def test_config_is_private(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "config.json"
            config.save_json(f, {"steam_api_key": "secret"})
            self.assertEqual(f.stat().st_mode & 0o777, 0o600)

    def test_sync_command_follows_sync_mode(self):
        cfg = {"rclone_remote": "gdrive:W", "wallpaper_dir": "/w", "sync_mode": "copy"}
        self.assertEqual(rclone_cmd(cfg)[:4], ["rclone", "copy", "gdrive:W", "/w"])
        self.assertEqual(split_remote(" nas:/Pics/ "), ("nas", "Pics"))


class RcloneErrorTest(unittest.TestCase):
    def test_missing_folder_lists_existing_folders(self):
        with mock.patch.object(sync, "remote_folders", return_value=["Pictures", "wallpapers"]) as rf:
            text = sync.describe_rclone_error(3, "proton:Wallpapers")
        rf.assert_called_once_with("proton:")
        self.assertIn("“Wallpapers” does not exist on “proton”", text)
        self.assertIn("Pictures, wallpapers", text)

    def test_nested_folder_looks_in_parent(self):
        with mock.patch.object(sync, "remote_folders", return_value=[]) as rf:
            sync.describe_rclone_error(3, "nas:Media/Walls")
        rf.assert_called_once_with("nas:Media")

    def test_other_codes_show_rclone_output(self):
        text = sync.describe_rclone_error(1, "proton:W", "INFO x\nERROR : login failed\n")
        self.assertIn("code 1", text)
        self.assertIn("ERROR : login failed", text)


def ui_strings():
    """Every string literal passed to _() in the package."""
    found = set()
    for path in (ROOT / "plasma_wallpicker").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == "_" and node.args
                    and isinstance(node.args[0], ast.Constant)):
                found.add(node.args[0].value)
    return found


class TranslationTest(unittest.TestCase):
    def test_every_ui_text_has_a_german_translation(self):
        self.assertEqual(sorted(ui_strings() - DE.keys()), [])

    def test_no_unused_translations(self):
        self.assertEqual(sorted(DE.keys() - ui_strings()), [])

    def test_placeholders_match(self):
        for en, de in DE.items():
            self.assertEqual(sorted(re.findall(r"{\w+}", en)), sorted(re.findall(r"{\w+}", de)), en)

    def test_switching_language(self):
        try:
            i18n.set_language("de")
            self.assertEqual(i18n._("Settings"), "Einstellungen")
            i18n.set_language("xx")
            self.assertEqual(i18n._("Settings"), "Settings")
        finally:
            i18n.set_language("en")


if __name__ == "__main__":
    unittest.main()
