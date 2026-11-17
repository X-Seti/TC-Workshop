#this belongs in apps/methods/img_peek.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - IMG Peek.

"""
IMG Peek - List and extract the entries of a GTA IMG archive (V1 dir/img or V2).
"""

##Methods list -
# extract_entries
# peek_img
# read_entries

import os
import struct

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QHBoxLayout, QMessageBox, QPushButton, QTableWidget,
                             QTableWidgetItem, QVBoxLayout)

SECTOR = 2048


def read_entries(path: str) -> list: #vers 1
    """[(name, offset, size)] in bytes; raises ValueError when not an IMG."""
    stem, ext = os.path.splitext(path)
    out = []
    if ext.lower() == ".dir":
        data = open(path, "rb").read()
        for i in range(0, len(data) - 31, 32):
            off, size = struct.unpack_from("<II", data, i)
            out.append((data[i + 8:i + 32].split(b"\0")[0].decode("latin-1"), off * SECTOR, size * SECTOR))
        return out
    with open(path, "rb") as f:
        head = f.read(8)
        if head[:4] == b"VER2":
            n = struct.unpack_from("<I", head, 4)[0]
            data = f.read(n * 32)
            for i in range(min(n, len(data) // 32)):
                off, a, b = struct.unpack_from("<IHH", data, i * 32)
                out.append((data[i * 32 + 8:i * 32 + 32].split(b"\0")[0].decode("latin-1"),
                            off * SECTOR, max(a, b) * SECTOR))
            return out
    d = stem + ".dir"
    if os.path.isfile(d):
        return read_entries(d)
    raise ValueError("Not a GTA IMG (no VER2 header, no .dir file).")


def extract_entries(img: str, entries: list, dest: str): #vers 1
    """Write entries out as files into dest."""
    stem, ext = os.path.splitext(img)
    src = stem + ".img" if ext.lower() == ".dir" else img
    with open(src, "rb") as f:
        for name, off, size in entries:
            f.seek(off)
            with open(os.path.join(dest, name), "wb") as o:
                o.write(f.read(size))


def peek_img(b): #vers 1
    """Show the selected IMG's entries; extract selected ones to the other panel."""
    from apps.methods.file_actions import _sel, _side
    side = _side(b)
    paths = [p for p in _sel(b, side) if p.lower().endswith((".img", ".dir"))]
    if not paths:
        QMessageBox.information(b, "IMG", "Select an .img file first.")
        return
    try:
        ents = read_entries(paths[0])
    except (OSError, ValueError) as e:
        QMessageBox.warning(b, "IMG", str(e))
        return
    dest = b._side_path("right" if side == "left" else "left")
    d = QDialog(b)
    d.setWindowTitle(f"{os.path.basename(paths[0])} - {len(ents)} entries")
    d.resize(560, 480)
    t = QTableWidget(len(ents), 3)
    t.setHorizontalHeaderLabels(["Name", "Size", "Offset"])
    t.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    for r, (n, o, s) in enumerate(ents):
        for c, v in enumerate((n, f"{s:,}", f"{o:,}")):
            it = QTableWidgetItem(v)
            it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
            t.setItem(r, c, it)
    t.resizeColumnsToContents()
    lay = QVBoxLayout(d)
    lay.addWidget(t)
    row = QHBoxLayout()
    ex, close = QPushButton("Extract selected to other panel"), QPushButton("Close")

    def go():
        rows = sorted({i.row() for i in t.selectedIndexes()}) or list(range(len(ents)))
        extract_entries(paths[0], [ents[r] for r in rows], dest)
        b._refresh_all_panels()
        QMessageBox.information(d, "IMG", f"Extracted {len(rows)} files to {dest}")
    ex.clicked.connect(go)
    close.clicked.connect(d.accept)
    row.addStretch()
    row.addWidget(ex)
    row.addWidget(close)
    lay.addLayout(row)
    d.exec()
