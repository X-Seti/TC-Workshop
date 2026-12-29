#this belongs in apps/methods/pane_views.py - Version: 9
# X-Seti - November 17 2026 - TC Workshop - Dolphin style views: details, icons, compact, tree toggle, '..' row.

"""
Pane Views - each pane shows its folder as details, icons or compact; tree toggle makes folders expandable.
"""

##Methods list -
# activate
# go_to
# add_buttons
# after
# attach
# set_mode
# set_tree
# fit_view
# _build
# _root
# _later
# _layout
# _select_from_list
# _select_from_tree
# _ctx
# _drag_on
# _drag_wire
# _tree_menu
# sync_btns

import os

from PyQt6 import sip
from PyQt6.QtCore import QModelIndex, QRect, QSize, QTimer, Qt
from PyQt6.QtWidgets import QAbstractItemView, QListView, QListWidget, QListWidgetItem, QMenu, QTreeWidgetItem

from apps.methods import folder_state

ROLE_UP = Qt.ItemDataRole.UserRole + 50
MODES = (("details", "Details"), ("icons", "Icons"), ("compact", "Compact"))


def _pv(tree) -> dict:
    if not hasattr(tree, "_pv"):
        tree._pv = {"mode": "details", "tree": True, "guard": False}
    return tree._pv


def _side(browser, tree) -> str:
    return "right" if tree is getattr(browser, "_second_tree", None) else "left"


def activate(browser, tree, item) -> None: #vers 3
    """Open a row of a tree pane."""
    if item is not None:
        go_to(browser, tree, item.data(0, ROLE_UP), item.data(0, Qt.ItemDataRole.UserRole))


def go_to(browser, tree, up, path) -> None: #vers 1
    """'..' and folders navigate inside the same pane, files open. Runs after the click signal ends."""
    side = _side(browser, tree)

    def go():
        if up:
            browser._twin_navigate(up, side)
        elif path and os.path.isdir(path):
            browser._twin_navigate(path, side)
        elif path and os.path.isfile(path):
            browser.file_opened.emit(path)
    QTimer.singleShot(0, go)


def _root(tree):
    """The folder's own top-level row ('..' is not it)."""
    for k in range(tree.topLevelItemCount()):
        it = tree.topLevelItem(k)
        if not it.data(0, ROLE_UP):
            return it
    return None


def _layout(tree) -> None: #vers 2
    """'..' on top; details tree keeps folders expandable, other views list the folder flat."""
    pv = _pv(tree)
    root, up = _root(tree), getattr(tree, "_up", None)
    if root is None:
        return
    flat = pv["mode"] != "details" or not pv["tree"]
    if up is not None:
        k = tree.indexOfTopLevelItem(up)
        if flat and k >= 0:
            tree.takeTopLevelItem(k)
            root.insertChild(0, up)
        elif not flat and k < 0:
            root.removeChild(up)
            tree.insertTopLevelItem(0, up)
    if flat:
        root.setExpanded(True)
        tree.setRootIndex(tree.model().index(tree.indexOfTopLevelItem(root), 0))
        tree.setItemsExpandable(False)
        tree.setRootIsDecorated(False)
    else:
        tree.setRootIndex(QModelIndex())
        tree.setItemsExpandable(True)
        tree.setRootIsDecorated(True)


def _breaks(name: str) -> str: #vers 1
    """Lets a long name wrap after . _ - and inside long runs of letters."""
    out, run = "", 0
    for ch in name:
        run = 0 if ch in " ._-" else run + 1
        out += ch
        if ch in "._-" or run == 10:
            out += "\u200b"
            run = 0
    return out


