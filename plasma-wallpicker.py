#!/usr/bin/env python3
"""Plasma Wallpicker – a wallpaper picker for KDE Plasma.

Shows every image in a local folder as a thumbnail grid, grouped by
subfolder. One click sets the image as the desktop wallpaper. The folder can
optionally be synced with a cloud storage via rclone (Proton Drive, Google
Drive, Nextcloud/WebDAV, SFTP, S3, OneDrive, …).

Usage:
  plasma-wallpicker            open the picker (run again to close it)
  plasma-wallpicker --random   set a random wallpaper without the GUI
  plasma-wallpicker --sync     sync the folder with the cloud storage once (rclone)

The UI is English by default; German can be selected in the settings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

APP = "plasma-wallpicker"
CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP
CACHE_DIR = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / APP / "thumbs"
CONFIG_FILE = CONFIG_DIR / "config.json"
STATE_FILE = CONFIG_DIR / "state.json"
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff", ".jxl", ".avif", ".heic"}
THUMB_W, THUMB_H = 480, 270

LANGUAGES = {"en": "English", "de": "Deutsch"}
LANG = "en"


def _(text: str) -> str:
    """Translates a UI text. English is the source language."""
    return DE.get(text, text) if LANG == "de" else text

# German translations (English is the source language)
DE = {
    # core / command line
    "Local folder": "Lokaler Ordner",
    "Neither plasma-apply-wallpaperimage nor qdbus was found.":
        "Weder plasma-apply-wallpaperimage noch qdbus gefunden.",
    "plasma-apply-wallpaperimage failed": "plasma-apply-wallpaperimage fehlgeschlagen",
    "qdbus failed": "qdbus fehlgeschlagen",
    "Local mode: no cloud storage configured, nothing to sync.":
        "Lokaler Modus: kein Cloud-Speicher eingerichtet, nichts zu synchronisieren.",
    "rclone is not installed (sudo pacman -S rclone).":
        "rclone ist nicht installiert (sudo pacman -S rclone).",
    "No wallpapers found in {path}": "Keine Wallpaper gefunden in {path}",
    "Wallpaper picker for KDE Plasma": "Wallpaper-Auswahl für KDE Plasma",
    "set a random wallpaper (no GUI)": "zufälliges Wallpaper setzen (ohne GUI)",
    "sync the folder with the cloud storage (rclone)":
        "Ordner mit dem Cloud-Speicher abgleichen (rclone)",
    # grid
    "● ACTIVE": "● AKTIV",
    "Loading …": "Wird geladen …",
    "Cannot be loaded": "Kann nicht geladen werden",
    # welcome dialog
    "Welcome": "Willkommen",
    "Welcome to Wallpicker 👋": "Willkommen beim Wallpicker 👋",
    "Where should your wallpapers come from? You can change this any time under ⚙ Settings.":
        "Woher sollen deine Wallpaper kommen? Das kannst du später jederzeit unter "
        "⚙ Einstellungen ändern.",
    "From this computer": "Von diesem Computer",
    "Use images from a folder on this PC": "Bilder aus einem Ordner auf diesem PC verwenden",
    "From a cloud storage": "Aus einem Cloud-Speicher",
    "Skip": "Überspringen",
    "Folder on this computer": "Ordner auf diesem Computer",
    "Enter the path to the folder that contains your wallpapers. Subfolders become "
    "categories in the picker.":
        "Gib den Pfad zu dem Ordner ein, in dem deine Wallpaper liegen. Unterordner werden "
        "im Picker zu Kategorien.",
    "Browse …": "Durchsuchen …",
    "Back": "Zurück",
    "Done": "Fertig",
    "Choose wallpaper folder": "Wallpaper-Ordner wählen",
    "Please enter a path or pick one with “Browse …”.":
        "Bitte einen Pfad eingeben oder über „Durchsuchen …“ wählen.",
    "Please enter a full path, e.g. {path}": "Bitte einen vollständigen Pfad angeben, z. B. {path}",
    "That is a file, not a folder.": "Das ist eine Datei, kein Ordner.",
    "Create folder?": "Ordner anlegen?",
    "The folder\n{path}\ndoes not exist yet. Create it now?":
        "Den Ordner\n{path}\ngibt es noch nicht. Jetzt anlegen?",
    "Could not create the folder: {error}": "Konnte den Ordner nicht anlegen: {error}",
    # settings
    "Settings": "Einstellungen",
    "Where should the wallpapers come from?": "Woher sollen die Wallpaper kommen?",
    "Language": "Sprache",
    "Source": "Quelle",
    "Local folder only": "Nur lokaler Ordner",
    "Cloud storage via rclone": "Cloud-Speicher über rclone",
    "Choose …": "Wählen …",
    "Remote": "Remote",
    "Folder in the cloud": "Ordner in der Cloud",
    "Folder in the cloud storage, e.g. Wallpapers": "Ordner im Cloud-Speicher, z. B. Wallpapers",
    "Sync": "Abgleich",
    "Mirror (local = cloud)": "Spiegeln (lokal = Cloud)",
    "Add only (never delete locally)": "Nur hinzufügen (lokal nie löschen)",
    "Whatever you delete in the cloud is removed locally too.":
        "Was du in der Cloud löschst, verschwindet auch lokal.",
    "New images are added, nothing is ever deleted locally.":
        "Neue Bilder kommen dazu, lokal wird nie etwas gelöscht.",
    "Test connection": "Verbindung testen",
    "Testing …": "Teste …",
    "✓  Connected – {n} images found": "✓  Verbunden – {n} Bilder gefunden",
    "unknown error": "unbekannter Fehler",
    "not configured": "nicht eingerichtet",
    "Please choose a remote first.": "Bitte zuerst ein Remote angeben.",
    "To connect a new cloud storage (Proton Drive, Google Drive, Nextcloud, SFTP, …) run "
    "<b>rclone config</b> in a terminal, then reopen this dialog. See DEPLOY.md for details.":
        "Neuen Cloud-Speicher verbinden (Proton Drive, Google Drive, Nextcloud, SFTP, …): im "
        "Terminal <b>rclone config</b> ausführen, danach diesen Dialog neu öffnen. Details "
        "stehen in DEPLOY.de.md.",
    "No cloud storage configured yet. Run <b>rclone config</b> in a terminal (Proton Drive, "
    "Google Drive, Nextcloud, SFTP, …), then reopen this dialog.":
        "Noch kein Cloud-Speicher eingerichtet. Im Terminal <b>rclone config</b> ausführen "
        "(Proton Drive, Google Drive, Nextcloud, SFTP, …), danach diesen Dialog neu öffnen.",
    "Folder missing": "Ordner fehlt",
    "Please enter a local folder.": "Bitte einen lokalen Ordner angeben.",
    "Remote missing": "Remote fehlt",
    "Please choose an rclone remote.": "Bitte ein rclone-Remote angeben.",
    "Save": "Speichern",
    "Cancel": "Abbrechen",
    # main window
    "Lock screen too": "Auch Sperrbildschirm",
    "Close after choosing": "Nach Auswahl schließen",
    "Sync now": "Jetzt synchronisieren",
    "Syncing …": "Sync läuft …",
    "Open folder": "Ordner öffnen",
    "Language, source, folder and cloud storage (Ctrl+,)":
        "Sprache, Quelle, Ordner und Cloud-Speicher (Strg+,)",
    "All": "Alle",
    "Search …": "Suchen …",
    "Name": "Name",
    "Newest first": "Neueste zuerst",
    "Random": "Zufällig",
    "Rescan folder (F5)": "Ordner neu einlesen (F5)",
    "Set a random wallpaper from this view (Ctrl+R)":
        "Zufälliges Wallpaper aus dieser Ansicht setzen (Strg+R)",
    "Click  set   ·   Right-click  more   ·   Ctrl+D  favorite   ·   Esc  close":
        "Klick  setzen   ·   Rechtsklick  mehr   ·   Strg+D  Favorit   ·   Esc  schließen",
    "LIBRARY": "BIBLIOTHEK",
    "FOLDERS": "ORDNER",
    "Favorites": "Favoriten",
    "Recently used": "Zuletzt benutzt",
    "Top level": "Hauptordner",
    "{n} wallpapers": "{n} Wallpaper",
    "of {total}": "von {total}",
    "✓  Settings saved": "✓  Einstellungen gespeichert",
    "Folder missing: {path}": "Ordner fehlt: {path}",
    "click “Sync now”": "„Jetzt synchronisieren“ klicken",
    "choose a folder in the settings": "in den Einstellungen einen Ordner wählen",
    "No images in {path}": "Keine Bilder in {path}",
    "Error": "Fehler",
    "✓  Set: {name}": "✓  Gesetzt: {name}",
    "(+ lock screen)": "(+ Sperrbildschirm)",
    "Set as wallpaper": "Als Hintergrund setzen",
    "Set as wallpaper + lock screen": "Hintergrund + Sperrbildschirm",
    "Add to favorites": "Zu Favoriten",
    "Remove from favorites": "Aus Favoriten entfernen",
    "Open in image viewer": "Im Bildbetrachter öffnen",
    "Show in file manager": "Im Dateimanager zeigen",
    "rclone missing": "rclone fehlt",
    "Syncing with {source} …": "Synchronisiere mit {source} …",
    "Sync failed": "Sync fehlgeschlagen",
    "rclone exited with code {code}.\nIs the remote “{remote}” configured?\n"
    "Test in a terminal:  rclone lsd {remote}":
        "rclone beendete sich mit Code {code}.\nIst das Remote „{remote}“ eingerichtet?\n"
        "Test im Terminal:  rclone lsd {remote}",
    "✓  Sync finished": "✓  Sync fertig",
}


# --------------------------------------------------------------------------- #
# Configuration, state and translations
# --------------------------------------------------------------------------- #
def xdg_pictures() -> Path:
    try:
        out = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True,
                             text=True, timeout=2).stdout.strip()
        if out and Path(out) != Path.home():
            return Path(out)
    except Exception:
        pass
    return Path.home() / "Pictures"


def default_config() -> dict:
    return {
        "wallpaper_dir": str(xdg_pictures() / "Wallpapers"),
        "source": "local",             # "local" = local folder only, "rclone" = cloud via rclone
        "rclone_remote": "",           # e.g. "proton:Wallpapers", "gdrive:Wallpapers"
        "sync_mode": "mirror",         # "mirror" = exact mirror, "copy" = only add new files
        "close_after_apply": False,
        "also_lockscreen": False,
        "setup_done": False,           # welcome dialog already shown?
        "language": "en",              # "en" or "de"
    }


def load_json(path: Path, default: dict) -> dict:
    try:
        data = json.loads(path.read_text())
        if isinstance(data, dict):
            return {**default, **data}
    except Exception:
        pass
    return dict(default)


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tmp.replace(path)


def load_config() -> dict:
    cfg = load_json(CONFIG_FILE, default_config())
    try:
        raw = json.loads(CONFIG_FILE.read_text())
    except Exception:
        raw = None
    if isinstance(raw, dict):
        # configs from older versions: keep cloud mode and skip the welcome dialog
        if "source" not in raw and raw.get("rclone_remote"):
            cfg["source"] = "rclone"
        if "setup_done" not in raw:
            cfg["setup_done"] = True
    return cfg


def load_state() -> dict:
    return load_json(STATE_FILE, {"current": "", "favorites": [], "recent": []})


# --------------------------------------------------------------------------- #
# Finding images
# --------------------------------------------------------------------------- #
@dataclass
class Entry:
    path: str
    name: str
    folder: str  # relative to the wallpaper folder, "" = top level
    mtime: float


def scan(root: Path) -> list[Entry]:
    entries: list[Entry] = []
    if not root.is_dir():
        return entries
    for dirpath, dirnames, filenames in os.walk(root, followlinks=True):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        rel = os.path.relpath(dirpath, root)
        rel = "" if rel == "." else rel.replace(os.sep, "/")
        for fn in filenames:
            if fn.startswith(".") or Path(fn).suffix.lower() not in EXTS:
                continue
            full = os.path.join(dirpath, fn)
            try:
                mtime = os.stat(full).st_mtime
            except OSError:
                continue
            entries.append(Entry(full, Path(fn).stem, rel, mtime))
    return entries


# --------------------------------------------------------------------------- #
# Setting the wallpaper
# --------------------------------------------------------------------------- #
def file_url(path: str) -> str:
    return Path(path).resolve().as_uri()


def apply_wallpaper(path: str, lockscreen: bool = False) -> str | None:
    """Sets the wallpaper on all screens. Returns an error message or None."""
    error = None
    exe = shutil.which("plasma-apply-wallpaperimage")
    if exe:
        r = subprocess.run([exe, path], capture_output=True, text=True, timeout=15)
        if r.returncode != 0:
            error = (r.stderr or r.stdout).strip() or _("plasma-apply-wallpaperimage failed")
    else:
        qdbus = shutil.which("qdbus6") or shutil.which("qdbus")
        if not qdbus:
            return _("Neither plasma-apply-wallpaperimage nor qdbus was found.")
        script = (
            "for (const d of desktops()) {"
            " d.wallpaperPlugin = 'org.kde.image';"
            " d.currentConfigGroup = ['Wallpaper', 'org.kde.image', 'General'];"
            f" d.writeConfig('Image', {json.dumps(file_url(path))}); }}"
        )
        r = subprocess.run([qdbus, "org.kde.plasmashell", "/PlasmaShell",
                            "org.kde.PlasmaShell.evaluateScript", script],
                           capture_output=True, text=True, timeout=15)
        if r.returncode != 0:
            error = (r.stderr or r.stdout).strip() or _("qdbus failed")

    if lockscreen:
        kw = shutil.which("kwriteconfig6") or shutil.which("kwriteconfig5")
        if kw:
            for key in ("Image", "PreviewImage"):
                subprocess.run([kw, "--file", "kscreenlockerrc", "--group", "Greeter",
                                "--group", "Wallpaper", "--group", "org.kde.image",
                                "--group", "General", "--key", key, file_url(path)],
                               capture_output=True, timeout=10)
    return error


def remember_applied(state: dict, path: str) -> None:
    state["current"] = path
    recent = [p for p in state.get("recent", []) if p != path]
    state["recent"] = [path] + recent[:49]
    save_json(STATE_FILE, state)


# --------------------------------------------------------------------------- #
# Cloud sync and command line modes
# --------------------------------------------------------------------------- #
PROVIDERS = {
    "protondrive": "Proton Drive", "drive": "Google Drive", "onedrive": "OneDrive",
    "dropbox": "Dropbox", "webdav": "WebDAV / Nextcloud", "sftp": "SFTP", "s3": "S3",
    "smb": "SMB / NAS", "ftp": "FTP", "pcloud": "pCloud", "mega": "MEGA", "box": "Box",
    "seafile": "Seafile", "koofr": "Koofr", "jottacloud": "Jottacloud",
    "filefabric": "Enterprise File Fabric", "b2": "Backblaze B2", "local": "Local",
}


def is_cloud(cfg: dict) -> bool:
    return cfg.get("source") == "rclone" and bool(cfg.get("rclone_remote", "").strip())


def list_remotes() -> dict[str, str]:
    """Configured rclone remotes: name -> type."""
    if not shutil.which("rclone"):
        return {}
    try:
        out = subprocess.run(["rclone", "listremotes", "--long"], capture_output=True,
                             text=True, timeout=10).stdout
    except Exception:
        return {}
    remotes = {}
    for line in out.splitlines():
        name, _sep, typ = line.partition(":")
        if name.strip():
            remotes[name.strip()] = typ.strip()
    return remotes


def split_remote(spec: str) -> tuple[str, str]:
    name, _sep, path = spec.partition(":")
    return name.strip(), path.strip().strip("/")


def source_label(cfg: dict, remotes: dict[str, str] | None = None) -> str:
    if not is_cloud(cfg):
        return _("Local folder")
    name, path = split_remote(cfg["rclone_remote"])
    typ = (remotes if remotes is not None else list_remotes()).get(name, "")
    label = PROVIDERS.get(typ, name)
    return f"{label} · {path}" if path else label


def rclone_cmd(cfg: dict) -> list[str]:
    verb = "copy" if cfg.get("sync_mode") == "copy" else "sync"
    return ["rclone", verb, cfg["rclone_remote"], cfg["wallpaper_dir"],
            "--create-empty-src-dirs", "--stats-one-line", "-v"]


def cli_sync(cfg: dict) -> int:
    if not is_cloud(cfg):
        print(_("Local mode: no cloud storage configured, nothing to sync."))
        return 0
    if not shutil.which("rclone"):
        print(_("rclone is not installed (sudo pacman -S rclone)."), file=sys.stderr)
        return 1
    Path(cfg["wallpaper_dir"]).mkdir(parents=True, exist_ok=True)
    return subprocess.run(rclone_cmd(cfg)).returncode


def set_sync_timer(enabled: bool) -> None:
    """Enables or disables the systemd timer for automatic syncing."""
    unit = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "systemd" / "user" / \
        f"{APP}-sync.timer"
    if not unit.exists() or not shutil.which("systemctl"):
        return
    subprocess.run(["systemctl", "--user", "enable" if enabled else "disable", "--now", unit.name],
                   capture_output=True, timeout=15)


def cli_random(cfg: dict, state: dict) -> int:
    entries = [e for e in scan(Path(cfg["wallpaper_dir"])) if e.path != state.get("current")]
    if not entries:
        print(_("No wallpapers found in {path}").format(path=cfg["wallpaper_dir"]), file=sys.stderr)
        return 1
    e = random.choice(entries)
    err = apply_wallpaper(e.path, cfg.get("also_lockscreen", False))
    if err:
        print(err, file=sys.stderr)
        return 1
    remember_applied(state, e.path)
    print(e.path)
    return 0


# --------------------------------------------------------------------------- #
# GUI
# --------------------------------------------------------------------------- #
def run_gui(cfg: dict, state: dict) -> int:
    from PyQt6.QtCore import (QFileSystemWatcher, QObject, QPointF, QProcess, QRectF,
                              QRunnable, QSize, Qt, QThreadPool, QTimer, QUrl, pyqtSignal)
    from PyQt6.QtGui import (QBrush, QColor, QDesktopServices, QFont, QFontMetrics, QIcon,
                             QImage, QImageReader, QKeySequence, QLinearGradient, QPainter,
                             QPainterPath, QPalette, QPen, QPixmap, QShortcut)
    from PyQt6.QtNetwork import QLocalServer, QLocalSocket
    from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox,
                                 QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                                 QFrame, QHBoxLayout, QLabel, QLineEdit, QListView,
                                 QListWidget, QListWidgetItem, QMainWindow, QMenu,
                                 QMessageBox, QPushButton, QStackedWidget, QStyle,
                                 QStyledItemDelegate,
                                 QVBoxLayout, QWidget)

    # ---- Colors ----------------------------------------------------------- #
    BG = "#0d0e12"
    SIDE = "#13151b"
    SURF = "#1a1d25"
    SURF2 = "#232733"
    BORDER = "#2a2f3c"
    TEXT = "#e8eaf0"
    MUTED = "#8a90a2"
    ACCENT = "#8b5cf6"
    ACCENT_HI = "#a78bfa"

    ROLE_PATH = Qt.ItemDataRole.UserRole
    ROLE_PIX = Qt.ItemDataRole.UserRole + 1
    ROLE_NAME = Qt.ItemDataRole.UserRole + 2
    ROLE_FOLDER = Qt.ItemDataRole.UserRole + 3
    ROLE_FAV = Qt.ItemDataRole.UserRole + 4
    ROLE_CUR = Qt.ItemDataRole.UserRole + 5
    ROLE_COUNT = Qt.ItemDataRole.UserRole + 6
    ROLE_DEPTH = Qt.ItemDataRole.UserRole + 7
    ROLE_HEADER = Qt.ItemDataRole.UserRole + 8
    ROLE_GLYPH = Qt.ItemDataRole.UserRole + 9
    THUMB = QSize(THUMB_W, THUMB_H)
    MIN_CARD_W = 280

    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setDesktopFileName(APP)

    # ---- Single instance: a second launch toggles the existing window ----- #
    server_name = f"{APP}-{os.getuid()}"
    sock = QLocalSocket()
    sock.connectToServer(server_name)
    if sock.waitForConnected(300):
        sock.write(b"toggle")
        sock.flush()
        sock.waitForBytesWritten(300)
        return 0
    QLocalServer.removeServer(server_name)
    server = QLocalServer()
    server.listen(server_name)

    # ---- Dark Theme ------------------------------------------------------- #
    app.setStyle("Fusion")
    pal = QPalette()
    for role, col in [(QPalette.ColorRole.Window, BG), (QPalette.ColorRole.WindowText, TEXT),
                      (QPalette.ColorRole.Base, SURF), (QPalette.ColorRole.AlternateBase, SURF2),
                      (QPalette.ColorRole.Text, TEXT), (QPalette.ColorRole.Button, SURF2),
                      (QPalette.ColorRole.ButtonText, TEXT), (QPalette.ColorRole.Highlight, ACCENT),
                      (QPalette.ColorRole.HighlightedText, "#ffffff"),
                      (QPalette.ColorRole.ToolTipBase, SURF2), (QPalette.ColorRole.ToolTipText, TEXT),
                      (QPalette.ColorRole.PlaceholderText, MUTED), (QPalette.ColorRole.Link, ACCENT_HI)]:
        pal.setColor(role, QColor(col))
    app.setPalette(pal)
    arrow = CACHE_DIR.parent / "arrow.svg"
    arrow.parent.mkdir(parents=True, exist_ok=True)
    arrow.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 12 12">'
                     f'<path d="M2.5 4.5 6 8l3.5-3.5" fill="none" stroke="{MUTED}" '
                     'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    app.setStyleSheet(f"""
        QWidget {{ color: {TEXT}; font-size: 10pt; }}
        QMainWindow, #main {{ background: {BG}; }}
        #side {{ background: {SIDE}; border-right: 1px solid {BORDER}; }}
        #appTitle {{ font-size: 15pt; font-weight: 700; }}
        #appSub, #muted, #footer {{ color: {MUTED}; }}
        #catTitle {{ font-size: 19pt; font-weight: 700; }}
        #catSub {{ color: {MUTED}; font-size: 10pt; }}
        QListWidget {{ background: transparent; border: none; outline: none; }}
        QLineEdit {{
            background: {SURF}; border: 1px solid {BORDER}; border-radius: 10px;
            padding: 8px 12px; selection-background-color: {ACCENT};
        }}
        QLineEdit:focus {{ border-color: {ACCENT}; }}
        QComboBox {{
            background: {SURF}; border: 1px solid {BORDER}; border-radius: 10px;
            padding: 7px 12px; min-width: 130px;
        }}
        QComboBox:hover {{ border-color: #3a4152; }}
        QComboBox::drop-down {{ border: none; width: 26px; }}
        QComboBox::down-arrow {{ image: url("{arrow.as_posix()}"); width: 12px; height: 12px; }}
        QComboBox QAbstractItemView {{
            background: {SURF2}; border: 1px solid {BORDER}; border-radius: 8px;
            padding: 4px; selection-background-color: {ACCENT}; outline: none;
        }}
        QPushButton {{
            background: {SURF}; border: 1px solid {BORDER}; border-radius: 10px;
            padding: 8px 16px; font-weight: 600;
        }}
        QPushButton:hover {{ background: {SURF2}; border-color: #3a4152; }}
        QPushButton:pressed {{ background: {BORDER}; }}
        QPushButton:disabled {{ color: {MUTED}; }}
        QPushButton#primary {{ background: {ACCENT}; border-color: {ACCENT}; color: white; }}
        QPushButton#primary:hover {{ background: {ACCENT_HI}; border-color: {ACCENT_HI}; }}
        QPushButton#ghost {{ background: transparent; border: none; color: {MUTED};
                             text-align: left; padding: 6px 4px; font-weight: 500; }}
        QPushButton#ghost:hover {{ color: {TEXT}; }}
        QPushButton#card {{
            background: {SURF2}; border: 1px solid {BORDER}; border-radius: 14px;
            text-align: left;
        }}
        QPushButton#card:hover {{ border-color: {ACCENT}; background: #2a2440; }}
        QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px 2px; }}
        QScrollBar::handle:vertical {{ background: #343a49; border-radius: 3px; min-height: 40px; }}
        QScrollBar::handle:vertical:hover {{ background: #4a5266; }}
        QScrollBar::add-line, QScrollBar::sub-line,
        QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
        QMenu {{ background: {SURF2}; border: 1px solid {BORDER}; border-radius: 10px; padding: 6px; }}
        QMenu::item {{ padding: 7px 18px; border-radius: 6px; }}
        QMenu::item:selected {{ background: {ACCENT}; color: white; }}
        QMenu::separator {{ height: 1px; background: {BORDER}; margin: 5px 8px; }}
        QToolTip {{ background: {SURF2}; color: {TEXT}; border: 1px solid {BORDER};
                    border-radius: 6px; padding: 6px; }}
        QMessageBox, QDialog {{ background: {SURF}; }}
        QFileDialog QWidget {{ font-size: 10pt; }}
    """)

    def rounded(r: QRectF, radius: float) -> QPainterPath:
        path = QPainterPath()
        path.addRoundedRect(r, radius, radius)
        return path

    # ---- Thumbnails, generated in background threads --------------------- #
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

    # ---- Wallpaper card in the grid --------------------------------------- #
    class CardDelegate(QStyledItemDelegate):
        PAD = 8

        def __init__(self, view):
            super().__init__(view)
            self.view = view

        def sizeHint(self, option, index):
            return self.view.gridSize()

        def paint(self, p: QPainter, opt, idx):
            p.save()
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            r = QRectF(opt.rect).adjusted(self.PAD, self.PAD, -self.PAD, -self.PAD)
            hover = bool(opt.state & QStyle.StateFlag.State_MouseOver)
            selected = bool(opt.state & QStyle.StateFlag.State_Selected)
            current = bool(idx.data(ROLE_CUR))
            path = rounded(r, 14)

            p.fillPath(path, QColor(SURF))
            pm = idx.data(ROLE_PIX)
            p.setClipPath(path)
            if isinstance(pm, QPixmap) and not pm.isNull():
                p.drawPixmap(r, pm, QRectF(pm.rect()))
            else:
                p.setPen(QColor(MUTED))
                p.drawText(r, Qt.AlignmentFlag.AlignCenter,
                           _("Loading …") if pm is None else _("Cannot be loaded"))

            # dark gradient at the bottom so the label stays readable
            gh = min(70.0, r.height() * 0.45)
            g = QLinearGradient(QPointF(0, r.bottom() - gh), QPointF(0, r.bottom()))
            g.setColorAt(0, QColor(0, 0, 0, 0))
            g.setColorAt(1, QColor(0, 0, 0, 200))
            p.fillRect(QRectF(r.left(), r.bottom() - gh, r.width(), gh), QBrush(g))
            if hover:
                p.fillPath(path, QColor(255, 255, 255, 16))
            p.setClipping(False)

            # name + folder
            f = QFont(opt.font)
            f.setPointSizeF(10.5)
            f.setWeight(QFont.Weight.DemiBold)
            p.setFont(f)
            p.setPen(QColor("#ffffff"))
            folder = idx.data(ROLE_FOLDER) or ""
            fm_small = QFontMetrics(QFont(opt.font))
            folder_w = min(fm_small.horizontalAdvance(folder) + 4, int(r.width() * 0.4)) if folder else 0
            text_r = QRectF(r.left() + 12, r.bottom() - 30, r.width() - 24 - folder_w - 8, 22)
            name = QFontMetrics(f).elidedText(idx.data(ROLE_NAME) or "",
                                              Qt.TextElideMode.ElideRight, int(text_r.width()))
            p.drawText(text_r, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, name)
            if folder:
                p.setFont(QFont(opt.font))
                p.setPen(QColor(255, 255, 255, 150))
                fr = QRectF(r.right() - 12 - folder_w, r.bottom() - 30, folder_w, 22)
                p.drawText(fr, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                           fm_small.elidedText(folder, Qt.TextElideMode.ElideLeft, folder_w))

            # Badges
            bf = QFont(opt.font)
            bf.setPointSizeF(8.5)
            bf.setWeight(QFont.Weight.Bold)
            p.setFont(bf)
            if current:
                badge = _("● ACTIVE")
                bw = QFontMetrics(bf).horizontalAdvance(badge) + 20
                br = QRectF(r.left() + 10, r.top() + 10, bw, 22)
                p.fillPath(rounded(br, 11), QColor(ACCENT))
                p.setPen(QColor("#ffffff"))
                p.drawText(br, Qt.AlignmentFlag.AlignCenter, badge)
            if idx.data(ROLE_FAV):
                br = QRectF(r.right() - 34, r.top() + 10, 24, 24)
                p.fillPath(rounded(br, 12), QColor(0, 0, 0, 150))
                p.setPen(QColor("#fbbf24"))
                sf = QFont(opt.font)
                sf.setPointSizeF(11)
                p.setFont(sf)
                p.drawText(br, Qt.AlignmentFlag.AlignCenter, "★")

            # border
            if current:
                p.setPen(QPen(QColor(ACCENT), 3))
                p.drawPath(rounded(r.adjusted(1.5, 1.5, -1.5, -1.5), 13))
            elif hover or selected:
                p.setPen(QPen(QColor(255, 255, 255, 110 if hover else 70), 1.5))
                p.drawPath(rounded(r.adjusted(0.75, 0.75, -0.75, -0.75), 13.5))
            p.restore()

    class Grid(QListWidget):
        def resizeEvent(self, e):
            super().resizeEvent(e)
            w = self.viewport().width() - 2
            cols = max(1, w // MIN_CARD_W)
            cw = w // cols
            ch = int((cw - 2 * CardDelegate.PAD) * 9 / 16) + 2 * CardDelegate.PAD
            if self.gridSize() != QSize(cw, ch):
                self.setGridSize(QSize(cw, ch))

    # ---- Sidebar ----------------------------------------------------------- #
    class SideDelegate(QStyledItemDelegate):
        def sizeHint(self, option, index):
            return QSize(option.rect.width(), 38 if index.data(ROLE_HEADER) else 34)

        def paint(self, p: QPainter, opt, idx):
            p.save()
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            r = QRectF(opt.rect)
            if idx.data(ROLE_HEADER):
                f = QFont(opt.font)
                f.setPointSizeF(8)
                f.setWeight(QFont.Weight.Bold)
                f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.2)
                p.setFont(f)
                p.setPen(QColor(MUTED))
                p.drawText(r.adjusted(14, 0, -10, -6),
                           Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft,
                           idx.data(Qt.ItemDataRole.DisplayRole))
                p.restore()
                return
            box = r.adjusted(8, 2, -8, -2)
            selected = bool(opt.state & QStyle.StateFlag.State_Selected)
            if selected:
                p.fillPath(rounded(box, 8), QColor(139, 92, 246, 60))
                p.fillPath(rounded(QRectF(box.left(), box.top() + 7, 3, box.height() - 14), 1.5),
                           QColor(ACCENT_HI))
            elif opt.state & QStyle.StateFlag.State_MouseOver:
                p.fillPath(rounded(box, 8), QColor(255, 255, 255, 12))
            indent = 14 + 16 * (idx.data(ROLE_DEPTH) or 0)
            glyph = idx.data(ROLE_GLYPH) or ""
            f = QFont(opt.font)
            if glyph:
                p.setPen(QColor(ACCENT_HI if selected else MUTED))
                p.drawText(QRectF(box.left() + indent - 4, box.top(), 20, box.height()),
                           Qt.AlignmentFlag.AlignCenter, glyph)
                indent += 20
            f.setWeight(QFont.Weight.DemiBold if selected else QFont.Weight.Normal)
            p.setFont(f)
            count = str(idx.data(ROLE_COUNT) or 0)
            cw = QFontMetrics(f).horizontalAdvance(count) + 12
            p.setPen(QColor("#ffffff" if selected else TEXT))
            text = QFontMetrics(f).elidedText(idx.data(Qt.ItemDataRole.DisplayRole),
                                              Qt.TextElideMode.ElideRight,
                                              int(box.width() - indent - cw - 6))
            p.drawText(box.adjusted(indent, 0, -cw, 0),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
            p.setPen(QColor(MUTED))
            p.drawText(box.adjusted(0, 0, -12, 0),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, count)
            p.restore()

    class Toggle(QCheckBox):
        """Modern toggle switch."""

        def sizeHint(self):
            fm = self.fontMetrics()
            return QSize(42 + fm.horizontalAdvance(self.text()) + 4, 28)

        def hitButton(self, pos):
            return self.rect().contains(pos)

        def paintEvent(self, _event):
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            track = QRectF(0, (self.height() - 20) / 2, 36, 20)
            on = self.isChecked()
            p.fillPath(rounded(track, 10), QColor(ACCENT if on else "#3a4050"))
            knob_x = track.right() - 18 if on else track.left() + 2
            p.setBrush(QColor("#ffffff"))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QRectF(knob_x, track.top() + 2, 16, 16))
            p.setPen(QColor(TEXT))
            p.drawText(QRectF(46, 0, self.width() - 46, self.height()),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())

    class Card(QPushButton):
        """Large selectable card with icon, title and subtitle."""

        def __init__(self, icon: str, title: str, subtitle: str):
            super().__init__(objectName="card")
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            lay = QHBoxLayout(self)
            lay.setContentsMargins(20, 16, 20, 16)
            lay.setSpacing(16)
            ic = QLabel(icon)
            ic.setStyleSheet("font-size: 22pt; background: transparent;")
            texts = QVBoxLayout()
            texts.setSpacing(2)
            t = QLabel(title)
            t.setStyleSheet("font-size: 12pt; font-weight: 700; background: transparent;")
            st = QLabel(subtitle)
            st.setStyleSheet(f"color: {MUTED}; background: transparent;")
            texts.addWidget(t)
            texts.addWidget(st)
            lay.addWidget(ic)
            lay.addLayout(texts, 1)
            arrow = QLabel("›")
            arrow.setStyleSheet(f"font-size: 20pt; color: {MUTED}; background: transparent;")
            lay.addWidget(arrow)
            for w in (ic, t, st, arrow):
                w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self.setMinimumHeight(84)

    # ---- Language -------------------------------------------------------- #
    def restart_app():
        """Restarts the picker so a new language takes effect."""
        server.close()
        QProcess.startDetached(sys.executable, [os.path.abspath(__file__)])
        QApplication.quit()

    def language_combo(parent, restart_on_change: bool = False) -> QComboBox:
        combo = QComboBox(parent)
        for code, name in LANGUAGES.items():
            combo.addItem("🌐  " + name, code)
        combo.setCurrentIndex(max(0, combo.findData(cfg.get("language", "en"))))
        if restart_on_change:
            def changed(_i):
                cfg["language"] = combo.currentData()
                save_json(CONFIG_FILE, cfg)
                restart_app()
            combo.currentIndexChanged.connect(changed)
        return combo

    # ---- Welcome dialog (first start) ------------------------------------- #
    class WelcomeDialog(QDialog):
        """Asks on first start where the wallpapers should come from."""

        def __init__(self, parent):
            super().__init__(parent)
            self.setWindowTitle(_("Welcome"))
            self.setMinimumWidth(600)
            self.choice = "skip"
            self.pages = QStackedWidget()

            # page 1: choose a source
            p1 = QWidget()
            l1 = QVBoxLayout(p1)
            l1.setContentsMargins(0, 0, 0, 0)
            l1.setSpacing(12)
            head1 = QHBoxLayout()
            head1.addWidget(QLabel(_("Welcome to Wallpicker 👋"), objectName="catTitle"), 1)
            head1.addWidget(language_combo(self, restart_on_change=True))
            l1.addLayout(head1)
            sub = QLabel(_("Where should your wallpapers come from? You can change this "
                           "any time under ⚙ Settings."), objectName="catSub")
            sub.setWordWrap(True)
            l1.addWidget(sub)
            l1.addSpacing(8)
            b_local = Card("📁", _("From this computer"),
                           _("Use images from a folder on this PC"))
            b_local.clicked.connect(lambda: self.pages.setCurrentIndex(1))
            b_cloud = Card("☁", _("From a cloud storage"),
                           "Proton Drive, Google Drive, Nextcloud, SFTP, OneDrive, …")
            b_cloud.clicked.connect(lambda: self.finish("cloud"))
            l1.addWidget(b_local)
            l1.addWidget(b_cloud)
            l1.addStretch(1)
            r1 = QHBoxLayout()
            r1.addStretch(1)
            skip = QPushButton(_("Skip"), objectName="ghost")
            skip.clicked.connect(lambda: self.finish("skip"))
            r1.addWidget(skip)
            l1.addLayout(r1)

            # page 2: local folder
            p2 = QWidget()
            l2 = QVBoxLayout(p2)
            l2.setContentsMargins(0, 0, 0, 0)
            l2.setSpacing(12)
            l2.addWidget(QLabel(_("Folder on this computer"), objectName="catTitle"))
            info = QLabel(_("Enter the path to the folder that contains your wallpapers. "
                            "Subfolders become categories in the picker."), objectName="catSub")
            info.setWordWrap(True)
            l2.addWidget(info)
            l2.addSpacing(8)
            self.path = QLineEdit()
            self.path.setPlaceholderText(str(xdg_pictures() / "Wallpapers"))
            self.path.returnPressed.connect(self.accept_local)
            browse = QPushButton(_("Browse …"))
            browse.clicked.connect(self.browse)
            row = QHBoxLayout()
            row.addWidget(self.path, 1)
            row.addWidget(browse)
            l2.addLayout(row)
            self.error = QLabel("", objectName="muted")
            self.error.setStyleSheet("color: #f87171;")
            l2.addWidget(self.error)
            l2.addStretch(1)
            r2 = QHBoxLayout()
            back = QPushButton(_("Back"), objectName="ghost")
            back.clicked.connect(lambda: self.pages.setCurrentIndex(0))
            done = QPushButton(_("Done"), objectName="primary")
            done.clicked.connect(self.accept_local)
            r2.addWidget(back)
            r2.addStretch(1)
            r2.addWidget(done)
            l2.addLayout(r2)

            self.pages.addWidget(p1)
            self.pages.addWidget(p2)
            self.pages.currentChanged.connect(
                lambda i: self.path.setFocus() if i == 1 else None)
            lay = QVBoxLayout(self)
            lay.setContentsMargins(30, 26, 30, 22)
            lay.addWidget(self.pages)
            self.resize(640, 400)

        def browse(self):
            d = QFileDialog.getExistingDirectory(self, _("Choose wallpaper folder"),
                                                 self.path.text() or str(Path.home()))
            if d:
                self.path.setText(d)
                self.error.clear()

        def accept_local(self):
            text = self.path.text().strip()
            if not text:
                self.error.setText(_("Please enter a path or pick one with “Browse …”."))
                return
            folder = Path(text).expanduser()
            if not folder.is_absolute():
                self.error.setText(_("Please enter a full path, e.g. {path}").format(
                    path=xdg_pictures() / "Wallpapers"))
                return
            if folder.exists() and not folder.is_dir():
                self.error.setText(_("That is a file, not a folder."))
                return
            if not folder.exists():
                r = QMessageBox.question(self, _("Create folder?"),
                                         _("The folder\n{path}\ndoes not exist yet. Create it now?")
                                         .format(path=folder))
                if r != QMessageBox.StandardButton.Yes:
                    return
                try:
                    folder.mkdir(parents=True)
                except OSError as e:
                    self.error.setText(_("Could not create the folder: {error}").format(error=e.strerror))
                    return
            cfg["source"] = "local"
            cfg["wallpaper_dir"] = str(folder)
            self.finish("local")

        def finish(self, choice):
            self.choice = choice
            self.accept()

    # ---- Settings ---------------------------------------------------------- #
    class SettingsDialog(QDialog):
        def __init__(self, parent, preset_source: str | None = None):
            super().__init__(parent)
            self.setWindowTitle(_("Settings"))
            self.setMinimumWidth(640)
            self.remotes = list_remotes()
            self.test_proc: QProcess | None = None

            title = QLabel(_("Settings"), objectName="catTitle")
            sub = QLabel(_("Where should the wallpapers come from?"), objectName="catSub")

            self.source = QComboBox()
            self.source.addItem(_("Local folder only"), "local")
            self.source.addItem(_("Cloud storage via rclone"), "rclone")
            self.source.setCurrentIndex(
                1 if (preset_source or ("rclone" if is_cloud(cfg) else "local")) == "rclone" else 0)

            self.folder = QLineEdit(cfg["wallpaper_dir"])
            pick = QPushButton(_("Choose …"))
            pick.clicked.connect(self.pick_folder)
            frow = QHBoxLayout()
            frow.addWidget(self.folder, 1)
            frow.addWidget(pick)

            name, path = split_remote(cfg.get("rclone_remote", ""))
            self.remote = QComboBox()
            self.remote.setEditable(True)
            for rn, typ in sorted(self.remotes.items()):
                self.remote.addItem(f"{rn}", rn)
                self.remote.setItemData(self.remote.count() - 1,
                                        PROVIDERS.get(typ, typ), Qt.ItemDataRole.ToolTipRole)
            self.remote.setCurrentText(name or (next(iter(self.remotes), "")))
            self.remote_type = QLabel("", objectName="muted")
            self.remote.currentTextChanged.connect(self.update_type)
            rrow = QHBoxLayout()
            rrow.addWidget(self.remote, 1)
            rrow.addWidget(self.remote_type)

            self.rpath = QLineEdit(path or "Wallpapers")
            self.rpath.setPlaceholderText(_("Folder in the cloud storage, e.g. Wallpapers"))
            self.mode = QComboBox()
            self.mode.addItem(_("Mirror (local = cloud)"), "mirror")
            self.mode.addItem(_("Add only (never delete locally)"), "copy")
            self.mode.setItemData(0, _("Whatever you delete in the cloud is removed locally too."),
                                  Qt.ItemDataRole.ToolTipRole)
            self.mode.setItemData(1, _("New images are added, nothing is ever deleted locally."),
                                  Qt.ItemDataRole.ToolTipRole)
            self.mode.setCurrentIndex(1 if cfg.get("sync_mode") == "copy" else 0)

            self.test_btn = QPushButton(_("Test connection"))
            self.test_btn.clicked.connect(self.test_remote)
            self.test_result = QLabel("", objectName="muted")
            self.test_result.setWordWrap(True)
            trow = QHBoxLayout()
            trow.addWidget(self.test_btn)
            trow.addWidget(self.test_result, 1)

            hint = QLabel(
                _("To connect a new cloud storage (Proton Drive, Google Drive, Nextcloud, SFTP, …) "
                  "run <b>rclone config</b> in a terminal, then reopen this dialog. "
                  "See DEPLOY.md for details.") if self.remotes else
                _("No cloud storage configured yet. Run <b>rclone config</b> in a terminal "
                  "(Proton Drive, Google Drive, Nextcloud, SFTP, …), then reopen this dialog."),
                objectName="muted")
            hint.setWordWrap(True)

            self.form = form = QFormLayout()
            form.setVerticalSpacing(12)
            form.setHorizontalSpacing(18)
            self.lang = language_combo(self)
            form.addRow(_("Language"), self.lang)
            form.addRow(_("Source"), self.source)
            form.addRow(_("Local folder"), frow)
            form.addRow(_("Remote"), rrow)
            form.addRow(_("Folder in the cloud"), self.rpath)
            form.addRow(_("Sync"), self.mode)
            form.addRow("", trow)
            form.addRow("", hint)

            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                       QDialogButtonBox.StandardButton.Cancel)
            buttons.button(QDialogButtonBox.StandardButton.Save).setText(_("Save"))
            buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("primary")
            buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(_("Cancel"))
            buttons.accepted.connect(self.save)
            buttons.rejected.connect(self.reject)

            lay = QVBoxLayout(self)
            lay.setContentsMargins(26, 22, 26, 20)
            lay.setSpacing(14)
            lay.addWidget(title)
            lay.addWidget(sub)
            lay.addSpacing(6)
            lay.addLayout(form)
            lay.addStretch(1)
            lay.addWidget(buttons)

            self.source.currentIndexChanged.connect(self.update_visibility)
            self.update_visibility()
            self.update_type(self.remote.currentText())

        def update_visibility(self, *_args):
            cloud = self.source.currentData() == "rclone"
            for row in range(3, self.form.rowCount()):
                self.form.setRowVisible(row, cloud)
            QTimer.singleShot(0, self.fit_height)

        def fit_height(self):
            # grow with wrapped text so nothing gets cut off
            lay = self.layout()
            h = lay.heightForWidth(self.width()) if lay.hasHeightForWidth() else lay.sizeHint().height()
            self.setMinimumHeight(max(h, lay.minimumSize().height()))
            self.resize(self.width(), self.minimumHeight())

        def update_type(self, name):
            typ = self.remotes.get(name.strip(), "")
            self.remote_type.setText(PROVIDERS.get(typ, typ) if typ else
                                     (_("not configured") if name.strip() else ""))

        def pick_folder(self):
            d = QFileDialog.getExistingDirectory(self, _("Choose wallpaper folder"), self.folder.text())
            if d:
                self.folder.setText(d)

        def remote_spec(self) -> str:
            name = self.remote.currentText().strip().rstrip(":")
            return f"{name}:{self.rpath.text().strip().strip('/')}" if name else ""

        def test_remote(self):
            spec = self.remote_spec()
            if not shutil.which("rclone"):
                self.test_result.setText(_("rclone is not installed (sudo pacman -S rclone)."))
                return
            if not spec:
                self.test_result.setText(_("Please choose a remote first."))
                return
            self.test_btn.setEnabled(False)
            self.test_result.setText(_("Testing …"))
            self.test_proc = QProcess(self)
            self.test_proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
            self.test_proc.finished.connect(self.on_test_done)
            self.test_proc.start("rclone", ["lsf", spec, "--recursive", "--files-only",
                                            "--contimeout", "15s"])

        def on_test_done(self, code, _status):
            out = bytes(self.test_proc.readAllStandardOutput()).decode(errors="replace")
            self.test_proc = None
            self.test_btn.setEnabled(True)
            if code == 0:
                n = sum(1 for l in out.splitlines() if Path(l).suffix.lower() in EXTS)
                self.test_result.setText(_("✓  Connected – {n} images found").format(n=n))
            else:
                last = (out.strip().splitlines() or [_("unknown error")])[-1]
                self.test_result.setText("✗  " + last[:200])

        def save(self):
            folder = self.folder.text().strip()
            if not folder:
                QMessageBox.warning(self, _("Folder missing"), _("Please enter a local folder."))
                return
            src = self.source.currentData()
            if src == "rclone" and not self.remote_spec():
                QMessageBox.warning(self, _("Remote missing"), _("Please choose an rclone remote."))
                return
            cfg["language"] = self.lang.currentData()
            cfg["wallpaper_dir"] = str(Path(folder).expanduser())
            cfg["source"] = src
            if src == "rclone":
                cfg["rclone_remote"] = self.remote_spec()
                cfg["sync_mode"] = self.mode.currentData()
            save_json(CONFIG_FILE, cfg)
            set_sync_timer(is_cloud(cfg) and split_remote(cfg["rclone_remote"])[0] in self.remotes)
            self.accept()

    # ---- Main window -------------------------------------------------------- #
    class Picker(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("Plasma Wallpicker")
            self.setWindowIcon(QIcon.fromTheme("preferences-desktop-wallpaper"))
            self.resize(1400, 860)
            self.entries: list[Entry] = []
            self.pixmaps: dict[str, QPixmap | bool] = {}  # False = could not be loaded
            self.pending: set[str] = set()
            self.items: dict[str, QListWidgetItem] = {}
            self.pool = QThreadPool(self)
            self.pool.setMaxThreadCount(max(2, (os.cpu_count() or 4) - 1))
            self.signals = ThumbSignals()
            self.signals.done.connect(self.on_thumb)
            self.sync_proc: QProcess | None = None

            # ---------- sidebar ----------
            side = QFrame(objectName="side")
            side.setFixedWidth(260)
            sl = QVBoxLayout(side)
            sl.setContentsMargins(0, 20, 0, 16)
            sl.setSpacing(0)
            t = QLabel("Wallpicker", objectName="appTitle")
            t.setContentsMargins(22, 0, 0, 0)
            self.src_label = QLabel("", objectName="appSub")
            self.src_label.setContentsMargins(22, 2, 0, 10)
            sl.addWidget(t)
            sl.addWidget(self.src_label)

            self.cats = QListWidget()
            self.cats.setItemDelegate(SideDelegate(self.cats))
            self.cats.setMouseTracking(True)
            self.cats.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover)
            self.cats.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
            self.cats.currentRowChanged.connect(self.refresh_grid)
            sl.addWidget(self.cats, 1)

            bottom = QVBoxLayout()
            bottom.setContentsMargins(18, 12, 18, 0)
            bottom.setSpacing(8)
            line = QFrame()
            line.setFixedHeight(1)
            line.setStyleSheet(f"background: {BORDER};")
            bottom.addWidget(line)
            bottom.addSpacing(4)
            self.chk_lock = Toggle(_("Lock screen too"))
            self.chk_lock.setChecked(cfg.get("also_lockscreen", False))
            self.chk_lock.toggled.connect(lambda v: self.set_cfg("also_lockscreen", v))
            self.chk_close = Toggle(_("Close after choosing"))
            self.chk_close.setChecked(cfg.get("close_after_apply", False))
            self.chk_close.toggled.connect(lambda v: self.set_cfg("close_after_apply", v))
            bottom.addWidget(self.chk_lock)
            bottom.addWidget(self.chk_close)
            bottom.addSpacing(6)
            self.btn_sync = QPushButton("⟳  " + _("Sync now"))
            self.btn_sync.clicked.connect(self.start_sync)
            bottom.addWidget(self.btn_sync)
            links = QHBoxLayout()
            links.setSpacing(4)
            self.btn_open = QPushButton("📂  " + _("Open folder"), objectName="ghost")
            self.btn_open.clicked.connect(lambda: QDesktopServices.openUrl(
                QUrl.fromLocalFile(cfg["wallpaper_dir"])))
            btn_settings = QPushButton("⚙  " + _("Settings"), objectName="ghost")
            btn_settings.setToolTip(_("Language, source, folder and cloud storage (Ctrl+,)"))
            btn_settings.clicked.connect(lambda: self.open_settings())
            links.addWidget(self.btn_open)
            links.addStretch(1)
            links.addWidget(btn_settings)
            bottom.addLayout(links)
            sl.addLayout(bottom)

            # watch the folder: new or deleted images show up automatically
            self.watcher = QFileSystemWatcher(self)
            self.watch_timer = QTimer(self)
            self.watch_timer.setSingleShot(True)
            self.watch_timer.setInterval(800)
            self.watch_timer.timeout.connect(self.rescan)
            self.watcher.directoryChanged.connect(lambda _path: self.watch_timer.start())

            # ---------- header ----------
            self.cat_title = QLabel(_("All"), objectName="catTitle")
            self.cat_sub = QLabel("", objectName="catSub")
            titles = QVBoxLayout()
            titles.setSpacing(0)
            titles.addWidget(self.cat_title)
            titles.addWidget(self.cat_sub)

            self.search = QLineEdit(placeholderText=_("Search …"))
            self.search.setClearButtonEnabled(True)
            self.search.setFixedWidth(280)
            self.search.textChanged.connect(self.refresh_grid)
            self.sort = QComboBox()
            self.sort.addItems([_("Name"), _("Newest first"), _("Random")])
            self.sort.currentIndexChanged.connect(self.refresh_grid)
            btn_reload = QPushButton("↻")
            btn_reload.setToolTip(_("Rescan folder (F5)"))
            btn_reload.setFixedWidth(42)
            btn_reload.clicked.connect(self.rescan)
            btn_random = QPushButton("⇄  " + _("Random"), objectName="primary")
            btn_random.setToolTip(_("Set a random wallpaper from this view (Ctrl+R)"))
            btn_random.clicked.connect(self.apply_random)

            head = QHBoxLayout()
            head.setSpacing(10)
            head.addLayout(titles)
            head.addStretch(1)
            head.addWidget(self.search)
            head.addWidget(self.sort)
            head.addWidget(btn_reload)
            head.addWidget(btn_random)

            # ---------- grid ----------
            self.grid = Grid()
            self.grid.setViewMode(QListView.ViewMode.IconMode)
            self.grid.setItemDelegate(CardDelegate(self.grid))
            self.grid.setGridSize(QSize(320, 190))
            self.grid.setResizeMode(QListView.ResizeMode.Adjust)
            self.grid.setMovement(QListView.Movement.Static)
            self.grid.setUniformItemSizes(True)
            self.grid.setSpacing(0)
            self.grid.setMouseTracking(True)
            self.grid.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover)
            self.grid.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
            self.grid.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.grid.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
            self.grid.verticalScrollBar().setSingleStep(40)
            self.grid.itemClicked.connect(self.on_item)
            self.grid.itemActivated.connect(self.on_item)
            self.grid.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            self.grid.customContextMenuRequested.connect(self.context_menu)

            self.footer = QLabel("", objectName="footer")
            hint = QLabel(_("Click  set   ·   Right-click  more   ·   Ctrl+D  favorite   ·   "
                            "Esc  close"), objectName="muted")
            foot = QHBoxLayout()
            foot.addWidget(self.footer, 1)
            foot.addWidget(hint)

            main = QWidget(objectName="main")
            ml = QVBoxLayout(main)
            ml.setContentsMargins(24, 20, 16, 12)
            ml.setSpacing(14)
            ml.addLayout(head)
            ml.addWidget(self.grid, 1)
            ml.addLayout(foot)

            root = QWidget()
            rl = QHBoxLayout(root)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(0)
            rl.addWidget(side)
            rl.addWidget(main, 1)
            self.setCentralWidget(root)

            QShortcut(QKeySequence("Esc"), self, self.close)
            QShortcut(QKeySequence("Ctrl+F"), self, self.search.setFocus)
            QShortcut(QKeySequence("F5"), self, self.rescan)
            QShortcut(QKeySequence("Ctrl+,"), self, lambda: self.open_settings())
            QShortcut(QKeySequence("Ctrl+D"), self, self.toggle_fav_current)
            QShortcut(QKeySequence("Ctrl+R"), self, self.apply_random)

            self.update_source_ui()
            self.rescan()

        # -- helpers --
        def update_source_ui(self):
            cloud = is_cloud(cfg)
            self.src_label.setText(("☁  " if cloud else "📁  ") + source_label(cfg))
            self.btn_sync.setVisible(cloud)
            if cloud:
                verb = "copy" if cfg.get("sync_mode") == "copy" else "sync"
                self.btn_sync.setToolTip(f"rclone {verb} {cfg['rclone_remote']} → {cfg['wallpaper_dir']}")
            self.btn_open.setToolTip(cfg["wallpaper_dir"])

        def first_run(self):
            dlg = WelcomeDialog(self)
            dlg.exec()
            cfg["setup_done"] = True
            save_json(CONFIG_FILE, cfg)
            if dlg.choice == "cloud":
                self.open_settings("rclone")
            else:
                set_sync_timer(False)
                self.pixmaps.clear()
                self.update_source_ui()
                self.rescan()

        def open_settings(self, preset_source: str | None = None):
            old_dir, old_lang = cfg["wallpaper_dir"], cfg.get("language", "en")
            if SettingsDialog(self, preset_source or None).exec():
                if cfg.get("language", "en") != old_lang:
                    restart_app()
                    return
                self.update_source_ui()
                if cfg["wallpaper_dir"] != old_dir:
                    self.pixmaps.clear()
                self.rescan()
                self.msg(_("✓  Settings saved"))

        def watch(self, root: Path):
            old = self.watcher.directories()
            if old:
                self.watcher.removePaths(old)
            if root.is_dir():
                dirs = [str(root)] + [str(Path(dp) / d) for dp, dns, _files in os.walk(root, followlinks=True)
                                      for d in dns if not d.startswith(".")]
                self.watcher.addPaths(dirs[:2000])
        def set_cfg(self, key, value):
            cfg[key] = value
            save_json(CONFIG_FILE, cfg)

        def msg(self, text: str):
            self.footer.setText(text)

        def known(self) -> set[str]:
            return {e.path for e in self.entries}

        def cat_item(self, key: str) -> QListWidgetItem | None:
            for i in range(self.cats.count()):
                it = self.cats.item(i)
                if not it.data(ROLE_HEADER) and it.data(ROLE_PATH) == key:
                    return it
            return None

        def update_counts(self):
            known = self.known()
            for key, lst in (("__fav__", "favorites"), ("__recent__", "recent")):
                it = self.cat_item(key)
                if it:
                    it.setData(ROLE_COUNT, len(set(state.get(lst, [])) & known))

        # -- data --
        def rescan(self):
            root = Path(cfg["wallpaper_dir"])
            self.entries = scan(root)
            known = self.known()
            self.pixmaps = {p: i for p, i in self.pixmaps.items() if p in known}
            self.watch(root)
            self.build_categories()
            if not root.is_dir():
                self.msg(_("Folder missing: {path}").format(path=root) + "  –  " +
                         (_("click “Sync now”") if is_cloud(cfg)
                          else _("choose a folder in the settings")))
            elif not self.entries:
                self.msg(_("No images in {path}").format(path=root))
            else:
                self.msg(str(root))

        def build_categories(self):
            cur = self.cats.currentItem()
            prev = cur.data(ROLE_PATH) if cur else "__all__"
            counts: dict[str, int] = {}
            for e in self.entries:
                parts = e.folder.split("/") if e.folder else []
                counts[""] = counts.get("", 0) + (0 if parts else 1)
                for i in range(1, len(parts) + 1):
                    k = "/".join(parts[:i])
                    counts[k] = counts.get(k, 0) + 1
            self.cats.blockSignals(True)
            self.cats.clear()

            def header(text):
                it = QListWidgetItem(text)
                it.setData(ROLE_HEADER, True)
                it.setFlags(Qt.ItemFlag.NoItemFlags)
                self.cats.addItem(it)

            def add(label, key, count, glyph="", depth=0):
                it = QListWidgetItem(label)
                it.setData(ROLE_PATH, key)
                it.setData(ROLE_COUNT, count)
                it.setData(ROLE_GLYPH, glyph)
                it.setData(ROLE_DEPTH, depth)
                it.setToolTip(key if key and not key.startswith("__") else label)
                self.cats.addItem(it)

            header(_("LIBRARY"))
            add(_("All"), "__all__", len(self.entries), "▦")
            add(_("Favorites"), "__fav__", 0, "★")
            add(_("Recently used"), "__recent__", 0, "↺")
            folders = sorted((k for k in counts if k), key=str.lower)
            if folders or counts.get(""):
                header(_("FOLDERS"))
            if counts.get(""):
                add(_("Top level"), "", counts[""], "▢")
            for k in folders:
                depth = k.count("/")
                add(k.split("/")[-1], k, counts[k], "▢" if depth == 0 else "›", depth)
            self.update_counts()

            row = 1
            for i in range(self.cats.count()):
                it = self.cats.item(i)
                if not it.data(ROLE_HEADER) and it.data(ROLE_PATH) == prev:
                    row = i
            self.cats.setCurrentRow(row)
            self.cats.blockSignals(False)
            self.refresh_grid()

        def current_key(self):
            it = self.cats.currentItem()
            return it.data(ROLE_PATH) if it and not it.data(ROLE_HEADER) else "__all__"

        def visible_entries(self) -> list[Entry]:
            key = self.current_key()
            if key == "__all__":
                es = list(self.entries)
            elif key == "__fav__":
                favs = set(state.get("favorites", []))
                es = [e for e in self.entries if e.path in favs]
            elif key == "__recent__":
                by_path = {e.path: e for e in self.entries}
                es = [by_path[p] for p in state.get("recent", []) if p in by_path]
            elif key == "":
                es = [e for e in self.entries if e.folder == ""]
            else:
                es = [e for e in self.entries if e.folder == key or e.folder.startswith(key + "/")]

            q = self.search.text().strip().lower()
            if q:
                es = [e for e in es if q in e.name.lower() or q in e.folder.lower()]

            mode = self.sort.currentIndex()
            if key == "__recent__" and mode == 0:
                return es
            if mode == 0:
                es.sort(key=lambda e: (e.folder.lower(), e.name.lower()))
            elif mode == 1:
                es.sort(key=lambda e: e.mtime, reverse=True)
            else:
                random.shuffle(es)
            return es

        def style_item(self, it: QListWidgetItem, e: Entry):
            it.setData(ROLE_FAV, e.path in state.get("favorites", []))
            it.setData(ROLE_CUR, e.path == state.get("current"))

        def refresh_grid(self, *_args):
            es = self.visible_entries()
            key = self.current_key()
            it = self.cats.currentItem()
            self.cat_title.setText(it.text() if it and not it.data(ROLE_HEADER) else _("All"))
            n = len(es)
            self.cat_sub.setText(_("{n} wallpapers").format(n=n) +
                                 ("" if key == "__all__" or not self.entries
                                  else "  ·  " + _("of {total}").format(total=len(self.entries))))
            self.grid.setUpdatesEnabled(False)
            self.grid.clear()
            self.items = {}
            current_item = None
            show_folder = key in ("__all__", "__fav__", "__recent__") or "/" in key or \
                any(e.folder != key for e in es)
            for e in es:
                item = QListWidgetItem()
                item.setData(ROLE_PATH, e.path)
                item.setData(ROLE_NAME, e.name)
                item.setData(ROLE_FOLDER, e.folder if show_folder else "")
                pm = self.pixmaps.get(e.path)
                item.setData(ROLE_PIX, pm if isinstance(pm, QPixmap) else (False if pm is False else None))
                item.setToolTip(f"{e.name}\n{e.folder or _('Top level')}")
                self.style_item(item, e)
                self.grid.addItem(item)
                self.items[e.path] = item
                if e.path == state.get("current"):
                    current_item = item
                if e.path not in self.pixmaps and e.path not in self.pending:
                    self.pending.add(e.path)
                    self.pool.start(ThumbJob(e.path, self.signals))
            self.grid.setUpdatesEnabled(True)
            if current_item:
                self.grid.setCurrentItem(current_item)
                self.grid.scrollToItem(current_item, QAbstractItemView.ScrollHint.PositionAtCenter)

        def on_thumb(self, path: str, img: QImage):
            self.pending.discard(path)
            pm = False if img.isNull() else QPixmap.fromImage(img)
            self.pixmaps[path] = pm
            it = self.items.get(path)
            if it is not None:
                it.setData(ROLE_PIX, pm)

        def entry(self, path: str) -> Entry | None:
            return next((e for e in self.entries if e.path == path), None)

        # -- actions --
        def on_item(self, it: QListWidgetItem):
            self.apply(it.data(ROLE_PATH))

        def apply(self, path: str, lockscreen: bool | None = None):
            if lockscreen is None:
                lockscreen = self.chk_lock.isChecked()
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                err = apply_wallpaper(path, lockscreen)
            finally:
                QApplication.restoreOverrideCursor()
            if err:
                QMessageBox.warning(self, _("Error"), err)
                return
            old = state.get("current")
            remember_applied(state, path)
            for p in (old, path):
                if p in self.items and (e := self.entry(p)):
                    self.style_item(self.items[p], e)
            self.update_counts()
            self.msg(_("✓  Set: {name}").format(name=Path(path).name) +
                     ("  " + _("(+ lock screen)") if lockscreen else ""))
            if self.chk_close.isChecked():
                self.close()

        def apply_random(self):
            es = [e for e in self.visible_entries() if e.path != state.get("current")]
            if es:
                e = random.choice(es)
                if e.path in self.items:
                    self.grid.setCurrentItem(self.items[e.path])
                    self.grid.scrollToItem(self.items[e.path])
                self.apply(e.path)

        def toggle_fav(self, path: str):
            favs = state.setdefault("favorites", [])
            if path in favs:
                favs.remove(path)
            else:
                favs.append(path)
            save_json(STATE_FILE, state)
            if path in self.items and (e := self.entry(path)):
                self.style_item(self.items[path], e)
            self.update_counts()

        def toggle_fav_current(self):
            it = self.grid.currentItem()
            if it:
                self.toggle_fav(it.data(ROLE_PATH))

        def context_menu(self, pos):
            it = self.grid.itemAt(pos)
            if not it:
                return
            path = it.data(ROLE_PATH)
            m = QMenu(self)
            m.addAction(_("Set as wallpaper"), lambda: self.apply(path, False))
            m.addAction(_("Set as wallpaper + lock screen"), lambda: self.apply(path, True))
            fav = path in state.get("favorites", [])
            m.addAction("☆  " + _("Remove from favorites") if fav else "★  " + _("Add to favorites"),
                        lambda: self.toggle_fav(path))
            m.addSeparator()
            m.addAction(_("Open in image viewer"),
                        lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(path)))
            m.addAction(_("Show in file manager"),
                        lambda: subprocess.Popen(["dolphin", "--select", path])
                        if shutil.which("dolphin") else
                        QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).parent))))
            m.exec(self.grid.viewport().mapToGlobal(pos))

        def start_sync(self):
            if self.sync_proc is not None or not is_cloud(cfg):
                return
            if not shutil.which("rclone"):
                QMessageBox.warning(self, _("rclone missing"),
                                    _("rclone is not installed (sudo pacman -S rclone)."))
                return
            Path(cfg["wallpaper_dir"]).mkdir(parents=True, exist_ok=True)
            cmd = rclone_cmd(cfg)
            self.sync_proc = QProcess(self)
            self.sync_proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
            self.sync_proc.readyReadStandardOutput.connect(self.on_sync_output)
            self.sync_proc.finished.connect(self.on_sync_done)
            self.btn_sync.setEnabled(False)
            self.btn_sync.setText("⟳  " + _("Syncing …"))
            self.msg(_("Syncing with {source} …").format(source=source_label(cfg)))
            self.sync_proc.start(cmd[0], cmd[1:])

        def on_sync_output(self):
            out = bytes(self.sync_proc.readAllStandardOutput()).decode(errors="replace").strip()
            if out:
                self.msg(out.splitlines()[-1][:160])

        def on_sync_done(self, code, _status):
            self.sync_proc = None
            self.btn_sync.setEnabled(True)
            self.btn_sync.setText("⟳  " + _("Sync now"))
            self.rescan()
            if code != 0:
                QMessageBox.warning(self, _("Sync failed"),
                                    _("rclone exited with code {code}.\n"
                                      "Is the remote “{remote}” configured?\n"
                                      "Test in a terminal:  rclone lsd {remote}")
                                    .format(code=code, remote=cfg["rclone_remote"]))
            else:
                self.msg(_("✓  Sync finished"))

    win = Picker()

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
    server.close()
    return rc


def main() -> int:
    global LANG
    cfg, state = load_config(), load_state()
    LANG = cfg.get("language", "en")
    ap = argparse.ArgumentParser(prog=APP, description=_("Wallpaper picker for KDE Plasma"))
    ap.add_argument("--random", action="store_true", help=_("set a random wallpaper (no GUI)"))
    ap.add_argument("--sync", action="store_true", help=_("sync the folder with the cloud storage (rclone)"))
    args = ap.parse_args()
    if args.sync:
        return cli_sync(cfg)
    if args.random:
        return cli_random(cfg, state)
    return run_gui(cfg, state)


if __name__ == "__main__":
    sys.exit(main())
