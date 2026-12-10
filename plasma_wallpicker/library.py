"""Finding images in the wallpaper folder."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff", ".jxl", ".avif", ".heic"}


@dataclass
class Entry:
    path: str
    name: str
    folder: str  # relative to the wallpaper folder, "" = top level
    mtime: float
    kind: str = "image"  # "image", or for Wallpaper Engine: "video", "scene", "web"

    @property
    def live(self) -> bool:
        return self.kind != "image"


def scan(root: Path) -> list[Entry]:
    entries: list[Entry] = []
    if not root.is_dir():
        return entries
    for dirpath, dirnames, filenames in os.walk(root, followlinks=True):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        rel = os.path.relpath(dirpath, root)
        rel = "" if rel == "." else rel.replace(os.sep, "/")
        for fn in filenames:
            if fn.startswith(".") or Path(fn).suffix.lower() not in EXTS:
                continue
            full = os.path.join(dirpath, fn)
            try:
                mtime = os.stat(full).st_mtime
            except OSError:
                continue
            entries.append(Entry(full, Path(fn).stem, rel, mtime))
    return entries


WE_FOLDER = "Wallpaper Engine"


def scan_live() -> list[Entry]:
    """Wallpaper Engine wallpapers that Steam has downloaded."""
    from .wallpaper_engine import find_wallpapers
    entries = []
    for item in find_wallpapers():
        try:
            mtime = item.dir.stat().st_mtime
        except OSError:
            continue
        entries.append(Entry(str(item.dir), item.title, WE_FOLDER, mtime, item.type))
    return entries


def scan_all(cfg: dict) -> list[Entry]:
    """Images from the wallpaper folder, plus Wallpaper Engine ones if enabled."""
    entries = scan(Path(cfg["wallpaper_dir"]))
    if cfg.get("wallpaper_engine", True):
        entries += scan_live()
    return entries


def watch_dirs(cfg: dict) -> list[str]:
    """Folders whose changes should trigger a rescan."""
    root = Path(cfg["wallpaper_dir"])
    dirs = []
    if root.is_dir():
        dirs = [str(root)] + [str(Path(dp) / d) for dp, dns, _files in os.walk(root, followlinks=True)
                              for d in dns if not d.startswith(".")]
    if cfg.get("wallpaper_engine", True):
        from .wallpaper_engine import project_dirs, steam_libraries
        for lib in steam_libraries():
            dirs += [str(d) for d in project_dirs(lib)]
    return dirs[:2000]
