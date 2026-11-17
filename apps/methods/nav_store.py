#this belongs in apps/methods/nav_store.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Navigation Store.

"""
Navigation Store - Saved bookmarks, recent folders, tab sets and panel sync flag.
"""

##Methods list -
# add_bookmark
# add_recent
# load
# remove_bookmark
# save
# save_tabset

import json
from pathlib import Path

PATH = Path.home() / ".config" / "TC-Workshop" / "nav.json"
MAX_RECENT = 20


def load() -> dict: #vers 1
    """Read nav.json; defaults when missing."""
    d = {"bookmarks": [], "recent": [], "tabsets": {}, "sync": False}
    try:
        d.update(json.loads(PATH.read_text()))
    except (OSError, ValueError):
        pass
    return d


def save(d: dict): #vers 1
    """Write nav.json."""
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps(d, indent=2))


def add_recent(path: str): #vers 1
    """Put a folder first in the recent list."""
    d = load()
    if d["recent"] and d["recent"][0] == path:
        return
    d["recent"] = [path] + [p for p in d["recent"] if p != path][:MAX_RECENT - 1]
    save(d)


def add_bookmark(path: str): #vers 1
    """Bookmark a folder once."""
    d = load()
    if path not in [b["path"] for b in d["bookmarks"]]:
        d["bookmarks"].append({"path": path})
        save(d)


def remove_bookmark(path: str): #vers 1
    """Drop a bookmark."""
    d = load()
    d["bookmarks"] = [b for b in d["bookmarks"] if b["path"] != path]
    save(d)


def save_tabset(name: str, left: list, right: list): #vers 1
    """Store the tab folders of both panels under a name."""
    d = load()
    d["tabsets"][name] = {"left": list(left), "right": list(right)}
    save(d)
