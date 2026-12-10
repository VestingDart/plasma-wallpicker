#!/usr/bin/env python3
"""Wallpaper Picker für KDE Plasma.

Zeigt alle Bilder aus einem (mit Proton Drive synchronisierten) Ordner als
Vorschau-Raster an, gruppiert nach Unterordnern. Ein Klick setzt das Bild
als Hintergrund.

Aufrufe:
  wallpaper-picker            GUI öffnen (nochmal aufrufen = schließen)
  wallpaper-picker --random   zufälliges Wallpaper setzen, ohne GUI
  wallpaper-picker --sync     Ordner einmal mit Proton Drive abgleichen (rclone)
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

APP = "wallpaper-picker"
CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP
CACHE_DIR = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / APP / "thumbs"
CONFIG_FILE = CONFIG_DIR / "config.json"
STATE_FILE = CONFIG_DIR / "state.json"
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff", ".jxl", ".avif", ".heic"}
THUMB_W, THUMB_H = 320, 180


# --------------------------------------------------------------------------- #
# Konfiguration & Zustand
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
        "rclone_remote": "proton:Wallpapers",
        "close_after_apply": False,
        "also_lockscreen": False,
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
    if not CONFIG_FILE.exists():
        save_json(CONFIG_FILE, cfg)
    return cfg


def load_state() -> dict:
    return load_json(STATE_FILE, {"current": "", "favorites": [], "recent": []})


# --------------------------------------------------------------------------- #
# Dateien finden
# --------------------------------------------------------------------------- #
@dataclass
class Entry:
    path: str
    name: str
    folder: str  # relativ zum Wallpaper-Ordner, "" = Hauptordner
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
# Wallpaper setzen
# --------------------------------------------------------------------------- #
def file_url(path: str) -> str:
    return Path(path).resolve().as_uri()


def apply_wallpaper(path: str, lockscreen: bool = False) -> str | None:
    """Setzt das Wallpaper auf allen Bildschirmen. Gibt Fehlertext oder None zurück."""
    error = None
    exe = shutil.which("plasma-apply-wallpaperimage")
    if exe:
        r = subprocess.run([exe, path], capture_output=True, text=True, timeout=15)
        if r.returncode != 0:
            error = (r.stderr or r.stdout).strip() or "plasma-apply-wallpaperimage fehlgeschlagen"
    else:
        qdbus = shutil.which("qdbus6") or shutil.which("qdbus")
        if not qdbus:
            return "Weder plasma-apply-wallpaperimage noch qdbus gefunden."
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
            error = (r.stderr or r.stdout).strip() or "qdbus fehlgeschlagen"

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
# CLI-Modi
# --------------------------------------------------------------------------- #
def rclone_cmd(cfg: dict) -> list[str]:
    return ["rclone", "sync", cfg["rclone_remote"], cfg["wallpaper_dir"],
            "--create-empty-src-dirs", "--stats-one-line", "-v"]


def cli_sync(cfg: dict) -> int:
    if not shutil.which("rclone"):
        print("rclone ist nicht installiert (sudo pacman -S rclone).", file=sys.stderr)
        return 1
    Path(cfg["wallpaper_dir"]).mkdir(parents=True, exist_ok=True)
    return subprocess.run(rclone_cmd(cfg)).returncode


def cli_random(cfg: dict, state: dict) -> int:
    entries = [e for e in scan(Path(cfg["wallpaper_dir"])) if e.path != state.get("current")]
    if not entries:
        print("Keine Wallpaper gefunden in " + cfg["wallpaper_dir"], file=sys.stderr)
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
    from PyQt6.QtCore import (QObject, QProcess, QRunnable, QSize, Qt, QThreadPool,
                              QUrl, pyqtSignal)
    from PyQt6.QtGui import (QAction, QColor, QDesktopServices, QFont, QIcon, QImage,
                             QImageReader, QKeySequence, QPainter, QPixmap, QShortcut)
    from PyQt6.QtNetwork import QLocalServer, QLocalSocket
    from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox,
                                 QHBoxLayout, QLabel, QLineEdit, QListView, QListWidget,
                                 QListWidgetItem, QMainWindow, QMenu, QMessageBox,
                                 QPushButton, QSplitter, QVBoxLayout, QWidget)

    ROLE_PATH = Qt.ItemDataRole.UserRole
    THUMB = QSize(THUMB_W, THUMB_H)

    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setDesktopFileName(APP)

    # ---- Single-Instance: zweiter Aufruf schaltet das Fenster um ---------- #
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

    # ---- Thumbnails im Hintergrund --------------------------------------- #
    class ThumbSignals(QObject):
        done = pyqtSignal(str, QImage)

    def thumb_cache_path(path: str) -> Path:
        try:
            st = os.stat(path)
            key = f"{path}|{st.st_mtime_ns}|{st.st_size}"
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
        img.save(str(cache), "JPG", 85)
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

    def placeholder(text: str = "") -> QIcon:
        pm = QPixmap(THUMB)
        pm.fill(QColor(60, 63, 68))
        if text:
            p = QPainter(pm)
            p.setPen(QColor(200, 200, 200))
            p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, text)
            p.end()
        return QIcon(pm)

    # ---- Hauptfenster ----------------------------------------------------- #
    class Picker(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("Wallpaper auswählen")
            self.resize(1320, 820)
            self.entries: list[Entry] = []
            self.icons: dict[str, QIcon] = {}
            self.pending: set[str] = set()
            self.items: dict[str, QListWidgetItem] = {}
            self.loading_icon = placeholder()
            self.broken_icon = placeholder("Kann nicht geladen werden")
            self.pool = QThreadPool(self)
            self.pool.setMaxThreadCount(max(2, (os.cpu_count() or 4) - 1))
            self.signals = ThumbSignals()
            self.signals.done.connect(self.on_thumb)
            self.sync_proc: QProcess | None = None

            # Kopfzeile
            self.search = QLineEdit(placeholderText="Suchen …  (Strg+F)")
            self.search.setClearButtonEnabled(True)
            self.search.textChanged.connect(self.refresh_grid)
            self.sort = QComboBox()
            self.sort.addItems(["Name", "Neueste zuerst", "Zufällig"])
            self.sort.currentIndexChanged.connect(self.refresh_grid)
            btn_random = QPushButton(QIcon.fromTheme("media-playlist-shuffle"), "Zufällig setzen")
            btn_random.clicked.connect(self.apply_random)
            self.btn_sync = QPushButton(QIcon.fromTheme("folder-sync"), "Sync")
            self.btn_sync.setToolTip("Mit Proton Drive abgleichen (" + cfg["rclone_remote"] + ")")
            self.btn_sync.clicked.connect(self.start_sync)
            btn_reload = QPushButton(QIcon.fromTheme("view-refresh"), "")
            if btn_reload.icon().isNull():
                btn_reload.setText("Neu laden")
            btn_reload.setToolTip("Ordner neu einlesen (F5)")
            btn_reload.clicked.connect(self.rescan)
            btn_open = QPushButton(QIcon.fromTheme("folder-open"), "")
            if btn_open.icon().isNull():
                btn_open.setText("Ordner")
            btn_open.setToolTip("Wallpaper-Ordner öffnen")
            btn_open.clicked.connect(lambda: QDesktopServices.openUrl(
                QUrl.fromLocalFile(cfg["wallpaper_dir"])))
            self.chk_lock = QCheckBox("Auch Sperrbildschirm")
            self.chk_lock.setChecked(cfg.get("also_lockscreen", False))
            self.chk_lock.toggled.connect(lambda v: self.set_cfg("also_lockscreen", v))
            self.chk_close = QCheckBox("Nach Auswahl schließen")
            self.chk_close.setChecked(cfg.get("close_after_apply", False))
            self.chk_close.toggled.connect(lambda v: self.set_cfg("close_after_apply", v))

            top = QHBoxLayout()
            top.addWidget(self.search, 1)
            top.addWidget(self.sort)
            top.addWidget(btn_random)
            top.addWidget(self.btn_sync)
            top.addWidget(btn_reload)
            top.addWidget(btn_open)
            top.addSpacing(12)
            top.addWidget(self.chk_lock)
            top.addWidget(self.chk_close)

            # Kategorien
            self.cats = QListWidget()
            self.cats.setMinimumWidth(180)
            self.cats.currentRowChanged.connect(self.refresh_grid)

            # Raster
            self.grid = QListWidget()
            self.grid.setViewMode(QListView.ViewMode.IconMode)
            self.grid.setIconSize(THUMB)
            self.grid.setGridSize(QSize(THUMB_W + 16, THUMB_H + 34))
            self.grid.setResizeMode(QListView.ResizeMode.Adjust)
            self.grid.setMovement(QListView.Movement.Static)
            self.grid.setUniformItemSizes(True)
            self.grid.setWordWrap(False)
            self.grid.setTextElideMode(Qt.TextElideMode.ElideMiddle)
            self.grid.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.grid.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
            self.grid.verticalScrollBar().setSingleStep(40)
            self.grid.itemClicked.connect(self.on_item)
            self.grid.itemActivated.connect(self.on_item)
            self.grid.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            self.grid.customContextMenuRequested.connect(self.context_menu)

            split = QSplitter()
            split.addWidget(self.cats)
            split.addWidget(self.grid)
            split.setStretchFactor(1, 1)
            split.setSizes([220, 1100])

            root = QWidget()
            lay = QVBoxLayout(root)
            lay.addLayout(top)
            lay.addWidget(split, 1)
            self.setCentralWidget(root)
            self.status = QLabel()
            self.statusBar().addWidget(self.status, 1)

            QShortcut(QKeySequence("Esc"), self, self.close)
            QShortcut(QKeySequence("Ctrl+F"), self, self.search.setFocus)
            QShortcut(QKeySequence("F5"), self, self.rescan)
            QShortcut(QKeySequence("Ctrl+D"), self, self.toggle_fav_current)
            QShortcut(QKeySequence("Ctrl+R"), self, self.apply_random)

            self.rescan()

        # -- Hilfen --
        def set_cfg(self, key, value):
            cfg[key] = value
            save_json(CONFIG_FILE, cfg)

        def msg(self, text: str):
            self.status.setText(text)

        # -- Daten --
        def rescan(self):
            root = Path(cfg["wallpaper_dir"])
            self.entries = scan(root)
            known = {e.path for e in self.entries}
            self.icons = {p: i for p, i in self.icons.items() if p in known}
            self.build_categories()
            if not root.is_dir():
                self.msg(f"Ordner existiert nicht: {root} – auf „Sync“ klicken oder Pfad in "
                         f"{CONFIG_FILE} anpassen.")
            elif not self.entries:
                self.msg(f"Keine Bilder in {root}.")

        def build_categories(self):
            prev = self.cats.currentItem().data(ROLE_PATH) if self.cats.currentItem() else "__all__"
            counts: dict[str, int] = {}
            for e in self.entries:
                parts = e.folder.split("/") if e.folder else []
                counts[""] = counts.get("", 0) + (0 if parts else 1)
                for i in range(1, len(parts) + 1):
                    k = "/".join(parts[:i])
                    counts[k] = counts.get(k, 0) + 1
            favs = set(state.get("favorites", []))
            known = {e.path for e in self.entries}
            self.cats.blockSignals(True)
            self.cats.clear()

            def add(label, key, bold=False):
                it = QListWidgetItem(label)
                it.setData(ROLE_PATH, key)
                if bold:
                    f = it.font()
                    f.setBold(True)
                    it.setFont(f)
                self.cats.addItem(it)

            add(f"Alle  ({len(self.entries)})", "__all__", True)
            add(f"★ Favoriten  ({len(favs & known)})", "__fav__", True)
            add(f"Zuletzt benutzt  ({len(set(state.get('recent', [])) & known)})", "__recent__", True)
            if counts.get(""):
                add(f"Hauptordner  ({counts['']})", "")
            for k in sorted((k for k in counts if k), key=str.lower):
                depth = k.count("/")
                add("    " * depth + k.split("/")[-1] + f"  ({counts[k]})", k)
            row = 0
            for i in range(self.cats.count()):
                if self.cats.item(i).data(ROLE_PATH) == prev:
                    row = i
            self.cats.setCurrentRow(row)
            self.cats.blockSignals(False)
            self.refresh_grid()

        def visible_entries(self) -> list[Entry]:
            it = self.cats.currentItem()
            key = it.data(ROLE_PATH) if it else "__all__"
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

        def label_for(self, e: Entry) -> str:
            star = "★ " if e.path in state.get("favorites", []) else ""
            return star + e.name

        def style_item(self, it: QListWidgetItem, e: Entry):
            it.setText(self.label_for(e))
            f = it.font()
            f.setBold(e.path == state.get("current"))
            it.setFont(f)

        def refresh_grid(self, *_):
            es = self.visible_entries()
            self.grid.setUpdatesEnabled(False)
            self.grid.clear()
            self.items = {}
            current_item = None
            for e in es:
                it = QListWidgetItem(self.icons.get(e.path, self.loading_icon), "")
                it.setData(ROLE_PATH, e.path)
                it.setToolTip(f"{e.name}\n{e.folder or 'Hauptordner'}")
                self.style_item(it, e)
                self.grid.addItem(it)
                self.items[e.path] = it
                if e.path == state.get("current"):
                    current_item = it
                if e.path not in self.icons and e.path not in self.pending:
                    self.pending.add(e.path)
                    self.pool.start(ThumbJob(e.path, self.signals))
            self.grid.setUpdatesEnabled(True)
            if current_item:
                self.grid.setCurrentItem(current_item)
                self.grid.scrollToItem(current_item, QAbstractItemView.ScrollHint.PositionAtCenter)
            if self.entries:
                self.msg(f"{len(es)} von {len(self.entries)} Wallpapern  ·  {cfg['wallpaper_dir']}"
                         "  ·  Klick = setzen, Rechtsklick = mehr, Esc = schließen")

        def on_thumb(self, path: str, img: QImage):
            self.pending.discard(path)
            icon = self.broken_icon if img.isNull() else QIcon(QPixmap.fromImage(img))
            self.icons[path] = icon
            it = self.items.get(path)
            if it is not None:
                it.setIcon(icon)

        def entry(self, path: str) -> Entry | None:
            return next((e for e in self.entries if e.path == path), None)

        # -- Aktionen --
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
                QMessageBox.warning(self, "Fehler", err)
                return
            old = state.get("current")
            remember_applied(state, path)
            for p in (old, path):
                if p in self.items and (e := self.entry(p)):
                    self.style_item(self.items[p], e)
            known = {e.path for e in self.entries}
            self.cats.item(2).setText(
                f"Zuletzt benutzt  ({len(set(state['recent']) & known)})")
            self.msg("Gesetzt: " + Path(path).name)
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
            # Zähler in der Seitenleiste aktualisieren
            it = self.cats.item(1)
            known = {e.path for e in self.entries}
            it.setText(f"★ Favoriten  ({len(set(favs) & known)})")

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
            m.addAction(QIcon.fromTheme("preferences-desktop-wallpaper"),
                        "Als Hintergrund setzen", lambda: self.apply(path, False))
            m.addAction(QIcon.fromTheme("system-lock-screen"),
                        "Als Hintergrund + Sperrbildschirm", lambda: self.apply(path, True))
            fav = path in state.get("favorites", [])
            m.addAction(QIcon.fromTheme("starred-symbolic" if not fav else "non-starred-symbolic"),
                        "Aus Favoriten entfernen" if fav else "Zu Favoriten (Strg+D)",
                        lambda: self.toggle_fav(path))
            m.addSeparator()
            m.addAction(QIcon.fromTheme("document-open"), "Mit Bildbetrachter öffnen",
                        lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(path)))
            m.addAction(QIcon.fromTheme("folder-open"), "Im Dateimanager zeigen",
                        lambda: subprocess.Popen(["dolphin", "--select", path])
                        if shutil.which("dolphin") else
                        QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).parent))))
            m.exec(self.grid.viewport().mapToGlobal(pos))

        def start_sync(self):
            if self.sync_proc is not None:
                return
            if not shutil.which("rclone"):
                QMessageBox.warning(self, "rclone fehlt",
                                    "rclone ist nicht installiert:\n\nsudo pacman -S rclone")
                return
            Path(cfg["wallpaper_dir"]).mkdir(parents=True, exist_ok=True)
            cmd = rclone_cmd(cfg)
            self.sync_proc = QProcess(self)
            self.sync_proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
            self.sync_proc.readyReadStandardOutput.connect(self.on_sync_output)
            self.sync_proc.finished.connect(self.on_sync_done)
            self.btn_sync.setEnabled(False)
            self.btn_sync.setText("Sync läuft …")
            self.msg("Synchronisiere mit " + cfg["rclone_remote"] + " …")
            self.sync_proc.start(cmd[0], cmd[1:])

        def on_sync_output(self):
            out = bytes(self.sync_proc.readAllStandardOutput()).decode(errors="replace").strip()
            if out:
                self.msg(out.splitlines()[-1][:200])

        def on_sync_done(self, code, _status):
            self.sync_proc = None
            self.btn_sync.setEnabled(True)
            self.btn_sync.setText("Sync")
            self.rescan()
            if code != 0:
                QMessageBox.warning(self, "Sync fehlgeschlagen",
                                    f"rclone beendete sich mit Code {code}.\n"
                                    f"Ist das Remote „{cfg['rclone_remote']}“ eingerichtet?\n"
                                    "Test im Terminal:  rclone lsd " + cfg["rclone_remote"])
            else:
                self.msg("Sync fertig. " + self.status.text())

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
    rc = app.exec()
    win.pool.clear()
    win.pool.waitForDone(3000)
    server.close()
    return rc


def main() -> int:
    ap = argparse.ArgumentParser(prog=APP, description="Wallpaper Picker für KDE Plasma")
    ap.add_argument("--random", action="store_true", help="zufälliges Wallpaper setzen (ohne GUI)")
    ap.add_argument("--sync", action="store_true", help="Ordner mit Proton Drive abgleichen (rclone)")
    args = ap.parse_args()
    cfg, state = load_config(), load_state()
    if args.sync:
        return cli_sync(cfg)
    if args.random:
        return cli_random(cfg, state)
    return run_gui(cfg, state)


if __name__ == "__main__":
    sys.exit(main())
