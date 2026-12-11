"""Command line entry point: GUI, --random, --sync and --rescue."""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

from .config import APP, load_config, load_state
from .i18n import _, set_language
from .library import scan_all
from .sync import cli_sync
from .wallpaper import apply_wallpaper, remember_applied


def cli_random(cfg: dict, state: dict) -> int:
    from .config import broken_scenes
    blocked = broken_scenes()
    entries = [e for e in scan_all(cfg, state)
               if e.path != state.get("current") and not (e.live and Path(e.path).name in blocked)]
    if not entries:
        print(_("No wallpapers found in {path}").format(path=cfg["wallpaper_dir"]), file=sys.stderr)
        return 1
    e = random.choice(entries)
    err = apply_wallpaper(e.path, cfg.get("also_lockscreen", False))
    if err:
        print(err, file=sys.stderr)
        return 1
    remember_applied(state, e.path)
    print(e.path)
    return 0


def main(argv: list[str] | None = None) -> int:
    cfg, state = load_config(), load_state()
    set_language(cfg.get("language", "en"))
    ap = argparse.ArgumentParser(prog=APP, description=_("Wallpaper picker for KDE Plasma"))
    ap.add_argument("--random", action="store_true", help=_("set a random wallpaper (no GUI)"))
    ap.add_argument("--sync", action="store_true", help=_("sync the folder with the cloud storage (rclone)"))
    ap.add_argument("--view", choices=("grid", "carousel"),
                    help=_("open a specific view: grid or carousel"))
    ap.add_argument("--shortcut", action="store_true",
                    help=_("what the keyboard shortcut runs: opens the view chosen in the settings"))
    ap.add_argument("--guard", action="store_true",
                    help=_("at login: remove a live wallpaper that is blocked because it crashed Plasma"))
    ap.add_argument("--watch-live", metavar="PATH", help=argparse.SUPPRESS)
    ap.add_argument("--pid", type=int, help=argparse.SUPPRESS)
    ap.add_argument("--rescue", action="store_true",
                    help=_("desktop or taskbar gone? switch back to an image and restart Plasma"))
    args = ap.parse_args(argv)
    if args.watch_live:
        from .guard import watch_live
        watch_live(args.watch_live, args.pid)
        return 0
    if args.guard:
        from .guard import login_guard
        print(login_guard())
        return 0
    if args.rescue:
        from .guard import fallback_image
        from .plasma import rescue
        print(rescue(fallback_image(state)))
        return 0
    if args.sync:
        return cli_sync(cfg)
    if args.random:
        return cli_random(cfg, state)
    from .gui.app import run_gui  # Qt is only imported when the GUI is needed
    view = args.view or (cfg.get("shortcut_view", "carousel") if args.shortcut else "grid")
    return run_gui(cfg, state, view)
