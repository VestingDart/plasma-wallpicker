"""Workshop browser: search Wallpaper Engine wallpapers on Steam, get them
through Steam and set them as soon as Steam has downloaded them."""
from __future__ import annotations

import shutil

from PyQt6.QtCore import QObject, QRunnable, Qt, QThreadPool, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QImage, QPixmap
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QHBoxLayout, QLabel,
                             QLineEdit, QListView, QListWidgetItem, QMenu, QPushButton,
                             QStackedWidget, QVBoxLayout, QWidget)

from ..config import CONFIG_FILE, save_json
from ..i18n import _
from ..wallpaper_engine import find_wallpapers, plugin_installed
from ..workshop import (API_KEY_URL, Page, WorkshopError, WorkshopItem, browse_page, human_count,
                        item_page, search)
from .roles import ROLE_BADGE, ROLE_FOLDER, ROLE_NAME, ROLE_PATH, ROLE_PIX
from .widgets import CardDelegate, Grid


class _Signals(QObject):
    done = pyqtSignal(object, object)  # Page | None, error message | None


class _SearchJob(QRunnable):
    def __init__(self, signals: _Signals, **kwargs):
        super().__init__()
        self.signals, self.kwargs = signals, kwargs

    def run(self):
        try:
            self.signals.done.emit(search(**self.kwargs), None)
        except WorkshopError as e:
            self.signals.done.emit(None, str(e))


