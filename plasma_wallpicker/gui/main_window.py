"""The main window: sidebar with folders, thumbnail grid, sync and actions."""
from __future__ import annotations

import os
import random
import shutil
import subprocess
import time
from pathlib import Path

from PyQt6.QtCore import (QByteArray, QEvent, QFileSystemWatcher, QProcess, QSize, Qt, QThreadPool,
                          QTimer, QUrl)
from PyQt6.QtGui import QDesktopServices, QIcon, QImage, QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QFrame, QHBoxLayout,
                             QLabel, QLineEdit, QListView, QListWidget, QListWidgetItem,
                             QMainWindow, QMenu, QMessageBox, QPushButton, QVBoxLayout, QWidget)

from ..config import STATE_FILE, broken_scenes, load_state, save_config, save_json
from ..i18n import _
from ..library import BROKEN, WE_FOLDER, Entry, live_folder, live_folder_names, live_sub, scan_all, watch_dirs
from ..sync import describe_rclone_error, is_cloud, rclone_cmd, set_sync_timer, source_label
from ..wallpaper import apply_wallpaper, remember_applied
from ..wallpaper_engine import is_live
from ..guard import WATCH_SECONDS
from .instance import restart_app
from .live_guard import ask_unblock, blocked_badge, broken_label, is_blocked, may_apply
from .live_folders import (MIME, create_folder, dissolve_folder, folder_menu, move_live,
                           rename_folder)
from .quality import image_size, low_resolution_note
from .roles import (ROLE_BADGE, ROLE_COUNT, ROLE_CUR, ROLE_DEPTH, ROLE_DROP, ROLE_FAV, ROLE_FOLDER, ROLE_GLYPH,
                    ROLE_HEADER, ROLE_NAME, ROLE_PATH, ROLE_PIX)
from .settings import SettingsDialog
from .theme import BORDER
from .thumbnails import ThumbJob, ThumbSignals
from .welcome import WelcomeDialog
from .workshop import WorkshopDialog
from .widgets import CardDelegate, Grid, SideDelegate, Toggle


