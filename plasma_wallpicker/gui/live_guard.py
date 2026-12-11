"""Blocked live wallpapers in the windows: badge, asking before setting, unblocking."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import QMessageBox, QWidget

from ..config import broken_scenes, save_config, unblock_scene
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
    """Asks before a live wallpaper is set: never a blocked one; before the first scene a
    one-time hint that scenes can crash Plasma."""
    if is_blocked(path):
        QMessageBox.warning(parent, _("Blocked"), blocked_message())
        return False
    if entry is not None and entry.kind == "scene" and not cfg.get("scene_hint_shown"):
        answer = QMessageBox.question(
            parent, _("Scene wallpaper"),
            _("Scenes are only partly supported by the KDE plugin and can make Plasma (desktop "
              "and taskbar) crash. Video wallpapers are safer.\n\nIf Plasma crashes, the previous "
              "wallpaper comes back by itself and the scene gets blocked.\n\nSet it anyway?"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        cfg["scene_hint_shown"] = True
        save_config(cfg)
        return answer == QMessageBox.StandardButton.Yes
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
