#this belongs in apps/methods/amiga_info.py - Version: 8
# X-Seti - November 17 2026 - TC Workshop - Amiga Info Icons.

"""
Amiga Info Icons - Read classic Workbench .info icons and show them in the file lists.
"""

##Methods list -
# apply_icons
# glow_images
# newicon
# load_info
# restore_icons
# install_mates
# uninstall_mates
# _with_mates
# _packbits
# _rgb
# _unrle

import os
import re
import struct

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon, QImage, QPixmap

from apps.methods import wb_palette

_ROLE_DONE = Qt.ItemDataRole.UserRole + 41
_ROLE_OLD = Qt.ItemDataRole.UserRole + 42
_ROLE_HID = Qt.ItemDataRole.UserRole + 43
_ROLE_MATE = Qt.ItemDataRole.UserRole + 44
_cache = {}


def _packbits(src: bytes) -> bytes: #vers 1
    """Byte RLE (PackBits)."""
    out, i = bytearray(), 0
    while i < len(src):
        c = src[i]
        i += 1
        if c <= 127:
            out += src[i:i + c + 1]
            i += c + 1
        elif c != 128:
            out += bytes([src[i]]) * (257 - c)
            i += 1
    return bytes(out)


def _unrle(data: bytes, dep: int, count: int) -> list: #vers 1
    """Glow image RLE: 8 bit controls, depth bit values."""
    bits = "".join(f"{x:08b}" for x in data)
    p, out = 0, []
    while len(out) < count and p + 8 <= len(bits):
        c = int(bits[p:p + 8], 2)
        p += 8
        if c <= 127:
            for _ in range(c + 1):
                out.append(int(bits[p:p + dep], 2))
                p += dep
        elif c != 128:
            v = int(bits[p:p + dep], 2)
            p += dep
            out += [v] * (257 - c)
    return out[:count]