class WorkshopDialog(QDialog):
    """Emits ``chosen(path)`` when an installed wallpaper is clicked."""

    chosen = pyqtSignal(str)

    def __init__(self, parent, cfg: dict):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle("Wallpaper Engine Workshop")
        self.resize(1180, 780)
        self.items: dict[str, QListWidgetItem] = {}
        self.data: dict[str, WorkshopItem] = {}
        self.pending: set[str] = set()      # opened in Steam, waiting for the download
        self.installed = self.local_items()
        self.cursor: str | None = None
        self.busy = False
        self.has_steam = bool(shutil.which("steam"))

        self.pool = QThreadPool(self)
        self.signals = _Signals()
        self.signals.done.connect(self.on_results)
        self.net = QNetworkAccessManager(self)
        self.net.finished.connect(self.on_preview)

        title = QLabel("Wallpaper Engine Workshop", objectName="catTitle")
        sub = QLabel(_("Search live wallpapers. Click one to get it through Steam – as soon as "
                       "Steam has downloaded it, a click sets it."), objectName="catSub")
        sub.setWordWrap(True)

        self.query = QLineEdit(placeholderText=_("Search …"))
        self.query.setClearButtonEnabled(True)
        self.query.returnPressed.connect(self.new_search)
        self.type = QComboBox()
        for label, value in [(_("All types"), ""), ("Video", "Video"), (_("Scene"), "Scene"),
                             ("Web", "Web")]:
            self.type.addItem(label, value)
        self.sort = QComboBox()
        for label, value in [(_("Trending"), "trend"), (_("Most popular"), "popular"),
                             (_("Newest first"), "newest"), (_("Top rated"), "top")]:
            self.sort.addItem(label, value)
        self.type.currentIndexChanged.connect(self.new_search)
        self.sort.currentIndexChanged.connect(self.new_search)
        btn = QPushButton(_("Search"), objectName="primary")
        btn.clicked.connect(self.new_search)
        bar = QHBoxLayout()
        bar.setSpacing(10)
        bar.addWidget(self.query, 1)
        bar.addWidget(self.type)
        bar.addWidget(self.sort)
        bar.addWidget(btn)

        # page 0: API key needed, page 1: results
        self.pages = QStackedWidget()
        self.pages.addWidget(self.build_key_page())
        self.grid = Grid()
        self.grid.setViewMode(QListView.ViewMode.IconMode)
        self.grid.setItemDelegate(CardDelegate(self.grid))
        self.grid.setResizeMode(QListView.ResizeMode.Adjust)
        self.grid.setMovement(QListView.Movement.Static)
        self.grid.setUniformItemSizes(True)
        self.grid.setSpacing(0)
        self.grid.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.grid.setMouseTracking(True)
        self.grid.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.grid.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.grid.verticalScrollBar().setSingleStep(40)
        self.grid.verticalScrollBar().valueChanged.connect(self.maybe_load_more)
        self.grid.itemClicked.connect(self.on_click)
        self.grid.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.grid.customContextMenuRequested.connect(self.context_menu)
        self.pages.addWidget(self.grid)

        self.status = QLabel("", objectName="muted")
        self.status.setWordWrap(True)
        btn_key = QPushButton(_("API key"), objectName="ghost")
        btn_key.clicked.connect(lambda: self.pages.setCurrentIndex(0))
        btn_steam = QPushButton(_("Open in Steam"), objectName="ghost")
        btn_steam.clicked.connect(self.open_browse)
        foot = QHBoxLayout()
        foot.addWidget(self.status, 1)
        foot.addWidget(btn_key)
        foot.addWidget(btn_steam)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 16)
        lay.setSpacing(12)
        lay.addWidget(title)
        lay.addWidget(sub)
        lay.addLayout(bar)
        lay.addWidget(self.pages, 1)
        lay.addLayout(foot)

        # watch for downloads while something is pending
        self.poll = QTimer(self, interval=3000)
        self.poll.timeout.connect(self.check_downloads)

        if not plugin_installed():
            self.status.setText(_("Note: the KDE plugin for Wallpaper Engine is not installed yet, "
                                  "so downloaded wallpapers cannot play. See DEPLOY.md."))
        if self.cfg.get("steam_api_key"):
            self.pages.setCurrentIndex(1)
            QTimer.singleShot(0, self.new_search)
        else:
            self.pages.setCurrentIndex(0)

    # ---------------------------------------------------------------- key
    def build_key_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 30, 0, 0)
        lay.setSpacing(12)
        head = QLabel(_("Steam Web API key"), objectName="catTitle")
        head.setStyleSheet("font-size: 14pt;")
        info = QLabel(_(
            "To search the Workshop inside the picker, Steam needs a free API key from your "
            "account. Open the key page, enter any domain name (e.g. <b>localhost</b>), copy the "
            "key and paste it here. It is only stored on this PC (in config.json).<br><br>"
            "Without a key, “Open in Steam” searches directly in Steam."))
        info.setWordWrap(True)
        info.setTextFormat(Qt.TextFormat.RichText)
        self.key = QLineEdit(self.cfg.get("steam_api_key", ""))
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText(_("Paste API key"))
        get = QPushButton(_("Open key page"))
        get.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(API_KEY_URL)))
        save = QPushButton(_("Save and search"), objectName="primary")
        save.clicked.connect(self.save_key)
        row = QHBoxLayout()
        row.addWidget(self.key, 1)
        row.addWidget(get)
        row.addWidget(save)
        lay.addWidget(head)
        lay.addWidget(info)
        lay.addLayout(row)
        lay.addStretch(1)
        return w

    def save_key(self):
        self.cfg["steam_api_key"] = self.key.text().strip()
        save_json(CONFIG_FILE, self.cfg)
        if self.cfg["steam_api_key"]:
            self.pages.setCurrentIndex(1)
            self.new_search()

    # ------------------------------------------------------------- search
    def new_search(self, *_args):
        if not self.cfg.get("steam_api_key"):
            self.pages.setCurrentIndex(0)
            return
        self.pages.setCurrentIndex(1)
        self.grid.clear()
        self.items.clear()
        self.cursor = "*"
        self.busy = False
        self.load_page()

    def load_page(self):
        if self.busy or not self.cursor:
            return
        self.busy = True
        self.status.setText(_("Searching …"))
        self.pool.start(_SearchJob(self.signals, key=self.cfg.get("steam_api_key", ""),
                                   text=self.query.text(), sort=self.sort.currentData(),
                                   type_=self.type.currentData(), cursor=self.cursor))

    def maybe_load_more(self, value: int):
        sb = self.grid.verticalScrollBar()
        if value >= sb.maximum() - 300:
            self.load_page()

    def on_results(self, page: Page | None, error: str | None):
        self.busy = False
        if error:
            self.status.setText("✗  " + error)
            self.cursor = None
            return
        self.cursor = page.next_cursor
        for it in page.items:
            if it.id in self.items:
                continue
            self.data[it.id] = it
            item = QListWidgetItem()
            item.setData(ROLE_PATH, it.id)
            item.setData(ROLE_NAME, it.title)
            item.setData(ROLE_FOLDER, " · ".join(x for x in (
                it.type, "▲ " + human_count(it.subscriptions)) if x))
            item.setData(ROLE_PIX, None)
            item.setToolTip("\n".join(x for x in (
                it.title, it.type, _("{n} subscribers").format(n=human_count(it.subscriptions)),
                f"{it.file_size / 1e6:.0f} MB" if it.file_size else "") if x))
            self.grid.addItem(item)
            self.items[it.id] = item
            self.update_badge(it.id)
            if it.preview_url:
                req = QNetworkRequest(QUrl(it.preview_url))
                req.setAttribute(QNetworkRequest.Attribute.User, it.id)
                self.net.get(req)
        n = len(self.items)
        self.status.setText(_("{n} of {total} results").format(n=n, total=page.total) if n
                            else _("Nothing found."))

    def on_preview(self, reply: QNetworkReply):
        item_id = reply.request().attribute(QNetworkRequest.Attribute.User)
        img = QImage()
        if reply.error() == QNetworkReply.NetworkError.NoError:
            img.loadFromData(reply.readAll())
        reply.deleteLater()
        it = self.items.get(item_id)
        if it is not None:
            it.setData(ROLE_PIX, QPixmap.fromImage(img) if not img.isNull() else False)

    # ----------------------------------------------------- get & install
    @staticmethod
    def local_items() -> dict[str, str]:
        """Workshop id -> local folder of everything Steam has downloaded."""
        return {w.workshop_id: str(w.dir) for w in find_wallpapers()}

    def update_badge(self, item_id: str):
        it = self.items.get(item_id)
        if it is None:
            return
        if item_id in self.installed:
            it.setData(ROLE_BADGE, ("✓  " + _("Installed"), "#16a34a"))
        elif item_id in self.pending:
            it.setData(ROLE_BADGE, ("⏳  " + _("Waiting for Steam"), "#b45309"))
        else:
            it.setData(ROLE_BADGE, None)

    def on_click(self, it: QListWidgetItem):
        item_id = it.data(ROLE_PATH)
        if item_id in self.installed:
            self.chosen.emit(self.installed[item_id])
            self.accept()
            return
        QDesktopServices.openUrl(QUrl(item_page(item_id, self.has_steam)))
        self.pending.add(item_id)
        self.update_badge(item_id)
        self.poll.start()
        self.status.setText(_("Click “Subscribe” in Steam. As soon as Steam has downloaded "
                              "“{title}”, it shows up here and in the picker.")
                            .format(title=self.data[item_id].title))

    def check_downloads(self):
        if not self.pending:
            self.poll.stop()
            return
        self.installed = self.local_items()
        for item_id in [i for i in self.pending if i in self.installed]:
            self.pending.discard(item_id)
            self.update_badge(item_id)
            self.status.setText(_("✓  “{title}” is downloaded – click it to set it.")
                                .format(title=self.data[item_id].title))

    def context_menu(self, pos):
        it = self.grid.itemAt(pos)
        if not it:
            return
        item_id = it.data(ROLE_PATH)
        m = QMenu(self)
        if self.has_steam:
            m.addAction(_("Open in Steam"),
                        lambda: QDesktopServices.openUrl(QUrl(item_page(item_id, True))))
        m.addAction(_("Open in browser"),
                    lambda: QDesktopServices.openUrl(QUrl(item_page(item_id, False))))
        m.exec(self.grid.viewport().mapToGlobal(pos))

    def open_browse(self):
        QDesktopServices.openUrl(QUrl(browse_page(self.query.text(), self.has_steam)))

    def done(self, r):
        self.poll.stop()
        self.pool.clear()
        self.pool.waitForDone(2000)
        super().done(r)
