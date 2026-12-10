"""Warns when an image is smaller than the screen, since Plasma then has to
enlarge it and it looks blurry (the small thumbnails hide this)."""
from __future__ import annotations

from PyQt6.QtCore import QSize
from PyQt6.QtGui import QImageReader
from PyQt6.QtWidgets import QApplication

from ..i18n import _
from ..wallpaper_engine import is_live


def screen_pixels() -> QSize:
    """Largest physical screen resolution (scaling taken into account)."""
    best = QSize()
    for s in QApplication.screens():
        size = s.size() * s.devicePixelRatio()
        if size.width() * size.height() > best.width() * best.height():
            best = size
    return best


def image_size(path: str) -> QSize:
    if is_live(path):
        return QSize()
    reader = QImageReader(path)
    reader.setAutoTransform(True)
    return reader.size()


def low_resolution_note(path: str) -> str:
    """Empty, or a short warning if the image is clearly smaller than the screen."""
    img, scr = image_size(path), screen_pixels()
    if not img.isValid() or scr.isEmpty():
        return ""
    # cover-fill: what counts is how much the image gets enlarged
    factor = max(scr.width() / img.width(), scr.height() / img.height())
    if factor < 1.25:
        return ""
    return _("⚠  only {w}×{h} – your screen has {sw}×{sh}, so it looks blurry").format(
        w=img.width(), h=img.height(), sw=scr.width(), sh=scr.height())
