#this belongs in apps/methods/open_with.py - Version: 3
# X-Seti - November 17 2026 - TC Workshop - Open With Choices.

"""
Open With Choices - remembers the application picked for each file type; Save As copy.
"""

##Methods list -
# extend_menu
# key_for
# load
# remember_on
# run_default
# save_as
# set_default
# set_remember

import json
import os
import shlex
import shutil
from pathlib import Path

from PyQt6.QtCore import QMimeDatabase
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QFileDialog, QMessageBox

from apps.methods import filetypes, kde_actions

CONFIG = Path.home() / ".config" / "TC-Workshop" / "open_with.json"
_db = QMimeDatabase()


def load() -> dict: #vers 1
    """{key: command} of remembered choices."""
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(d: dict): #vers 1
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(d, indent=1), encoding="utf-8")


def remember_on() -> bool: #vers 1
    """Open With remembers the pick; on by default."""
    return load().get("*remember", True) is not False


def set_remember(on: bool): #vers 1
    """Store the Remember choice switch."""
    d = load()
    d["*remember"] = bool(on)
    _save(d)


def key_for(path: str) -> str: #vers 1
    """File extension, or mime type when there is none."""
    ext = os.path.splitext(path)[1].lower()
    return ext or _db.mimeTypeForFile(path).name()


def set_default(path: str, cmd: str = ""): #vers 1
    """Remember cmd for the type of path; empty forgets it."""
    d = load()
    if cmd:
        d[key_for(path)] = cmd
    else:
        d.pop(key_for(path), None)
    _save(d)


def run_default(path: str) -> bool: #vers 2
    """File type double-click command, else the remembered application; False when none."""
    if filetypes.run_double_click(path):
        return True
    cmd = load().get(key_for(path))
    if not cmd or not os.path.isfile(path):
        return False
    kde_actions._exec_run(cmd, [path])
    return True


def save_as(path: str, refresh=None, parent=None): #vers 1
    """Copy a file to a name and folder picked in a dialog."""
    dst, _ = QFileDialog.getSaveFileName(parent, "Save As", path)
    if not dst or os.path.abspath(dst) == os.path.abspath(path):
        return
    try:
        shutil.copy2(path, dst)
    except OSError as e:
        QMessageBox.warning(parent, "Save As", str(e))
    if refresh:
        refresh()


def extend_menu(menu, paths: list, refresh=None, parent=None): #vers 1
    """Always Open With submenu (remembers per type) and Save As for one file."""
    files = [p for p in paths if os.path.isfile(p)]
    if len(files) != 1:
        return
    p, k = files[0], key_for(files[0])
    cur = load().get(k, "")
    sub = menu.addMenu(f"Always Open {k} With")
    for name, icon, cmd in kde_actions._apps_for(_db.mimeTypeForFile(p).name()):
        a = sub.addAction(QIcon.fromTheme(icon), name)
        a.setCheckable(True)
        a.setChecked(cmd == cur)
        a.triggered.connect(lambda _c=False, c=cmd: set_default(p, c))
    sub.addSeparator()

    def other():
        exe, _ = QFileDialog.getOpenFileName(parent, "Choose application", "/usr/bin")
        if exe:
            set_default(p, shlex.quote(exe) + " %F")
    sub.addAction("Other Application...").triggered.connect(other)
    if cur:
        sub.addAction(f"Forget choice for {k}").triggered.connect(lambda: set_default(p, ""))
    menu.addAction("Save As...").triggered.connect(lambda: save_as(p, refresh, parent))
