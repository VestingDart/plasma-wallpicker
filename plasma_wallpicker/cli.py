"""Command line entry point: GUI, --random and --sync."""
from __future__ import annotations

import argparse
import random
import sys

from .config import APP, load_config, load_state
from .i18n import _, set_language
from .library import scan_all
from .sync import cli_sync
from .wallpaper import apply_wallpaper, remember_applied


def cli_random(cfg: dict, state: dict) -> int:
    entries = [e for e in scan_all(cfg, state) if e.path != state.get("current")]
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
    args = ap.parse_args(argv)
    if args.sync:
        return cli_sync(cfg)
    if args.random:
        return cli_random(cfg, state)
    from .gui.app import run_gui  # Qt is only imported when the GUI is needed
    view = args.view or (cfg.get("shortcut_view", "carousel") if args.shortcut else "grid")
    return run_gui(cfg, state, view)
