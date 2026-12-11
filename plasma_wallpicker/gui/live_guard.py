"""Blocked live wallpapers in the windows: they are hidden, and never set."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import QMessageBox, QWidget

from ..config import broken_scenes
from ..i18n import _
from ..wallpaper_engine import blocked_message, is_live


def is_blocked(path: str, blocked: set[str] | None = None) -> bool:
    if not is_live(path):
        return False
    return Path(path).name in (blocked if blocked is not None else broken_scenes())


def may_apply(parent: QWidget, path: str) -> bool:
    """Never sets a blocked live wallpaper (it crashed Plasma before)."""
    if is_blocked(path):
        QMessageBox.warning(parent, _("Blocked"), blocked_message())
        return False
    return True
