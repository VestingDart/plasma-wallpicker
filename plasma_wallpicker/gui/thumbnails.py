"""Thumbnails, generated in background threads and cached on disk."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

from PyQt6.QtCore import QObject, QRunnable, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QImage, QImageReader

from ..config import CACHE_DIR
from ..wallpaper_engine import preview_of

THUMB_W, THUMB_H = 480, 270


class ThumbSignals(QObject):
    done = pyqtSignal(str, QImage)

def thumb_cache_path(path: str, w: int = THUMB_W, h: int = THUMB_H) -> Path:
    try:
        st = os.stat(path)
        key = f"{path}|{st.st_mtime_ns}|{st.st_size}|{w}x{h}"
    except OSError:
        key = path
    return CACHE_DIR / (hashlib.sha1(key.encode()).hexdigest() + ".jpg")


def make_thumb(path: str, w: int = THUMB_W, h: int = THUMB_H, cache: bool = True) -> QImage:
    """Loads ``path`` scaled and center-cropped to w x h (cached on disk if ``cache``)."""
    cache_file = thumb_cache_path(path, w, h) if cache else None
    if cache_file and cache_file.exists():
        img = QImage(str(cache_file))
        if not img.isNull():
            return img
    target = QSize(w, h)
    source = preview_of(path)  # Wallpaper Engine folders: their preview image
    if not source:
        return QImage()
    reader = QImageReader(source)
    reader.setAutoTransform(True)
    size = reader.size()
    if size.isValid():
        reader.setScaledSize(size.scaled(target, Qt.AspectRatioMode.KeepAspectRatioByExpanding))
    img = reader.read()
    if img.isNull():
        return img
    img = img.scaled(target, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                     Qt.TransformationMode.SmoothTransformation)
    x = max(0, (img.width() - w) // 2)
    y = max(0, (img.height() - h) // 2)
    img = img.copy(x, y, w, h).convertToFormat(QImage.Format.Format_RGB32)
    if cache_file:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        img.save(str(cache_file), "JPG", 88)
    return img


class ThumbJob(QRunnable):
    def __init__(self, path: str, signals: ThumbSignals,
                 size: tuple[int, int] = (THUMB_W, THUMB_H), cache: bool = True):
        super().__init__()
        self.path, self.signals, self.size, self.cache = path, signals, size, cache

    def run(self):
        try:
            img = make_thumb(self.path, *self.size, cache=self.cache)
        except Exception:
            img = QImage()
        self.signals.done.emit(self.path, img)
