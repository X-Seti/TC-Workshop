#this belongs in apps/methods/thumbs.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Image Thumbnails.

"""
Image Thumbnails - shows gif, png, jpg and other images as thumbnail icons in a tree.
"""

##Methods list -
# apply_thumbs
# is_pending
# restore_thumbs
# _thumb

import os

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon, QImageReader, QPixmap

_DONE = Qt.ItemDataRole.UserRole + 51
_OLD = Qt.ItemDataRole.UserRole + 52
_AMIGA = Qt.ItemDataRole.UserRole + 41      # item already has a .info icon
_EXTS = {bytes(f).decode().lower() for f in QImageReader.supportedImageFormats()} - {"svg", "svgz", "pdf"}
_CACHE = {}
PER_PASS = 40


def _thumb(path: str, px: int): #vers 1
    """Cached scaled icon of an image file, or None."""
    try:
        key = (path, os.stat(path).st_mtime_ns, px)
    except OSError:
        return None
    if key not in _CACHE:
        rd = QImageReader(path)
        rd.setAutoTransform(True)
        sz = rd.size()
        if sz.isValid() and sz.width() and sz.height():
            sz.scale(px, px, Qt.AspectRatioMode.KeepAspectRatio)
            rd.setScaledSize(sz)
        img = rd.read()
        _CACHE[key] = None if img.isNull() else QIcon(QPixmap.fromImage(img))
        if len(_CACHE) > 3000:
            _CACHE.pop(next(iter(_CACHE)))
    return _CACHE[key]


def apply_thumbs(tree, px: int = 48) -> bool: #vers 1
    """Thumbnail icons for image files; returns True when more remain for the next pass."""
    if tree.property("_thumb_isz") is None:
        tree.setProperty("_thumb_isz", tree.iconSize())
    if tree.iconSize() != QSize(px, px):
        tree.setIconSize(QSize(px, px))
    done = 0
    stack = [tree.invisibleRootItem()]
    while stack:
        item = stack.pop()
        for i in range(item.childCount()):
            stack.append(item.child(i))
        if item.data(0, _DONE) or item.data(0, _AMIGA):
            continue
        p = item.data(0, Qt.ItemDataRole.UserRole)
        if not p or os.path.splitext(p)[1][1:].lower() not in _EXTS or not os.path.isfile(p):
            continue
        if done >= PER_PASS:
            return True
        ic = _thumb(p, px)
        item.setData(0, _DONE, 1)
        if ic is not None:
            item.setData(0, _OLD, item.icon(0))
            item.setIcon(0, ic)
            done += 1
    return False


def restore_thumbs(tree): #vers 1
    """Original icons and icon size back."""
    stack = [tree.invisibleRootItem()]
    while stack:
        item = stack.pop()
        for i in range(item.childCount()):
            stack.append(item.child(i))
        if item.data(0, _DONE):
            old = item.data(0, _OLD)
            if old is not None:
                item.setIcon(0, old)
            item.setData(0, _DONE, None)
            item.setData(0, _OLD, None)
    sz = tree.property("_thumb_isz")
    if sz is not None:
        tree.setIconSize(sz)
        tree.setProperty("_thumb_isz", None)