def glow_images(d: bytes) -> list: #vers 1
    """[QImage] of the Glow (FORM ICON) images: normal, then selected; [] when none."""
    i = d.find(b"FORM", 78)
    while i >= 0 and d[i + 8:i + 12] != b"ICON":
        i = d.find(b"FORM", i + 4)
    if i < 0:
        return []
    pos, end = i + 12, min(len(d), i + 8 + struct.unpack_from(">I", d, i + 4)[0])
    face, imgs = None, []
    while pos + 8 <= end:
        cid, ln = d[pos:pos + 4], struct.unpack_from(">I", d, pos + 4)[0]
        body = d[pos + 8:pos + 8 + ln]
        if cid == b"FACE":
            face = body
        elif cid == b"IMAG":
            imgs.append(body)
        pos += 8 + ln + (ln & 1)
    if face is None:
        return []
    w, h = face[0] + 1, face[1] + 1
    out, last_pal = [], None
    for b in imgs:
        tr, _nc, fl, ifmt, pfmt, dep = b[:6]
        isz, psz = struct.unpack_from(">HH", b, 6)
        isz, psz = isz + 1, psz + 1
        data = b[10:10 + isz]
        if fl & 2:
            pal = b[10 + isz:10 + isz + psz]
            last_pal = _packbits(pal) if pfmt == 1 else pal
        if last_pal is None:
            return out
        if ifmt == 1:
            px = _unrle(data, dep, w * h)
        else:
            bits = "".join(f"{x:08b}" for x in data)
            px = [int(bits[k * dep:(k + 1) * dep], 2) for k in range(w * h)]
        img = QImage(w, h, QImage.Format.Format_ARGB32)
        img.fill(0)
        n = len(last_pal) // 3
        for k, v in enumerate(px):
            if (fl & 1 and v == tr) or v >= n:
                continue
            img.setPixel(k % w, k // w, 0xff000000 | last_pal[v * 3] << 16 | last_pal[v * 3 + 1] << 8 | last_pal[v * 3 + 2])
        out.append(img)
    return out


def _rgb(c) -> int: #vers 1
    """(r, g, b) to 0xRRGGBB."""
    return c[0] << 16 | c[1] << 8 | c[2]


def newicon(data: bytes):  #vers 1
    """QImage from the IM1= tool types of a NewIcon, or None."""
    lines = re.findall(rb"IM1=([^\x00]*)\x00", data)
    if not lines or len(lines[0]) < 5:
        return None
    hd = lines[0]
    transp = hd[0] == ord("B")
    w, h = hd[1] - 0x21, hd[2] - 0x21
    ncol = ((hd[3] - 0x21) << 6) + (hd[4] - 0x21)
    if w <= 0 or h <= 0 or ncol <= 0:
        return None
    queue = [hd[5:]] + lines[1:]

    def decode(bits, entries):
        out, buf, nb, loop = [], 0, 0, 0
        src, pos = queue.pop(0), 0
        while len(out) < entries:
            if loop:
                byte, loop = 0, loop - 1
            else:
                if pos >= len(src):
                    if not queue:
                        raise ValueError("truncated")
                    src, pos, nb = queue.pop(0), 0, 0
                byte = src[pos]
                pos += 1
                if byte < 0xA0:
                    byte -= 0x20
                elif byte < 0xD1:
                    byte -= 0x51
                else:
                    loop, byte = byte - 0xD1, 0
            buf = (buf << 7 | byte) & 0xFFFFFF
            nb += 7
            while nb >= bits and len(out) < entries:
                out.append(buf >> (nb - bits) & ((1 << bits) - 1))
                nb -= bits
        return out
    try:
        pal = decode(8, ncol * 3)
        idx = decode(max(1, (ncol - 1).bit_length()), w * h)
    except (ValueError, IndexError):
        return None
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(0)
    for k, v in enumerate(idx):
        if v == 0 and transp:
            continue
        v = min(v, ncol - 1)
        img.setPixel(k % w, k // w, 0xff000000 | pal[v * 3] << 16 | pal[v * 3 + 1] << 8 | pal[v * 3 + 2])
    return img


def load_info(path: str):  #vers 4
    """QImage of the normal state icon, or None when it cannot be read."""
    try:
        st = os.stat(path)
        key = (path, st.st_mtime_ns, wb_palette.current_name())
        if key in _cache:
            return _cache[key]
        d = open(path, "rb").read(1 << 20)
        img = None
        glow = glow_images(d) if d[:2] == b"\xe3\x10" else []
        if glow:
            img = glow[0]
        elif b"IM1=" in d and newicon(d):
            img = newicon(d)
        elif d[:4] == b"\x89PNG":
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
                    pal = wb_palette.current()
                    for y in range(h):
                        for x in range(w):
                            pen = 0
                            for p in range(depth):
                                byte = d[off + (p * h + y) * row + (x >> 3)]
                                pen |= ((byte >> (7 - (x & 7))) & 1) << p
                            if pen:
                                img.setPixel(x, y, 0xff000000 | _rgb(pal[pen % len(pal)]))
        _cache[key] = img
        return img
    except (OSError, struct.error):
        return None


def apply_icons(tree):  #vers 5
    """Give items their .info icon, or the default icon of their type."""
    names = {}
    it = tree.invisibleRootItem()
    stack = [it.child(i) for i in range(it.childCount())]
    allitems, hidden = [], []
    while stack:
        item = stack.pop()
        for i in range(item.childCount()):
            stack.append(item.child(i))
        allitems.append(item)
        if item.data(0, _ROLE_DONE):
            continue
        p = item.data(0, Qt.ItemDataRole.UserRole)
        if not p:
            continue
        folder = os.path.dirname(p)
        if folder not in names:
            try:
                names[folder] = set(os.listdir(folder))
            except OSError:
                names[folder] = set()
        if p.lower().endswith(".info"):                  # the .info file shows its own icon
            tgt = p
            if os.path.basename(p)[:-5] in names[folder]:    # partner shows the icon, hide the .info row
                item.setHidden(True)
                item.setData(0, _ROLE_DONE, 1)
                item.setData(0, _ROLE_HID, 1)
                hidden.append(item)
                continue
        else:
            tgt = None
        src = tgt or (p + ".info" if os.path.basename(p) + ".info" in names[folder] else "")
        if not src and not item.text(0) == "..":
            from apps.methods import def_icons
            src = def_icons.find(p)
        if src:
            img = load_info(src)
            if img is not None:
                item.setData(0, _ROLE_OLD, item.icon(0))
                item.setIcon(0, QIcon(QPixmap.fromImage(img.scaled(
                    max(16, img.width()), max(16, img.height()), Qt.AspectRatioMode.KeepAspectRatio))))
                item.setData(0, _ROLE_DONE, 1)
                if tree.property("_info_isz") is None:
                    tree.setProperty("_info_isz", tree.iconSize())
                if tree.iconSize().width() < 48:
                    tree.setIconSize(QSize(48, 22))


    if hidden:
        bypath = {x.data(0, Qt.ItemDataRole.UserRole): x for x in allitems}
        for h in hidden:
            mate = bypath.get(h.data(0, Qt.ItemDataRole.UserRole)[:-5])
            if mate is not None:
                h.setData(0, _ROLE_MATE, mate)
                mate.setData(0, _ROLE_MATE, h)


def _with_mates(tree) -> list:  #vers 1
    """Selected items plus the hidden .info item of each selected file."""
    items = tree._orig_selected()
    out = list(items)
    for item in items:
        try:
            mate = item.data(0, _ROLE_MATE)
            if mate is not None and not item.data(0, _ROLE_HID) and mate not in out:
                out.append(mate)
        except RuntimeError:
            continue
    return out


def install_mates(tree):  #vers 1
    """selectedItems() of this tree also returns the hidden .info items of selected files."""
    if not hasattr(tree, "_orig_selected"):
        tree._orig_selected = tree.selectedItems
        tree.selectedItems = lambda: _with_mates(tree)


def uninstall_mates(tree):  #vers 1
    """Plain selectedItems() again."""
    if hasattr(tree, "_orig_selected"):
        del tree.selectedItems
        del tree._orig_selected


def restore_icons(tree):  #vers 3
    """Put the original icons back."""
    stack = [tree.invisibleRootItem()]
    while stack:
        item = stack.pop()
        for i in range(item.childCount()):
            stack.append(item.child(i))
        if item.data(0, _ROLE_HID):
            item.setHidden(False)
            item.setData(0, _ROLE_HID, None)
        item.setData(0, _ROLE_MATE, None)
        if item.data(0, _ROLE_DONE):
            old = item.data(0, _ROLE_OLD)
            if old is not None:
                item.setIcon(0, old)
            item.setData(0, _ROLE_DONE, None)
    old_sz = tree.property("_info_isz")
    if old_sz is not None:
        tree.setIconSize(old_sz)
        tree.setProperty("_info_isz", None)
