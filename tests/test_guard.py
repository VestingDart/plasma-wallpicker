"""Crash guard for live wallpapers: rollback after a plasmashell crash, the block list, and that
a blocked wallpaper is never set. Nothing here talks to a real Plasma: subprocess, systemctl,
pgrep and kwriteconfig are all mocked."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from plasma_wallpicker import cli, config, guard, plasma, wallpaper_engine as we

PLUGIN = we.PLUGIN_ID
GONE = "Cannot find 'org.kde.PlasmaShell.evaluateScript' in object /PlasmaShell at org.kde.plasmashell"


def appletsrc(desks: dict) -> str:
    """{N: (plugin, {key: value})} -> appletsrc text, with a panel that must stay untouched."""
    out = ["[Containments][9]", "plugin=org.kde.panel", ""]
    for n, (plugin, values) in desks.items():
        out += [f"[Containments][{n}]", "activityId=x", f"wallpaperplugin={plugin}", ""]
        out += [f"[Containments][{n}][Wallpaper][{plugin}][General]"]
        out += [f"{k}={v}" for k, v in values.items()] + [""]
    return "\n".join(out)


def scene_values(wid: str) -> dict:
    return {"SteamLibraryPath": "file:///steam", "WallpaperWorkShopId": wid,
            "WallpaperSource": f"file:///steam/steamapps/workshop/content/431960/{wid}/scene.pkg+scene"}


class Sandbox(unittest.TestCase):
    """Config, state, cache and ~/.config all in a temporary folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.cfg_file, self.state_file = base / "cfg/config.json", base / "cfg/state.json"
        self.xdg = base / "xdg"
        self.xdg.mkdir()
        self.image = base / "last.jpg"
        self.image.write_bytes(b"x")
        for p in [mock.patch.object(config, "CONFIG_FILE", self.cfg_file),
                  mock.patch.object(config, "STATE_FILE", self.state_file),
                  mock.patch.object(guard, "STATE_FILE", self.state_file),
                  mock.patch.object(guard, "ROLLBACK_FILE", base / "cache/rollback.json"),
                  mock.patch.object(config, "xdg_pictures", return_value=base),
                  mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.xdg)})]:
            p.start()
            self.addCleanup(p.stop)

    def write_applets(self, desks: dict):
        (self.xdg / plasma.APPLETSRC).write_text(appletsrc(desks))

    def write_state(self, **state):
        config.save_json(self.state_file, {"current": "", "favorites": [], "recent": [], **state})


class ParseTest(unittest.TestCase):
    def test_reads_plugin_and_settings_of_every_desktop(self):
        text = appletsrc({"1": ("org.kde.image", {"Image": "file:///a.jpg"}),
                          "3": (PLUGIN, scene_values("555"))})
        desks = guard.desktops(text)
        self.assertEqual(set(desks), {"1", "3"})  # not the panel
        self.assertEqual(desks["1"], {"plugin": "org.kde.image", "values": {"Image": "file:///a.jpg"}})
        self.assertEqual(guard.workshop_id(desks["3"]), "555")
        self.assertEqual(guard.workshop_id(desks["1"]), "")

    def test_workshop_id_from_the_source_alone(self):
        values = {"WallpaperSource": "file:///x/431960/777/scene.pkg+scene"}
        self.assertEqual(guard.workshop_id({"plugin": PLUGIN, "values": values}), "777")

    def test_repairs_go_back_to_what_was_there(self):
        now = {"1": {"plugin": PLUGIN, "values": scene_values("555")},
               "2": {"plugin": PLUGIN, "values": scene_values("555")},
               "4": {"plugin": "org.kde.image", "values": {}}}
        saved = {"1": {"plugin": "org.kde.image", "values": {"Image": "file:///old.jpg"}},
                 "2": {"plugin": PLUGIN, "values": scene_values("666")}}
        fixes = guard.repairs(now, saved, blocked={"555"}, image="/pics/last.jpg")
        self.assertEqual(fixes["1"], ("org.kde.image", {"Image": "file:///old.jpg"}))
        self.assertEqual(fixes["2"], (PLUGIN, scene_values("666")))  # a working live one stays
        self.assertNotIn("4", fixes)  # not a live wallpaper: left alone

    def test_saved_blocked_wallpaper_or_nothing_saved_gives_an_image(self):
        now = {"1": {"plugin": PLUGIN, "values": scene_values("555")}}
        saved = {"1": {"plugin": PLUGIN, "values": scene_values("666")}}
        fixes = guard.repairs(now, saved, blocked={"555", "666"}, image="/pics/last.jpg")
        self.assertEqual(fixes["1"], ("org.kde.image", {"Image": "file:///pics/last.jpg"}))
        self.assertEqual(guard.repairs(now, {}, {"555"}, None)["1"], ("org.kde.image", {}))