def fit_view(tree) -> None: #vers 1
    """Icon and compact cells sized to the names and the text size, so names can be read in full."""
    pv, ov = _pv(tree), getattr(tree, "_overlay", None)
    if ov is None or pv["mode"] == "details" or not ov.count():
        return
    ov.ensurePolished()
    fm = ov.fontMetrics()
    room = max(200, ov.viewport().width() - 4)
    if pv["mode"] == "icons":
        px = max(64, fm.height() * 3)
        w = min(room, max(px + 46, fm.horizontalAdvance("n" * 15) + 20))
        flags = int(Qt.AlignmentFlag.AlignHCenter) | int(Qt.TextFlag.TextWordWrap)
        rows = max(fm.boundingRect(QRect(0, 0, w - 14, 9999), flags, ov.item(k).text()).height() for k in range(ov.count()))
        tall = max([ov.item(k).icon().actualSize(QSize(px, px)).height() for k in range(ov.count())] + [16])
        h = tall + min(rows, fm.height() * 6) + 20
        ov.setIconSize(QSize(px, px))
    else:
        px = max(20, fm.height())
        w = max(fm.horizontalAdvance(ov.item(k).text()) for k in range(ov.count())) + px + 26
        h = max(px, fm.height()) + 6
        ov.setIconSize(QSize(px, px))
    ov.setGridSize(QSize(w, h))
    for k in range(ov.count()):
        ov.item(k).setSizeHint(QSize(w - 4, h - 4))
        if pv["mode"] == "icons":
            ov.item(k).setTextAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)


def _build(browser, tree) -> None: #vers 2
    """Fill the icon / compact list from the folder's rows."""
    pv = _pv(tree)
    ov = getattr(tree, "_overlay", None)
    root = _root(tree)
    if ov is None or root is None or pv["mode"] == "details":
        return
    if root.childCount() == 1 and root.child(0).data(0, Qt.ItemDataRole.UserRole + 1):
        root.removeChild(root.child(0))
        browser.populate_tree_recursive(root, root.data(0, Qt.ItemDataRole.UserRole))
    pv["guard"] = True
    ov.clear()
    ov._map = {}
    for k in range(root.childCount()):
        it = root.child(k)
        if it.isHidden() or it.data(0, Qt.ItemDataRole.UserRole + 1):
            continue
        up = it.data(0, ROLE_UP)
        li = QListWidgetItem(it.icon(0), _breaks(it.text(0)) if pv["mode"] == "icons" else it.text(0))
        li.setToolTip(it.text(0))
        li.setData(Qt.ItemDataRole.UserRole, it.data(0, Qt.ItemDataRole.UserRole))
        li.setData(ROLE_UP, up)
        if up:
            li.setFlags(Qt.ItemFlag.ItemIsEnabled)
        else:
            ov._map[li.data(Qt.ItemDataRole.UserRole)] = it
        ov.addItem(li)
        if it.isSelected():
            li.setSelected(True)
    pv["guard"] = False
    fit_view(tree)


def _select_from_list(browser, tree) -> None: #vers 2
    pv = _pv(tree)
    if pv["guard"]:
        return
    ov = tree._overlay
    browser._active_tree = tree
    pv["guard"] = True
    tree.clearSelection()
    for li in ov.selectedItems():
        it = ov._map.get(li.data(Qt.ItemDataRole.UserRole))
        try:
            if it is not None:
                it.setSelected(True)
        except RuntimeError:                       # row of an earlier folder
            pass
    pv["guard"] = False


def _select_from_tree(browser, tree) -> None: #vers 1
    pv = _pv(tree)
    ov = getattr(tree, "_overlay", None)
    if pv["guard"] or ov is None or pv["mode"] == "details":
        return
    want = {it.data(0, Qt.ItemDataRole.UserRole) for it in tree.selectedItems()}
    pv["guard"] = True
    for k in range(ov.count()):
        li = ov.item(k)
        li.setSelected(li.data(Qt.ItemDataRole.UserRole) in want and not li.data(ROLE_UP))
    pv["guard"] = False


