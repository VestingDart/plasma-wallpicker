"""Talking to plasmashell: waiting while it restarts, clear errors, and the --rescue repair."""
import subprocess
import unittest
from unittest import mock

from plasma_wallpicker import plasma

GONE = "Cannot find 'org.kde.PlasmaShell.evaluateScript' in object /PlasmaShell at org.kde.plasmashell"


def done(code=0, out="", err=""):
    return subprocess.CompletedProcess([], code, out, err)


class PlasmaTest(unittest.TestCase):
    def setUp(self):
        patches = [mock.patch.object(plasma, "pace"), mock.patch.object(plasma.time, "sleep"),
                   mock.patch.object(plasma, "qdbus", return_value="/usr/bin/qdbus6")]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_retries_once_when_plasmashell_restarts_during_the_call(self):
        with mock.patch.object(plasma, "wait_for_plasmashell", return_value=True), \
             mock.patch.object(plasma, "plasmashell_ready", return_value=False), \
             mock.patch.object(plasma.subprocess, "run",
                               side_effect=[done(1, err=GONE), done(0)]) as run:
            self.assertIsNone(plasma.evaluate("script"))
        self.assertEqual(run.call_count, 2)

    def test_clear_message_when_plasmashell_stays_gone(self):
        with mock.patch.object(plasma, "wait_for_plasmashell", return_value=False):
            msg = plasma.evaluate("script")
        self.assertIn("plasma-wallpicker --rescue", msg)
        self.assertNotIn("Cannot find", msg)

    def test_crash_on_both_attempts_gives_the_clear_message(self):
        with mock.patch.object(plasma, "wait_for_plasmashell", return_value=True), \
             mock.patch.object(plasma, "plasmashell_ready", return_value=False), \
             mock.patch.object(plasma.subprocess, "run", return_value=done(1, err=GONE)):
            self.assertIn("--rescue", plasma.evaluate("script"))

    def test_real_errors_are_passed_on(self):
        with mock.patch.object(plasma, "wait_for_plasmashell", return_value=True), \
             mock.patch.object(plasma, "plasmashell_ready", return_value=True), \
             mock.patch.object(plasma.subprocess, "run", return_value=done(1, err="TypeError: x")):
            self.assertEqual(plasma.evaluate("script"), "TypeError: x")

    def test_finds_desktops_with_the_live_plugin(self):
        text = """[ActionPlugins][0]
wallpaperplugin=nope

[Containments][1]
activityId=a
wallpaperplugin=com.github.catsout.wallpaperEngineKde

[Containments][1][Wallpaper][com.github.catsout.wallpaperEngineKde][General]
WallpaperSource=file:///x+video

[Containments][2]
plugin=org.kde.panel
wallpaperplugin=org.kde.image

[Containments][7]
wallpaperplugin=com.github.catsout.wallpaperEngineKde
"""
        self.assertEqual(plasma.live_containments(text, "com.github.catsout.wallpaperEngineKde"),
                         ["1", "7"])


class PacingTest(unittest.TestCase):
    def test_waits_between_two_changes(self):
        plasma._next_change = 0.0
        with mock.patch.object(plasma.time, "monotonic", side_effect=[100.0, 100.0, 100.5, 101.7]), \
             mock.patch.object(plasma.time, "sleep") as sleep:
            plasma.pace()
            plasma.pace()
        sleep.assert_called_once()
        self.assertAlmostEqual(sleep.call_args[0][0], plasma.MIN_GAP - 0.5)

    def test_live_wallpapers_get_longer_to_load(self):
        plasma._next_change = 0.0
        with mock.patch.object(plasma.time, "monotonic", side_effect=[100.0, 100.0, 102.0, 105.0]), \
             mock.patch.object(plasma.time, "sleep") as sleep:
            plasma.pace(plasma.LIVE_SETTLE)
            plasma.pace()  # clicked again 2 s after a live wallpaper
        self.assertAlmostEqual(sleep.call_args[0][0], plasma.LIVE_SETTLE - 2.0)


if __name__ == "__main__":
    unittest.main()
