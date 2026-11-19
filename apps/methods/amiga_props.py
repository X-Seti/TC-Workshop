#this belongs in apps/methods/amiga_props.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Amiga Properties.

"""
Amiga Properties - file icon, OS file data and .info data (default tool, tool types, stack) in one dialog.
"""

##Methods list -
# show
# _disk_tab
# _file_tab
# _human
# _info_tab

import grp
import os
import pwd
import stat
import time

from PyQt6.QtCore import QMimeDatabase
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                             QPlainTextEdit, QSpinBox, QTabWidget, QVBoxLayout, QWidget)

from apps.methods import amiga_disk, amiga_info, info_edit

_db = QMimeDatabase()


def _human(n: int) -> str: #vers 2
    v = float(n)
    for u in ("B", "KiB", "MiB", "GiB", "TiB"):
        if v < 1024 or u == "TiB":
            return f"{n:,} B" if u == "B" else f"{v:,.1f} {u} ({n:,} B)"
        v /= 1024


def _when(t: float) -> str: #vers 1
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t))


def _file_tab(path: str) -> QWidget: #vers 1
    """OS data of the file or folder."""
    st = os.lstat(path)
    form = QFormLayout()
    form.addRow("Name", QLabel(os.path.basename(path) or path))
    form.addRow("Location", QLabel(os.path.dirname(path) or "/"))
    kind = "Folder" if stat.S_ISDIR(st.st_mode) else _db.mimeTypeForFile(path).comment()
    if stat.S_ISLNK(st.st_mode):
        kind = "Link to " + os.readlink(path)
    form.addRow("Type", QLabel(kind))
    if stat.S_ISDIR(st.st_mode):
        try:
            form.addRow("Contains", QLabel(f"{len(os.listdir(path))} items"))
        except OSError:
            pass
    else:
        form.addRow("Size", QLabel(_human(st.st_size)))
    form.addRow("Modified", QLabel(_when(st.st_mtime)))
    form.addRow("Accessed", QLabel(_when(st.st_atime)))
    form.addRow("Changed", QLabel(_when(st.st_ctime)))
    try:
        owner = f"{pwd.getpwuid(st.st_uid).pw_name} / {grp.getgrgid(st.st_gid).gr_name}"
    except KeyError:
        owner = f"{st.st_uid} / {st.st_gid}"
    form.addRow("Owner / group", QLabel(owner))
    form.addRow("Permissions", QLabel(f"{stat.filemode(st.st_mode)}  ({stat.S_IMODE(st.st_mode):04o})"))
    w = QWidget()
    w.setLayout(form)
    return w


def _info_tab(info_path: str, data: dict, dlg) -> QWidget: #vers 1
    """Editable .info data."""
    form = QFormLayout()
    form.addRow("Info file", QLabel(f"{os.path.basename(info_path)}  ({_human(data['size'])})"))
    form.addRow("Icon type", QLabel(info_edit.type_name(data["type"]) + ("  (Glow icon)" if data["glow"] else "")))
    tool = QLineEdit(data["tool"])
    stack = QSpinBox()
    stack.setRange(0, 16777215)
    stack.setValue(data["stack"])
    tts = QPlainTextEdit("\n".join(data["tooltypes"]))
    tts.setMinimumHeight(110)
    form.addRow("Default tool", tool)
    form.addRow("Stack", stack)
    form.addRow("Tool types", tts)
    form.addRow("Icon position", QLabel(f"{data['x']}, {data['y']}"))
    if data["drawer"]:
        form.addRow("Window", QLabel("left {}  top {}  width {}  height {}".format(*data["drawer"])))
    dlg._edit = (info_path, tool, tts, stack)
    w = QWidget()
    w.setLayout(form)
    return w


def _disk_tab(path: str) -> QWidget: #vers 1
    """Volume data of an ADF or HDF image."""
    form = QFormLayout()
    try:
        vols = amiga_disk.info(path)
    except (amiga_disk.DiskError, OSError) as e:
        form.addRow("Disk", QLabel(str(e)))
        vols = []
    for v in vols:
        head = v.get("label") or "Volume"
        form.addRow(QLabel(f"<b>{head}</b>"))
        if v.get("name"):
            form.addRow("Name", QLabel(v["name"] + ":"))
        form.addRow("Filesystem", QLabel(v["type"]))
        form.addRow("Size", QLabel(f"{_human(v['size'])}   {v['blocks']:,} blocks of {v['bsize']}"))
        if "free" in v:
            used = v["blocks"] - v["free"]
            form.addRow("Used / free", QLabel(f"{used:,} / {v['free']:,} blocks   ({100 * used // max(1, v['blocks'])}% used)"))
        if "modified" in v:
            form.addRow("Modified", QLabel(_when(v["modified"])))
        if "bootable" in v:
            form.addRow("Boot block", QLabel("bootable" if v["bootable"] else "no boot code"))
        if v.get("error"):
            form.addRow("Note", QLabel(v["error"]))
    w = QWidget()
    w.setLayout(form)
    return w


def show(parent, path: str, refresh=None): #vers 2
    """Properties dialog for one file or folder."""
    if not path or not os.path.lexists(path):
        return
    info_path = path if path.lower().endswith(".info") else path + ".info"
    data = info_edit.read(info_path) if os.path.isfile(info_path) else None
    dlg = QDialog(parent)
    dlg.setWindowTitle("Properties - " + (os.path.basename(path) or path))
    dlg._edit = None
    top = QHBoxLayout()
    for img in (amiga_info.glow_images(open(info_path, "rb").read()) if data and data["glow"] else []) or \
            [amiga_info.load_info(info_path)] if os.path.isfile(info_path) else []:
        if img is not None and not img.isNull():
            lab = QLabel()
            lab.setPixmap(QPixmap.fromImage(img))
            top.addWidget(lab)
    if top.count() == 0:
        lab = QLabel()
        ic = QIcon.fromTheme(_db.mimeTypeForFile(path).iconName(), QIcon.fromTheme("text-x-generic"))
        lab.setPixmap(ic.pixmap(48, 48))
        top.addWidget(lab)
    name = QLabel(os.path.basename(path) or path)
    name.setStyleSheet("font-weight:bold;")
    top.addWidget(name, 1)
    tabs = QTabWidget()
    tabs.addTab(_file_tab(path), "File")
    if amiga_disk.is_disk(path):
        tabs.addTab(_disk_tab(path), "Amiga disk")
    if data is not None:
        tabs.addTab(_info_tab(info_path, data, dlg), "Amiga .info")
    elif os.path.isfile(info_path):
        tabs.addTab(QLabel("This .info file is not a classic DiskObject (PNG icon or unreadable)."), "Amiga .info")
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    box.rejected.connect(dlg.reject)
    if dlg._edit:
        save = box.addButton("Save .info", QDialogButtonBox.ButtonRole.AcceptRole)

        def do_save():
            ip, tool, tts, stack = dlg._edit
            try:
                info_edit.write(ip, tool.text().strip(), tts.toPlainText().splitlines(), stack.value())
            except (OSError, ValueError) as e:
                QMessageBox.warning(dlg, "Save .info", str(e))
                return
            amiga_info._cache.clear()
            if refresh:
                refresh()
            dlg.accept()
        save.clicked.connect(do_save)
    lay = QVBoxLayout(dlg)
    lay.addLayout(top)
    lay.addWidget(tabs)
    lay.addWidget(box)
    dlg.setMinimumWidth(460)
    dlg.exec()
