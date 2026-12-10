#!/usr/bin/env python3
"""Plasma Wallpicker für KDE Plasma.

Zeigt alle Bilder aus einem (mit Proton Drive synchronisierten) Ordner als
Vorschau-Raster an, gruppiert nach Unterordnern. Ein Klick setzt das Bild
als Hintergrund.

Aufrufe:
  plasma-wallpicker            GUI öffnen (nochmal aufrufen = schließen)
  plasma-wallpicker --random   zufälliges Wallpaper setzen, ohne GUI
  plasma-wallpicker --sync     Ordner einmal mit Proton Drive abgleichen (rclone)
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
    from PyQt6.QtCore import (QObject, QPointF, QProcess, QRectF, QRunnable, QSize, Qt,
                              QThreadPool, QUrl, pyqtSignal)
    from PyQt6.QtGui import (QBrush, QColor, QDesktopServices, QFont, QFontMetrics, QIcon,
                             QImage, QImageReader, QKeySequence, QLinearGradient, QPainter,
                             QPainterPath, QPalette, QPen, QPixmap, QShortcut)
    from PyQt6.QtNetwork import QLocalServer, QLocalSocket
    from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox,
                                 QFrame, QHBoxLayout, QLabel, QLineEdit, QListView,
                                 QListWidget, QListWidgetItem, QMainWindow, QMenu,
                                 QMessageBox, QPushButton, QStyle, QStyledItemDelegate,
                                 QVBoxLayout, QWidget)

    # ---- Farben ----------------------------------------------------------- #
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
        QMessageBox {{ background: {SURF}; }}
    """)

    def rounded(r: QRectF, radius: float) -> QPainterPath:
        path = QPainterPath()
        path.addRoundedRect(r, radius, radius)
        return path

    # ---- Thumbnails im Hintergrund --------------------------------------- #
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

    # ---- Wallpaper-Karte im Raster --------------------------------------- #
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
                           "Wird geladen …" if pm is None else "Kann nicht geladen werden")

            # Verlauf unten für die Schrift
            gh = min(70.0, r.height() * 0.45)
            g = QLinearGradient(QPointF(0, r.bottom() - gh), QPointF(0, r.bottom()))
            g.setColorAt(0, QColor(0, 0, 0, 0))
            g.setColorAt(1, QColor(0, 0, 0, 200))
            p.fillRect(QRectF(r.left(), r.bottom() - gh, r.width(), gh), QBrush(g))
            if hover:
                p.fillPath(path, QColor(255, 255, 255, 16))
            p.setClipping(False)

            # Name + Ordner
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
                br = QRectF(r.left() + 10, r.top() + 10, 62, 22)
                p.fillPath(rounded(br, 11), QColor(ACCENT))
                p.setPen(QColor("#ffffff"))
                p.drawText(br, Qt.AlignmentFlag.AlignCenter, "● AKTIV")
            if idx.data(ROLE_FAV):
                br = QRectF(r.right() - 34, r.top() + 10, 24, 24)
                p.fillPath(rounded(br, 12), QColor(0, 0, 0, 150))
                p.setPen(QColor("#fbbf24"))
                sf = QFont(opt.font)
                sf.setPointSizeF(11)
                p.setFont(sf)
                p.drawText(br, Qt.AlignmentFlag.AlignCenter, "★")

            # Rahmen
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

    # ---- Seitenleiste ----------------------------------------------------- #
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
        """Kippschalter im modernen Stil."""

        def sizeHint(self):
            fm = self.fontMetrics()
            return QSize(42 + fm.horizontalAdvance(self.text()) + 4, 28)

        def hitButton(self, pos):
            return self.rect().contains(pos)

        def paintEvent(self, _):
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

    # ---- Hauptfenster ----------------------------------------------------- #
    class Picker(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("Plasma Wallpicker")
            self.setWindowIcon(QIcon.fromTheme("preferences-desktop-wallpaper"))
            self.resize(1400, 860)
            self.entries: list[Entry] = []
            self.pixmaps: dict[str, QPixmap | bool] = {}  # False = defekt
            self.pending: set[str] = set()
            self.items: dict[str, QListWidgetItem] = {}
            self.pool = QThreadPool(self)
            self.pool.setMaxThreadCount(max(2, (os.cpu_count() or 4) - 1))
            self.signals = ThumbSignals()
            self.signals.done.connect(self.on_thumb)
            self.sync_proc: QProcess | None = None

            # ---------- Seitenleiste ----------
            side = QFrame(objectName="side")
            side.setFixedWidth(260)
            sl = QVBoxLayout(side)
            sl.setContentsMargins(0, 20, 0, 16)
            sl.setSpacing(0)
            t = QLabel("Wallpicker", objectName="appTitle")
            t.setContentsMargins(22, 0, 0, 0)
            remote = QLabel("☁  " + cfg["rclone_remote"], objectName="appSub")
            remote.setContentsMargins(22, 2, 0, 10)
            sl.addWidget(t)
            sl.addWidget(remote)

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
            self.chk_lock = Toggle("Auch Sperrbildschirm")
            self.chk_lock.setChecked(cfg.get("also_lockscreen", False))
            self.chk_lock.toggled.connect(lambda v: self.set_cfg("also_lockscreen", v))
            self.chk_close = Toggle("Nach Auswahl schließen")
            self.chk_close.setChecked(cfg.get("close_after_apply", False))
            self.chk_close.toggled.connect(lambda v: self.set_cfg("close_after_apply", v))
            bottom.addWidget(self.chk_lock)
            bottom.addWidget(self.chk_close)
            bottom.addSpacing(6)
            self.btn_sync = QPushButton("⟳  Mit Proton Drive syncen")
            self.btn_sync.setToolTip("rclone sync " + cfg["rclone_remote"] + " → " + cfg["wallpaper_dir"])
            self.btn_sync.clicked.connect(self.start_sync)
            bottom.addWidget(self.btn_sync)
            btn_open = QPushButton("📂  Ordner öffnen", objectName="ghost")
            btn_open.setToolTip(cfg["wallpaper_dir"])
            btn_open.clicked.connect(lambda: QDesktopServices.openUrl(
                QUrl.fromLocalFile(cfg["wallpaper_dir"])))
            bottom.addWidget(btn_open)
            sl.addLayout(bottom)

            # ---------- Kopfbereich ----------
            self.cat_title = QLabel("Alle", objectName="catTitle")
            self.cat_sub = QLabel("", objectName="catSub")
            titles = QVBoxLayout()
            titles.setSpacing(0)
            titles.addWidget(self.cat_title)
            titles.addWidget(self.cat_sub)

            self.search = QLineEdit(placeholderText="Suchen …")
            self.search.setClearButtonEnabled(True)
            self.search.setFixedWidth(280)
            self.search.textChanged.connect(self.refresh_grid)
            self.sort = QComboBox()
            self.sort.addItems(["Name", "Neueste zuerst", "Zufällig"])
            self.sort.currentIndexChanged.connect(self.refresh_grid)
            btn_reload = QPushButton("↻")
            btn_reload.setToolTip("Ordner neu einlesen (F5)")
            btn_reload.setFixedWidth(42)
            btn_reload.clicked.connect(self.rescan)
            btn_random = QPushButton("⇄  Zufällig", objectName="primary")
            btn_random.setToolTip("Zufälliges Wallpaper aus dieser Ansicht setzen (Strg+R)")
            btn_random.clicked.connect(self.apply_random)

            head = QHBoxLayout()
            head.setSpacing(10)
            head.addLayout(titles)
            head.addStretch(1)
            head.addWidget(self.search)
            head.addWidget(self.sort)
            head.addWidget(btn_reload)
            head.addWidget(btn_random)

            # ---------- Raster ----------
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
            hint = QLabel("Klick  setzen   ·   Rechtsklick  mehr   ·   Strg+D  Favorit   ·   "
                          "Esc  schließen", objectName="muted")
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
            QShortcut(QKeySequence("Ctrl+D"), self, self.toggle_fav_current)
            QShortcut(QKeySequence("Ctrl+R"), self, self.apply_random)

            self.rescan()

        # -- Hilfen --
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

        # -- Daten --
        def rescan(self):
            root = Path(cfg["wallpaper_dir"])
            self.entries = scan(root)
            known = self.known()
            self.pixmaps = {p: i for p, i in self.pixmaps.items() if p in known}
            self.build_categories()
            if not root.is_dir():
                self.msg(f"Ordner fehlt: {root}  –  „Mit Proton Drive syncen“ klicken")
            elif not self.entries:
                self.msg(f"Keine Bilder in {root}")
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

            header("BIBLIOTHEK")
            add("Alle", "__all__", len(self.entries), "▦")
            add("Favoriten", "__fav__", 0, "★")
            add("Zuletzt benutzt", "__recent__", 0, "↺")
            folders = sorted((k for k in counts if k), key=str.lower)
            if folders or counts.get(""):
                header("ORDNER")
            if counts.get(""):
                add("Hauptordner", "", counts[""], "▢")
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

        def refresh_grid(self, *_):
            es = self.visible_entries()
            key = self.current_key()
            it = self.cats.currentItem()
            self.cat_title.setText(it.text() if it and not it.data(ROLE_HEADER) else "Alle")
            n = len(es)
            self.cat_sub.setText(f"{n} Wallpaper" + ("" if key == "__all__" or not self.entries
                                                     else f"  ·  von {len(self.entries)}"))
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
                item.setToolTip(f"{e.name}\n{e.folder or 'Hauptordner'}")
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
            self.update_counts()
            self.msg("✓  Gesetzt: " + Path(path).name + ("  (+ Sperrbildschirm)" if lockscreen else ""))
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
            m.addAction("Als Hintergrund setzen", lambda: self.apply(path, False))
            m.addAction("Hintergrund + Sperrbildschirm", lambda: self.apply(path, True))
            fav = path in state.get("favorites", [])
            m.addAction("☆  Aus Favoriten entfernen" if fav else "★  Zu Favoriten",
                        lambda: self.toggle_fav(path))
            m.addSeparator()
            m.addAction("Im Bildbetrachter öffnen",
                        lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(path)))
            m.addAction("Im Dateimanager zeigen",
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
            self.btn_sync.setText("⟳  Sync läuft …")
            self.msg("Synchronisiere mit " + cfg["rclone_remote"] + " …")
            self.sync_proc.start(cmd[0], cmd[1:])

        def on_sync_output(self):
            out = bytes(self.sync_proc.readAllStandardOutput()).decode(errors="replace").strip()
            if out:
                self.msg(out.splitlines()[-1][:160])

        def on_sync_done(self, code, _status):
            self.sync_proc = None
            self.btn_sync.setEnabled(True)
            self.btn_sync.setText("⟳  Mit Proton Drive syncen")
            self.rescan()
            if code != 0:
                QMessageBox.warning(self, "Sync fehlgeschlagen",
                                    f"rclone beendete sich mit Code {code}.\n"
                                    f"Ist das Remote „{cfg['rclone_remote']}“ eingerichtet?\n"
                                    "Test im Terminal:  rclone lsd " + cfg["rclone_remote"])
            else:
                self.msg("✓  Sync fertig")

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
    ap = argparse.ArgumentParser(prog=APP, description="Plasma Wallpicker für KDE Plasma")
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
