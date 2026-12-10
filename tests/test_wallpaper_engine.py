"""Wallpaper Engine: finding Steam libraries and projects, and the Plasma script."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from plasma_wallpicker import wallpaper, wallpaper_engine as we


def project(folder: Path, **data):
    folder.mkdir(parents=True)
    (folder / "project.json").write_text(json.dumps(data))
    if data.get("preview"):
        (folder / data["preview"]).write_bytes(b"x")


class WallpaperEngineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.steam = base / "Steam"
        self.other = base / "Games"  # second library, listed in libraryfolders.vdf
        (self.steam / "steamapps").mkdir(parents=True)
        (self.other / "steamapps").mkdir(parents=True)
        (self.steam / "steamapps/libraryfolders.vdf").write_text(
            '"libraryfolders"\n{\n "0" { "path" "%s" }\n "1" { "path" "%s" }\n}\n'
            % (self.steam, self.other))
        ws = self.steam / "steamapps/workshop/content/431960"
        project(ws / "111", title="Misty Mountains", type="Video", file="rain.mp4",
                preview="preview.jpg")
        project(ws / "222", title="Some App", type="application", file="app.exe")
        (ws / "333").mkdir()
        (ws / "333/project.json").write_text("{broken")
        project(self.other / "steamapps/workshop/content/431960/444", title="City",
                type="scene", file="scene.pkg", preview="preview.gif")
        project(self.steam / "steamapps/common/wallpaper_engine/projects/defaultprojects/clouds",
                title="Clouds", type="web", file="index.html")

    def tearDown(self):
        self.tmp.cleanup()

    def test_finds_libraries_from_vdf(self):
        libs = we.steam_libraries([self.steam, Path("/missing")])
        self.assertEqual([p.name for p in libs], ["Steam", "Games"])

    def test_finds_playable_wallpapers_only(self):
        items = we.find_wallpapers(we.steam_libraries([self.steam]))
        found = {(i.workshop_id, i.type, i.title) for i in items}
        self.assertEqual(found, {("111", "video", "Misty Mountains"), ("444", "scene", "City"),
                                 ("clouds", "web", "Clouds")})
        clouds = next(i for i in items if i.workshop_id == "clouds")
        self.assertIsNone(clouds.preview)

    def test_preview_and_library_lookup(self):
        folder = self.other / "steamapps/workshop/content/431960/444"
        self.assertTrue(we.is_live(str(folder)))
        self.assertTrue(we.preview_of(str(folder)).endswith("444/preview.gif"))
        self.assertEqual(we.library_of(folder), self.other)
        self.assertEqual(we.preview_of("/some/image.jpg"), "/some/image.jpg")

    def test_plasma_script_uses_the_plugins_own_format(self):
        item = we.read_project(self.steam / "steamapps/workshop/content/431960/111", self.steam)
        script = we.plasma_script(item)
        self.assertIn('d.wallpaperPlugin = "com.github.catsout.wallpaperEngineKde"', script)
        self.assertIn(f'"SteamLibraryPath", "{self.steam.resolve().as_uri()}"', script)
        self.assertIn('"WallpaperWorkShopId", "111"', script)
        self.assertIn('/431960/111/rain.mp4+video"', script)

    def test_apply_wallpaper_sends_folders_to_the_plugin(self):
        folder = str(self.steam / "steamapps/workshop/content/431960/111")
        with mock.patch.object(wallpaper, "apply_live", return_value=None) as live:
            self.assertIsNone(wallpaper.apply_wallpaper(folder, lockscreen=True))
        live.assert_called_once_with(folder)

    def test_missing_plugin_gives_a_clear_error(self):
        folder = str(self.steam / "steamapps/workshop/content/431960/111")
        with mock.patch.object(we, "plugin_installed", return_value=False):
            self.assertIn("wallpaper-engine-kde-plugin", we.apply_live(folder))


if __name__ == "__main__":
    unittest.main()
