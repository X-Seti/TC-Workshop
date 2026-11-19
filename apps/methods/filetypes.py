#this belongs in apps/methods/filetypes.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - File Types.

"""
File Types - Opus style types: name patterns with a double-click command and extra right-click actions.
"""

##Methods list -
# edit_dialog
# extend_menu
# load
# match
# run_double_click

import fnmatch
import json
import os
from pathlib import Path

from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLineEdit, QListWidget,
                             QPlainTextEdit, QPushButton, QVBoxLayout, QLabel)

from apps.methods import kde_actions

CONFIG = Path.home() / ".config" / "TC-Workshop" / "filetypes.json"


def load() -> list: #vers 1
    """[{name, patterns, dclick, actions: [{label, cmd}]}]"""
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _save(types: list): #vers 1
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(types, indent=1), encoding="utf-8")


def match(path: str) -> list: #vers 1
    """Types whose patterns match the file name."""
    base = os.path.basename(path).lower()
    out = []
    for t in load():
        pats = [p.strip().lower() for p in t.get("patterns", "").replace(";", ",").split(",") if p.strip()]
        if any(fnmatch.fnmatch(base, p) for p in pats):
            out.append(t)
    return out


def run_double_click(path: str) -> bool: #vers 1
    """Run the double-click command of the first matching type; False when none."""
    if not os.path.isfile(path):
        return False
    for t in match(path):
        if t.get("dclick", "").strip():
            kde_actions._exec_run(t["dclick"], [path])
            return True
    return False


def extend_menu(menu, paths: list): #vers 1
    """Actions of the matching file types for one selected file."""
    files = [p for p in paths if os.path.isfile(p)]
    if len(files) != 1:
        return
    for t in match(files[0]):
        acts = t.get("actions", [])
        if not acts:
            continue
        sub = menu.addMenu(t.get("name") or "File type")
        for a in acts:
            sub.addAction(a["label"]).triggered.connect(
                lambda _c=False, c=a["cmd"]: kde_actions._exec_run(c, files))


def edit_dialog(parent): #vers 1
    """Editor of the file types list."""
    types = load()
    dlg = QDialog(parent)
    dlg.setWindowTitle("File types")
    lst = QListWidget()
    name, pats, dclick = QLineEdit(), QLineEdit(), QLineEdit()
    acts = QPlainTextEdit()
    acts.setPlaceholderText("Label = command   (one per line, %f is the file)")
    form = QFormLayout()
    form.addRow("Name", name)
    form.addRow("Patterns", pats)
    form.addRow("Double-click", dclick)
    form.addRow("Actions", acts)
    cur = [-1]

    def store():
        i = cur[0]
        if 0 <= i < len(types):
            lines = [ln for ln in acts.toPlainText().splitlines() if "=" in ln]
            types[i] = {"name": name.text().strip(), "patterns": pats.text().strip(), "dclick": dclick.text().strip(),
                        "actions": [{"label": ln.split("=", 1)[0].strip(), "cmd": ln.split("=", 1)[1].strip()} for ln in lines]}
            lst.item(i).setText(types[i]["name"] or "(unnamed)")

    def show(i):
        store()
        cur[0] = i
        ok = 0 <= i < len(types)
        for w in (name, pats, dclick, acts):
            w.setEnabled(ok)
        t = types[i] if ok else {}
        name.setText(t.get("name", ""))
        pats.setText(t.get("patterns", ""))
        dclick.setText(t.get("dclick", ""))
        acts.setPlainText("\n".join(f"{a['label']} = {a['cmd']}" for a in t.get("actions", [])))
    for t in types:
        lst.addItem(t.get("name") or "(unnamed)")
    lst.currentRowChanged.connect(show)

    def add():
        store()
        types.append({"name": "New type", "patterns": "*.ext", "dclick": "", "actions": []})
        lst.addItem("New type")
        lst.setCurrentRow(len(types) - 1)

    def remove():
        i = lst.currentRow()
        if 0 <= i < len(types):
            cur[0] = -1
            types.pop(i)
            lst.takeItem(i)
            show(lst.currentRow())
    left = QVBoxLayout()
    left.addWidget(lst)
    row = QHBoxLayout()
    for text, fn in (("Add", add), ("Remove", remove)):
        b = QPushButton(text)
        b.clicked.connect(fn)
        row.addWidget(b)
    left.addLayout(row)
    body = QHBoxLayout()
    body.addLayout(left, 1)
    body.addLayout(form, 2)
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)

    def save():
        store()
        _save(types)
        dlg.accept()
    box.accepted.connect(save)
    box.rejected.connect(dlg.reject)
    lay = QVBoxLayout(dlg)
    lay.addWidget(QLabel("Patterns like *.mp3, *.ogg. Commands use %f for the file."))
    lay.addLayout(body)
    lay.addWidget(box)
    show(-1)
    if types:
        lst.setCurrentRow(0)
    dlg.resize(640, 360)
    dlg.exec()