def _ctx(browser, tree, pos) -> None: #vers 2
    """Context menu of the icon list; empty space gives the pane menu."""
    ov = tree._overlay
    li = ov.itemAt(pos)
    if li is None or li.data(ROLE_UP):
        browser._pane_menu(tree, ov.viewport().mapToGlobal(pos))
        return
    it = ov._map.get(li.data(Qt.ItemDataRole.UserRole))
    if it is None or sip.isdeleted(it):
        return
    if not li.isSelected():
        ov.clearSelection()
        li.setSelected(True)
    browser._ctx_global = ov.viewport().mapToGlobal(pos)
    old = tree.itemAt
    tree.itemAt = lambda _p, i=it: i
    browser.sender = lambda t=tree: t
    try:
        browser.show_context_menu(pos)
    finally:
        del browser.sender
        tree.itemAt = old
        browser._ctx_global = None


def set_mode(browser, tree, mode: str, remember: bool = True) -> None: #vers 3
    """details, icons or compact."""
    pv = _pv(tree)
    ov = getattr(tree, "_overlay", None)
    pv["mode"] = mode
    _layout(tree)
    if ov is None:
        return
    if mode == "details":
        ov.hide()
        tree.show()
    else:
        if mode == "icons":
            ov.setViewMode(QListView.ViewMode.IconMode)
            ov.setFlow(QListView.Flow.LeftToRight)
            ov.setWordWrap(True)
        else:
            ov.setViewMode(QListView.ViewMode.ListMode)
            ov.setFlow(QListView.Flow.TopToBottom)
            ov.setWordWrap(False)
        ov.setWrapping(True)
        ov.setResizeMode(QListView.ResizeMode.Adjust)
        _drag_on(ov)
        tree.hide()
        ov.show()
        _build(browser, tree)
    if remember:
        p = browser._side_path(_side(browser, tree))
        if p:
            folder_state.put(p, mode=mode, tree=pv["tree"])


def set_tree(browser, tree, on: bool, remember: bool = True) -> None: #vers 1
    """Folders expandable in the details list."""
    pv = _pv(tree)
    pv["tree"] = bool(on)
    _layout(tree)
    if remember:
        p = browser._side_path(_side(browser, tree))
        if p:
            folder_state.put(p, mode=pv["mode"], tree=pv["tree"])


def after(browser, tree, path: str) -> None: #vers 1
    """After a folder was loaded: '..' row, saved or kept view, icon list."""
    root = tree.topLevelItem(0)
    if root is None:
        return
    parent = os.path.dirname(path.rstrip(os.sep))
    tree._up = None
    if parent and parent != path:
        up = QTreeWidgetItem()
        up.setText(0, "..")
        up.setFlags(Qt.ItemFlag.ItemIsEnabled)
        up.setData(0, ROLE_UP, parent)
        up.setIcon(0, root.icon(0))
        tree.insertTopLevelItem(0, up)
        tree._up = up
    pv = _pv(tree)
    ov = getattr(tree, "_overlay", None)
    if ov is not None:                                   # rows of the old folder are gone
        pv["guard"] = True
        ov.clear()
        ov._map = {}
        pv["guard"] = False
    saved = folder_state.get(path)
    if "mode" in saved:
        pv["mode"], pv["tree"] = saved["mode"], bool(saved.get("tree", True))
    _layout(tree)
    set_mode(browser, tree, pv["mode"], False)
    sync_btns(tree)
    _build(browser, tree)
    QTimer.singleShot(250, lambda: _build(browser, tree) if _pv(tree)["mode"] != "details" else None)


def sync_btns(tree) -> None: #vers 2
    """Button states follow the pane's view."""
    pv = _pv(tree)
    tb = getattr(tree, "_tree_btn", None)
    if tb is not None:
        tb.setChecked(pv["tree"])
    vb = getattr(tree, "_view_btn", None)
    if vb is not None:
        vb.setToolTip("View: " + dict(MODES)[pv["mode"]])
    seen = getattr(tree, "_mode_seen", None)
    if seen is not None:
        seen()


def _later(browser, tree) -> None: #vers 1
    """One rebuild shortly after the last icon change."""
    pv = _pv(tree)
    if tree._overlay.isVisible() and not pv.get("pending"):
        pv["pending"] = True

        def go():
            pv["pending"] = False
            _build(browser, tree)
        QTimer.singleShot(300, go)


