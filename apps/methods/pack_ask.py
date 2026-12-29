#this belongs in apps/methods/pack_ask.py - Version: 1
# X-Seti - December 29 2026 - TC Workshop - Name and kind of a new archive.

"""
Pack Ask - asks for the name and kind of an archive; the last kind used is remembered.
"""

##Methods list -
# ask

import os

from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QGridLayout, QLabel, QLineEdit, QMessageBox

KINDS = (("zip", "zip - opens anywhere"), ("7z", "7z - smallest"), ("tar.zst", "tar.zst - fastest, Linux"),
         ("tar.gz", "tar.gz - Linux"), ("tar.xz", "tar.xz - small, Linux"))


def ask(parent, names: list, base: str, dst: str) -> tuple: #vers 1
    """(name, kind), or ('', '') for cancel."""
    from apps.methods.button_bank import load_config
    st = QSettings("TC-Workshop", "TC-Workshop")
    pt = max(11, min(20, int(load_config().get("list_pt", 0) or 0)))
    dlg = QDialog(parent)
    dlg.setWindowTitle("Pack")
    dlg.setStyleSheet(f"QLabel, QLineEdit, QComboBox, QPushButton {{ font-size:{pt}pt; }}")
    dlg.setMinimumWidth(40 * pt)
    lay = QGridLayout(dlg)
    what = names[0] if len(names) == 1 else f"{len(names)} items"
    head = QLabel(f"Pack {what}\ninto {dst}")
    head.setWordWrap(True)
    name = QLineEdit(base)
    name.setObjectName("name")
    kind = QComboBox()
    kind.setObjectName("kind")
    for key, text in KINDS:
        kind.addItem(text, key)
    kind.setCurrentIndex(max(0, kind.findData(st.value("pack_kind", "zip"))))
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    box.button(QDialogButtonBox.StandardButton.Ok).setText("Pack")
    lay.addWidget(head, 0, 0, 1, 2)
    lay.addWidget(QLabel("Name"), 1, 0)
    lay.addWidget(name, 1, 1)
    lay.addWidget(QLabel("Kind"), 2, 0)
    lay.addWidget(kind, 2, 1)
    lay.addWidget(box, 3, 0, 1, 2)

    def okay():
        n = name.text().strip()
        if not n or os.sep in n or n in (".", ".."):
            QMessageBox.information(dlg, "Pack", "Give it a name without a / in it.")
            return
        dlg.accept()
    box.accepted.connect(okay)
    box.rejected.connect(dlg.reject)
    name.selectAll()
    name.setFocus()
    if not dlg.exec():
        return "", ""
    key, n = kind.currentData(), name.text().strip()
    st.setValue("pack_kind", key)
    return (n[:-len(key) - 1] if n.lower().endswith("." + key) and len(n) > len(key) + 1 else n), key
