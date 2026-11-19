#this belongs in apps/methods/snapshot.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Folder Snapshots.

"""
Snapshot - remembers column widths of a folder, and window layout of icon windows.
"""

##Methods list -
# apply
# forget
# has
# load
# save_tree
# save_window

import json
from pathlib import Path

from PyQt6.QtCore import QTimer

CONFIG = Path.home() / ".config" / "TC-Workshop" / "snapshots.json"


def load() -> dict: #vers 1
    """{folder: data} of snapshots."""
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(d: dict): #vers 1
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(d, indent=1), encoding="utf-8")


def has(path: str) -> bool: #vers 1
    return path in load()


def save_tree(tree, path: str): #vers 1
    """Store column widths of a list for a folder."""
    h = tree.header()
    d = load()
    e = d.setdefault(path, {})
    e["widths"] = [h.sectionSize(i) for i in range(h.count())]
    _save(d)


def save_window(path: str, geometry: list, icons: dict): #vers 1
    """Store an icon window's size, position and icon positions for a folder."""
    d = load()
    e = d.setdefault(path, {})
    e["win"] = geometry
    e["icons"] = icons
    _save(d)


def forget(path: str): #vers 1
    d = load()
    d.pop(path, None)
    _save(d)


def apply(tree, path: str): #vers 1
    """Restore column widths when a snapshot exists (after the list has filled)."""
    e = load().get(path)
    if not e or not e.get("widths"):
        return

    def go():
        h = tree.header()
        for i, w in enumerate(e.get("widths") or []):
            if i < h.count() and w > 0:
                h.resizeSection(i, w)
    QTimer.singleShot(0, go)
