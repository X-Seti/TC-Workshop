#this belongs in apps/methods/icon_window.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Icon Window.

"""
Icon Window - Workbench style window: files and folders as free placed icons, positions from .info files.
"""

##Methods list -
# IconItem
# IconWindow
# _auto_pos
# _pixmap
# open_for

import os

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QAction, QColor, QIcon, QPixmap
from PyQt6.QtWidgets import (QGraphicsPixmapItem, QGraphicsScene, QGraphicsSimpleTextItem, QGraphicsView, QMainWindow,
                             QMenu)

from apps.methods import amiga_info, amiga_props, info_edit, snapshot

CELL_W, CELL_H, NO_POS = 112, 96, -2147483648
_windows = []


def _pixmap(path: str) -> QPixmap: #vers 1
    """Icon of a path: its .info image, else the theme icon of folder or file type."""
    img = amiga_info.load_info(path + ".info") if os.path.isfile(path + ".info") else None
    if img is not None and not img.isNull():
        return QPixmap.fromImage(img)
    from PyQt6.QtCore import QMimeDatabase
    if os.path.isdir(path):
        ic = QIcon.fromTheme("folder")
    else:
        ic = QIcon.fromTheme(QMimeDatabase().mimeTypeForFile(path).iconName(), QIcon.fromTheme("text-x-generic"))
    return ic.pixmap(48, 48)


def _auto_pos(n: int, width: int) -> QPointF: #vers 1
    """Grid slot n for a window of this width."""
    cols = max(1, width // CELL_W)
    return QPointF(8 + (n % cols) * CELL_W, 8 + (n // cols) * CELL_H)


class IconItem(QGraphicsPixmapItem):
    def __init__(self, path: str, pm: QPixmap, color: QColor):
        super().__init__(pm)
        self.path = path
        self.setFlags(QGraphicsPixmapItem.GraphicsItemFlag.ItemIsMovable | QGraphicsPixmapItem.GraphicsItemFlag.ItemIsSelectable)
        self.setShapeMode(QGraphicsPixmapItem.ShapeMode.BoundingRectShape)
        name = os.path.basename(path)
        self.label = QGraphicsSimpleTextItem(name if len(name) < 16 else name[:14] + "..", self)
        self.label.setBrush(color)
        r = self.label.boundingRect()
        self.label.setPos((pm.width() - r.width()) / 2, pm.height() + 2)

    def paint(self, p, opt, w=None):
        super().paint(p, opt, w)
        if self.isSelected():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(60, 100, 200, 90))
            p.drawRect(QRectF(0, 0, self.pixmap().width(), self.pixmap().height() + 16))


class IconWindow(QMainWindow):
    def __init__(self, folder: str, open_cb, ctx_cb=None):
        super().__init__()
        self.folder, self._open_cb, self._ctx_cb, self._hidden = folder, open_cb, ctx_cb, False
        self.scene = QGraphicsScene(self)
        self.view = QGraphicsView(self.scene)
        self.view.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.view.customContextMenuRequested.connect(self._menu)
        self.view.viewport().installEventFilter(self)
        self.setCentralWidget(self.view)
        mb = self.menuBar().addMenu("Window")
        for text, fn in (("Parent", self._parent), ("Refresh", self.load), ("Clean up", self._clean),
                         ("Snapshot", self._snapshot), ("Forget snapshot", self._forget)):
            mb.addAction(text, fn)
        a = QAction("Show hidden files", self, checkable=True)
        a.toggled.connect(self._toggle_hidden)
        mb.addAction(a)
        self.resize(640, 420)
        self.load()

    def eventFilter(self, obj, ev):
        from PyQt6.QtCore import QEvent
        if ev.type() == QEvent.Type.MouseButtonDblClick and ev.button() == Qt.MouseButton.LeftButton:
            it = self.scene.itemAt(self.view.mapToScene(ev.position().toPoint()), self.view.transform())
            it = it.parentItem() if it is not None and not isinstance(it, IconItem) else it
            if isinstance(it, IconItem):
                self._open(it.path)
                return True
        return super().eventFilter(obj, ev)

    def _open(self, path: str):
        if os.path.isdir(path):
            self.folder = path
            self.load()
        else:
            self._open_cb(path)

    def _parent(self):
        up = os.path.dirname(self.folder.rstrip(os.sep))
        if up and up != self.folder:
            self.folder = up
            self.load()

    def _toggle_hidden(self, on: bool):
        self._hidden = on
        self.load()

    def load(self):
        """Fill the window with the folder's icons."""
        self.scene.clear()
        self.setWindowTitle(self.folder)
        try:
            names = sorted(os.listdir(self.folder), key=lambda n: (not os.path.isdir(os.path.join(self.folder, n)), n.lower()))
        except OSError:
            names = []
        snap = snapshot.load().get(self.folder, {})
        win = snap.get("win")
        if win:
            self.setGeometry(*win)
        saved = snap.get("icons", {})
        col = self.palette().windowText().color()
        slot = 0
        for n in names:
            p = os.path.join(self.folder, n)
            if (n.startswith(".") and not self._hidden) or (n.lower().endswith(".info") and n[:-5] in names):
                continue
            it = IconItem(p, _pixmap(p), col)
            pos = None
            if os.path.isfile(p + ".info"):
                d = info_edit.read(p + ".info")
                if d and 0 <= d["x"] < 8000 and 0 <= d["y"] < 8000:
                    pos = (d["x"], d["y"])
            if n in saved:
                it.setPos(*saved[n])
            elif pos:
                it.setPos(*pos)
            else:
                it.setPos(_auto_pos(slot, self.width() - 20))
            slot += 1
            self.scene.addItem(it)
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-8, -8, 8, 8))

    def _clean(self):
        items = [i for i in self.scene.items() if isinstance(i, IconItem)]
        items.sort(key=lambda i: (not os.path.isdir(i.path), os.path.basename(i.path).lower()))
        for k, it in enumerate(items):
            it.setPos(_auto_pos(k, self.view.viewport().width() - 20))
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-8, -8, 8, 8))

    def _snapshot(self):
        icons = {os.path.basename(i.path): [i.pos().x(), i.pos().y()] for i in self.scene.items() if isinstance(i, IconItem)}
        g = self.geometry()
        snapshot.save_window(self.folder, [g.x(), g.y(), g.width(), g.height()], icons)

    def _forget(self):
        snapshot.forget(self.folder)

    def _menu(self, pos):
        it = self.scene.itemAt(self.view.mapToScene(pos), self.view.transform())
        it = it.parentItem() if it is not None and not isinstance(it, IconItem) else it
        m = QMenu(self)
        if isinstance(it, IconItem):
            if not it.isSelected():
                self.scene.clearSelection()
                it.setSelected(True)
            sel = [i.path for i in self.scene.selectedItems() if isinstance(i, IconItem)]
            m.addAction("Open", lambda: self._open(sel[0]))
            m.addAction("Properties...", lambda: amiga_props.show(self, sel[0], self.load))
            if self._ctx_cb:
                self._ctx_cb(m, sel)
        else:
            m.addAction("Clean up", self._clean)
            m.addAction("Parent", self._parent)
            m.addAction("Snapshot", self._snapshot)
        m.exec(self.view.mapToGlobal(pos))


def open_for(folder: str, open_cb, ctx_cb=None) -> IconWindow: #vers 1
    """Open an icon window for a folder and keep it alive."""
    w = IconWindow(folder, open_cb, ctx_cb)
    w.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    _windows.append(w)
    w.destroyed.connect(lambda _o=None, x=w: _windows.remove(x) if x in _windows else None)
    w.show()
    return w
