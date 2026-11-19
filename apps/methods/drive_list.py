#this belongs in apps/methods/drive_list.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Drive List.

"""
Drive List - Mounted drives and bookmarks as (label, path, tip, kind) entries.
"""

##Methods list -
# entries
# mark_menu

import os

from PyQt6.QtCore import QStorageInfo

from apps.methods import nav_store

SKIP_FS = {"tmpfs", "devtmpfs", "squashfs", "overlay", "efivarfs", "proc", "sysfs", "cgroup2", "ramfs"}
SKIP_ROOTS = ("/proc", "/sys", "/dev", "/boot", "/var", "/snap")


def entries(max_drives: int = 12, max_marks: int = 8) -> list: #vers 1
    """[(label, path, tip, kind)] kind is drive or mark; falls back to / and Home."""
    out = []
    for v in QStorageInfo.mountedVolumes():
        root = v.rootPath()
        fs = bytes(v.fileSystemType()).decode(errors="ignore")
        if not (v.isValid() and v.isReady()) or fs in SKIP_FS or root.startswith(SKIP_ROOTS):
            continue
        name = "/" if root == "/" else (v.displayName() or os.path.basename(root.rstrip("/")) or "/")
        out.append((name[:9], root, f"{root}  ({fs})", "drive"))
        if len(out) >= max_drives:
            break
    if not out:
        out = [("/", "/", "/", "drive"), ("Home", os.path.expanduser("~"), os.path.expanduser("~"), "drive")]
    for b in nav_store.load()["bookmarks"][:max_marks]:
        p = b["path"]
        out.append(((os.path.basename(p.rstrip("/")) or "/")[:9], p, "Bookmark: " + p, "mark"))
    return out


def mark_menu(w, root: str, done) -> None: #vers 1
    """Right-click on a bookmark button: remove it."""
    from PyQt6.QtWidgets import QMenu
    m = QMenu(w)
    m.addAction("Remove bookmark button", lambda: (nav_store.remove_bookmark(root), done()))
    m.exec(w.mapToGlobal(w.rect().bottomLeft()))