def _drag_on(ov) -> None: #vers 1
    """Drag and drop switched on; Qt resets it when the view mode changes."""
    ov.setMovement(QListView.Movement.Static)
    ov.setDragEnabled(True)
    ov.setAcceptDrops(True)
    ov.viewport().setAcceptDrops(True)
    ov.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
    ov.setDefaultDropAction(Qt.DropAction.CopyAction)


def _drag_wire(browser, tree, ov) -> None: #vers 2
    """Icon and compact lists: drag files out and drop files in, like the details list."""
    ov._drag_on = lambda: _drag_on(ov)
    _drag_on(ov)
    ov.startDrag = lambda actions: tree.startDrag(actions)
    from apps.methods.dragdrop_functions import press_drag
    press_drag(ov, ov.itemAt, lambda: tree.startDrag(None))

    def accept(ev):
        if ev.mimeData().hasUrls():
            ev.setDropAction(Qt.DropAction.MoveAction if ev.modifiers() & Qt.KeyboardModifier.ShiftModifier
                             else Qt.DropAction.CopyAction)
            ev.accept()
        else:
            ev.ignore()

    def drop(ev):
        urls = [u.toLocalFile() for u in ev.mimeData().urls() if u.isLocalFile()]
        li = ov.itemAt(ev.position().toPoint())
        dst = li.data(Qt.ItemDataRole.UserRole) if li is not None and not li.data(ROLE_UP) else None
        if not dst or not os.path.isdir(dst):
            dst = browser._side_path("right" if tree is getattr(browser, "_second_tree", None) else "left")
        if not urls or not os.path.isdir(dst):
            ev.ignore()
            return
        move = bool(ev.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        ev.setDropAction(Qt.DropAction.MoveAction if move else Qt.DropAction.CopyAction)
        ev.accept()
        QTimer.singleShot(0, lambda: browser.transfer(urls, dst, move))

    ov.dragEnterEvent = accept
    ov.dragMoveEvent = accept
    ov.dropEvent = drop


def attach(browser, tree, holder_layout) -> None: #vers 2
    """Create the icon / compact list beside the tree."""
    ov = QListWidget()
    ov._map = {}
    ov.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    ov.setUniformItemSizes(True)
    ov.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    ov.hide()
    tree._overlay = ov
    _drag_wire(browser, tree, ov)
    holder_layout.addWidget(ov, 1)
    ov.itemSelectionChanged.connect(lambda: _select_from_list(browser, tree))
    tree.itemSelectionChanged.connect(lambda: _select_from_tree(browser, tree))
    ov.customContextMenuRequested.connect(lambda pos: _ctx(browser, tree, pos))

    def dbl(li):
        if li is not None:
            go_to(browser, tree, li.data(ROLE_UP), li.data(Qt.ItemDataRole.UserRole))
    ov.itemDoubleClicked.connect(dbl)
    tree.itemChanged.connect(lambda *_: _later(browser, tree))


def _tree_menu(browser, tree, btn) -> None: #vers 1
    m = QMenu(btn)
    cur = _pv(tree)["mode"]
    for key, label in MODES:
        a = m.addAction(label, lambda _c=False, k=key: (set_mode(browser, tree, k), sync_btns(tree)))
        a.setCheckable(True)
        a.setChecked(cur == key)
    m.exec(btn.mapToGlobal(btn.rect().bottomLeft()))


def add_buttons(browser, tree, addr_lay, small) -> None: #vers 1
    """View menu and tree toggle in a pane's address row."""
    vb = small("Vw", "View", 24)
    vb.clicked.connect(lambda: _tree_menu(browser, tree, vb))
    tb = small("Tr", "Tree view: folders expand", 24)
    tb.setCheckable(True)
    tb.setChecked(True)
    tb.toggled.connect(lambda on: set_tree(browser, tree, on) if on != _pv(tree)["tree"] else None)
    tree._view_btn, tree._tree_btn = vb, tb
    addr_lay.addWidget(vb)
    addr_lay.addWidget(tb)
