#this belongs in apps/methods/amiga_info.py - Version: 2
# X-Seti - November 17 2026 - TC Workshop - Amiga Info Icons.

"""
Amiga Info Icons - Read classic Workbench .info icons and show them in the file lists.
"""

##Methods list -
# apply_icons
# load_info
# restore_icons

import os
import struct

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon, QImage, QPixmap

_PEN = {0: 0xaaaaaa, 1: 0x000000, 2: 0xffffff, 3: 0x6688bb,
        4: 0x959595, 5: 0xe9bdb0, 6: 0xb3a28d, 7: 0xffa997}
_ROLE_DONE = Qt.ItemDataRole.UserRole + 41
_ROLE_OLD = Qt.ItemDataRole.UserRole + 42
_cache = {}


def load_info(path: str):  #vers 1
    """QImage of the normal state icon, or None when it cannot be read."""
    try:
        st = os.stat(path)
        key = (path, st.st_mtime_ns)
        if key in _cache:
            return _cache[key]
        d = open(path, "rb").read(1 << 20)
        img = None
        if d[:4] == b"\x89PNG":
            img = QImage.fromData(d)
            img = img if not img.isNull() else None
        elif len(d) > 100 and struct.unpack_from(">H", d, 0)[0] == 0xE310:
            off = 78 + (56 if struct.unpack_from(">I", d, 66)[0] else 0)
            if struct.unpack_from(">I", d, 22)[0] and len(d) >= off + 20:
                w, h, depth = struct.unpack_from(">hhh", d, off + 4)
                off += 20
                row = ((w + 15) // 16) * 2
                if 0 < w <= 256 and 0 < h <= 256 and 1 <= depth <= 8 and len(d) >= off + row * h * depth:
                    img = QImage(w, h, QImage.Format.Format_ARGB32)
                    img.fill(0)
                    for y in range(h):
                        for x in range(w):
                            pen = 0
                            for p in range(depth):
                                byte = d[off + (p * h + y) * row + (x >> 3)]
                                pen |= ((byte >> (7 - (x & 7))) & 1) << p
                            if pen:
                                img.setPixel(x, y, 0xff000000 | _PEN.get(pen, 0x808080))
        _cache[key] = img
        return img
    except (OSError, struct.error):
        return None


def apply_icons(tree):  #vers 2
    """Give items that have a .info file its icon."""
    names = {}
    it = tree.invisibleRootItem()
    stack = [it.child(i) for i in range(it.childCount())]
    while stack:
        item = stack.pop()
        for i in range(item.childCount()):
            stack.append(item.child(i))
        if item.data(0, _ROLE_DONE):
            continue
        p = item.data(0, Qt.ItemDataRole.UserRole)
        if not p:
            continue
        if p.lower().endswith(".info"):                  # the .info file shows its own icon
            tgt = p
        else:
            tgt = None
        folder = os.path.dirname(p)
        if folder not in names:
            try:
                names[folder] = set(os.listdir(folder))
            except OSError:
                names[folder] = set()
        if tgt is not None or os.path.basename(p) + ".info" in names[folder]:
            img = load_info(tgt or p + ".info")
            if img is not None:
                item.setData(0, _ROLE_OLD, item.icon(0))
                item.setIcon(0, QIcon(QPixmap.fromImage(img.scaled(
                    max(16, img.width()), max(16, img.height()), Qt.AspectRatioMode.KeepAspectRatio))))
                item.setData(0, _ROLE_DONE, 1)
                if tree.property("_info_isz") is None:
                    tree.setProperty("_info_isz", tree.iconSize())
                if tree.iconSize().width() < 48:
                    tree.setIconSize(QSize(48, 22))


def restore_icons(tree):  #vers 2
    """Put the original icons back."""
    stack = [tree.invisibleRootItem()]
    while stack:
        item = stack.pop()
        for i in range(item.childCount()):
            stack.append(item.child(i))
        if item.data(0, _ROLE_DONE):
            old = item.data(0, _ROLE_OLD)
            if old is not None:
                item.setIcon(0, old)
            item.setData(0, _ROLE_DONE, None)
    old_sz = tree.property("_info_isz")
    if old_sz is not None:
        tree.setIconSize(old_sz)
        tree.setProperty("_info_isz", None)
