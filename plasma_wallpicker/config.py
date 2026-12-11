"""Paths, configuration and persistent state (favorites, recently used)."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

APP = "plasma-wallpicker"
CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP
CACHE_DIR = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / APP / "thumbs"
CONFIG_FILE = CONFIG_DIR / "config.json"
STATE_FILE = CONFIG_DIR / "state.json"
# Scenes the KDE plugin is known to crash on (std::out_of_range in libWallpaperEngineKde.so)
KNOWN_BROKEN = ("2644495685", "2981249186")


def xdg_pictures() -> Path:
    try:
        out = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True,
                             text=True, timeout=2).stdout.strip()
        if out and Path(out) != Path.home():
            return Path(out)
    except Exception:
        pass
    return Path.home() / "Pictures"


def default_config() -> dict:
    return {
        "wallpaper_dir": str(xdg_pictures() / "Wallpapers"),
        "source": "local",             # "local" = local folder only, "rclone" = cloud via rclone
        "rclone_remote": "",           # e.g. "proton:Wallpapers", "gdrive:Wallpapers"
        "sync_mode": "mirror",         # "mirror" = exact mirror, "copy" = only add new files
        "close_after_apply": False,
        "also_lockscreen": False,
        "setup_done": False,           # welcome dialog already shown?
        "language": "en",              # "en" or "de"
        "shortcut_view": "carousel",   # what the keyboard shortcut opens: "carousel" or "grid"
        "wallpaper_engine": True,      # also show Wallpaper Engine wallpapers from Steam
        # Wallpaper Engine scenes that crashed Plasma: never set again (Workshop ids)
        "broken_scenes": list(KNOWN_BROKEN),
        "scene_hint_shown": False,     # the one-time "scenes can crash Plasma" hint
    }


def load_json(path: Path, default: dict) -> dict:
    try:
        data = json.loads(path.read_text())
        if isinstance(data, dict):
            return {**default, **data}
    except Exception:
        pass
    return dict(default)


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    os.chmod(tmp, 0o600)  # may contain the Steam API key: readable for you only
    tmp.replace(path)


def save_config(cfg: dict) -> None:
    """Saves the config. The list of broken scenes is merged with the one on disk: the crash
    guard runs in its own process and may have added one while a window had the config open."""
    try:
        on_disk = json.loads(CONFIG_FILE.read_text()).get("broken_scenes") or []
    except Exception:
        on_disk = []
    cfg["broken_scenes"] = list(dict.fromkeys([*cfg.get("broken_scenes", []), *on_disk]))
    save_json(CONFIG_FILE, cfg)


def broken_scenes() -> set[str]:
    """Workshop ids of the scenes that must not be set (always read fresh from disk)."""
    return {str(i) for i in load_config().get("broken_scenes", [])}


def block_scene(workshop_id: str) -> None:
    cfg = load_config()
    if workshop_id not in cfg["broken_scenes"]:
        cfg["broken_scenes"].append(workshop_id)
    save_config(cfg)


def unblock_scene(cfg: dict, workshop_id: str) -> None:
    """Takes a scene off the list (in cfg and on disk)."""
    disk = load_config()
    for c in (cfg, disk):
        c["broken_scenes"] = [i for i in c.get("broken_scenes", []) if i != workshop_id]
    save_json(CONFIG_FILE, disk)
    save_config(cfg)


def load_config() -> dict:
    cfg = load_json(CONFIG_FILE, default_config())
    try:
        raw = json.loads(CONFIG_FILE.read_text())
    except Exception:
        raw = None
    if isinstance(raw, dict):
        # configs from older versions: keep cloud mode and skip the welcome dialog
        if "source" not in raw and raw.get("rclone_remote"):
            cfg["source"] = "rclone"
        if "setup_done" not in raw:
            cfg["setup_done"] = True
    cfg.pop("view", None)  # older versions: one view for everything, now see shortcut_view
    return cfg


def load_state() -> dict:
    return load_json(STATE_FILE, {"current": "", "favorites": [], "recent": []})
