"""Live wallpapers that crashed Plasma: badge, never set, unblocking."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import QMessageBox, QWidget

from ..config import broken_scenes, unblock_scenes
from ..i18n import _
from ..wallpaper_engine import blocked_message, is_live

BLOCKED_COLOR = "#dc2626"


def blocked_badge() -> tuple[str, str]:
    return "⚠  " + _("CRASHES PLASMA"), BLOCKED_COLOR


def broken_label() -> str:
    return _("Crashes Plasma")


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


def ask_unblock(parent: QWidget, cfg: dict, paths: list[str]) -> bool:
    """Takes wallpapers off the block list after a warning; they go back to their folder.
    True if they were unblocked."""
    answer = QMessageBox.warning(
        parent, _("Unblock"),
        _("These wallpapers made Plasma crash. They go back to their folder. If one crashes "
          "Plasma again, the previous wallpaper comes back by itself and it is blocked again."
          "\n\nUnblock {n}?").format(n=len(paths)),
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    if answer != QMessageBox.StandardButton.Yes:
        return False
    unblock_scenes(cfg, {Path(p).name for p in paths})
    return True
