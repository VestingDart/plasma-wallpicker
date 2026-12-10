"""Custom painted widgets: wallpaper cards, sidebar entries, toggle, choice card."""
from __future__ import annotations

from PyQt6.QtCore import QMimeData, QPoint, QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import (QBrush, QColor, QDrag, QFont, QFontMetrics, QLinearGradient, QPainter,
                         QPen, QPixmap)
from PyQt6.QtWidgets import (QCheckBox, QHBoxLayout, QLabel, QListWidget, QPushButton, QStyle,
                             QStyledItemDelegate, QVBoxLayout)

from ..i18n import _
from .live_folders import MIME
from .roles import (ROLE_BADGE, ROLE_COUNT, ROLE_CUR, ROLE_DEPTH, ROLE_DROP, ROLE_FAV, ROLE_FOLDER,
                    ROLE_GLYPH, ROLE_HEADER, ROLE_NAME, ROLE_PATH, ROLE_PIX)
from .theme import ACCENT, ACCENT_HI, MUTED, SURF, TEXT, rounded

MIN_CARD_W = 280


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
        custom = idx.data(ROLE_BADGE)
        if current or custom:
            badge, color = custom if custom else (_("● ACTIVE"), ACCENT)
            bw = QFontMetrics(bf).horizontalAdvance(badge) + 20
            br = QRectF(r.left() + 10, r.top() + 10, bw, 22)
            p.fillPath(rounded(br, 11), QColor(color))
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

    # dragging live wallpapers onto a folder in the sidebar
    def mimeTypes(self):
        return [MIME]

    def mimeData(self, items):
        md = QMimeData()
        md.setData(MIME, "\n".join(it.data(ROLE_PATH) for it in items).encode())
        return md

    def startDrag(self, actions):
        items = [it for it in self.selectedItems() if it.flags() & Qt.ItemFlag.ItemIsDragEnabled]
        if not items:
            return
        drag = QDrag(self)
        drag.setMimeData(self.mimeData(items))
        pm = items[0].data(ROLE_PIX)
        if isinstance(pm, QPixmap) and not pm.isNull():
            small = pm.scaledToWidth(160, Qt.TransformationMode.SmoothTransformation)
            if len(items) > 1:
                p = QPainter(small)
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                badge = QRectF(small.width() - 38, 6, 32, 24)
                p.fillPath(rounded(badge, 12), QColor(ACCENT))
                p.setPen(QColor("#ffffff"))
                p.drawText(badge, Qt.AlignmentFlag.AlignCenter, str(len(items)))
                p.end()
            drag.setPixmap(small)
            drag.setHotSpot(QPoint(small.width() // 2, small.height() // 2))
        drag.exec(Qt.DropAction.MoveAction)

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
        if idx.data(ROLE_DROP):
            p.fillPath(rounded(box, 8), QColor(139, 92, 246, 45))
            p.setPen(QPen(QColor(ACCENT_HI), 1.5, Qt.PenStyle.DashLine))
            p.drawPath(rounded(box.adjusted(0.75, 0.75, -0.75, -0.75), 8))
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
        count = "" if idx.data(ROLE_COUNT) is None else str(idx.data(ROLE_COUNT))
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
