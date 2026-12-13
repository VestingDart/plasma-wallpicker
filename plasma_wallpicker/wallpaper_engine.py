"""Wallpaper Engine support: finds the wallpapers Steam has downloaded and sets
them as live wallpapers through the KDE plugin "wallpaper-engine-kde-plugin".

Wallpaper Engine itself (app 431960) must be owned and installed in Steam:
the plugin needs its assets, and Steam downloads Workshop wallpapers you
subscribe to into ``steamapps/workshop/content/431960/<id>/``.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from .i18n import _

APP_ID = "431960"
PLUGIN_ID = "com.github.catsout.wallpaperEngineKde"
LIVE_TYPES = {"video", "scene", "web"}  # what the KDE plugin can play

_HOME = Path.home()
STEAM_ROOTS = [
    _HOME / ".local/share/Steam",
    _HOME / ".steam/steam",
    _HOME / ".var/app/com.valvesoftware.Steam/.local/share/Steam",  # Flatpak
]
# the plugin also checks these spellings of the workshop folder
_WORKSHOP_SUBDIRS = ["steamapps/workshop/content", "Steamapps/Workshop/content",
                     "Steamapps/Workshop/Content", "steamapps/Workshop/Content"]


@dataclass
class LiveWallpaper:
    dir: Path          # folder with project.json
    library: Path      # Steam library that contains it
    workshop_id: str   # folder name (Workshop id, or the project name for built-in ones)
    title: str
    type: str          # video / scene / web
    file: str          # main file relative to ``dir``
    preview: Path | None


def steam_libraries(roots: list[Path] | None = None) -> list[Path]:
    """All Steam library folders: the default ones plus those in libraryfolders.vdf."""
    found: list[Path] = []
    for root in roots if roots is not None else STEAM_ROOTS:
        if not root.is_dir():
            continue
        found.append(root)
        vdf = root / "steamapps" / "libraryfolders.vdf"
        try:
            text = vdf.read_text(errors="replace")
        except OSError:
            continue
        for m in re.finditer(r'"path"\s+"([^"]+)"', text):
            found.append(Path(m.group(1).replace("\\\\", "\\")))
    unique, seen = [], set()
    for lib in found:
        try:
            key = lib.resolve()
        except OSError:
            continue
        if key not in seen and lib.is_dir():
            seen.add(key)
            unique.append(lib)
    return unique


def project_dirs(library: Path) -> list[Path]:
    dirs = [library / sub / APP_ID for sub in _WORKSHOP_SUBDIRS]
    projects = library / "steamapps/common/wallpaper_engine/projects"
    dirs += [projects / "defaultprojects", projects / "myprojects"]
    return [d for d in dirs if d.is_dir()]


def read_project(folder: Path, library: Path) -> LiveWallpaper | None:
    try:
        project = json.loads((folder / "project.json").read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return None
    if not isinstance(project, dict):
        return None
    typ = str(project.get("type", "")).lower()
    file = str(project.get("file", ""))
    if typ not in LIVE_TYPES or not file:
        return None
    preview = folder / str(project.get("preview", "")) if project.get("preview") else None
    if preview is not None and not preview.is_file():
        preview = None
    return LiveWallpaper(folder, library, folder.name, str(project.get("title") or folder.name),
                         typ, file, preview)


def find_wallpapers(libraries: list[Path] | None = None) -> list[LiveWallpaper]:
    items: list[LiveWallpaper] = []
    for lib in libraries if libraries is not None else steam_libraries():
        for base in project_dirs(lib):
            for d in sorted(base.iterdir()):
                if d.is_dir() and (item := read_project(d, lib)):
                    items.append(item)
    return items


def is_live(path: str) -> bool:
    """True if ``path`` is a Wallpaper Engine project folder."""
    return os.path.isdir(path) and os.path.isfile(os.path.join(path, "project.json"))


def preview_of(path: str) -> str:
    """The preview image of a project folder (or ``path`` itself for normal images)."""
    if not is_live(path):
        return path
    item = read_project(Path(path), Path(path))
    return str(item.preview) if item and item.preview else ""


def plugin_installed() -> bool:
    data_dirs = [os.environ.get("XDG_DATA_HOME") or str(_HOME / ".local/share")]
    data_dirs += (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    return any(Path(d, "plasma/wallpapers", PLUGIN_ID).is_dir() for d in data_dirs if d)


def library_of(folder: Path) -> Path:
    """Steam library folder that contains a project folder."""
    for parent in folder.parents:
        if (parent / "steamapps").is_dir() or (parent / "Steamapps").is_dir():
            return parent
    return folder.parent


def plasma_script(item: LiveWallpaper) -> str:
    """Plasma script that switches every desktop to the plugin with this wallpaper.

    The values are stored the way the plugin stores them itself:
    ``SteamLibraryPath`` and ``WallpaperSource`` as file URLs, the source as
    ``<project folder>/<file>+<type>``.
    """
    source = f"{item.dir.resolve().as_uri()}/{item.file}+{item.type}"
    values = {
        "SteamLibraryPath": item.library.resolve().as_uri(),
        "WallpaperWorkShopId": item.workshop_id,
        "WallpaperSource": source,
    }
    # Every write makes the plugin reload, and reloading again while it is still starting a
    # wallpaper can crash plasmashell. So: switch the plugin only if needed, write only what
    # changed, and the source (which starts playback) last.
    writes = " ".join(
        f"if (String(d.readConfig({json.dumps(k)}, '')) !== {json.dumps(v)})"
        f" d.writeConfig({json.dumps(k)}, {json.dumps(v)});" for k, v in values.items())
    return ("for (const d of desktops()) {"
            f" if (d.wallpaperPlugin !== {json.dumps(PLUGIN_ID)}) d.wallpaperPlugin = {json.dumps(PLUGIN_ID)};"
            f" d.currentConfigGroup = ['Wallpaper', {json.dumps(PLUGIN_ID)}, 'General'];"
            f" {writes} }}")


def blocked_message() -> str:
    return _("This live wallpaper crashed Plasma before, so it is blocked. It waits in "
             "Wallpaper Engine → “Crashes Plasma”.\nRight-click → “Unblock …” puts it back into "
             "its folder, if you want to try it again.")


def apply_live(path: str) -> str | None:
    """Sets a Wallpaper Engine wallpaper. Returns an error message or None.

    Never sets a blocked one. For the others the crash guard (guard.py) remembers the previous
    wallpaper and watches plasmashell for a few seconds; if it crashes, it goes back."""
    folder = Path(path)
    item = read_project(folder, library_of(folder))
    if item is None:
        return _("This Wallpaper Engine wallpaper cannot be played (only video, scene and web).")
    from .config import broken_scenes
    if item.workshop_id in broken_scenes():
        return blocked_message()
    if not plugin_installed():
        return _("The KDE plugin for Wallpaper Engine is not installed.\n"
                 "Install “wallpaper-engine-kde-plugin” (AUR) and log out and back in.")
    from . import guard, plasma
    watch = guard.prepare(path)
    pid = plasma.plasmashell_pid()
    error = plasma.evaluate(plasma_script(item), retry=False, settle=plasma.LIVE_SETTLE)
    if not watch.get("again"):  # set twice in a row: the first watcher is still on it
        guard.spawn_watch(path, pid)
    if error == plasma.not_running_message():
        return _("Plasma crashed while starting this live wallpaper. The previous wallpaper "
                 "comes back by itself in a few seconds, and this one gets blocked.")
    return error
