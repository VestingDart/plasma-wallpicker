"""Setting the wallpaper (desktop and lock screen) through Plasma's tools."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .config import STATE_FILE, save_json
from .plasma import evaluate, run_tool
from .wallpaper_engine import apply_live, is_live


def file_url(path: str) -> str:
    return Path(path).resolve().as_uri()


def image_script(path: str) -> str:
    """Plasma script for an image; only switches the plugin where it is a different one."""
    return ("for (const d of desktops()) {"
            " if (d.wallpaperPlugin !== 'org.kde.image') d.wallpaperPlugin = 'org.kde.image';"
            " d.currentConfigGroup = ['Wallpaper', 'org.kde.image', 'General'];"
            f" d.writeConfig('Image', {json.dumps(file_url(path))}); }}")


def apply_wallpaper(path: str, lockscreen: bool = False) -> str | None:
    """Sets the wallpaper on all screens. Returns an error message or None.

    ``path`` can also be a Wallpaper Engine project folder (live wallpaper);
    the lock screen only takes images, so it is left alone then.
    """
    if is_live(path):
        return apply_live(path)
    exe = shutil.which("plasma-apply-wallpaperimage")
    if exe:
        error = run_tool([exe, path])
    else:
        error = evaluate(image_script(path))

    if lockscreen:
        kw = shutil.which("kwriteconfig6") or shutil.which("kwriteconfig5")
        if kw:
            for key in ("Image", "PreviewImage"):
                subprocess.run([kw, "--file", "kscreenlockerrc", "--group", "Greeter",
                                "--group", "Wallpaper", "--group", "org.kde.image",
                                "--group", "General", "--key", key, file_url(path)],
                               capture_output=True, timeout=10)
    return error


def remember_applied(state: dict, path: str) -> None:
    state["current"] = path
    recent = [p for p in state.get("recent", []) if p != path]
    state["recent"] = [path] + recent[:49]
    save_json(STATE_FILE, state)
