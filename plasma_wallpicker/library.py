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
    # live wallpaper that crashed Plasma: shown in its own section (BROKEN), never set. Its own
    # folder stays remembered in ``folder``, so it goes back there once it is unblocked.
    broken: bool = False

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
BROKEN = "__broken__"  # view key of the "Crashes Plasma" section


# Steam owns the Wallpaper Engine files, so they are never moved on disk. Their folders are
# remembered in state.json instead, relative to the Wallpaper Engine section:
# {"live_folders": {"<workshop id>": "Anime/Chill"}} shows up as "Wallpaper Engine/Anime/Chill".
def live_key(path: str) -> str:
    return Path(path).name


def clean_folder(name: str) -> str:
    """A folder name from the user: "a / b/" -> "a/b"; "" if nothing usable is left."""
    parts = [s.strip() for s in name.replace("\\", "/").split("/")]
    return "/".join(s for s in parts if s and s not in (".", ".."))


def live_sub(folder: str) -> str:
    """"Wallpaper Engine/Anime" -> "Anime", "Wallpaper Engine" -> ""."""
    return folder[len(WE_FOLDER) + 1:] if folder.startswith(WE_FOLDER + "/") else ""


def live_folder(state: dict | None, path: str) -> str:
    sub = ((state or {}).get("live_folders") or {}).get(live_key(path))
    return f"{WE_FOLDER}/{sub}" if sub else WE_FOLDER


def set_live_folder(state: dict, paths: list[str], sub: str) -> None:
    """Put live wallpapers into a folder of the Wallpaper Engine section ("" = no folder)."""
    folders = state.setdefault("live_folders", {})
    for path in paths:
        if sub:
            folders[live_key(path)] = sub
        else:
            folders.pop(live_key(path), None)


def live_folder_names(state: dict | None, entries: list[Entry] | None = None) -> list[str]:
    """All folders of the Wallpaper Engine section, the empty ones you created included."""
    names = set((state or {}).get("live_folder_list") or [])
    names |= {live_sub(e.folder) for e in entries or [] if e.live}
    names |= {"/".join(f.split("/")[:i + 1]) for f in list(names) for i in range(f.count("/"))}
    return sorted(names - {""}, key=str.lower)


def add_live_folder(state: dict, sub: str) -> None:
    names = state.setdefault("live_folder_list", [])
    if sub and sub not in names:
        names.append(sub)


def remove_live_folder(state: dict, sub: str) -> None:
    """Remove a folder with its subfolders; the wallpapers in it go back to "no folder"."""
    def inside(f: str) -> bool:
        return f == sub or f.startswith(sub + "/")
    folders = state.setdefault("live_folders", {})
    for key, f in list(folders.items()):
        if inside(f):
            del folders[key]
    state["live_folder_list"] = [f for f in state.get("live_folder_list", []) if not inside(f)]


def rename_live_folder(state: dict, old: str, new: str) -> int:
    """Rename a folder with its subfolders ("" = dissolve it). Returns how many moved."""
    def moved_name(f: str) -> str:
        return "/".join(s for s in (new, f[len(old):].strip("/")) if s)
    state["live_folder_list"] = [moved_name(f) if f == old or f.startswith(old + "/") else f
                                 for f in state.get("live_folder_list", [])]
    state["live_folder_list"] = [f for f in dict.fromkeys(state["live_folder_list"]) if f]
    folders = state.setdefault("live_folders", {})
    n = 0
    for key, sub in list(folders.items()):
        if sub == old or sub.startswith(old + "/"):
            moved = "/".join(s for s in (new, sub[len(old):].strip("/")) if s)
            if moved:
                folders[key] = moved
            else:
                del folders[key]
            n += 1
    return n


def scan_live(state: dict | None = None) -> list[Entry]:
    """Wallpaper Engine wallpapers that Steam has downloaded. Those that crashed Plasma are
    marked broken; they keep their folder, so unblocking puts them back where they were."""
    from .config import broken_scenes
    from .wallpaper_engine import find_wallpapers
    blocked = broken_scenes()
    entries = []
    for item in find_wallpapers():
        try:
            mtime = item.dir.stat().st_mtime
        except OSError:
            continue
        entries.append(Entry(str(item.dir), item.title, live_folder(state, str(item.dir)),
                             mtime, item.type, item.workshop_id in blocked))
    return entries


def scan_all(cfg: dict, state: dict | None = None) -> list[Entry]:
    """Images from the wallpaper folder, plus Wallpaper Engine ones if enabled."""
    entries = scan(Path(cfg["wallpaper_dir"]))
    if cfg.get("wallpaper_engine", True):
        entries += scan_live(state)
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
