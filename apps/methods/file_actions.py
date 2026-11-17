#this belongs in apps/methods/file_actions.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - File Actions.

"""
File Actions - Compare, bulk rename, checksums, duplicates, split / join, touch / chmod.
"""

##Methods list -
# bulk_rename
# checksum
# chmod_touch
# compare_panels
# find_duplicates
# split_join

import hashlib
import os
import re
import stat

from PyQt6.QtCore import QDateTime, Qt
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDateTimeEdit, QDialog, QFormLayout,
                             QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QMessageBox,
                             QPlainTextEdit, QProgressDialog, QPushButton, QSpinBox, QTreeWidgetItemIterator,
                             QVBoxLayout)


def _side(b) -> str: #vers 1
    """Side of the panel last used."""
    return "left" if getattr(b, "_active_tree", b.tree) is b.tree else "right"


def _sel(b, side: str) -> list: #vers 1
    """Selected paths in a panel."""
    return [i.data(0, Qt.ItemDataRole.UserRole) for i in b._side_tree(side).selectedItems()
            if i.data(0, Qt.ItemDataRole.UserRole)]


def _hash(path: str, algo: str) -> str: #vers 1
    """Hex digest of a file."""
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _text_dialog(parent, title: str, text: str): #vers 1
    """Read-only text window."""
    d = QDialog(parent)
    d.setWindowTitle(title)
    d.resize(640, 420)
    lay = QVBoxLayout(d)
    box = QPlainTextEdit(text)
    box.setReadOnly(True)
    lay.addWidget(box)
    ok = QPushButton("Okay")
    ok.clicked.connect(d.accept)
    lay.addWidget(ok)
    d.exec()


def _select_paths(b, side: str, paths: set): #vers 1
    """Select the listed paths in a panel."""
    tree = b._side_tree(side)
    tree.clearSelection()
    it = QTreeWidgetItemIterator(tree)
    while it.value():
        if it.value().data(0, Qt.ItemDataRole.UserRole) in paths:
            it.value().setSelected(True)
        it += 1


def _list(path: str) -> dict: #vers 1
    """name -> (size, mtime) for a folder."""
    out = {}
    try:
        for e in os.scandir(path):
            st = e.stat()
            out[e.name] = (-1 if e.is_dir() else st.st_size, int(st.st_mtime))
    except OSError:
        pass
    return out


def compare_panels(b): #vers 1
    """List names only on one side or differing; select them in the panels."""
    lp, rp = b._side_path("left"), b._side_path("right")
    a, c = _list(lp), _list(rp)
    only_l = sorted(set(a) - set(c))
    only_r = sorted(set(c) - set(a))
    diff = sorted(n for n in set(a) & set(c) if a[n] != c[n] and a[n][0] != -1)
    lines = [f"Only left ({len(only_l)}):"] + ["  " + n for n in only_l]
    lines += [f"Only right ({len(only_r)}):"] + ["  " + n for n in only_r]
    lines += [f"Differ in size or date ({len(diff)}):"] + [f"  {n}  L {a[n][0]}  R {c[n][0]}" for n in diff]
    _select_paths(b, "left", {os.path.join(lp, n) for n in only_l + diff})
    _select_paths(b, "right", {os.path.join(rp, n) for n in only_r + diff})
    _text_dialog(b, "Compare panels", "\n".join(lines))


