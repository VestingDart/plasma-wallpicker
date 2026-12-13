"""Crash guard for live wallpapers.

Some Wallpaper Engine scenes make the KDE plugin abort inside plasmashell (for example
``std::out_of_range`` after ``unknown tex "_rt_FullDepthBuffer"``). The wallpaper is stored in
the appletsrc, so plasmashell crashes again on every restart until systemd gives up: black
screen, no taskbar. So, for every live wallpaper:

1. before setting it, the wallpaper settings of every desktop are saved (``prepare``),
2. a separate process watches plasmashell for a few seconds (``watch_live``),
3. if it crashes: stop plasmashell, write the old settings back with kwriteconfig (plasmashell
   is dead, so no D-Bus), start it again, block the wallpaper and say so (``handle_crash``).

``login_guard`` runs at login and repairs a desktop that still has a blocked wallpaper.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import plasma
from .config import CACHE_DIR, STATE_FILE, block_scene, broken_scenes, load_state, save_json
from .i18n import _

WATCH_SECONDS = 15.0
ROLLBACK_FILE = CACHE_DIR.parent / "rollback.json"
IMAGE_PLUGIN = "org.kde.image"


def plugin_id() -> str:
    from .wallpaper_engine import PLUGIN_ID
    return PLUGIN_ID


# ------------------------------------------------------------ reading the appletsrc --------- #
def desktops(text: str) -> dict[str, dict]:
    """{N: {"plugin": ..., "values": {key: value}}} for every [Containments][N] with a
    wallpaper plugin; values are the settings of that plugin."""
    plugins: dict[str, str] = {}
    settings: dict[tuple[str, str], dict[str, str]] = {}
    target: dict[str, str] | None = None
    group = None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("["):
            target, group = None, None
            if m := re.fullmatch(r"\[Containments\]\[(\d+)\]", line):
                group = m.group(1)
            elif m := re.fullmatch(r"\[Containments\]\[(\d+)\]\[Wallpaper\]\[([^\]]+)\]\[General\]",
                                   line):
                target = settings.setdefault((m.group(1), m.group(2)), {})
        elif "=" in line:
            key, value = (s.strip() for s in line.split("=", 1))
            if group and key == "wallpaperplugin":
                plugins[group] = value
            elif target is not None:
                target[key] = value
    return {n: {"plugin": p, "values": settings.get((n, p), {})} for n, p in plugins.items()}


def workshop_id(desk: dict) -> str:
    """The Wallpaper Engine wallpaper a desktop shows ("" for other plugins)."""
    if desk.get("plugin") != plugin_id():
        return ""
    values = desk.get("values", {})
    if values.get("WallpaperWorkShopId"):
        return values["WallpaperWorkShopId"]
    m = re.search(r"/([^/]+)/[^/]*\+\w+$", values.get("WallpaperSource", ""))
    return m.group(1) if m else ""


# ------------------------------------------------------------ before / after setting -------- #
def prepare(path: str, state: dict | None = None) -> dict:
    """Remembers how every desktop looks right now, before a live wallpaper is set.

    "again": the same wallpaper was just set (a double click): keep the first snapshot, its
    watcher is still running. "unsure": another live wallpaper was set only seconds ago and may
    still be loading; if Plasma crashes now, it is not clear which one was to blame."""
    state = state if state is not None else load_state()
    before = load_rollback()
    recent = time.time() - float(before.get("time") or 0) < WATCH_SECONDS
    if recent and before.get("path") == path:
        return {**before, "again": True}
    data = {"path": path, "id": Path(path).name, "current": state.get("current", ""),
            "desktops": desktops(plasma.read_appletsrc()), "time": time.time(),
            "unsure": recent}
    ROLLBACK_FILE.parent.mkdir(parents=True, exist_ok=True)
    ROLLBACK_FILE.write_text(json.dumps(data, indent=2))
    return data


def load_rollback() -> dict:
    try:
        data = json.loads(ROLLBACK_FILE.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def spawn_watch(path: str, pid: int | None) -> None:
    """Starts the watcher as its own process, so the window does not freeze and the watcher
    also finishes when the window is closed."""
    pkg_parent = str(Path(__file__).resolve().parent.parent)
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [pkg_parent, env.get("PYTHONPATH")]))
    cmd = [sys.executable, "-m", "plasma_wallpicker", "--watch-live", path]
    if pid:
        cmd += ["--pid", str(pid)]
    try:
        subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def crashed(old_pid: int | None, seconds: float = WATCH_SECONDS, poll: float = 0.5) -> bool:
    """Watches plasmashell for a while. A crash shows as: gone, or a new process id (systemd
    restarts it right away)."""
    base = old_pid or plasma.plasmashell_pid()
    if base is None:
        return False  # plasmashell was not running at all: nothing to compare with
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if plasma.plasmashell_pid() != base:
            return True
        time.sleep(poll)
    return False


def fallback_image(state: dict) -> str | None:
    """The last normal image that was set (for desktops with nothing better to go back to)."""
    from .wallpaper_engine import is_live
    return next((p for p in [state.get("current", "")] + state.get("recent", [])
                 if p and not is_live(p) and Path(p).is_file()), None)


def repairs(current: dict[str, dict], saved: dict[str, dict], blocked: set[str],
            image: str | None) -> dict[str, tuple[str, dict]]:
    """What to write for each desktop that shows a live wallpaper now: its saved settings, or
    an image if those were a blocked wallpaper too (or there are none)."""
    image_values = {"Image": Path(image).resolve().as_uri()} if image else {}
    out = {}
    for n, desk in current.items():
        if desk["plugin"] != plugin_id():
            continue
        before = saved.get(n)
        if before and before.get("plugin") and workshop_id(before) not in blocked:
            out[n] = (before["plugin"], dict(before.get("values", {})))
        else:
            out[n] = (IMAGE_PLUGIN, dict(image_values))
    return out


def restore(fixes: dict[str, tuple[str, dict]]) -> bool:
    """Stops plasmashell, writes the fixes, starts it again. True if Plasma is back."""
    unit = plasma.has_unit()
    plasma.stop_plasmashell(unit)
    kw = plasma.kwrite()
    if kw:
        for n, (plugin, values) in fixes.items():
            plasma.write_desktop(kw, n, plugin, values)
    return plasma.start_plasmashell(unit)


def notify(title: str, body: str) -> None:
    exe = shutil.which("notify-send")
    if exe:
        try:
            subprocess.run([exe, "-a", "Plasma Wallpicker", "-i", "dialog-warning", "-u", "critical",
                            title, body], capture_output=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            pass


def title_of(info: dict) -> str:
    from .wallpaper_engine import read_project
    path = info.get("path", "")
    item = read_project(Path(path), Path(path)) if path else None
    return item.title if item else (info.get("id") or path)


def handle_crash(info: dict) -> bool:
    """plasmashell crashed after a live wallpaper was set: go back, block it, tell the user.

    If another live wallpaper was set just before ("unsure"), either could be to blame: then
    nothing is blocked, and the desktops go back to an image, not to that other wallpaper."""
    wid = info.get("id") or Path(info.get("path", "")).name
    unsure = bool(info.get("unsure"))
    if wid and not unsure:
        block_scene(wid)
    state = load_state()
    blocked = broken_scenes()
    current = desktops(plasma.read_appletsrc())
    # desktops that were not saved yet still count: plasmashell may have saved the new one
    for n, desk in info.get("desktops", {}).items():
        current.setdefault(n, desk)
    saved = {} if unsure else info.get("desktops", {})
    ok = restore(repairs(current, saved, blocked, fallback_image(state)))
    if state.get("current") == info.get("path"):
        state["current"] = info.get("current", "")
        save_json(STATE_FILE, state)
    title = _("Live wallpaper crashed Plasma")
    if unsure:
        body = _("Plasma crashed while switching live wallpapers quickly. Your last image is back; "
                 "nothing was blocked. Give a live wallpaper a few seconds before switching again.")
    else:
        body = _("“{name}” made Plasma (desktop and taskbar) crash. The previous wallpaper was "
                 "restored and this wallpaper is now blocked.").format(name=title_of(info))
    if not ok:
        body += "\n" + _("Plasma did not start. Log out and back in, or restart the computer.")
    notify(title, body)
    return ok


def watch_live(path: str, old_pid: int | None, seconds: float = WATCH_SECONDS) -> bool:
    """The --watch-live process. True if it had to roll back."""
    if not crashed(old_pid, seconds):
        return False
    info = load_rollback()
    if info.get("path") != path:
        return False  # another wallpaper was set meanwhile; its own watcher takes care of it
    handle_crash(info)
    return True


# ------------------------------------------------------------ at login --------------------- #
def crash_loop(wait: float = 60.0) -> bool:
    """True if systemd gave up on plasmashell (it kept crashing) before it came up."""
    end = time.monotonic() + wait
    while time.monotonic() < end:
        if plasma.plasmashell_ready():
            return False
        if plasma._systemctl("is-failed", "--quiet", plasma.UNIT) == 0:
            return True
        time.sleep(1)
    return False


def login_guard(wait: float = 60.0) -> str:
    """Runs at login (autostart; it does not need plasmashell). Repairs desktops that show a
    blocked live wallpaper, and a crash loop on a live wallpaper that systemd gave up on."""
    current = desktops(plasma.read_appletsrc())
    blocked = broken_scenes()
    bad = {n for n, d in current.items() if workshop_id(d) and workshop_id(d) in blocked}
    if not bad and any(workshop_id(d) for d in current.values()):
        # a live wallpaper is set: if Plasma does not come up and systemd gave up, it is to blame
        if crash_loop(wait):
            for d in current.values():
                if wid := workshop_id(d):
                    block_scene(wid)
            blocked = broken_scenes()
            bad = {n for n, d in current.items() if workshop_id(d) in blocked and workshop_id(d)}
    if not bad:
        return _("Nothing to repair.")
    image = fallback_image(load_state())
    fixes = repairs({n: current[n] for n in bad}, {}, blocked, image)
    ok = restore(fixes)
    notify(_("Blocked live wallpaper removed"),
           _("A live wallpaper that crashes Plasma was still set. It was replaced by an image."))
    return _("Switched {n} desktop(s) from Wallpaper Engine back to an image.").format(n=len(fixes)) \
        + ("" if ok else "\n" + _("Plasma did not start. Log out and back in, or restart the computer."))
