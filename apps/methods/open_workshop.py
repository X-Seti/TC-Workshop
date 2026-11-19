#this belongs in apps/methods/open_workshop.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Open As Workshop.

"""
Open As Workshop - opens a file in the standalone TXD, COL or Model Workshop.
"""

##Methods list -
# extend_menu
# find_repo
# open_in

import os
import subprocess
import sys

from PyQt6.QtWidgets import QMessageBox

# kind -> (label, sibling repo folder, module, opener)
WORKSHOPS = {
    "txd": ("TXD Workshop", "Txd-Workshop", "apps.components.Txd_Editor.txd_workshop", "open_txd_workshop"),
    "col": ("COL Workshop", "Col-Workshop", "apps.components.Col_Editor.col_workshop", "open_col_workshop"),
    "model": ("Model Workshop", "Model-Workshop", "apps.components.Model_Editor.model_workshop", "open_model_workshop"),
}

_RUN = ("import sys; sys.path.insert(0, sys.argv[1]); "
        "from PyQt6.QtWidgets import QApplication; app = QApplication([]); "
        "import importlib; m = importlib.import_module(sys.argv[2]); "
        "w = getattr(m, sys.argv[3])(None, sys.argv[4]); sys.exit(app.exec() if w else 1)")


def app_root() -> str: #vers 1
    """Folder holding TC Workshop."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def find_repo(kind: str) -> str: #vers 1
    """Sibling folder of a workshop, or empty."""
    p = os.path.join(os.path.dirname(app_root()), WORKSHOPS[kind][1])
    return p if os.path.isdir(os.path.join(p, "apps")) else ""


def open_in(kind: str, path: str, parent=None): #vers 1
    """Start the workshop in its own process with the file."""
    label, _repo, mod, func = WORKSHOPS[kind]
    root = find_repo(kind)
    if not root:
        QMessageBox.warning(parent, label, f"{WORKSHOPS[kind][1]} folder not found beside TC-Workshop.")
        return
    subprocess.Popen([sys.executable, "-c", _RUN, root, mod, func, path], cwd=root, start_new_session=True)


def extend_menu(menu, paths: list, parent=None): #vers 1
    """Add Open As > TXD / COL / Model Workshop for one selected file."""
    files = [p for p in paths if os.path.isfile(p)]
    if len(files) != 1:
        return
    sub = menu.addMenu("Open As")
    for kind, (label, *_rest) in WORKSHOPS.items():
        a = sub.addAction(label)
        a.setEnabled(bool(find_repo(kind)))
        a.triggered.connect(lambda _c=False, k=kind: open_in(k, files[0], parent))
