#this belongs in apps/methods/tree_dnd.py - Version: 2
# X-Seti - November 17 2026 - TC Workshop - Drag and drop of files and folders between and inside panes.

"""
Tree DnD - drag items onto a folder or pane: copy, with Shift held move.
"""

##Methods list -
# install
# _paths

import os

from PyQt6.QtCore import QEvent, QMimeData, QObject, QPoint, QTimer, QUrl, Qt
from PyQt6.QtGui import QDrag
from PyQt6.QtWidgets import QApplication


def _paths(mime) -> list:
    return [u.toLocalFile() for u in mime.urls() if u.isLocalFile()]


class _Filter(QObject):
    def __init__(self, browser, tree, pane_path):
        super().__init__(tree)
        self.b, self.tree, self.pane_path = browser, tree, pane_path
        self.press = None

    def _target(self, pos: QPoint) -> str:
        it = self.tree.itemAt(pos)
        if it is not None:
            p = it.data(0, Qt.ItemDataRole.UserRole)
            if p and os.path.isdir(p):
                return p
        return self.pane_path() or ""

    def eventFilter(self, obj, ev):
        t = ev.type()
        if t == QEvent.Type.MouseButtonPress and ev.button() == Qt.MouseButton.LeftButton:
            self.press = ev.position().toPoint()
        elif t == QEvent.Type.MouseMove and self.press is not None and ev.buttons() & Qt.MouseButton.LeftButton:
            if (ev.position().toPoint() - self.press).manhattanLength() >= QApplication.startDragDistance():
                press, self.press = self.press, None
                if self.tree.itemAt(press) is not None:
                    self._drag()
                    return True
        elif t == QEvent.Type.MouseButtonRelease:
            self.press = None
        elif t in (QEvent.Type.DragEnter, QEvent.Type.DragMove):
            if ev.mimeData().hasUrls() and os.path.isdir(self._target(ev.position().toPoint())):
                ev.setDropAction(Qt.DropAction.MoveAction if ev.modifiers() & Qt.KeyboardModifier.ShiftModifier
                                 else Qt.DropAction.CopyAction)
                ev.accept()
                return True
        elif t == QEvent.Type.Drop:
            paths = _paths(ev.mimeData())
            target = self._target(ev.position().toPoint())
            if paths and os.path.isdir(target):
                move = bool(ev.modifiers() & Qt.KeyboardModifier.ShiftModifier)
                ev.setDropAction(Qt.DropAction.MoveAction if move else Qt.DropAction.CopyAction)
                ev.accept()
                QTimer.singleShot(0, lambda: self.b.transfer(paths, target, move))
                return True
        return False

    def _drag(self):
        paths = []
        for it in self.tree.selectedItems():
            p = it.data(0, Qt.ItemDataRole.UserRole)
            if p and os.path.exists(p) and p not in paths:
                paths.append(p)
        if not paths:
            return
        md = QMimeData()
        md.setUrls([QUrl.fromLocalFile(p) for p in paths])
        d = QDrag(self.tree)
        d.setMimeData(md)
        d.exec(Qt.DropAction.CopyAction | Qt.DropAction.MoveAction, Qt.DropAction.CopyAction)


def install(browser, tree, pane_path) -> None: #vers 1
    """Enable drag and drop on a panel tree; pane_path() gives the pane's folder."""
    if tree is None or getattr(tree, "_dnd", None) is not None:
        return
    tree.setAcceptDrops(True)
    tree.viewport().setAcceptDrops(True)
    tree._dnd = _Filter(browser, tree, pane_path)
    tree.viewport().installEventFilter(tree._dnd)