class BlockListTest(Sandbox):
    def test_known_broken_scenes_are_blocked_from_the_start(self):
        self.assertTrue({"2644495685", "2981249186"} <= config.broken_scenes())

    def test_a_window_saving_its_old_config_keeps_a_new_block(self):
        window_cfg = config.load_config()  # a window opened before the crash
        config.block_scene("555")            # the guard process blocks it meanwhile
        window_cfg["language"] = "de"
        config.save_config(window_cfg)       # the window saves its (older) config
        self.assertIn("555", config.broken_scenes())
        self.assertEqual(config.load_config()["language"], "de")

    def test_show_again_removes_them_everywhere(self):
        config.block_scene("555")
        config.block_scene("666")
        window_cfg = config.load_config()
        config.unblock_scenes(window_cfg, {"555"})
        self.assertNotIn("555", config.broken_scenes())
        self.assertIn("666", config.broken_scenes())
        self.assertNotIn("555", window_cfg["broken_scenes"])
        config.unblock_scenes(window_cfg)  # all
        self.assertEqual(config.broken_scenes(), set())

    def test_crashed_wallpaper_waits_aside_and_goes_back_to_its_folder(self):
        from plasma_wallpicker import library
        lib = Path(self.tmp.name) / "Steam"
        ws = lib / "steamapps/workshop/content/431960"
        for wid in ("555", "666"):
            (ws / wid).mkdir(parents=True)
            (ws / wid / "project.json").write_text(json.dumps({"type": "scene", "file": "s.pkg"}))
        state = {"live_folders": {"555": "Berge", "666": "Berge"}}

        def scan():
            with mock.patch.object(we, "STEAM_ROOTS", [lib]):
                return {Path(e.path).name: e for e in library.scan_live(state)}

        config.block_scene("555")
        es = scan()
        self.assertTrue(es["555"].broken)
        self.assertFalse(es["666"].broken)
        # the old place is kept while it is blocked ...
        self.assertEqual(es["555"].folder, "Wallpaper Engine/Berge")
        self.assertEqual(state["live_folders"]["555"], "Berge")
        # ... so unblocking puts it right back there
        config.unblock_scenes(config.load_config(), {"555"})
        es = scan()
        self.assertFalse(es["555"].broken)
        self.assertEqual(es["555"].folder, "Wallpaper Engine/Berge")

