#this belongs in apps/methods/transfer_ask.py - Version: 1
# X-Seti - December 29 2026 - TC Workshop - Asks what to do when a copied or moved file already exists.

"""
Transfer Ask - Replace, Update, Skip, Keep both or Cancel, for one item or all of them.
"""

##Methods list -
# ask
# command
# _about

import json
import os
import sys
import tempfile
from datetime import datetime

from PyQt6.QtWidgets import QCheckBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout


def _about(path: str) -> tuple: #vers 1
    """(size, date) as text."""
    from apps.methods.delete_dialog import _human
    try:
        st = os.stat(path)
    except OSError:
        return "", ""
    return "folder" if os.path.isdir(path) else _human(st.st_size), f"{datetime.fromtimestamp(st.st_mtime):%d %b %Y  %H:%M}"


def ask(parent, src: str, dst: str, more: int, both: bool = True) -> tuple: #vers 1
    """(answer, same for the rest): answer is replace, update, skip, both or '' for cancel."""
    dlg = QDialog(parent)
    dlg.setWindowTitle("Already there")
    from apps.methods.button_bank import load_config
    pt = max(11, min(20, int(load_config().get("list_pt", 0) or 0)))
    dlg.setStyleSheet(f"QLabel, QCheckBox, QPushButton {{ font-size:{pt}pt; }}")
    dlg.setMinimumWidth(44 * pt)
    lay = QVBoxLayout(dlg)
    folder = os.path.isdir(src) and os.path.isdir(dst)
    head = QLabel(f"{os.path.basename(dst)}\nis already in {os.path.dirname(dst)}")
    head.setWordWrap(True)
    lay.addWidget(head)
    grid = QGridLayout()
    for r, (word, path) in enumerate((("Already there", dst), ("New one", src))):
        for c, t in enumerate((word,) + _about(path)):
            grid.addWidget(QLabel(t), r, c)
    lay.addLayout(grid)
    note = QLabel(("The two folders are joined. Files that are only in the one there are kept.\n\n" if folder else "")
                  + "Replace: use the new " + ("files" if folder else "one")
                  + "\nUpdate: only what is missing, a different size, or newer"
                  + "\nSkip: leave what is there" + (", and add what is missing" if folder else "")
                  + ("\nKeep both: the new one gets another name" if both else ""))
    note.setWordWrap(True)
    lay.addWidget(note)
    rest = QCheckBox(f"Do the same for the other {more}")
    rest.setChecked(True)
    rest.setVisible(more > 0)
    lay.addWidget(rest)
    row = QHBoxLayout()
    out = {"v": ""}
    for text, key in (("Replace", "replace"), ("Update", "update"), ("Skip", "skip"), ("Keep both", "both"), ("Cancel", "")):
        if key == "both" and not both:
            continue
        b = QPushButton(text)
        b.setObjectName(key or "cancel")
        b.clicked.connect(lambda _c=False, k=key: (out.update(v=k), dlg.accept()))
        if not key:
            b.setToolTip("Panic: stop, and change nothing")
        b.setDefault(key == "skip")
        row.addWidget(b)
    lay.addLayout(row)
    dlg.exec()
    return out["v"], more > 0 and rest.isChecked()


def command(items: list, move: bool) -> list: #vers 1
    """Command for transfer_job: items are [(from, to, how)]."""
    from apps.methods import phone_fs
    far = lambda p: "phone:" + phone_fs.far_path(p) if phone_fs.is_phone(p) else p
    ph = next((p for i in items for p in i[:2] if phone_fs.is_phone(p)), None)
    fd, name = tempfile.mkstemp(prefix="tc-job-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8", errors="surrogateescape") as f:
        json.dump({"serial": phone_fs.serial_of(ph) if ph else "", "move": move,
                   "items": [[far(s), far(d), how] for s, d, how in items]}, f, ensure_ascii=False)
    return [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "transfer_job.py"), name]
