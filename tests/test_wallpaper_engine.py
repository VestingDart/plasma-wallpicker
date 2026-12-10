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
        # gentle on the plugin: switch only if needed, write only changed values, source last
        self.assertIn('if (d.wallpaperPlugin !== "com.github.catsout.wallpaperEngineKde")', script)
        self.assertIn("if (String(d.readConfig(\"WallpaperSource\", '')) !==", script)
        self.assertLess(script.index('"WallpaperWorkShopId"'), script.index('"WallpaperSource"'))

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


class LiveFolderTest(unittest.TestCase):
    """Folders for live wallpapers are only remembered, Steam's files never move."""

    def test_clean_folder_names(self):
        from plasma_wallpicker.library import clean_folder
        self.assertEqual(clean_folder(" Anime / Chill/ "), "Anime/Chill")
        self.assertEqual(clean_folder("a\\b/../c"), "a/b/c")
        self.assertEqual(clean_folder("  /  "), "")

    def test_move_rename_and_dissolve(self):
        from plasma_wallpicker.library import (WE_FOLDER, live_folder, rename_live_folder,
                                               set_live_folder)
        state = {}
        a, b = "/steam/431960/111", "/steam/431960/222"
        self.assertEqual(live_folder(state, a), WE_FOLDER)
        set_live_folder(state, [a, b], "Anime/Chill")
        self.assertEqual(state["live_folders"], {"111": "Anime/Chill", "222": "Anime/Chill"})
        self.assertEqual(live_folder(state, a), WE_FOLDER + "/Anime/Chill")
        rename_live_folder(state, "Anime", "Japan")
        self.assertEqual(live_folder(state, b), WE_FOLDER + "/Japan/Chill")
        set_live_folder(state, [a], "")
        self.assertNotIn("111", state["live_folders"])
        rename_live_folder(state, "Japan", "")  # dissolve, subfolders move up
        self.assertEqual(state["live_folders"], {"222": "Chill"})
        rename_live_folder(state, "Chill", "")
        self.assertEqual(state["live_folders"], {})

    def test_scan_uses_the_remembered_folder(self):
        from plasma_wallpicker import library
        d = Path(tempfile.gettempdir())
        item = we.LiveWallpaper(d, d, d.name, "Rain", "video", "a.mp4", None)
        with mock.patch.object(we, "find_wallpapers", return_value=[item]):
            state = {"live_folders": {item.dir.name: "Cozy"}}
            self.assertEqual([e.folder for e in library.scan_live(state)],
                             [library.WE_FOLDER + "/Cozy"])
            self.assertEqual([e.folder for e in library.scan_live()], [library.WE_FOLDER])

    def test_empty_folders_are_kept_and_renamed(self):
        from plasma_wallpicker.library import (add_live_folder, live_folder_names,
                                               remove_live_folder, rename_live_folder,
                                               set_live_folder)
        state = {}
        add_live_folder(state, "Anime/Chill")
        add_live_folder(state, "Cozy")
        self.assertEqual(live_folder_names(state), ["Anime", "Anime/Chill", "Cozy"])
        set_live_folder(state, ["/steam/431960/1"], "Anime/Chill")
        rename_live_folder(state, "Anime", "Japan")
        self.assertEqual(live_folder_names(state), ["Cozy", "Japan", "Japan/Chill"])
        self.assertEqual(state["live_folders"], {"1": "Japan/Chill"})
        remove_live_folder(state, "Japan")
        self.assertEqual(live_folder_names(state), ["Cozy"])
        self.assertEqual(state["live_folders"], {})
