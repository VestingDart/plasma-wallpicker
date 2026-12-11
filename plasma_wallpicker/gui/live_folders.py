"""Folders for Wallpaper Engine wallpapers (they stay where Steam put them, see library.py)."""
from __future__ import annotations

from typing import Callable

from PyQt6.QtWidgets import QInputDialog, QLineEdit, QMenu, QWidget

from ..config import STATE_FILE, save_json
from ..i18n import _
from ..library import (Entry, add_live_folder, clean_folder, live_folder_names, live_sub,
                       remove_live_folder, rename_live_folder, set_live_folder)

MIME = "application/x-plasma-wallpicker-paths"


def ask_folder(parent: QWidget, title: str, text: str = "") -> str:
    """Ask for a folder name; "" if cancelled or empty."""
    name, ok = QInputDialog.getText(
        parent, title, _("Folder name (use / for subfolders, e.g. Anime/Chill):"),
        QLineEdit.EchoMode.Normal, text)
    return clean_folder(name) if ok else ""


def move_live(state: dict, paths: list[str], sub: str) -> None:
    set_live_folder(state, paths, sub)
    add_live_folder(state, sub)
    save_json(STATE_FILE, state)


def create_folder(parent: QWidget, state: dict, inside: str = "") -> str:
    """Asks for a name and creates an (empty) folder, optionally inside another one."""
    name = ask_folder(parent, _("New folder"))
    if not name:
        return ""
    folder = f"{inside}/{name}" if inside else name
    add_live_folder(state, folder)
    save_json(STATE_FILE, state)
    return folder


def folder_menu(parent: QWidget, state: dict, entries: list[Entry], paths: list[str],
                on_done: Callable[[], None]) -> QMenu | None:
    """Submenu "Move to folder" for the live wallpapers among paths (None if there are none)."""
    by_path = {e.path: e for e in entries}
    # broken ones keep the folder they go back to when unblocked
    live = [p for p in paths if p in by_path and by_path[p].live and not by_path[p].broken]
    if not live:
        return None
    current = {live_sub(by_path[p].folder) for p in live}
    subs = live_folder_names(state, entries)

    def move(sub: str):
        move_live(state, live, sub)
        on_done()

    def new_folder():
        folder = ask_folder(parent, _("New folder"))
        if folder:
            move(folder)

    title = _("Move to folder") if len(live) == 1 else \
        _("Move {n} live wallpapers to folder").format(n=len(live))
    m = QMenu("📁  " + title, parent)
    for f in [""] + subs:
        a = m.addAction(_("No folder") if not f else "    " * (f.count("/") + 1) + f.split("/")[-1],
                        lambda f=f: move(f))
        if current == {f}:
            a.setCheckable(True)
            a.setChecked(True)
            a.setEnabled(False)
    m.addSeparator()
    m.addAction("＋  " + _("New folder …"), new_folder)
    return m


def rename_folder(parent: QWidget, state: dict, sub: str) -> bool:
    new = ask_folder(parent, _("Rename folder"), sub)
    if not new or new == sub:
        return False
    rename_live_folder(state, sub, new)
    save_json(STATE_FILE, state)
    return True


def dissolve_folder(state: dict, sub: str) -> None:
    """Remove the folder; every live wallpaper in it (and its subfolders) goes back to no folder."""
    remove_live_folder(state, sub)
    save_json(STATE_FILE, state)
