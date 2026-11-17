#this belongs in apps/methods/mod_install.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Mod Install.

"""
Mod Install - Copy files into a game folder with a backup, and undo the last install.
"""

##Methods list -
# install
# restore

import json
import os
import shutil
import time

from PyQt6.QtWidgets import QMessageBox

BACKUP = ".tc_backup"


def _walk(paths: list) -> list: #vers 1
    """[(source file, relative path)] for files and folder contents."""
    out = []
    for p in paths:
        if os.path.isdir(p):
            base = os.path.dirname(p.rstrip(os.sep))
            for dp, _dn, fn in os.walk(p):
                out += [(os.path.join(dp, n), os.path.relpath(os.path.join(dp, n), base)) for n in fn]
        elif os.path.isfile(p):
            out.append((p, os.path.basename(p)))
    return [x for x in out if BACKUP not in x[1].split(os.sep)]


def install(b): #vers 1
    """Copy the selection into the other panel's folder; overwritten files are backed up first."""
    from apps.methods.file_actions import _sel, _side
    side = _side(b)
    other = "right" if side == "left" else "left"
    dst = b._side_path(other)
    files = _walk(_sel(b, side))
    if not files or not os.path.isdir(dst):
        QMessageBox.information(b, "Install", "Select files, with a target folder in the other panel.")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bdir = os.path.join(dst, BACKUP, stamp)
    man = {"added": [], "backed": []}
    for src, rel in files:
        tgt = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(tgt), exist_ok=True)
        if os.path.exists(tgt):
            keep = os.path.join(bdir, rel)
            os.makedirs(os.path.dirname(keep), exist_ok=True)
            shutil.copy2(tgt, keep)
            man["backed"].append(rel)
        else:
            man["added"].append(rel)
        shutil.copy2(src, tgt)
    os.makedirs(bdir, exist_ok=True)
    with open(os.path.join(bdir, "manifest.json"), "w") as f:
        json.dump(man, f)
    b._refresh_all_panels()
    QMessageBox.information(b, "Install", f"{len(files)} files installed ({len(man['backed'])} backed up).")


def restore(b): #vers 1
    """Undo the last install made into the active panel's folder."""
    from apps.methods.file_actions import _side
    folder = b._side_path(_side(b))
    root = os.path.join(folder, BACKUP)
    stamps = sorted(os.listdir(root)) if os.path.isdir(root) else []
    if not stamps:
        QMessageBox.information(b, "Restore", "No install backup in this folder.")
        return
    bdir = os.path.join(root, stamps[-1])
    try:
        man = json.load(open(os.path.join(bdir, "manifest.json")))
    except (OSError, ValueError):
        QMessageBox.warning(b, "Restore", "Backup manifest is missing.")
        return
    if QMessageBox.question(b, "Restore", f"Undo install {stamps[-1]}?\n{len(man['added'])} added, "
                            f"{len(man['backed'])} replaced.") != QMessageBox.StandardButton.Yes:
        return
    for rel in man["added"]:
        try:
            os.remove(os.path.join(folder, rel))
        except OSError:
            pass
    for rel in man["backed"]:
        shutil.copy2(os.path.join(bdir, rel), os.path.join(folder, rel))
    shutil.rmtree(bdir, ignore_errors=True)
    b._refresh_all_panels()
