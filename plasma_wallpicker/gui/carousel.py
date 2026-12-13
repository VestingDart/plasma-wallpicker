"""Carousel view: a fullscreen strip of slanted cards, the selected wallpaper
large in the middle and blurred as the background.

Keys: ← → (or the mouse wheel) browse, Enter sets, F favorite, R random,
L lock screen too, / search, G grid view, Esc close.
"""
from __future__ import annotations

import math
import random
import shutil
import subprocess
from collections import OrderedDict
from pathlib import Path

from PyQt6.QtCore import (QEasingCurve, QFileSystemWatcher, QPointF, QRectF, QSize, Qt, QThreadPool, QTimer, QUrl,
                          QVariantAnimation)
from PyQt6.QtGui import (QColor, QCursor, QDesktopServices, QFont, QFontMetrics, QImage,
                         QImageReader, QKeySequence, QPainter, QPainterPath, QPen, QPixmap,
                         QShortcut)
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QFrame, QGraphicsBlurEffect,
                             QGraphicsPixmapItem, QGraphicsScene, QHBoxLayout, QLabel,
                             QLineEdit, QMenu, QMessageBox, QPushButton, QWidget)

from ..config import STATE_FILE, broken_scenes, load_state, save_config, save_json
from ..i18n import _
from ..library import BROKEN, WE_FOLDER, Entry, scan_all, watch_dirs
from ..sync import is_cloud
from ..wallpaper import apply_wallpaper, remember_applied
from ..wallpaper_engine import is_live
from .theme import ACCENT, BG, rounded
from ..guard import WATCH_SECONDS
from .live_folders import folder_menu
from .live_guard import ask_unblock, blocked_badge, broken_label, is_blocked, may_apply
from .quality import low_resolution_note
from .screens import current_screen
from .thumbnails import ThumbJob, ThumbSignals
from .workshop import WorkshopDialog

PREVIEW = (1920, 1200)   # size of the large picture in the middle (16:10)
SLANT = 0.10             # horizontal shift of the top edge, relative to the card height
GAP = 14                 # space between cards

CAROUSEL_QSS = f"""
#cbar {{ background: rgba(10, 12, 18, 200); border: 1px solid rgba(255, 255, 255, 28);
         border-radius: 12px; }}
#cbar QLineEdit {{ background: rgba(255, 255, 255, 14); border: 1px solid rgba(255, 255, 255, 20);
                   border-radius: 8px; padding: 5px 10px; }}
#cbar QLineEdit:focus {{ border-color: {ACCENT}; }}
#cbar QPushButton {{ background: transparent; border: none; border-radius: 8px;
                     padding: 6px 12px; font-weight: 600; color: rgba(232, 234, 240, 200); }}
#cbar QPushButton:hover {{ background: rgba(255, 255, 255, 18); color: white; }}
#cbar QPushButton:checked {{ background: #f2f3f7; color: #0d0e12; }}
#cbar QPushButton#lock:checked {{ background: {ACCENT}; color: white; }}
#cbar QPushButton#fav {{ font-size: 13pt; padding: 2px 8px; }}
#cname {{ font-weight: 700; }}
#cmeta, #ccount {{ color: rgba(232, 234, 240, 150); }}
#csep {{ background: rgba(255, 255, 255, 30); }}
#toast {{ background: rgba(10, 12, 18, 220); border: 1px solid rgba(255, 255, 255, 28);
          border-radius: 10px; padding: 8px 16px; font-weight: 600; }}
#chint {{ color: rgba(232, 234, 240, 110); }}
"""


def blurred(img: QImage, size: QSize, radius: float = 22) -> QPixmap:
    """Gaussian blur on a small copy, then scaled up to ``size`` (fast and smooth)."""
    if img.isNull() or size.isEmpty():
        return QPixmap()
    smooth = Qt.TransformationMode.SmoothTransformation
    small = img.scaled(384, 216, Qt.AspectRatioMode.IgnoreAspectRatio, smooth)
    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(QPixmap.fromImage(small))
    effect = QGraphicsBlurEffect()
    effect.setBlurRadius(radius)
    effect.setBlurHints(QGraphicsBlurEffect.BlurHint.QualityHint)
    item.setGraphicsEffect(effect)
    scene.addItem(item)
    m = radius  # leave out the edges, the blur fades them to transparent there
    src = QRectF(m, m, small.width() - 2 * m, small.height() - 2 * m)
    out = QImage(int(src.width()), int(src.height()), QImage.Format.Format_RGB32)
    out.fill(QColor(BG))
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    scene.render(p, QRectF(out.rect()), src)
    p.end()
    return QPixmap.fromImage(out.scaled(size, Qt.AspectRatioMode.IgnoreAspectRatio, smooth))


