"""Starts the Qt application and wires up the main window."""
from __future__ import annotations

import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from ..config import APP
from . import instance
from .main_window import Picker
from .theme import apply_theme


def run_gui(cfg: dict, state: dict) -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setDesktopFileName(APP)

    server = instance.acquire()
    if server is None:  # another instance is running and toggles its window
        return 0
    apply_theme(app)
    win = Picker(cfg, state)

    def on_connection():
        conn = server.nextPendingConnection()
        if conn:
            conn.close()
        if win.isVisible() and win.isActiveWindow():
            win.close()
        else:
            win.showNormal()
            win.raise_()
            win.activateWindow()

    server.newConnection.connect(on_connection)
    win.show()
    if not cfg.get("setup_done"):
        QTimer.singleShot(250, win.first_run)
    rc = app.exec()
    win.pool.clear()
    win.pool.waitForDone(3000)
    instance.release()
    return rc
