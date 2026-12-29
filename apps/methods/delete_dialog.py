#this belongs in apps/methods/delete_dialog.py - Version: 2
# X-Seti - November 17 2026 - TC Workshop - Delete requester: names, sizes, icons, trash or delete.

"""
Delete Dialog - lists what will be removed; returns trash, delete or cancel.
"""

##Methods list -
# ask
# _human
# _size

import os

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton,
                             QTableWidget, QTableWidgetItem, QVBoxLayout)


def _human(n: float) -> str: #vers 1
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{int(n)} B" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return ""


def _size(path: str, limit: int = 20000) -> str: #vers 1
    """Size of a file, or of a folder's contents (stops counting after limit files)."""
    try:
        if not os.path.isdir(path) or os.path.islink(path):
            return _human(os.lstat(path).st_size)
        total = count = 0
        for root, _d, files in os.walk(path):
            for f in files:
                count += 1
                if count > limit:
                    return _human(total) + "+"
                try:
                    total += os.lstat(os.path.join(root, f)).st_size
                except OSError:
                    pass
        return f"{_human(total)}  ({count} files)"
    except OSError:
        return ""


def ask(parent, entries: list, extra: int = 0, trash: bool = True, note: str = "") -> str: #vers 2
    """entries: [(path, QIcon)]. Returns 'trash', 'delete' or ''. extra = hidden companion files.
    trash False: no wastebin there, so only Delete and Cancel."""
    dlg = QDialog(parent)
    dlg.setWindowTitle("Delete")
    dlg.setMinimumWidth(520)
    lay = QVBoxLayout(dlg)
    lay.addWidget(QLabel(f"{len(entries)} item(s) selected" + (f" (+ {extra} .info)" if extra else "")))
    tbl = QTableWidget(len(entries), 3)
    tbl.horizontalHeader().setVisible(False)
    tbl.verticalHeader().setVisible(False)
    tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    tbl.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
    tbl.setShowGrid(False)
    hh = tbl.horizontalHeader()
    hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
    hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
    for r, (path, icon) in enumerate(entries):
        name = os.path.basename(path.rstrip(os.sep)) + (os.sep if os.path.isdir(path) else "")
        tbl.setItem(r, 0, QTableWidgetItem(name))
        sz = QTableWidgetItem("folder" if not trash and os.path.isdir(path) else _size(path))      # counting a phone's folder is slow
        sz.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        tbl.setItem(r, 1, sz)
        ic = QTableWidgetItem()
        if icon is not None:
            ic.setIcon(icon)
        tbl.setItem(r, 2, ic)
    tbl.setMinimumHeight(min(260, 30 * max(2, len(entries)) + 4))
    lay.addWidget(tbl)
    if note:
        lab = QLabel(note)
        lab.setWordWrap(True)
        lay.addWidget(lab)
    row = QHBoxLayout()
    row.addStretch()
    out = {"v": ""}
    for text, key in (("Move to trash", "trash"), ("Delete", "delete"), ("Cancel", "")):
        if key == "trash" and not trash:
            continue
        b = QPushButton(text)
        b.setObjectName(key or "cancel")
        b.clicked.connect(lambda _c=False, k=key: (out.update(v=k), dlg.accept()))
        row.addWidget(b)
        b.setDefault(key == ("trash" if trash else ""))
    lay.addLayout(row)
    dlg.exec()
    return out["v"]
