"""Thumbnails, generated in background threads and cached on disk."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

from PyQt6.QtCore import QObject, QRunnable, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QImage, QImageReader

from ..config import CACHE_DIR

THUMB_W, THUMB_H = 480, 270
THUMB = QSize(THUMB_W, THUMB_H)


class ThumbSignals(QObject):
    done = pyqtSignal(str, QImage)

def thumb_cache_path(path: str) -> Path:
    try:
        st = os.stat(path)
        key = f"{path}|{st.st_mtime_ns}|{st.st_size}|{THUMB_W}x{THUMB_H}"
    except OSError:
        key = path
    return CACHE_DIR / (hashlib.sha1(key.encode()).hexdigest() + ".jpg")

def make_thumb(path: str) -> QImage:
    cache = thumb_cache_path(path)
    if cache.exists():
        img = QImage(str(cache))
        if not img.isNull():
            return img
    reader = QImageReader(path)
    reader.setAutoTransform(True)
    size = reader.size()
    if size.isValid():
        reader.setScaledSize(size.scaled(THUMB, Qt.AspectRatioMode.KeepAspectRatioByExpanding))
    img = reader.read()
    if img.isNull():
        return img
    img = img.scaled(THUMB, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                     Qt.TransformationMode.SmoothTransformation)
    x = max(0, (img.width() - THUMB_W) // 2)
    y = max(0, (img.height() - THUMB_H) // 2)
    img = img.copy(x, y, THUMB_W, THUMB_H).convertToFormat(QImage.Format.Format_RGB32)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    img.save(str(cache), "JPG", 88)
    return img

class ThumbJob(QRunnable):
    def __init__(self, path: str, signals: ThumbSignals):
        super().__init__()
        self.path, self.signals = path, signals

    def run(self):
        try:
            img = make_thumb(self.path)
        except Exception:
            img = QImage()
        self.signals.done.emit(self.path, img)