class Picker(QMainWindow):
    def __init__(self, cfg: dict, state: dict, views=None):
        super().__init__()
        self.cfg, self.state, self.views = cfg, state, views
        self.setWindowTitle("Plasma Wallpicker")
        self.setWindowIcon(QIcon.fromTheme("preferences-desktop-wallpaper"))
        self.resize(1400, 860)
        self.entries: list[Entry] = []
        self.pixmaps: dict[str, QPixmap | bool] = {}  # False = could not be loaded
        self.pending: set[str] = set()
        self.items: dict[str, QListWidgetItem] = {}
        self.blocked: set[str] = broken_scenes()  # live wallpapers that crashed Plasma
        self.last_click = ""  # path of the last clicked card
        self.last_click_time = 0.0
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
        self.cats.itemClicked.connect(self.on_cat_clicked)
        self.cats.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.cats.customContextMenuRequested.connect(self.side_menu)
        self.cats.viewport().setAcceptDrops(True)  # drop live wallpapers onto a folder
        self.cats.viewport().installEventFilter(self)
        self.drop_item: QListWidgetItem | None = None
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
        self.chk_lock.setChecked(self.cfg.get("also_lockscreen", False))
        self.chk_lock.toggled.connect(lambda v: self.set_cfg("also_lockscreen", v))
        self.chk_close = Toggle(_("Close after choosing"))
        self.chk_close.setChecked(self.cfg.get("close_after_apply", False))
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
            QUrl.fromLocalFile(self.cfg["wallpaper_dir"])))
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
        if views is not None:
            btn_carousel = QPushButton("◧  " + _("Carousel"))
            btn_carousel.setToolTip(_("Switch to the carousel view"))
            btn_carousel.clicked.connect(lambda: self.views.show("carousel"))
            head.addWidget(btn_carousel)
        btn_workshop = QPushButton("⬇  " + _("Workshop"))
        btn_workshop.setToolTip(_("Get more live wallpapers from the Steam Workshop (needs "
                                  "Wallpaper Engine in Steam). Subscribed ones show up here."))
        btn_workshop.clicked.connect(self.open_workshop)
        head.addWidget(btn_workshop)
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
        self.grid.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.grid.setDragEnabled(True)
        self.grid.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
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

        # where you left off last time (saved when the window closes, see save_ui)
        ui = self.state.get("ui", {}).get("grid", {})
        self.start_key = ui.get("category", "__all__")
        if isinstance(ui.get("sort"), int) and 0 <= ui["sort"] < self.sort.count() - 1:
            self.sort.blockSignals(True)
            self.sort.setCurrentIndex(ui["sort"])  # not "Random": that one is meant to change
            self.sort.blockSignals(False)
        if ui.get("geometry"):
            self.restoreGeometry(QByteArray.fromBase64(ui["geometry"].encode()))

        self.update_source_ui()
        self.rescan()

    def save_ui(self):
        """Remembers size, position, folder and sort order for the next start."""
        self.state.setdefault("ui", {})["grid"] = {
            "geometry": bytes(self.saveGeometry().toBase64()).decode(),
            "category": self.current_key(),
            "sort": self.sort.currentIndex(),
        }
        save_json(STATE_FILE, self.state)

    def closeEvent(self, e):
        self.save_ui()
        super().closeEvent(e)

    # -- helpers --
    def update_source_ui(self):
        cloud = is_cloud(self.cfg)
        self.src_label.setText(("☁  " if cloud else "📁  ") + source_label(self.cfg))
        self.btn_sync.setVisible(cloud)
        if cloud:
            verb = "copy" if self.cfg.get("sync_mode") == "copy" else "sync"
            self.btn_sync.setToolTip(f"rclone {verb} {self.cfg['rclone_remote']} → {self.cfg['wallpaper_dir']}")
        self.btn_open.setToolTip(self.cfg["wallpaper_dir"])

    def first_run(self):
        dlg = WelcomeDialog(self, self.cfg)
        dlg.exec()
        self.cfg["setup_done"] = True
        save_config(self.cfg)
        if dlg.choice == "cloud":
            self.open_settings("rclone")
        else:
            set_sync_timer(False)
            self.pixmaps.clear()
            self.update_source_ui()
            self.rescan()

    def open_workshop(self):
        dlg = WorkshopDialog(self, self.cfg)
        dlg.chosen.connect(self.set_downloaded)
        dlg.exec()

    def set_downloaded(self, path: str):
        self.rescan()
        self.apply(path)

    def open_settings(self, preset_source: str | None = None):
        old_dir, old_lang = self.cfg["wallpaper_dir"], self.cfg.get("language", "en")
        if SettingsDialog(self, self.cfg, preset_source or None).exec():
            if self.cfg.get("language", "en") != old_lang:
                restart_app()
                return
            self.update_source_ui()
            if self.cfg["wallpaper_dir"] != old_dir:
                self.pixmaps.clear()
            self.rescan()
            self.msg(_("✓  Settings saved"))

    def watch(self):
        old = self.watcher.directories()
        if old:
            self.watcher.removePaths(old)
        dirs = watch_dirs(self.cfg)
        if dirs:
            self.watcher.addPaths(dirs)
    def set_cfg(self, key, value):
        self.cfg[key] = value
        save_config(self.cfg)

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
                it.setData(ROLE_COUNT, len(set(self.state.get(lst, [])) & known))

    # -- data --
    def rescan(self):
        root = Path(self.cfg["wallpaper_dir"])
        self.entries = scan_all(self.cfg, self.state)  # with state: live folders stay
        known = self.known()
        self.pixmaps = {p: i for p, i in self.pixmaps.items() if p in known}
        self.watch()
        self.build_categories()
        if not root.is_dir():
            self.msg(_("Folder missing: {path}").format(path=root) + "  –  " +
                     (_("click “Sync now”") if is_cloud(self.cfg)
                      else _("choose a folder in the settings")))
        elif not self.entries:
            self.msg(_("No images in {path}").format(path=root))
        else:
            self.msg(str(root))

    def build_categories(self, refresh: bool = True):
        cur = self.cats.currentItem()
        prev = cur.data(ROLE_PATH) if cur else self.start_key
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
            if key == "__newlive__":  # an action, not a view: clicking it asks for a name
                it.setFlags(Qt.ItemFlag.ItemIsEnabled)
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
        images = [k for k in folders if k != WE_FOLDER and not k.startswith(WE_FOLDER + "/")]
        if images or counts.get(""):
            header(_("FOLDERS"))
        if counts.get(""):
            add(_("Top level"), "", counts[""], "▢")
        for k in images:
            depth = k.count("/")
            add(k.split("/")[-1], k, counts[k], "▢" if depth == 0 else "›", depth)
        if self.cfg.get("wallpaper_engine", True):
            # its own section: Steam's wallpapers and the folders you make for them
            header(WE_FOLDER.upper())
            # like folders on disk: each one holds only its own wallpapers, so a wallpaper you
            # sort into a folder disappears from "Unsorted" (all of them: "All", or ● Live)
            own: dict[str, int] = {}
            for e in self.entries:
                if e.live:
                    k = BROKEN if e.broken else e.folder
                    own[k] = own.get(k, 0) + 1
            add(_("Unsorted"), WE_FOLDER, own.get(WE_FOLDER, 0), "●")
            for sub in live_folder_names(self.state, self.entries):
                k = f"{WE_FOLDER}/{sub}"
                depth = sub.count("/")
                add(sub.split("/")[-1], k, own.get(k, 0), "▢" if depth == 0 else "›", depth)
            if own.get(BROKEN):  # crashed Plasma: waiting here, their own folder is remembered
                add(broken_label(), BROKEN, own[BROKEN], "⚠")
            add(_("New folder …"), "__newlive__", None, "＋")
        self.update_counts()

        row = 1
        for i in range(self.cats.count()):
            it = self.cats.item(i)
            if not it.data(ROLE_HEADER) and it.data(ROLE_PATH) == prev:
                row = i
        self.cats.setCurrentRow(row)
        self.cats.blockSignals(False)
        if refresh:
            self.refresh_grid()

    def current_key(self):
        it = self.cats.currentItem()
        return it.data(ROLE_PATH) if it and not it.data(ROLE_HEADER) else "__all__"

    def visible_entries(self) -> list[Entry]:
        key = self.current_key()
        if key == "__all__":
            es = list(self.entries)
        elif key == "__fav__":
            favs = set(self.state.get("favorites", []))
            es = [e for e in self.entries if e.path in favs]
        elif key == "__recent__":
            by_path = {e.path: e for e in self.entries}
            es = [by_path[p] for p in self.state.get("recent", []) if p in by_path]
        elif key == "":
            es = [e for e in self.entries if e.folder == ""]
        elif key == BROKEN:
            es = [e for e in self.entries if e.broken]
        elif key == WE_FOLDER or key.startswith(WE_FOLDER + "/"):
            # only its own, see build_categories; broken ones wait in their own section
            es = [e for e in self.entries if e.folder == key and not e.broken]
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
        it.setData(ROLE_FAV, e.path in self.state.get("favorites", []))
        it.setData(ROLE_CUR, e.path == self.state.get("current"))
        it.setData(ROLE_BADGE, blocked_badge() if e.broken else None)

    def update_header(self, n: int):
        key = self.current_key()
        it = self.cats.currentItem()
        self.cat_title.setText(it.text() if it and not it.data(ROLE_HEADER) else _("All"))
        self.cat_sub.setText(_("{n} wallpapers").format(n=n) +
                             ("" if key == "__all__" or not self.entries
                              else "  ·  " + _("of {total}").format(total=len(self.entries))))

    def refresh_grid(self, *_args):
        es = self.visible_entries()
        key = self.current_key()
        self.update_header(len(es))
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
            item.setData(ROLE_FOLDER, self.folder_label(e, key) if show_folder else "")
            pm = self.pixmaps.get(e.path)
            item.setData(ROLE_PIX, pm if isinstance(pm, QPixmap) else (False if pm is False else None))
            size = image_size(e.path)
            item.setToolTip(f"{e.name}\n{e.folder or _('Top level')}" +
                            (f"\n{size.width()}×{size.height()}" if size.isValid() else "") +
                            ("\n\n" + _("Drag it onto a folder on the left to sort it.")
                             if e.live else ""))
            if not e.live:  # images live in the synced folder; only Steam ones are sorted here
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDragEnabled)
            self.style_item(item, e)
            self.grid.addItem(item)
            self.items[e.path] = item
            if e.path == self.state.get("current"):
                current_item = item
            if e.path not in self.pixmaps and e.path not in self.pending:
                self.pending.add(e.path)
                self.pool.start(ThumbJob(e.path, self.signals))
        self.grid.setUpdatesEnabled(True)
        if current_item:
            self.grid.setCurrentItem(current_item)
            self.grid.scrollToItem(current_item, QAbstractItemView.ScrollHint.PositionAtCenter)

    @staticmethod
    def folder_label(e: Entry, key: str) -> str:
        """Folder shown on a card: relative to the selected folder, without "Wallpaper Engine/"."""
        if key and not key.startswith("__") and e.folder.startswith(key + "/"):
            return e.folder[len(key) + 1:]
        return (live_sub(e.folder) or WE_FOLDER) if e.live else e.folder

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
        if QApplication.keyboardModifiers() & (Qt.KeyboardModifier.ControlModifier |
                                               Qt.KeyboardModifier.ShiftModifier):
            return  # Ctrl/Shift+click only selects (e.g. to move several at once)
        # KDE activates items on a single click, so a click arrives as "clicked" and
        # "activated": set it once, not twice in a row (that is hard on live wallpapers)
        path, now = it.data(ROLE_PATH), time.monotonic()
        if path == self.last_click and now - self.last_click_time < 1.5:
            return
        self.last_click, self.last_click_time = path, now
        self.apply(path)
        self.last_click_time = time.monotonic()  # setting can take seconds: count from the end

    # -- folders for Wallpaper Engine wallpapers --
    def refolder(self, in_place: bool = True):
        """Live wallpapers were moved: update their folders without scanning again.

        in_place: keep the grid where it is and only take out the cards that no longer belong
        to this view, so the next ones slide up instead of the list jumping around."""
        for e in self.entries:
            if e.live:
                e.folder = live_folder(self.state, e.path)
        if not in_place:
            self.build_categories()
            return
        self.build_categories(refresh=False)
        key = self.current_key()
        visible = {e.path for e in self.visible_entries()}
        self.grid.setUpdatesEnabled(False)
        for path, item in list(self.items.items()):
            if path not in visible:
                self.grid.takeItem(self.grid.row(item))
                del self.items[path]
            elif (e := self.entry(path)) is not None and e.live:
                item.setData(ROLE_FOLDER, self.folder_label(e, key))
        self.grid.setUpdatesEnabled(True)
        self.update_header(len(visible))

    def drop_target(self, pos) -> QListWidgetItem | None:
        it = self.cats.itemAt(pos)
        if it is None or it.data(ROLE_HEADER):
            return None
        key = it.data(ROLE_PATH)
        return it if key == "__fav__" or key == WE_FOLDER or key.startswith(WE_FOLDER + "/") else None

    def set_drop_item(self, it: QListWidgetItem | None):
        if self.drop_item is not it:
            if self.drop_item is not None:
                self.drop_item.setData(ROLE_DROP, False)
            if it is not None:
                it.setData(ROLE_DROP, True)
            self.drop_item = it

    def eventFilter(self, obj, ev):
        if obj is self.cats.viewport():
            t = ev.type()
            if t in (QEvent.Type.DragEnter, QEvent.Type.DragMove):
                it = self.drop_target(ev.position().toPoint()) \
                    if ev.mimeData().hasFormat(MIME) else None
                self.set_drop_item(it)
                if it is not None or (t == QEvent.Type.DragEnter and ev.mimeData().hasFormat(MIME)):
                    ev.acceptProposedAction()
                else:
                    ev.ignore()
                return True
            if t == QEvent.Type.DragLeave:
                self.set_drop_item(None)
                return True
            if t == QEvent.Type.Drop:
                it = self.drop_target(ev.position().toPoint())
                self.set_drop_item(None)
                if it is None or not ev.mimeData().hasFormat(MIME):
                    ev.ignore()
                    return True
                paths = bytes(ev.mimeData().data(MIME)).decode().splitlines()
                ev.acceptProposedAction()
                QTimer.singleShot(0, lambda: self.drop_on(it.data(ROLE_PATH), it.text(), paths))
                return True
        return super().eventFilter(obj, ev)

    def drop_on(self, key: str, label: str, paths: list[str]):
        # broken ones keep the folder they go back to when unblocked
        live = [p for p in paths if (e := self.entry(p)) and e.live and not (e.broken and key != "__fav__")]
        if not live:
            return
        if key == "__fav__":
            favs = self.state.setdefault("favorites", [])
            favs += [p for p in live if p not in favs]
            save_json(STATE_FILE, self.state)
            self.refresh_grid()
            self.update_counts()
            self.msg(_("✓  Added to favorites"))
            return
        move_live(self.state, live, live_sub(key))
        self.refolder()
        self.msg(_("✓  Moved {n} to “{folder}”").format(n=len(live), folder=label))

    def on_cat_clicked(self, it: QListWidgetItem):
        if it.data(ROLE_PATH) == "__newlive__":
            QTimer.singleShot(0, self.new_live_folder)

    def new_live_folder(self, inside: str = ""):
        folder = create_folder(self, self.state, inside)
        if folder:
            self.build_categories()
            target = self.cat_item(f"{WE_FOLDER}/{folder}")
            if target is not None:
                self.cats.setCurrentItem(target)
            self.msg(_("✓  Folder “{folder}” created – drag live wallpapers onto it.")
                     .format(folder=folder.split("/")[-1]))

    def side_menu(self, pos):
        it = self.cats.itemAt(pos)
        if it is None or it.data(ROLE_HEADER):
            return
        key = it.data(ROLE_PATH)
        if key == BROKEN:
            m = QMenu(self)
            m.addAction("⚠  " + _("Unblock all …"),
                        lambda: self.unblock([e.path for e in self.entries if e.broken]))
            m.exec(self.cats.viewport().mapToGlobal(pos))
            return
        if key in (WE_FOLDER, "__newlive__"):
            m = QMenu(self)
            m.addAction("＋  " + _("New folder …"), lambda: self.new_live_folder())
            m.exec(self.cats.viewport().mapToGlobal(pos))
            return
        sub = live_sub(key)
        if not sub:
            return
        m = QMenu(self)
        m.addAction("＋  " + _("New subfolder …"), lambda: self.new_live_folder(sub))
        m.addAction("✎  " + _("Rename folder …"),
                    lambda: rename_folder(self, self.state, sub) and self.refolder(False))
        m.addAction("✕  " + _("Remove folder (the wallpapers stay)"),
                    lambda: (dissolve_folder(self.state, sub), self.refolder(False)))
        m.exec(self.cats.viewport().mapToGlobal(pos))

    def recheck_blocked(self):
        """The crash guard runs in its own process: show what it blocked or put back."""
        self.blocked = broken_scenes()
        self.state["current"] = load_state().get("current", self.state.get("current", ""))
        if any(e.broken != is_blocked(e.path, self.blocked) for e in self.entries if e.live):
            self.rescan()
        else:
            for p, it in self.items.items():
                if e := self.entry(p):
                    self.style_item(it, e)

    def unblock(self, paths: list[str]):
        if paths and ask_unblock(self, self.cfg, paths):
            self.recheck_blocked()
            self.msg(_("✓  Unblocked – back in its folder"))

    def apply(self, path: str, lockscreen: bool | None = None):
        if is_live(path) and not may_apply(self, path):
            self.recheck_blocked()
            return
        if lockscreen is None:
            lockscreen = self.chk_lock.isChecked()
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
        old = self.state.get("current")
        remember_applied(self.state, path)
        for p in (old, path):
            if p in self.items and (e := self.entry(p)):
                self.style_item(self.items[p], e)
        self.update_counts()
        self.msg(_("✓  Set: {name}").format(
            name=e.name if is_live(path) and (e := self.entry(path)) else Path(path).name) +
                 ("  " + _("(+ lock screen)") if lockscreen and not is_live(path) else "") +
                 (("     " + note) if (note := low_resolution_note(path)) else ""))
        if self.chk_close.isChecked():
            self.close()

    def apply_random(self):
        es = [e for e in self.visible_entries() if e.path != self.state.get("current")
              and not is_blocked(e.path, self.blocked)]
        if es:
            e = random.choice(es)
            if e.path in self.items:
                self.grid.setCurrentItem(self.items[e.path])
                self.grid.scrollToItem(self.items[e.path])
            self.apply(e.path)

    def toggle_fav(self, path: str):
        favs = self.state.setdefault("favorites", [])
        if path in favs:
            favs.remove(path)
        else:
            favs.append(path)
        save_json(STATE_FILE, self.state)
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
        if not it.isSelected():
            self.grid.setCurrentItem(it)
        selected = [i.data(ROLE_PATH) for i in self.grid.selectedItems()] or [path]
        m = QMenu(self)
        broken = [p for p in selected if (e := self.entry(p)) and e.broken]
        if broken:
            m.addAction("⚠  " + _("Unblock …"), lambda: self.unblock(broken))
            m.addSeparator()
        m.addAction(_("Set as wallpaper"), lambda: self.apply(path, False))
        m.addAction(_("Set as wallpaper + lock screen"), lambda: self.apply(path, True))
        fav = path in self.state.get("favorites", [])
        m.addAction("☆  " + _("Remove from favorites") if fav else "★  " + _("Add to favorites"),
                    lambda: self.toggle_fav(path))
        sub = folder_menu(self, self.state, self.entries, selected, self.refolder)
        if sub is not None:
            m.addMenu(sub)
        m.addSeparator()
        m.addAction(_("Open in image viewer"),
                    lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(path)))
        m.addAction(_("Show in file manager"),
                    lambda: subprocess.Popen(["dolphin", "--select", path])
                    if shutil.which("dolphin") else
                    QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).parent))))
        m.exec(self.grid.viewport().mapToGlobal(pos))

    def start_sync(self):
        if self.sync_proc is not None or not is_cloud(self.cfg):
            return
        if not shutil.which("rclone"):
            QMessageBox.warning(self, _("rclone missing"),
                                _("rclone is not installed (sudo pacman -S rclone)."))
            return
        Path(self.cfg["wallpaper_dir"]).mkdir(parents=True, exist_ok=True)
        cmd = rclone_cmd(self.cfg)
        self.sync_proc = QProcess(self)
        self.sync_proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.sync_proc.readyReadStandardOutput.connect(self.on_sync_output)
        self.sync_proc.finished.connect(self.on_sync_done)
        self.sync_log = ""
        self.btn_sync.setEnabled(False)
        self.btn_sync.setText("⟳  " + _("Syncing …"))
        self.msg(_("Syncing with {source} …").format(source=source_label(self.cfg)))
        self.sync_proc.start(cmd[0], cmd[1:])

    def on_sync_output(self):
        out = bytes(self.sync_proc.readAllStandardOutput()).decode(errors="replace").strip()
        if out:
            self.sync_log = (self.sync_log + "\n" + out)[-4000:]
            self.msg(out.splitlines()[-1][:160])

    def on_sync_done(self, code, _status):
        self.sync_proc = None
        self.btn_sync.setEnabled(True)
        self.btn_sync.setText("⟳  " + _("Sync now"))
        self.rescan()
        if code != 0:
            self.msg(_("Sync failed"))
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                text = describe_rclone_error(code, self.cfg["rclone_remote"], self.sync_log)
            finally:
                QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, _("Sync failed"), text)
        else:
            self.msg(_("✓  Sync finished"))