def bulk_rename(b): #vers 1
    """Rename the selection with find / replace, prefix, suffix, case and numbering."""
    side = _side(b)
    paths = _sel(b, side)
    if not paths:
        QMessageBox.information(b, "Rename", "Select files first.")
        return
    d = QDialog(b)
    d.setWindowTitle("Bulk rename")
    d.resize(560, 460)
    form = QFormLayout()
    find, repl, pre, suf = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
    rx = QCheckBox("Regular expression")
    case = QComboBox()
    case.addItems(["Keep case", "lower", "UPPER", "Title"])
    num = QCheckBox("Number from")
    start = QSpinBox()
    start.setRange(0, 99999)
    start.setValue(1)
    for lab, w in (("Find", find), ("Replace", repl), ("Prefix", pre), ("Suffix", suf), ("Case", case)):
        form.addRow(lab, w)
    form.addRow(rx)
    nrow = QHBoxLayout()
    nrow.addWidget(num)
    nrow.addWidget(start)
    form.addRow(nrow)
    prev = QListWidget()

    def newname(i, p):
        stem, ext = os.path.splitext(os.path.basename(p))
        if find.text():
            stem = re.sub(find.text(), repl.text(), stem) if rx.isChecked() else stem.replace(find.text(), repl.text())
        stem = {1: stem.lower(), 2: stem.upper(), 3: stem.title()}.get(case.currentIndex(), stem)
        if num.isChecked():
            stem += f"_{start.value() + i:03d}"
        return pre.text() + stem + suf.text() + ext

    def refresh(*_):
        prev.clear()
        try:
            for i, p in enumerate(paths):
                prev.addItem(f"{os.path.basename(p)}  ->  {newname(i, p)}")
        except re.error as e:
            prev.addItem(str(e))
    for w in (find, repl, pre, suf):
        w.textChanged.connect(refresh)
    for w in (rx, num):
        w.toggled.connect(refresh)
    case.currentIndexChanged.connect(refresh)
    start.valueChanged.connect(refresh)
    refresh()
    lay = QVBoxLayout(d)
    lay.addLayout(form)
    lay.addWidget(prev)
    row = QHBoxLayout()
    ok, cancel = QPushButton("Rename"), QPushButton("Cancel")
    ok.clicked.connect(d.accept)
    cancel.clicked.connect(d.reject)
    row.addStretch()
    row.addWidget(ok)
    row.addWidget(cancel)
    lay.addLayout(row)
    if d.exec() != QDialog.DialogCode.Accepted:
        return
    try:
        pairs = [(p, os.path.join(os.path.dirname(p), newname(i, p))) for i, p in enumerate(paths)]
    except re.error as e:
        QMessageBox.warning(b, "Rename", str(e))
        return
    if len({n for _, n in pairs}) != len(pairs) or any(os.path.exists(n) and n != p for p, n in pairs):
        QMessageBox.warning(b, "Rename", "Names clash; nothing renamed.")
        return
    for p, n in pairs:
        if p != n:
            os.rename(p, n)
    b._refresh_all_panels()


def checksum(b): #vers 1
    """Hash the selected files, or verify when a .md5 / .sha1 / .sha256 file is selected."""
    paths = [p for p in _sel(b, _side(b)) if os.path.isfile(p)]
    if not paths:
        QMessageBox.information(b, "Checksum", "Select files first.")
        return
    sums = [p for p in paths if p.lower().endswith((".md5", ".sha1", ".sha256"))]
    out = []
    if sums:
        for sp in sums:
            algo = sp.lower().rsplit(".", 1)[1]
            base = os.path.dirname(sp)
            for line in open(sp, errors="replace"):
                m = re.match(r"^([0-9a-fA-F]{32,64})\s+\*?(.+)$", line.strip())
                if not m:
                    continue
                f = os.path.join(base, m.group(2))
                if not os.path.isfile(f):
                    out.append(f"MISSING  {m.group(2)}")
                else:
                    out.append(("OK       " if _hash(f, algo) == m.group(1).lower() else "FAILED   ") + m.group(2))
        _text_dialog(b, "Verify checksums", "\n".join(out) or "No entries found.")
        return
    algo, ok = QInputDialog.getItem(b, "Checksum", "Algorithm", ["sha256", "md5", "sha1"], 0, False)
    if not ok:
        return
    for p in paths:
        out.append(f"{_hash(p, algo)}  {os.path.basename(p)}")
    text = "\n".join(out)
    if QMessageBox.question(b, "Checksum", text + f"\n\nSave as .{algo} file?") == QMessageBox.StandardButton.Yes:
        with open(os.path.join(os.path.dirname(paths[0]), f"checksums.{algo}"), "w") as f:
            f.write(text + "\n")
        b._refresh_all_panels()