class RollbackTest(Sandbox):
    def test_crash_restores_the_previous_wallpaper_blocks_and_notifies(self):
        scene = "/steam/steamapps/workshop/content/431960/555"
        self.write_state(current=scene, recent=[scene, str(self.image)])
        info = {"path": scene, "id": "555", "current": str(self.image),
                "desktops": {"1": {"plugin": "org.kde.image",
                                   "values": {"Image": self.image.as_uri()}}}}
        self.write_applets({"1": (PLUGIN, scene_values("555"))})  # plasmashell saved the scene
        calls = []

        def run(cmd, **_kw):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, "", "")

        with mock.patch.object(plasma.subprocess, "run", side_effect=run), \
             mock.patch.object(guard.subprocess, "run", side_effect=run), \
             mock.patch.object(plasma.shutil, "which", side_effect=lambda n: f"/usr/bin/{n}"), \
             mock.patch.object(guard.shutil, "which", side_effect=lambda n: f"/usr/bin/{n}"), \
             mock.patch.object(plasma, "plasmashell_pid", return_value=None), \
             mock.patch.object(plasma, "wait_for_plasmashell", return_value=True), \
             mock.patch.object(plasma.time, "sleep"):
            self.assertTrue(guard.handle_crash(info))

        flat = [" ".join(c) for c in calls]
        stop = flat.index(f"systemctl --user stop {plasma.UNIT}")
        writes = [i for i, c in enumerate(flat) if c.startswith("/usr/bin/kwriteconfig6")]
        reset = flat.index(f"systemctl --user reset-failed {plasma.UNIT}")
        start = flat.index(f"systemctl --user start {plasma.UNIT}")
        # written while plasmashell is stopped, then systemd's crash counter reset and started
        self.assertTrue(writes and stop < min(writes) and max(writes) < reset < start)
        self.assertIn(["/usr/bin/kwriteconfig6", "--file", plasma.APPLETSRC, "--group", "Containments",
                       "--group", "1", "--key", "wallpaperplugin", "org.kde.image"], calls)
        self.assertTrue(any(c[-2:] == ["Image", self.image.as_uri()] for c in calls))
        self.assertFalse(any("--group" in c and "9" in c for c in calls))  # panel untouched
        self.assertIn("555", config.broken_scenes())
        self.assertEqual(json.loads(self.state_file.read_text())["current"], str(self.image))
        self.assertTrue(any(c[0] == "/usr/bin/notify-send" for c in calls))

    def test_crash_after_quick_switching_blocks_nothing(self):
        self.write_state(recent=[str(self.image)])
        info = {"path": "/w/555", "id": "555", "unsure": True,
                "desktops": {"1": {"plugin": PLUGIN, "values": scene_values("444")}}}
        self.write_applets({"1": (PLUGIN, scene_values("555"))})
        with mock.patch.object(guard, "restore", return_value=True) as restore, \
             mock.patch.object(guard, "notify") as note:
            guard.handle_crash(info)
        self.assertNotIn("555", config.broken_scenes())
        self.assertNotIn("444", config.broken_scenes())
        # not back to 444 (it may be the one to blame): back to the last image
        restore.assert_called_once_with({"1": ("org.kde.image", {"Image": self.image.as_uri()})})
        self.assertIn("quickly", note.call_args[0][1])

    def test_snapshots_know_about_quick_switching_and_double_clicks(self):
        self.write_applets({"1": ("org.kde.image", {"Image": "file:///a.jpg"})})
        first = guard.prepare("/w/444", {"current": "/a.jpg"})
        self.assertFalse(first["unsure"])
        again = guard.prepare("/w/444", {"current": "/w/444"})  # clicked twice
        self.assertTrue(again["again"])
        self.assertEqual(guard.load_rollback()["current"], "/a.jpg")  # first snapshot kept
        other = guard.prepare("/w/555", {"current": "/w/444"})  # seconds later: another one
        self.assertTrue(other["unsure"])

    def test_watcher_rolls_back_only_on_a_crash(self):
        scene = "/steam/workshop/555"
        guard.ROLLBACK_FILE.parent.mkdir(parents=True)
        guard.ROLLBACK_FILE.write_text(json.dumps({"path": scene, "id": "555"}))
        with mock.patch.object(guard.time, "sleep"), \
             mock.patch.object(guard, "handle_crash") as crash:
            with mock.patch.object(plasma, "plasmashell_pid", return_value=100):
                self.assertFalse(guard.watch_live(scene, 100, seconds=0.05))
            crash.assert_not_called()
            # crashed: gone, then restarted by systemd with a new id
            with mock.patch.object(plasma, "plasmashell_pid", side_effect=[None, 230, 230]):
                self.assertTrue(guard.watch_live(scene, 100, seconds=5))
            crash.assert_called_once()
            # another wallpaper was set meanwhile: its own watcher handles it
            crash.reset_mock()
            with mock.patch.object(plasma, "plasmashell_pid", return_value=231):
                self.assertFalse(guard.watch_live("/steam/workshop/other", 100, seconds=5))
            crash.assert_not_called()

    def test_login_guard_removes_a_blocked_scene(self):
        self.write_state(recent=[str(self.image)])
        self.write_applets({"1": (PLUGIN, scene_values("2644495685")),
                            "2": ("org.kde.image", {"Image": "file:///x.jpg"})})
        with mock.patch.object(guard, "restore", return_value=True) as restore, \
             mock.patch.object(guard, "notify") as note:
            guard.login_guard(wait=0)
        restore.assert_called_once_with({"1": ("org.kde.image", {"Image": self.image.as_uri()})})
        note.assert_called_once()

    def test_login_guard_leaves_a_working_live_wallpaper_alone(self):
        self.write_applets({"1": (PLUGIN, scene_values("555"))})
        with mock.patch.object(plasma, "plasmashell_ready", return_value=True), \
             mock.patch.object(guard, "restore") as restore:
            guard.login_guard(wait=5)
        restore.assert_not_called()
        self.assertNotIn("555", config.broken_scenes())

    def test_login_guard_breaks_a_crash_loop_systemd_gave_up_on(self):
        self.write_applets({"1": (PLUGIN, scene_values("555"))})
        with mock.patch.object(plasma, "plasmashell_ready", return_value=False), \
             mock.patch.object(plasma, "_systemctl", return_value=0), \
             mock.patch.object(guard, "restore", return_value=True) as restore, \
             mock.patch.object(guard, "notify"):
            guard.login_guard(wait=5)
        restore.assert_called_once()
        self.assertIn("555", config.broken_scenes())


