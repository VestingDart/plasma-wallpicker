"""Starts the Qt application. The main window (grid) is the normal program;
the carousel is the quick switcher the keyboard shortcut opens on top."""
from __future__ import annotations

import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication, QWidget

from ..config import APP
from . import instance
from .carousel import Carousel
from .main_window import Picker
from .theme import apply_theme

VIEWS = ("grid", "carousel")


class Views:
    """Creates the windows on demand and shows one of them at a time."""

    def __init__(self, cfg: dict, state: dict):
        self.cfg, self.state = cfg, state
        self.windows: dict[str, QWidget] = {}
        self.current: QWidget | None = None

    def window(self, name: str) -> QWidget:
        if name not in self.windows:
            cls = Carousel if name == "carousel" else Picker
            self.windows[name] = cls(self.cfg, self.state, self)
        return self.windows[name]

    def show(self, name: str):
        """Shows a view. The switcher opens on top of the main window, which stays open."""
        name = name if name in VIEWS else "grid"
        win = self.window(name)
        if isinstance(win, Carousel):
            win.open()
        else:
            if win.isVisible() or "carousel" in self.windows:
                win.rescan()  # favorites or the active wallpaper may have changed
            win.showNormal()
            win.raise_()
            win.activateWindow()
            switcher = self.windows.get("carousel")
            if switcher is not None and switcher.isVisible():
                switcher.hide()

    def request(self, name: str):
        """Another launch asked for ``name``: the switcher toggles, the main window comes up."""
        win = self.windows.get(name)
        if name == "carousel" and win is not None and win.isVisible() and win.isActiveWindow():
            win.close()
        else:
            self.show(name)

    def save(self):
        grid = self.windows.get("grid")
        if grid is not None:
            grid.save_ui()

    def shutdown(self):
        for win in self.windows.values():
            win.pool.clear()
            win.pool.waitForDone(3000)


def run_gui(cfg: dict, state: dict, view: str = "grid") -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setDesktopFileName(APP)

    if not cfg.get("setup_done"):
        view = "grid"  # the welcome dialog belongs to the main window
    server = instance.acquire(view)
    if server is None:  # another instance is running and toggles its window
        return 0
    apply_theme(app)
    views = Views(cfg, state)

    def on_connection():
        conn = server.nextPendingConnection()
        if conn is None:
            return
        conn.waitForReadyRead(300)
        msg = bytes(conn.readAll()).decode(errors="replace")
        conn.close()
        views.request(msg.partition(":")[2] or "grid")

    server.newConnection.connect(on_connection)
    if not cfg.get("setup_done"):
        views.show("grid")  # the welcome dialog belongs to the grid window
        QTimer.singleShot(250, views.window("grid").first_run)
    else:
        views.show(view)
    # also when the session ends or the app is quit without closing its windows
    app.aboutToQuit.connect(views.save)
    rc = app.exec()
    views.shutdown()
    instance.release()
    return rc