def find_duplicates(b): #vers 1
    """Find identical files in both panel folders; offer to delete chosen copies."""
    roots = {b._side_path("left"), b._side_path("right")}
    by_size = {}
    for r in roots:
        for dp, _dn, fn in os.walk(r):
            for n in fn:
                p = os.path.join(dp, n)
                try:
                    if os.path.isfile(p) and not os.path.islink(p):
                        by_size.setdefault(os.path.getsize(p), []).append(p)
                except OSError:
                    pass
    cand = [v for k, v in by_size.items() if len(v) > 1 and k > 0]
    prog = QProgressDialog("Scanning...", "Cancel", 0, len(cand), b)
    prog.setWindowModality(Qt.WindowModality.WindowModal)
    groups = []
    for i, files in enumerate(cand):
        prog.setValue(i)
        QApplication.processEvents()
        if prog.wasCanceled():
            return
        h = {}
        for p in files:
            try:
                h.setdefault(_hash(p, "sha1"), []).append(p)
            except OSError:
                pass
        groups += [v for v in h.values() if len(v) > 1]
    prog.close()
    if not groups:
        QMessageBox.information(b, "Duplicates", "No duplicates found.")
        return
    d = QDialog(b)
    d.setWindowTitle(f"Duplicates - {len(groups)} sets")
    d.resize(720, 460)
    lst = QListWidget()
    lst.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
    for g in groups:
        for j, p in enumerate(g):
            lst.addItem(("* " if j == 0 else "  ") + p)
    lay = QVBoxLayout(d)
    lay.addWidget(QLabel("Select copies to delete (* is the first of each set)."))
    lay.addWidget(lst)
    row = QHBoxLayout()
    dele, close = QPushButton("Delete selected"), QPushButton("Close")
    dele.clicked.connect(lambda: _del_dupes(b, lst))
    close.clicked.connect(d.accept)
    row.addStretch()
    row.addWidget(dele)
    row.addWidget(close)
    lay.addLayout(row)
    d.exec()


def _del_dupes(b, lst): #vers 1
    """Delete the chosen duplicate files after confirming."""
    items = lst.selectedItems()
    if not items or QMessageBox.question(b, "Delete", f"Delete {len(items)} files?") != QMessageBox.StandardButton.Yes:
        return
    for it in items:
        try:
            os.remove(it.text()[2:])
            lst.takeItem(lst.row(it))
        except OSError as e:
            QMessageBox.warning(b, "Delete", str(e))
            break
    b._refresh_all_panels()


def split_join(b): #vers 1
    """Split a file into numbered parts, or join parts when a .001 file is selected."""
    paths = [p for p in _sel(b, _side(b)) if os.path.isfile(p)]
    if not paths:
        QMessageBox.information(b, "Split / Join", "Select a file first.")
        return
    p = paths[0]
    if p.endswith(".001"):
        base, n = p[:-4], 1
        with open(base, "wb") as out:
            while os.path.isfile(f"{base}.{n:03d}"):
                with open(f"{base}.{n:03d}", "rb") as part:
                    out.write(part.read())
                n += 1
        b._refresh_all_panels()
        return
    mb, ok = QInputDialog.getInt(b, "Split", "Part size (MB)", 100, 1, 100000)
    if not ok:
        return
    size, n = mb << 20, 1
    with open(p, "rb") as src:
        while True:
            data = src.read(size)
            if not data:
                break
            with open(f"{p}.{n:03d}", "wb") as out:
                out.write(data)
            n += 1
    b._refresh_all_panels()


def chmod_touch(b): #vers 1
    """Set date and permissions of the selection."""
    paths = _sel(b, _side(b))
    if not paths:
        QMessageBox.information(b, "Touch / Chmod", "Select files first.")
        return
    d = QDialog(b)
    d.setWindowTitle("Touch / Chmod")
    form = QFormLayout(d)
    when = QDateTimeEdit(QDateTime.currentDateTime())
    when.setCalendarPopup(True)
    use_date = QCheckBox("Set date")
    mode = QLineEdit(oct(stat.S_IMODE(os.stat(paths[0]).st_mode))[2:])
    use_mode = QCheckBox("Set permissions (octal)")
    rec = QCheckBox("Include folder contents")
    for a, w in ((use_date, when), (use_mode, mode)):
        form.addRow(a, w)
    form.addRow(rec)
    row = QHBoxLayout()
    ok, cancel = QPushButton("Apply"), QPushButton("Cancel")
    ok.clicked.connect(d.accept)
    cancel.clicked.connect(d.reject)
    row.addWidget(ok)
    row.addWidget(cancel)
    form.addRow(row)
    if d.exec() != QDialog.DialogCode.Accepted:
        return
    ts = when.dateTime().toSecsSinceEpoch() if use_date.isChecked() else None
    try:
        m = int(mode.text(), 8) if use_mode.isChecked() else None
    except ValueError:
        QMessageBox.warning(b, "Chmod", "Bad octal value.")
        return
    todo = []
    for p in paths:
        todo.append(p)
        if rec.isChecked() and os.path.isdir(p):
            for dp, dn, fn in os.walk(p):
                todo += [os.path.join(dp, n) for n in dn + fn]
    for p in todo:
        try:
            if ts is not None:
                os.utime(p, (ts, ts))
            if m is not None:
                os.chmod(p, m)
        except OSError as e:
            QMessageBox.warning(b, "Touch / Chmod", f"{p}\n{e}")
            break
    b._refresh_all_panels()
