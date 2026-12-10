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
