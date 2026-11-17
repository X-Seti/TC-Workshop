#this belongs in apps/methods/list_zoom.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - List Zoom.

"""
List Zoom - Shift or Ctrl with the mouse wheel changes list text size.
"""

##Methods list -
# eventFilter
# install

from PyQt6.QtCore import QEvent, QObject, Qt


class ListZoom(QObject): #vers 1
    """Wheel with Shift or Ctrl held calls step(+1 / -1) instead of scrolling."""

    def __init__(self, step, parent=None): #vers 1
        super().__init__(parent)
        self._step = step

    def install(self, widget): #vers 1
        """Watch a view's viewport."""
        widget.viewport().installEventFilter(self)

    def eventFilter(self, obj, ev): #vers 1
        if ev.type() == QEvent.Type.Wheel and ev.modifiers() & (Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier):
            d = ev.angleDelta().y() or ev.angleDelta().x()
            if d:
                self._step(1 if d > 0 else -1)
            return True
        return False