class ApplyTest(Sandbox):
    def setUp(self):
        super().setUp()
        lib = Path(self.tmp.name) / "Steam"
        (lib / "steamapps").mkdir(parents=True)
        self.folder = lib / "steamapps/workshop/content/431960/555"
        self.folder.mkdir(parents=True)
        (self.folder / "project.json").write_text(
            json.dumps({"title": "Broken City", "type": "scene", "file": "scene.pkg"}))
        for p in [mock.patch.object(we, "plugin_installed", return_value=True),
                  mock.patch.object(guard, "spawn_watch"),
                  mock.patch.object(plasma, "plasmashell_pid", return_value=100)]:
            p.start()
            self.addCleanup(p.stop)

    def test_a_blocked_scene_is_never_sent_to_plasma(self):
        config.block_scene("555")
        with mock.patch.object(plasma, "evaluate") as evaluate:
            self.assertIn("blocked", we.apply_live(str(self.folder)))
        evaluate.assert_not_called()
        guard.spawn_watch.assert_not_called()

    def test_live_wallpapers_are_saved_set_once_and_watched(self):
        self.write_applets({"1": ("org.kde.image", {"Image": "file:///a.jpg"})})
        with mock.patch.object(plasma, "evaluate", return_value=None) as evaluate:
            self.assertIsNone(we.apply_live(str(self.folder)))
        self.assertEqual(evaluate.call_args.kwargs, {"retry": False, "settle": plasma.LIVE_SETTLE})
        guard.spawn_watch.assert_called_once_with(str(self.folder), 100)
        saved = guard.load_rollback()
        self.assertEqual(saved["id"], "555")
        self.assertEqual(saved["desktops"]["1"]["values"], {"Image": "file:///a.jpg"})

    def test_a_crash_during_the_call_is_not_retried(self):
        with mock.patch.object(plasma, "pace"), mock.patch.object(plasma.time, "sleep"), \
             mock.patch.object(plasma, "qdbus", return_value="/usr/bin/qdbus6"), \
             mock.patch.object(plasma, "wait_for_plasmashell", return_value=True), \
             mock.patch.object(plasma, "plasmashell_ready", return_value=False), \
             mock.patch.object(plasma.subprocess, "run",
                               return_value=subprocess.CompletedProcess([], 1, "", GONE)) as run:
            msg = we.apply_live(str(self.folder))
        self.assertEqual(run.call_count, 1)  # the restarted plasmashell does not get it again
        self.assertIn("previous wallpaper", msg)
        guard.spawn_watch.assert_called_once()  # the watcher still runs and rolls back

    def test_random_skips_blocked_scenes(self):
        config.block_scene("555")
        image_dir = Path(self.tmp.name) / "walls"
        image_dir.mkdir()
        cfg = {**config.load_config(), "wallpaper_dir": str(image_dir), "wallpaper_engine": True}
        live = mock.Mock(path=str(self.folder), live=True)
        with mock.patch.object(cli, "scan_all", return_value=[live]), \
             mock.patch.object(cli, "apply_wallpaper") as apply:
            self.assertEqual(cli.cli_random(cfg, {"current": ""}), 1)
        apply.assert_not_called()


if __name__ == "__main__":
    unittest.main()
