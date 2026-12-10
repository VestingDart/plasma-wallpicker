"""Talking to plasmashell (desktop and panels): running scripts, waiting for it, repairing it.

plasmashell draws the desktop and the taskbar. If it crashes (for example inside the Wallpaper
Engine plugin) both are gone until it restarts, and its D-Bus object is missing meanwhile:
"Cannot find 'org.kde.PlasmaShell.evaluateScript' in object /PlasmaShell".
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from .i18n import _

SERVICE, OBJECT = "org.kde.plasmashell", "/PlasmaShell"
UNIT = "plasma-plasmashell.service"
APPLETSRC = "plasma-org.kde.plasma.desktop-appletsrc"
MIN_GAP = 1.2  # seconds between two wallpaper changes, so plugins can finish loading

_last_change = 0.0


def qdbus() -> str | None:
    return shutil.which("qdbus6") or shutil.which("qdbus")


def plasmashell_ready() -> bool:
    """True when plasmashell is running and answers scripts."""
    exe = qdbus()
    if not exe:
        return False
    try:
        r = subprocess.run([exe, SERVICE, OBJECT], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0 and "evaluateScript" in r.stdout


def wait_for_plasmashell(timeout: float = 20.0) -> bool:
    """Waits while plasmashell (re)starts. False if it does not come up in time."""
    if not qdbus():
        return True  # cannot check without qdbus: just try
    end = time.monotonic() + timeout
    while True:
        if plasmashell_ready():
            return True
        if time.monotonic() >= end:
            return False
        time.sleep(0.5)


def pace() -> None:
    """Leaves MIN_GAP between two changes: switching again while a live wallpaper is still
    loading is what tends to crash plasmashell."""
    global _last_change
    wait = _last_change + MIN_GAP - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _last_change = time.monotonic()


def not_running_message() -> str:
    return _("Plasma (desktop and taskbar) is not running – it probably crashed, often inside "
             "the Wallpaper Engine plugin.\nIf the taskbar does not come back, open a terminal "
             "(Ctrl+Alt+T) and run:  plasma-wallpicker --rescue")


def gone(output: str) -> bool:
    """Does this qdbus error mean plasmashell was not there (crashed or restarting)?"""
    return any(s in output for s in ("Cannot find 'org.kde.PlasmaShell", "ServiceUnknown",
                                     "was not provided by any .service", "not registered",
                                     "No such object path"))


def evaluate(script: str) -> str | None:
    """Runs a Plasma desktop script. Returns an error message or None."""
    exe = qdbus()
    if not exe:
        return _("Neither plasma-apply-wallpaperimage nor qdbus was found.")
    return _with_plasmashell([exe, SERVICE, OBJECT, "org.kde.PlasmaShell.evaluateScript", script],
                             _("qdbus failed"))


def run_tool(cmd: list[str]) -> str | None:
    """Runs a Plasma tool that talks to plasmashell (plasma-apply-wallpaperimage)."""
    return _with_plasmashell(cmd, _("plasma-apply-wallpaperimage failed"))


def _with_plasmashell(cmd: list[str], failed: str) -> str | None:
    """Runs cmd once plasmashell is there. If plasmashell disappears during the call (it
    crashed or restarts), waits for it and tries once more. Returns an error message or None."""
    pace()
    for _attempt in range(2):
        if not wait_for_plasmashell():
            return not_running_message()
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        except subprocess.TimeoutExpired:
            r = None
        if r is not None and r.returncode == 0:
            return None
        out = "" if r is None else (r.stderr or r.stdout).strip()
        if r is not None and not gone(out) and plasmashell_ready():
            return out or failed  # a real error; Plasma itself is fine
    return not_running_message()


# ---------------------------------------------------------------- repair ---------------------- #
def config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))


def live_containments(text: str, plugin: str) -> list[str]:
    """Numbers of the desktops ([Containments][N]) in the appletsrc that use plugin."""
    found, group = [], None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("["):
            m = re.fullmatch(r"\[Containments\]\[(\d+)\]", line)
            group = m.group(1) if m else None
        elif group and line.split("=", 1)[0].strip() == "wallpaperplugin":
            if line.split("=", 1)[1].strip() == plugin:
                found.append(group)
    return found


def _systemctl(*args: str) -> int:
    try:
        return subprocess.run(["systemctl", "--user", *args], capture_output=True,
                              timeout=30).returncode
    except (OSError, subprocess.TimeoutExpired):
        return 1


def _plasmashell_running() -> bool:
    return subprocess.run(["pgrep", "-x", "plasmashell"], capture_output=True).returncode == 0


def rescue(image: str | None = None) -> str:
    """Brings desktop and taskbar back: stops plasmashell, switches desktops that use the
    Wallpaper Engine plugin back to a normal image, starts plasmashell again.
    Returns a report for the terminal."""
    from .wallpaper_engine import PLUGIN_ID
    lines = []
    has_unit = _systemctl("cat", UNIT) == 0
    # 1) stop it, so it cannot write its old settings back over ours
    if has_unit:
        _systemctl("stop", UNIT)
    elif shutil.which("kquitapp6"):
        subprocess.run(["kquitapp6", "plasmashell"], capture_output=True, timeout=30)
    for _i in range(40):
        if not _plasmashell_running():
            break
        time.sleep(0.25)
    else:
        subprocess.run(["pkill", "-x", "plasmashell"], capture_output=True)
        time.sleep(1)

    # 2) live wallpaper -> image
    rc = config_home() / APPLETSRC
    kw = shutil.which("kwriteconfig6") or shutil.which("kwriteconfig5")
    try:
        text = rc.read_text(errors="replace")
    except OSError:
        text = ""
    groups = live_containments(text, PLUGIN_ID)
    if groups and kw:
        for n in groups:
            subprocess.run([kw, "--file", APPLETSRC, "--group", "Containments", "--group", n,
                            "--key", "wallpaperplugin", "org.kde.image"], capture_output=True)
            if image:
                subprocess.run([kw, "--file", APPLETSRC, "--group", "Containments", "--group", n,
                                "--group", "Wallpaper", "--group", "org.kde.image",
                                "--group", "General", "--key", "Image",
                                Path(image).resolve().as_uri()], capture_output=True)
        lines.append(_("Switched {n} desktop(s) from Wallpaper Engine back to an image.")
                     .format(n=len(groups)))
    else:
        lines.append(_("No desktop uses Wallpaper Engine; only restarting Plasma."))

    # 3) start it again (a crash loop may have made systemd give up on it)
    if has_unit:
        _systemctl("reset-failed", UNIT)
        _systemctl("start", UNIT)
    else:
        starter = shutil.which("kstart") or shutil.which("kstart6")
        cmd = [starter, "plasmashell"] if starter else ["plasmashell"]
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    if wait_for_plasmashell(30):
        lines.append(_("✓  Desktop and taskbar are back."))
    else:
        lines.append(_("Plasma did not start. Log out and back in, or restart the computer."))
    return "\n".join(lines)
