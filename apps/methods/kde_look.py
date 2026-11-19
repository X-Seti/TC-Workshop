#this belongs in apps/methods/kde_look.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - KDE Look.

"""
KDE Look - lists use the KDE icon theme, font and colours from kdeglobals.
"""

##Methods list -
# _colour
# apply_icons
# config
# css
# restore_icons
# save
# set_theme
# settings

import json
import os
from configparser import ConfigParser
from pathlib import Path

from PyQt6.QtCore import QMimeDatabase
from PyQt6.QtGui import QIcon

CONFIG = Path.home() / ".config" / "TC-Workshop" / "kde_look.json"
KDEGLOBALS = Path.home() / ".config" / "kdeglobals"
_KDE = 53          # item already has a KDE icon
_OLD = 54          # icon it had before
_db = QMimeDatabase()
_cache = {}
_orig = {"theme": None}


def config() -> dict: #vers 1
    """{icons, font, colours} switches, all off by default."""
    try:
        d = json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    return {k: bool(d.get(k, False)) for k in ("icons", "font", "colours")}


def save(cfg: dict): #vers 1
    """Store the switches."""
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(cfg, indent=1), encoding="utf-8")


def settings() -> ConfigParser: #vers 1
    """Parsed ~/.config/kdeglobals; empty when KDE has none."""
    cp = ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    try:
        cp.read(KDEGLOBALS, encoding="utf-8")
    except Exception:
        pass
    return cp


def _colour(cp, sec: str, key: str) -> str: #vers 1
    """'r,g,b' of kdeglobals as #rrggbb, or ''."""
    try:
        r, g, b = [int(x) for x in cp[sec][key].split(",")[:3]]
        return f"#{r:02x}{g:02x}{b:02x}"
    except (KeyError, ValueError):
        return ""


def css(cfg: dict = None) -> str: #vers 1
    """Style sheet for lists: KDE font and colours."""
    cfg = cfg or config()
    cp = settings()
    out = []
    if cfg["font"]:
        f = cp.get("General", "font", fallback="").split(",")
        if f and f[0]:
            sz = f";font-size:{f[1]}pt" if len(f) > 1 and f[1].strip().isdigit() else ""
            out.append(f'QTreeView, QTreeWidget, QListWidget, QHeaderView {{ font-family:"{f[0]}"{sz}; }}')
    if cfg["colours"]:
        v = lambda k: _colour(cp, "Colors:View", k)
        s = lambda k: _colour(cp, "Colors:Selection", k)
        bg, fg, alt = v("BackgroundNormal"), v("ForegroundNormal"), v("BackgroundAlternate")
        if bg and fg:
            out.append(f"QTreeView, QTreeWidget, QListWidget {{ background:{bg}; color:{fg}; "
                       f"alternate-background-color:{alt or bg}; }}")
        sb, sf = s("BackgroundNormal"), s("ForegroundNormal")
        if sb and sf:
            out.append(f"QTreeView::item:selected, QListWidget::item:selected {{ background:{sb}; color:{sf}; }}")
        hb = _colour(cp, "Colors:Header", "BackgroundNormal") or _colour(cp, "Colors:Window", "BackgroundNormal")
        hf = _colour(cp, "Colors:Header", "ForegroundNormal") or _colour(cp, "Colors:Window", "ForegroundNormal")
        if hb and hf:
            out.append(f"QHeaderView::section {{ background:{hb}; color:{hf}; }}")
    return "\n" + "\n".join(out) if out else ""


def set_theme(on: bool): #vers 1
    """Switch the Qt icon theme to the KDE one, or back."""
    if on:
        name = settings().get("Icons", "Theme", fallback="")
        if name:
            if _orig["theme"] is None:
                _orig["theme"] = QIcon.themeName()
            QIcon.setThemeName(name)
    elif _orig["theme"] is not None:
        QIcon.setThemeName(_orig["theme"])
        _orig["theme"] = None
    _cache.clear()


def _icon(path: str):  #vers 1
    """Theme icon of the file's mime type; folders use inode-directory."""
    if os.path.isdir(path):
        key = "inode-directory"
    else:
        m = _db.mimeTypeForFile(path, QMimeDatabase.MatchMode.MatchExtension)
        key = m.iconName() or "text-plain"
        gen = m.genericIconName()
    if key not in _cache:
        ic = QIcon.fromTheme(key)
        if ic.isNull() and key != "inode-directory" and gen:
            ic = QIcon.fromTheme(gen)
        _cache[key] = ic if not ic.isNull() else None
    return _cache[key]


def apply_icons(tree): #vers 1
    """Give list items the KDE mime icon; .info icons and thumbnails stay."""
    from apps.methods.thumbs import _AMIGA, _DONE
    stack = [tree.invisibleRootItem()]
    while stack:
        item = stack.pop()
        for i in range(item.childCount()):
            stack.append(item.child(i))
        if item.data(0, _KDE) or item.data(0, _AMIGA) or item.data(0, _DONE):
            continue
        p = item.data(0, 0x100)
        if not p or p == "..":
            continue
        ic = _icon(p)
        item.setData(0, _KDE, 1)
        if ic is not None:
            item.setData(0, _OLD, item.icon(0))
            item.setIcon(0, ic)


def restore_icons(tree): #vers 1
    """Original icons back."""
    stack = [tree.invisibleRootItem()]
    while stack:
        item = stack.pop()
        for i in range(item.childCount()):
            stack.append(item.child(i))
        if item.data(0, _KDE):
            old = item.data(0, _OLD)
            if old is not None:
                item.setIcon(0, old)
            item.setData(0, _KDE, None)
            item.setData(0, _OLD, None)