def cover_source(pm: QPixmap, target: QRectF) -> QRectF:
    """Part of ``pm`` that fills ``target`` without distortion (like CSS cover)."""
    pw, ph = pm.width(), pm.height()
    s = max(target.width() / pw, target.height() / ph)
    sw, sh = target.width() / s, target.height() / s
    return QRectF((pw - sw) / 2, (ph - sh) / 2, sw, sh)


def slanted(cx: float, cy: float, w: float, h: float) -> QPainterPath:
    k = h * SLANT / 2
    top, bottom = cy - h / 2, cy + h / 2
    path = QPainterPath(QPointF(cx - w / 2 + k, top))
    path.lineTo(cx + w / 2 + k, top)
    path.lineTo(cx + w / 2 - k, bottom)
    path.lineTo(cx - w / 2 - k, bottom)
    path.closeSubpath()
    return path


class Carousel(QWidget):
    def __init__(self, cfg: dict, state: dict, views=None):
        super().__init__()
        self.cfg, self.state, self.views = cfg, state, views
        self.blocked: set[str] = broken_scenes()  # live wallpapers that crashed Plasma
        self.setWindowTitle("Plasma Wallpicker")
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setStyleSheet(CAROUSEL_QSS)
        self.resize(1400, 820)

        self.all_entries: list[Entry] = []
        self.entries: list[Entry] = []
        self.filter = self.state.get("ui", {}).get("carousel_filter", "__all__")  # last tab
        self.index = 0
        self.pos = 0.0
        self.thumbs: dict[str, QPixmap | bool] = {}
        self.previews: OrderedDict[str, QPixmap] = OrderedDict()
        self.pending: set[str] = set()
        self.pending_preview: set[str] = set()
        self.hits: list[tuple[int, QPainterPath]] = []
        self.hover = -1
        self.wheel_acc = 0

        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(4)
        self.thumb_signals = ThumbSignals()
        self.thumb_signals.done.connect(self.on_thumb)
        self.preview_signals = ThumbSignals()
        self.preview_signals.done.connect(self.on_preview)

        self.anim = QVariantAnimation(self)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(self.on_pos)
        self.anim.finished.connect(self.settle)

        # background: the selected wallpaper, blurred, cross-faded on change
        self.bg_path = ""
        self.bg_cur = QPixmap()
        self.bg_prev = QPixmap()
        self.bg_fade = 1.0
        self.bg_anim = QVariantAnimation(self)
        self.bg_anim.setStartValue(0.0)
        self.bg_anim.setEndValue(1.0)
        self.bg_anim.setDuration(450)
        self.bg_anim.valueChanged.connect(self.on_fade)

        self.build_bars()
        # new images or newly downloaded Workshop wallpapers show up by themselves
        self.watcher = QFileSystemWatcher(self)
        self.watch_timer = QTimer(self, singleShot=True, interval=1200)
        self.watch_timer.timeout.connect(self.reload)
        self.watcher.directoryChanged.connect(lambda _p: self.watch_timer.start())
        self.toast_timer = QTimer(self, singleShot=True, interval=2200)
        self.toast_timer.timeout.connect(self.toast.hide)

        for keys, fn in [(("Esc",), self.on_escape), (("Ctrl+F", "/"), self.focus_search),
                         (("Ctrl+R",), self.apply_random), (("Ctrl+G",), self.to_grid)]:
            for k in keys:
                QShortcut(QKeySequence(k), self, fn)

    # ------------------------------------------------------------------ UI
    def build_bars(self):
        top = self.top = QFrame(self, objectName="cbar")
        tl = QHBoxLayout(top)
        tl.setContentsMargins(10, 8, 10, 8)
        tl.setSpacing(10)
        self.search = QLineEdit(placeholderText="/  " + _("Search …"))
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(200)
        self.search.textChanged.connect(lambda _t: self.refilter())
        self.search.returnPressed.connect(self.setFocus)
        self.search.installEventFilter(self)
        self.name = QLabel("", objectName="cname")
        self.meta = QLabel("", objectName="cmeta")
        self.btn_fav = QPushButton("☆", objectName="fav")
        self.btn_fav.setToolTip(_("Add to favorites") + "  (F)")
        self.btn_fav.clicked.connect(self.toggle_fav)
        self.count = QLabel("", objectName="ccount")
        sep = QFrame(objectName="csep")
        sep.setFixedSize(1, 22)
        tl.addWidget(self.search)
        tl.addWidget(sep)
        tl.addWidget(self.name)
        tl.addWidget(self.meta, 1)
        tl.addWidget(self.btn_fav)
        tl.addWidget(self.count)

        bottom = self.bottom = QFrame(self, objectName="cbar")
        bl = QHBoxLayout(bottom)
        bl.setContentsMargins(8, 6, 8, 6)
        bl.setSpacing(4)
        self.tabs = QButtonGroup(self)
        self.tab_buttons: dict[str, QPushButton] = {}
        # where they come from: Steam's Wallpaper Engine, or your images (cloud or local folder)
        images = "☁  " + _("Cloud") if is_cloud(self.cfg) else "▢  " + _("Images")
        for key, label in [("__all__", _("All")), ("__live__", "●  Wallpaper Engine"),
                           ("__static__", images), ("__fav__", "★  " + _("Favorites")),
                           ("__recent__", _("Recently used"))]:
            b = QPushButton(label, checkable=True)
            b.clicked.connect(lambda _c, k=key: self.set_filter(k))
            self.tabs.addButton(b)
            self.tab_buttons[key] = b
            bl.addWidget(b)
        self.btn_folder = QPushButton(_("Folder") + "  ▾", checkable=True)
        self.folder_menu = QMenu(self)
        self.btn_folder.clicked.connect(self.show_folder_menu)
        self.tabs.addButton(self.btn_folder)
        bl.addWidget(self.btn_folder)
        sep2 = QFrame(objectName="csep")
        sep2.setFixedSize(1, 22)
        bl.addSpacing(6)
        bl.addWidget(sep2)
        bl.addSpacing(6)
        self.btn_lock = QPushButton(_("Desktop & lock").replace("&", "&&"), objectName="lock", checkable=True)
        self.btn_lock.setToolTip(_("Also set the lock screen (L)"))
        self.btn_lock.setChecked(self.cfg.get("also_lockscreen", False))
        self.btn_lock.toggled.connect(self.set_lock)
        btn_random = QPushButton("⇄  " + _("Random"))
        btn_random.setToolTip(_("Set a random wallpaper from this view (Ctrl+R)"))
        btn_random.clicked.connect(self.apply_random)
        btn_workshop = QPushButton("⬇  " + _("Workshop"))
        btn_workshop.setToolTip(_("Get more live wallpapers from the Steam Workshop (needs "
                                  "Wallpaper Engine in Steam). Subscribed ones show up here."))
        btn_workshop.clicked.connect(self.open_workshop)
        btn_grid = QPushButton("▦  " + _("Grid"))
        btn_grid.setToolTip(_("Switch to the grid view (G)"))
        btn_grid.clicked.connect(self.to_grid)
        btn_grid.setVisible(self.views is not None)
        for b in (self.btn_lock, btn_random, btn_workshop, btn_grid):
            bl.addWidget(b)
        for w in (*self.tab_buttons.values(), self.btn_folder, self.btn_lock, btn_random,
                  btn_workshop, btn_grid, self.btn_fav):
            w.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            w.setCursor(Qt.CursorShape.PointingHandCursor)

        self.toast = QLabel("", self, objectName="toast")
        self.toast.hide()
        self.hint = QLabel(_("← →  browse   ·   Enter  set   ·   F  favorite   ·   Esc  close"),
                           self, objectName="chint")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        w = self.width()
        tw = min(860, int(w * 0.8))
        self.top.setGeometry((w - tw) // 2, 26, tw, self.top.sizeHint().height())
        bs = self.bottom.sizeHint()
        self.bottom.setGeometry((w - bs.width()) // 2, self.height() - bs.height() - 34,
                                bs.width(), bs.height())
        self.hint.adjustSize()
        self.hint.move(w - self.hint.width() - 24, self.height() - self.hint.height() - 12)
        self.place_toast()
        self.update_background(force=True)

    def place_toast(self):
        self.toast.adjustSize()
        self.toast.move((self.width() - self.toast.width()) // 2,
                        self.bottom.y() - self.toast.height() - 14)

    def show_toast(self, text: str):
        self.toast.setText(text)
        self.place_toast()
        self.toast.show()
        self.toast.raise_()
        self.toast_timer.start()

    # --------------------------------------------------------------- data
    def open(self):
        """Rescans the folder and shows the carousel fullscreen."""
        self.blocked = broken_scenes()
        self.reload(keep=self.state.get("current"))
        self.btn_lock.setChecked(self.cfg.get("also_lockscreen", False))
        screen = current_screen()
        if screen is not None and screen is not self.screen():
            if self.isVisible():
                self.hide()  # a fullscreen window only moves to another screen when shown again
            self.setScreen(screen)
            self.setGeometry(screen.geometry())
        self.showFullScreen()
        self.raise_()
        self.activateWindow()
        self.setFocus()

    def reload(self, keep: str | None = None):
        self.all_entries = scan_all(self.cfg, self.state)
        known = {e.path for e in self.all_entries}
        self.thumbs = {p: v for p, v in self.thumbs.items() if p in known}
        has_live = any(e.live for e in self.all_entries)
        self.tab_buttons["__live__"].setVisible(has_live)
        self.tab_buttons["__static__"].setVisible(has_live)
        if not has_live and self.filter in ("__live__", "__static__"):
            self.filter = "__all__"
        self.build_folder_menu()
        self.refilter(keep=keep or self.current_path())
        old = self.watcher.directories()
        if old:
            self.watcher.removePaths(old)
        dirs = watch_dirs(self.cfg)
        if dirs:
            self.watcher.addPaths(dirs)

    def build_folder_menu(self):
        self.folder_menu.clear()
        tops = sorted({e.folder.split("/")[0] for e in self.all_entries}, key=str.lower)
        live = sorted({"/".join(e.folder.split("/")[:2]) for e in self.all_entries
                       if e.folder.startswith(WE_FOLDER + "/")}, key=str.lower)
        tops = [f for f in tops if f != WE_FOLDER] + ([WE_FOLDER] if WE_FOLDER in tops else []) + live
        if any(e.broken for e in self.all_entries):
            tops.append(BROKEN)
        for f in tops:
            label = self.folder_title(f)
            n = sum(1 for e in self.all_entries if self.in_folder(e, f))
            self.folder_menu.addAction(f"{label}   {n}", lambda k=f: self.set_filter(k))
        self.btn_folder.setEnabled(bool(tops))
        if (not self.filter.startswith("__") or self.filter == BROKEN) and self.filter not in tops:
            self.filter = "__all__"
        self.sync_tabs()

    @staticmethod
    def folder_title(key: str) -> str:
        if key == BROKEN:
            return "⚠  " + broken_label()
        return (key or _("Top level")).replace("/", "  ›  ")

    @staticmethod
    def in_folder(e: Entry, key: str) -> bool:
        if key == BROKEN:  # crashed Plasma: they wait here, not in their folder
            return e.broken
        if key.startswith(WE_FOLDER):  # "Wallpaper Engine" or one of your folders in it
            return not e.broken and (e.folder == key or e.folder.startswith(key + "/"))
        return e.folder.split("/")[0] == key

    def show_folder_menu(self):
        self.sync_tabs()  # keep the old tab checked until a folder is chosen
        self.folder_menu.exec(self.btn_folder.mapToGlobal(self.btn_folder.rect().bottomLeft()))

    def sync_tabs(self):
        if self.filter in self.tab_buttons:
            self.tab_buttons[self.filter].setChecked(True)
            self.btn_folder.setText(_("Folder") + "  ▾")
        else:
            self.btn_folder.setChecked(True)
            self.btn_folder.setText(self.folder_title(self.filter) + "  ▾")
        self.relayout_bottom()

    def relayout_bottom(self):
        bs = self.bottom.sizeHint()
        self.bottom.setGeometry((self.width() - bs.width()) // 2, self.height() - bs.height() - 34,
                                bs.width(), bs.height())

    def hideEvent(self, e):
        """Closing or hiding the switcher remembers the tab you were on."""
        if self.state.get("ui", {}).get("carousel_filter") != self.filter:
            self.state.setdefault("ui", {})["carousel_filter"] = self.filter
            save_json(STATE_FILE, self.state)
        super().hideEvent(e)

    def set_filter(self, key: str):
        self.filter = key
        self.sync_tabs()
        self.refilter(keep=self.current_path())
        self.setFocus()

    def refilter(self, keep: str | None = None):
        keep = keep or self.current_path()
        key = self.filter
        if key == "__all__":
            es = list(self.all_entries)
        elif key == "__live__":
            es = [e for e in self.all_entries if e.live]
        elif key == "__static__":
            es = [e for e in self.all_entries if not e.live]
        elif key == "__fav__":
            favs = set(self.state.get("favorites", []))
            es = [e for e in self.all_entries if e.path in favs]
        elif key == "__recent__":
            by_path = {e.path: e for e in self.all_entries}
            es = [by_path[p] for p in self.state.get("recent", []) if p in by_path]
        else:
            es = [e for e in self.all_entries if self.in_folder(e, key)]
        if key != "__recent__":
            es.sort(key=lambda e: (e.folder.lower(), e.name.lower()))
        q = self.search.text().strip().lower()
        if q:
            es = [e for e in es if q in e.name.lower() or q in e.folder.lower()]
        self.entries = es
        idx = next((i for i, e in enumerate(es) if e.path == keep), 0)
        self.anim.stop()
        self.index, self.pos = idx, float(idx)
        self.settle()

    def current_path(self) -> str | None:
        if 0 <= self.index < len(self.entries):
            return self.entries[self.index].path
        return None

    # ----------------------------------------------------------- movement
    def go(self, idx: int, duration: int = 320):
        if not self.entries:
            return
        idx = max(0, min(len(self.entries) - 1, idx))
        if idx == self.index and not self.anim.state() == QVariantAnimation.State.Running:
            return
        self.index = idx
        self.update_info()
        self.anim.stop()
        self.anim.setDuration(duration if abs(idx - self.pos) < 6 else 520)
        self.anim.setStartValue(self.pos)
        self.anim.setEndValue(float(idx))
        self.anim.start()

    def on_pos(self, v):
        self.pos = float(v)
        self.request_thumbs()
        self.update()

    def settle(self):
        """Called when the movement stopped: load the big preview, change the background."""
        self.update_info()
        self.request_thumbs()
        path = self.current_path()
        if path and path not in self.previews and path not in self.pending_preview:
            self.pending_preview.add(path)
            self.pool.start(ThumbJob(path, self.preview_signals, PREVIEW, cache=False))
        self.update_background()
        self.update()

    def request_thumbs(self):
        lo, hi = int(self.pos) - 12, int(self.pos) + 13
        for i in range(max(0, lo), min(len(self.entries), hi)):
            p = self.entries[i].path
            if p not in self.thumbs and p not in self.pending:
                self.pending.add(p)
                self.pool.start(ThumbJob(p, self.thumb_signals))

    def on_thumb(self, path: str, img: QImage):
        self.pending.discard(path)
        self.thumbs[path] = False if img.isNull() else QPixmap.fromImage(img)
        if path == self.current_path():
            self.update_background()
        self.update()

    def on_preview(self, path: str, img: QImage):
        self.pending_preview.discard(path)
        if img.isNull():
            return
        self.previews[path] = QPixmap.fromImage(img)
        while len(self.previews) > 10:
            self.previews.popitem(last=False)
        self.update()

    def update_background(self, force: bool = False):
        path = self.current_path()
        pm = self.thumbs.get(path) if path else None
        if not isinstance(pm, QPixmap):
            return
        if path == self.bg_path and not force:
            return
        new = blurred(pm.toImage(), self.size())
        if force and path == self.bg_path:
            self.bg_cur = new
            return
        self.bg_prev, self.bg_cur, self.bg_path = self.bg_cur, new, path
        self.bg_anim.stop()
        self.bg_fade = 0.0
        self.bg_anim.start()

    def on_fade(self, v):
        self.bg_fade = float(v)
        self.update()

    def update_info(self):
        n = len(self.entries)
        self.count.setText(f"{self.index + 1} / {n}" if n else "0 / 0")
        e = self.entries[self.index] if n else None
        if not e:
            self.name.setText("")
            self.meta.setText("")
            self.btn_fav.setText("☆")
            return
        self.name.setText(QFontMetrics(self.name.font()).elidedText(
            e.name, Qt.TextElideMode.ElideRight, 260))
        if e.live:
            self.meta.setText("  ·  ".join((["⚠  " + broken_label()] if e.broken else []) +
                                           ["●  " + _("Live"), e.kind.capitalize(), e.folder]))
            self.meta.setStyleSheet("color: #f87171;" if e.broken else "")
            parts = None
        else:
            parts = [e.folder or _("Top level")]
        fav = e.path in self.state.get("favorites", [])
        self.btn_fav.setText("★" if fav else "☆")
        self.btn_fav.setStyleSheet("color: #fbbf24;" if fav else "")
        self.btn_fav.setToolTip((_("Remove from favorites") if fav else _("Add to favorites")) + "  (F)")
        if parts is None:
            return
        size = QImageReader(e.path).size()
        if size.isValid():
            parts.append(f"{size.width()}×{size.height()}")
        try:
            b = Path(e.path).stat().st_size
            parts.append(f"{b / 1e6:.1f} MB" if b >= 1e6 else f"{b / 1e3:.0f} KB")
        except OSError:
            pass
        self.meta.setText("  ·  ".join(parts))
        low = bool(low_resolution_note(e.path))
        self.meta.setStyleSheet("color: #fbbf24;" if low else "")
        self.meta.setToolTip(low_resolution_note(e.path))

    # ------------------------------------------------------------ geometry
    def metrics(self):
        W, H = self.width(), self.height()
        hc = min(H * 0.56, W * 0.44 / 1.6)
        return W, H, hc * 1.6, hc, hc * 0.27, hc * 0.93

    def card_geom(self, i: int):
        W, H, wc, hc, ws, hs = self.metrics()
        d = i - self.pos
        a = abs(d)
        t = min(a, 1.0)
        w = wc + (ws - wc) * t
        h = hc + (hs - hc) * t
        step_center = wc / 2 + GAP + ws / 2
        off = d * step_center if a <= 1 else math.copysign(step_center + (a - 1) * (ws + GAP), d)
        return W / 2 + off, H * 0.5, w, h

    # ------------------------------------------------------------ painting
    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor(BG))
        if not self.bg_prev.isNull() and self.bg_fade < 1:
            p.drawPixmap(self.rect(), self.bg_prev)
        if not self.bg_cur.isNull():
            p.setOpacity(self.bg_fade)
            p.drawPixmap(self.rect(), self.bg_cur)
            p.setOpacity(1.0)
        p.fillRect(self.rect(), QColor(6, 8, 12, 110))

        self.hits = []
        if not self.entries:
            p.setPen(QColor(232, 234, 240, 170))
            f = QFont(self.font())
            f.setPointSizeF(13)
            p.setFont(f)
            text = (_("No wallpapers match") if self.all_entries
                    else _("No images in {path}").format(path=self.cfg["wallpaper_dir"]))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, text)
            return

        W = self.width()
        _w, _h, wc, hc, ws, hs = self.metrics()
        reach = int((W / 2 - wc / 2) / (ws + GAP)) + 3
        lo, hi = max(0, int(self.pos) - reach), min(len(self.entries), int(self.pos) + reach + 2)
        order = sorted(range(lo, hi), key=lambda i: -abs(i - self.pos))
        current = self.state.get("current")
        for i in order:
            cx, cy, w, h = self.card_geom(i)
            k = h * SLANT / 2
            if cx + w / 2 + k < 0 or cx - w / 2 - k > W:
                continue
            e = self.entries[i]
            path = slanted(cx, cy, w, h)
            box = QRectF(cx - w / 2 - k, cy - h / 2, w + 2 * k, h)
            d = abs(i - self.pos)
            focus = d < 0.5

            p.save()
            p.setClipPath(path)
            pm = self.previews.get(e.path) if d < 1 else None
            if pm is None:
                pm = self.thumbs.get(e.path)
            if isinstance(pm, QPixmap) and not pm.isNull():
                p.drawPixmap(box, pm, cover_source(pm, box))
            else:
                p.fillRect(box, QColor(26, 29, 37))
            dim = min(170, int(140 * min(d, 1) + 12 * max(0, d - 1)))
            if i == self.hover and not focus:
                dim = max(0, dim - 70)
            if dim:
                p.fillRect(box, QColor(0, 0, 0, dim))
            p.restore()

            if focus:
                p.setPen(QPen(QColor(255, 255, 255, 235), 2))
                p.drawPath(path)
                self.paint_badges(p, e, cx, cy, w, h, k, e.path == current)
            else:
                p.setPen(QPen(QColor(255, 255, 255, 30), 1))
                p.drawPath(path)
                if e.path == current:
                    p.setPen(QPen(QColor(ACCENT), 2))
                    p.drawPath(path)
            self.hits.append((i, path))

    def paint_badges(self, p: QPainter, e: Entry, cx, cy, w, h, k, is_current: bool):
        top = cy - h / 2
        left = cx - w / 2 + k
        bf = QFont(self.font())
        bf.setPointSizeF(8.5)
        bf.setWeight(QFont.Weight.Bold)
        p.setFont(bf)
        if e.live:
            badge, color = blocked_badge() if e.broken else ("●  " + _("LIVE"), "#f87171")
            bw = QFontMetrics(bf).horizontalAdvance(badge) + 20
            br = QRectF(cx - w / 2 - k + 12, cy + h / 2 - 34, bw, 22)
            p.fillPath(rounded(br, 11), QColor(color) if e.broken else QColor(0, 0, 0, 160))
            p.setPen(QColor("#ffffff") if e.broken else QColor(color))
            p.drawText(br, Qt.AlignmentFlag.AlignCenter, badge)
        if is_current:
            badge = _("● ACTIVE")
            bw = QFontMetrics(bf).horizontalAdvance(badge) + 20
            br = QRectF(left + 12, top + 12, bw, 22)
            p.fillPath(rounded(br, 11), QColor(ACCENT))
            p.setPen(QColor("#ffffff"))
            p.drawText(br, Qt.AlignmentFlag.AlignCenter, badge)
        if e.path in self.state.get("favorites", []):
            br = QRectF(cx + w / 2 + k - 38, top + 12, 24, 24)
            p.fillPath(rounded(br, 12), QColor(0, 0, 0, 150))
            p.setPen(QColor("#fbbf24"))
            sf = QFont(self.font())
            sf.setPointSizeF(11)
            p.setFont(sf)
            p.drawText(br, Qt.AlignmentFlag.AlignCenter, "★")

    # --------------------------------------------------------------- input
    def card_at(self, pos) -> int:
        for i, path in reversed(self.hits):
            if path.contains(QPointF(pos)):
                return i
        return -1

    def mouseMoveEvent(self, e):
        i = self.card_at(e.position())
        if i != self.hover:
            self.hover = i
            self.setCursor(Qt.CursorShape.PointingHandCursor if i >= 0 else Qt.CursorShape.ArrowCursor)
            self.update()

    def leaveEvent(self, _e):
        self.hover = -1
        self.update()

    def mousePressEvent(self, e):
        self.setFocus()
        i = self.card_at(e.position())
        if i < 0:
            return
        if e.button() == Qt.MouseButton.RightButton:
            self.go(i)
            self.context_menu(i)
        elif e.button() == Qt.MouseButton.LeftButton:
            if i == self.index:
                self.apply_current()
            else:
                self.go(i)

    def wheelEvent(self, e):
        d = e.angleDelta()
        delta = d.y() if abs(d.y()) >= abs(d.x()) else -d.x()
        self.wheel_acc += delta
        steps = 0
        while self.wheel_acc <= -120:
            self.wheel_acc += 120
            steps += 1
        while self.wheel_acc >= 120:
            self.wheel_acc -= 120
            steps -= 1
        if steps:
            self.go(self.index + steps, 240)

    def keyPressEvent(self, e):
        key, mod = e.key(), e.modifiers()
        K = Qt.Key
        if key in (K.Key_Right, K.Key_Down, K.Key_D):
            self.go(self.index + 1)
        elif key in (K.Key_Left, K.Key_Up, K.Key_A):
            self.go(self.index - 1)
        elif key == K.Key_PageDown:
            self.go(self.index + 5)
        elif key == K.Key_PageUp:
            self.go(self.index - 5)
        elif key == K.Key_Home:
            self.go(0)
        elif key == K.Key_End:
            self.go(len(self.entries) - 1)
        elif key in (K.Key_Return, K.Key_Enter, K.Key_Space):
            self.apply_current()
        elif key == K.Key_F and not mod:
            self.toggle_fav()
        elif key == K.Key_R and not mod:
            self.apply_random()
        elif key == K.Key_L and not mod:
            self.btn_lock.toggle()
        elif key == K.Key_G and not mod:
            self.to_grid()
        else:
            super().keyPressEvent(e)

    def eventFilter(self, obj, e):
        # Esc or ↑/↓ in the search field hand the keyboard back to the carousel
        if obj is self.search and e.type() == e.Type.KeyPress:
            if e.key() == Qt.Key.Key_Escape:
                if self.search.text():
                    self.search.clear()
                self.setFocus()
                return True
            if e.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
                self.setFocus()
                return True
        return super().eventFilter(obj, e)

    def focus_search(self):
        self.search.setFocus()
        self.search.selectAll()

    def on_escape(self):
        if self.search.hasFocus():
            self.setFocus()
        else:
            self.close()

    # ------------------------------------------------------------- actions
    def set_lock(self, on: bool):
        self.cfg["also_lockscreen"] = on
        save_config(self.cfg)

    def apply_current(self, lockscreen: bool | None = None, close: bool = True):
        """Sets the selected wallpaper; the switcher then closes (not for “Random”)."""
        path = self.current_path()
        if not path:
            return
        if is_live(path) and not may_apply(self, path):
            self.recheck_blocked()
            return
        if lockscreen is None:
            lockscreen = self.btn_lock.isChecked()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            err = apply_wallpaper(path, lockscreen)
        finally:
            QApplication.restoreOverrideCursor()
        if is_live(path):  # the crash guard decides within a few seconds
            QTimer.singleShot(int(WATCH_SECONDS * 1000) + 8000, self.recheck_blocked)
        if err:
            QMessageBox.warning(self, _("Error"), err)
            return
        remember_applied(self.state, path)
        self.update()
        self.show_toast(_("✓  Set: {name}").format(
            name=self.entries[self.index].name if is_live(path) else Path(path).name) +
                        ("  " + _("(+ lock screen)") if lockscreen and not is_live(path) else "") +
                        (("\n" + note) if (note := low_resolution_note(path)) else ""))
        if close:
            QTimer.singleShot(450, self.close)  # long enough to see the confirmation

    def recheck_blocked(self):
        """The crash guard runs in its own process: show what it blocked or put back."""
        self.blocked = broken_scenes()
        self.state["current"] = load_state().get("current", self.state.get("current", ""))
        if any(e.broken != is_blocked(e.path, self.blocked) for e in self.all_entries if e.live):
            self.reload(keep=self.current_path())
        self.update_info()
        self.update()

    def unblock(self, paths: list[str]):
        if ask_unblock(self, self.cfg, paths):
            self.recheck_blocked()
            self.show_toast(_("✓  Unblocked – back in its folder"))

    def apply_random(self):
        choices = [i for i, e in enumerate(self.entries) if e.path != self.state.get("current")
                   and not is_blocked(e.path, self.blocked)]
        if not choices:
            return
        self.go(random.choice(choices))
        self.apply_current(close=False)  # stay open: press again for another one

    def toggle_fav(self):
        path = self.current_path()
        if not path:
            return
        favs = self.state.setdefault("favorites", [])
        if path in favs:
            favs.remove(path)
        else:
            favs.append(path)
        save_json(STATE_FILE, self.state)
        self.update_info()
        self.update()

    def context_menu(self, i: int):
        path = self.entries[i].path
        m = QMenu(self)
        if self.entries[i].broken:
            m.addAction("⚠  " + _("Unblock …"), lambda: self.unblock([path]))
            m.addSeparator()
        m.addAction(_("Set as wallpaper"), lambda: self.apply_current(False))
        m.addAction(_("Set as wallpaper + lock screen"), lambda: self.apply_current(True))
        fav = path in self.state.get("favorites", [])
        m.addAction("☆  " + _("Remove from favorites") if fav else "★  " + _("Add to favorites"),
                    self.toggle_fav)
        sub = folder_menu(self, self.state, self.all_entries, [path],
                          lambda: self.reload(keep=path))
        if sub is not None:
            m.addMenu(sub)
        m.addSeparator()
        m.addAction(_("Open in image viewer"),
                    lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(path)))
        m.addAction(_("Show in file manager"),
                    lambda: subprocess.Popen(["dolphin", "--select", path])
                    if shutil.which("dolphin") else
                    QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).parent))))
        m.exec(QCursor.pos())

    def open_workshop(self):
        """Workshop search; Steam downloads what you get there, the watcher adds it here."""
        dlg = WorkshopDialog(self, self.cfg)
        dlg.chosen.connect(self.set_downloaded)
        dlg.exec()
        self.activateWindow()
        self.setFocus()

    def set_downloaded(self, path: str):
        self.filter = "__live__"
        self.search.clear()
        self.reload(keep=path)
        self.sync_tabs()
        if self.current_path() == path:
            self.apply_current()

    def to_grid(self):
        if self.views is not None:
            self.views.show("grid")
