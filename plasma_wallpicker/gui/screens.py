"""Which screen you are on, so the switcher opens there."""
from __future__ import annotations

from PyQt6.QtCore import QPoint
from PyQt6.QtDBus import QDBusConnection, QDBusInterface
from PyQt6.QtGui import QCursor, QGuiApplication, QScreen


def kwin_active_output() -> str:
    """Name of the output KWin considers active (where you are working), "" if unknown."""
    try:
        kwin = QDBusInterface("org.kde.KWin", "/KWin", "org.kde.KWin", QDBusConnection.sessionBus())
        if not kwin.isValid():
            return ""
        kwin.setTimeout(500)
        reply = kwin.call("activeOutputName")
        args = reply.arguments()
        return str(args[0]) if args else ""
    except Exception:
        return ""


def current_screen() -> QScreen | None:
    """The screen you are on: KWin's active output, else the one under the mouse pointer."""
    screens = QGuiApplication.screens()
    name = kwin_active_output()
    for s in screens:
        if name and s.name() == name:
            return s
    # X11 knows the pointer position everywhere; on Wayland this is only a guess
    pos: QPoint = QCursor.pos()
    return QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
