"""Setting the wallpaper (desktop and lock screen) through Plasma's tools."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .config import STATE_FILE, save_json
from .i18n import _
from .wallpaper_engine import apply_live, is_live


def file_url(path: str) -> str:
    return Path(path).resolve().as_uri()


def apply_wallpaper(path: str, lockscreen: bool = False) -> str | None:
    """Sets the wallpaper on all screens. Returns an error message or None.

    ``path`` can also be a Wallpaper Engine project folder (live wallpaper);
    the lock screen only takes images, so it is left alone then.
    """
    if is_live(path):
        return apply_live(path)
    error = None
    exe = shutil.which("plasma-apply-wallpaperimage")
    if exe:
        r = subprocess.run([exe, path], capture_output=True, text=True, timeout=15)
        if r.returncode != 0:
            error = (r.stderr or r.stdout).strip() or _("plasma-apply-wallpaperimage failed")
    else:
        qdbus = shutil.which("qdbus6") or shutil.which("qdbus")
        if not qdbus:
            return _("Neither plasma-apply-wallpaperimage nor qdbus was found.")
        script = (
            "for (const d of desktops()) {"
            " d.wallpaperPlugin = 'org.kde.image';"
            " d.currentConfigGroup = ['Wallpaper', 'org.kde.image', 'General'];"
            f" d.writeConfig('Image', {json.dumps(file_url(path))}); }}"
        )
        r = subprocess.run([qdbus, "org.kde.plasmashell", "/PlasmaShell",
                            "org.kde.PlasmaShell.evaluateScript", script],
                           capture_output=True, text=True, timeout=15)
        if r.returncode != 0:
            error = (r.stderr or r.stdout).strip() or _("qdbus failed")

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
