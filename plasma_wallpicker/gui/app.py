"""Starts the Qt application and switches between the grid and carousel views."""
from __future__ import annotations

import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication, QWidget

from ..config import APP, CONFIG_FILE, save_json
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

    def show(self, name: str, remember: bool = False):
        name = name if name in VIEWS else "grid"
        if remember and self.cfg.get("view") != name:
            self.cfg["view"] = name
            save_json(CONFIG_FILE, self.cfg)
        old, win = self.current, self.window(name)
        self.current = win
        if isinstance(win, Carousel):
            win.open()
        else:
            if old is not None:
                win.rescan()  # favorites or the active wallpaper may have changed
            win.showNormal()
            win.raise_()
            win.activateWindow()
        if old is not None and old is not win:
            old.hide()

    def toggle(self):
        win = self.current
        if win is not None and win.isVisible() and win.isActiveWindow():
            win.close()
        else:
            self.show(self.cfg.get("view", "grid"))

    def shutdown(self):
        for win in self.windows.values():
            win.pool.clear()
            win.pool.waitForDone(3000)


def run_gui(cfg: dict, state: dict, view: str | None = None) -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setDesktopFileName(APP)

    server = instance.acquire()
    if server is None:  # another instance is running and toggles its window
        return 0
    apply_theme(app)
    views = Views(cfg, state)

    def on_connection():
        conn = server.nextPendingConnection()
        if conn:
            conn.close()
        views.toggle()

    server.newConnection.connect(on_connection)
    if not cfg.get("setup_done"):
        views.show("grid")  # the welcome dialog belongs to the grid window
        QTimer.singleShot(250, views.window("grid").first_run)
    else:
        views.show(view or cfg.get("view", "grid"))
    rc = app.exec()
    views.shutdown()
    instance.release()
    return rc
