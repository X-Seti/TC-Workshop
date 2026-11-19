#this belongs in apps/methods/column_fit.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Fit list columns to their content.

"""
Column Fit - sizes Type, Size and dates to content; Name takes the width that is left.
"""

##Methods list -
# fit
# schedule

from PyQt6.QtCore import QTimer

_MAX_TYPE = 150


def fit(tree, path: str) -> None: #vers 1
    """Fit columns to content unless a snapshot holds the widths for this folder."""
    from apps.methods import snapshot
    if tree is None or snapshot.has(path):
        return
    h = tree.header()
    n = h.count()
    for i in range(1, n):
        if tree.isColumnHidden(i):
            continue
        tree.resizeColumnToContents(i)
        w = h.sectionSize(i) + 8
        h.resizeSection(i, min(w, _MAX_TYPE) if i == 1 else w)
    tree.resizeColumnToContents(0)
    name = h.sectionSize(0) + 8
    others = sum(h.sectionSize(i) for i in range(1, n) if not tree.isColumnHidden(i))
    room = tree.viewport().width() - others
    h.resizeSection(0, max(name, room))


def schedule(tree, path: str) -> None: #vers 1
    """Fit after the list has filled."""
    QTimer.singleShot(0, lambda: fit(tree, path))
