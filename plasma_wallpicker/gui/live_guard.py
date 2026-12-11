"""Blocked live wallpapers in the windows: badge, asking before setting, unblocking."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import QMessageBox, QWidget

from ..config import broken_scenes, unblock_scene
from ..i18n import _
from ..library import Entry
from ..wallpaper_engine import blocked_message, is_live

BLOCKED_COLOR = "#dc2626"


def blocked_badge() -> tuple[str, str]:
    return "⚠  " + _("CRASHES PLASMA"), BLOCKED_COLOR


def is_blocked(path: str, blocked: set[str] | None = None) -> bool:
    if not is_live(path):
        return False
    return Path(path).name in (blocked if blocked is not None else broken_scenes())


def may_apply(parent: QWidget, cfg: dict, path: str, entry: Entry | None) -> bool:
    """Never sets a blocked live wallpaper (it crashed Plasma before)."""
    if is_blocked(path):
        QMessageBox.warning(parent, _("Blocked"), blocked_message())
        return False
    return True


def ask_unblock(parent: QWidget, cfg: dict, path: str) -> bool:
    """Takes a wallpaper off the block list after a warning. True if it was unblocked."""
    answer = QMessageBox.warning(
        parent, _("Unblock"),
        _("This wallpaper made Plasma crash. If it happens again, the previous wallpaper comes "
          "back by itself and it is blocked again.\n\nUnblock it?"),
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    if answer != QMessageBox.StandardButton.Yes:
        return False
    unblock_scene(cfg, Path(path).name)
    return True
