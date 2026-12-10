"""Single instance: a second launch toggles the window of the first one."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from PyQt6.QtCore import QProcess
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication

from ..config import APP

SERVER_NAME = f"{APP}-{os.getuid()}"
# directory that contains the plasma_wallpicker package
PACKAGE_ROOT = Path(__file__).resolve().parents[2]
_server: QLocalServer | None = None


def acquire(view: str) -> QLocalServer | None:
    """Becomes the running instance. Returns None if another instance was
    found; that one has then been asked to show (or toggle) ``view``."""
    global _server
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(300):
        sock.write(f"show:{view}".encode())
        sock.flush()
        sock.waitForBytesWritten(300)
        return None
    QLocalServer.removeServer(SERVER_NAME)
    _server = QLocalServer()
    _server.listen(SERVER_NAME)
    return _server


def release() -> None:
    if _server is not None:
        _server.close()


def restart_app() -> None:
    """Restarts the picker, e.g. so a new language takes effect."""
    release()
    QProcess.startDetached(sys.executable, ["-m", "plasma_wallpicker"], str(PACKAGE_ROOT))
    QApplication.quit()
