#this belongs in apps/methods/folder_state.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Remember view, open folders, selection per folder and tabs per pane.

"""
Folder State - per folder view mode, open subfolders, selection, scroll; panes and tabs of the last session.
"""

##Methods list -
# capture
# forget
# get
# load_session
# put
# restore
# save_session
# _load
# _save

import json
import os

_CFG = os.path.expanduser("~/.config/TC-Workshop/folders.json")
_MAX = 300


def _load() -> dict: #vers 1
    try:
        with open(_CFG) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"folders": {}, "session": {}}


def _save(d: dict) -> None: #vers 1
    os.makedirs(os.path.dirname(_CFG), exist_ok=True)
    d["folders"] = dict(list(d["folders"].items())[-_MAX:])
    with open(_CFG, "w") as f:
        json.dump(d, f)


def get(path: str) -> dict: #vers 1
    """Saved state of a folder, {} when none."""
    return _load()["folders"].get(path, {})


def put(path: str, **kw) -> None: #vers 1
    """Merge keys into a folder's saved state."""
    d = _load()
    e = d["folders"].pop(path, {})
    e.update(kw)
    d["folders"][path] = e
    _save(d)


def forget(path: str) -> None: #vers 1
    d = _load()
    d["folders"].pop(path, None)
    _save(d)


def capture(tree) -> dict: #vers 1
    """Open subfolders, selection and scroll of a panel tree."""
    from PyQt6.QtCore import Qt
    st = {"open": [], "sel": [], "scroll": tree.verticalScrollBar().value()}
    stack = [tree.topLevelItem(i) for i in range(tree.topLevelItemCount())]
    while stack:
        it = stack.pop()
        p = it.data(0, Qt.ItemDataRole.UserRole)
        if p and it.isExpanded():
            st["open"].append(p)
        if p and it.isSelected():
            st["sel"].append(p)
        stack += [it.child(k) for k in range(it.childCount())]
    return st


def restore(browser, tree, st: dict) -> None: #vers 1
    """Reopen folders, reselect, scroll."""
    if st:
        browser._restore_tree_state(tree, {"open": st.get("open", []), "sel": st.get("sel", []),
                                           "scroll": st.get("scroll", 0)})


def save_session(sides: dict) -> None: #vers 1
    """sides: {'left': {'tabs': [...], 'cur': n}, 'right': {...}}"""
    d = _load()
    d["session"] = sides
    _save(d)


def load_session() -> dict: #vers 1
    return _load().get("session", {})
