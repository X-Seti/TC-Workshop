#this belongs in apps/methods/panel_chrome.py - Version: 3
# X-Seti - November 17 2026 - TC Workshop - Worker / Dopus style panel chrome

"""
Panel chrome - counts bar, panel headers, breadcrumbs, tabs, path buttons, selection lines, drives.
"""

##Methods list -
# _fmt_size
# _is_dir

##class DirDelegate: -
# initStyleOption

##class PanelChrome: -
# __init__
# _build_side
# _count_text
# _crumbs
# _drive_buttons
# _apply_mode
# _fit
# _go
# _on_path
# _refresh
# _refresh_headers
# _sel_text
# _tab_changed
# _toggle_mode
# attach
# eventFilter
# set_enabled
# set_message

import os
import shutil
from typing import Dict, List

from PyQt6.QtCore import QEvent, QObject, Qt, QStorageInfo, QTimer
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QSizePolicy, QStyledItemDelegate,
                             QTabBar, QVBoxLayout, QWidget)

from apps.methods.wb_palette import wb_hex

RED = wb_hex(142)
BLUE = wb_hex(3)
GREY = "#aaaaaa"
PURPLE = "#880088"
HDR_CSS = (f"QHeaderView::section {{ color:#000000; background:{GREY}; padding:2px 4px; border:2px solid;"
           " border-color:#ffffff #555555 #555555 #ffffff; }")
TIP_CSS = "QToolTip { background:#ffffaa; color:#000000; border:1px solid #000000; padding:2px; }"
ORANGE = "#f0a030"
_SKIP_FS = {"tmpfs", "devtmpfs", "squashfs", "overlay", "efivarfs", "proc", "sysfs", "cgroup2", "ramfs"}
_DRIVE_COLOURS = [("#ffffff", "#000000"), ("#ff8800", "#000000"), (BLUE, "#ffffff"), ("#000000", "#ffffff"),
                  ("#cc3344", "#ffffff"), ("#44aa66", "#000000"), ("#ffee44", "#000000")]
_dir_cache: Dict[str, bool] = {}


def _is_dir(path) -> bool: #vers 1
    """Cached isdir for the delegate."""
    if not path:
        return False
    v = _dir_cache.get(path)
    if v is None:
        if len(_dir_cache) > 20000:
            _dir_cache.clear()
        v = _dir_cache[path] = os.path.isdir(path)
    return v


def _fmt_size(n: float) -> str: #vers 1
    """Bytes as B / KiB / MiB / GiB."""
    for u in ("B", "KiB", "MiB", "GiB", "TiB"):
        if n < 1024 or u == "TiB":
            return f"{int(n)} B" if u == "B" else f"{n:.1f} {u}"
        n /= 1024.0
    return f"{n:.1f} TiB"


class DirDelegate(QStyledItemDelegate): #vers 1
    """Folder names in blue, like Worker."""

    def initStyleOption(self, option, index): #vers 1
        super().initStyleOption(option, index)
        if index.column() == 0 and _is_dir(index.data(Qt.ItemDataRole.UserRole)):
            option.palette.setColor(QPalette.ColorRole.Text, QColor(BLUE))
            option.palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#000000"))


def _small(text, tip="", w=None, h=22) -> QPushButton:
    b = QPushButton(text)
    b.setToolTip(tip)
    b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    b.setStyleSheet("QPushButton { padding:0 3px; min-width:0; }")
    b.setFixedHeight(h)
    if w:
        b.setFixedWidth(w)
    return b


class PanelChrome(QObject): #vers 1
    """Adds the Worker / Dopus furniture around the twin panels; shown only when enabled."""

    def __init__(self, browser, host): #vers 1
        super().__init__(browser)
        self._b = browser
        self._host = host
        self._enabled = False
        self._widgets: List[QWidget] = []
        self._side: Dict[str, dict] = {}
        self._nav = False
        self._old_delegate = {}
        self._old_style = {}
        self._old_hdr = {}
        self._tick = QTimer(self)
        self._tick.setSingleShot(True)
        self._tick.setInterval(150)
        self._tick.timeout.connect(self._refresh)

    def attach(self): #vers 1
        """Build everything; call once the twin panels exist."""
        b = self._b
        lay = b.layout()
        self._msg = QLabel("OK")
        self._msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._msg.setStyleSheet("background:#ffffff; color:#000000; padding:2px;")
        self._counts = QLabel("")
        self._counts.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._counts.setStyleSheet(f"background:{BLUE}; color:#ffffff; padding:2px;")
        lay.insertWidget(0, self._counts)
        lay.insertWidget(0, self._msg)
        self._widgets += [self._msg, self._counts]
        for side in ("left", "right"):
            self._build_side(side)
        for side in ("left", "right"):
            self._go(side, None)
        self.set_enabled(False)

    def _build_side(self, side: str): #vers 1
        b = self._b
        panel = b._left_panel if side == "left" else b._right_panel
        lay = panel.layout()
        addr = b._left_addr if side == "left" else b._right_addr
        tree = b._side_tree(side)
        st = {"hist": [], "idx": -1, "tabs": [addr.text() or "/"], "widgets": []}
        self._side[side] = st

        addr_lay = lay.itemAt(0).layout()
        up = _small("..", "Parent folder", 26)
        back = _small("<", "Back", 22)
        fwd = _small(">", "Forward", 22)
        up.clicked.connect(lambda: self._go(side, os.path.dirname(addr.text().rstrip("/")) or "/"))
        back.clicked.connect(lambda: self._hist(side, -1))
        fwd.clicked.connect(lambda: self._hist(side, 1))
        addr_lay.insertWidget(1, up)
        addr_lay.insertWidget(2, back)
        addr_lay.insertWidget(4, fwd)
        st["widgets"] += [up, back, fwd]

        header = QLabel("")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        st["header"] = header
        crumbs = QWidget()
        cl = QHBoxLayout(crumbs)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(2)
        crumbs.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        crumbs.installEventFilter(self)
        st["crumbs"], st["crumb_lay"], st["addr"] = crumbs, cl, addr
        addr_lay.insertWidget(3, crumbs, 1)
        mode = _small("T", "Toggle path buttons / full text path", 22)
        mode.clicked.connect(lambda: self._toggle_mode(side))
        addr_lay.addWidget(mode)
        st["widgets"] += [crumbs, mode]
        trow = QWidget()
        tl = QHBoxLayout(trow)
        tl.setContentsMargins(2, 0, 2, 0)
        tl.setSpacing(2)
        plus = _small("+", "New tab at this folder", 22, 20)
        tabs = QTabBar()
        tabs.setTabsClosable(True)
        tabs.setExpanding(False)
        tabs.setDrawBase(False)
        tabs.addTab(os.path.basename(addr.text().rstrip("/")) or "/")
        plus.clicked.connect(lambda: self._new_tab(side))
        tabs.currentChanged.connect(lambda i: self._tab_changed(side, i))
        tabs.tabCloseRequested.connect(lambda i: self._close_tab(side, i))
        tl.addWidget(plus)
        tl.addWidget(tabs, 1)
        st["tabbar"], st["trow"] = tabs, trow
        lay.insertWidget(0, trow)
        lay.insertWidget(0, header)
        st["widgets"] += [header, trow]

        idx = lay.indexOf(tree)
        lay.removeWidget(tree)
        wrap = QWidget()
        h = QHBoxLayout(wrap)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(2)
        if side == "left":
            drives = QWidget()
            dl = QVBoxLayout(drives)
            dl.setContentsMargins(0, 0, 0, 0)
            dl.setSpacing(2)
            st["drives"], st["drive_lay"] = drives, dl
            h.addWidget(drives)
            st["widgets"].append(drives)
        h.addWidget(tree, 1)
        for txt, tip, fn in reversed((("P", "Parent folder", lambda: self._go(side, os.path.dirname(addr.text().rstrip("/")) or "/")),
                             ("R", "Root /", lambda: self._go(side, "/")),
                             ("H", "Home folder", lambda: self._go(side, os.path.expanduser("~"))),
                             ("A", "Select all", lambda: tree.selectAll()),
                             ("N", "Select none", lambda: tree.clearSelection()))):
            g = _small(txt, tip, 20, 18)
            g.clicked.connect(fn)
            tree.addScrollBarWidget(g, Qt.AlignmentFlag.AlignRight)
            st["widgets"].append(g)
        lay.insertWidget(idx, wrap, 1)

        info = QLabel("")
        info.setStyleSheet("padding:2px 4px;")
        lay.addWidget(info)
        st["info"] = info
        st["widgets"].append(info)

        addr.textChanged.connect(lambda _t, s=side: self._on_path(s))
        tree.itemSelectionChanged.connect(self._tick.start)
        tree.itemExpanded.connect(lambda *_: self._tick.start())
        tree.installEventFilter(self)
        tree.viewport().installEventFilter(self)
        self._widgets += st["widgets"]

    def eventFilter(self, obj, ev): #vers 2
        if ev.type() == QEvent.Type.Resize:
            for side, st in self._side.items():
                if obj is st["crumbs"]:
                    self._fit(side)
            return False
        if ev.type() == QEvent.Type.FocusIn or ev.type() == QEvent.Type.MouseButtonPress:
            for side in ("left", "right"):
                t = self._b._side_tree(side)
                if obj is t or obj is t.viewport():
                    self._b._active_tree = t
                    self._refresh_headers()
                    self._tick.start()
        return False

    def _active(self) -> str:
        t = getattr(self._b, "_active_tree", self._b.tree)
        return "left" if t is self._b.tree else "right"

    def _go(self, side: str, path): #vers 1
        """Navigate a panel; None just redraws."""
        if path:
            self._b._twin_navigate(path, side)
        self._on_path(side)

    def _hist(self, side: str, step: int): #vers 1
        st = self._side[side]
        i = st["idx"] + step
        if 0 <= i < len(st["hist"]):
            st["idx"] = i
            self._nav = True
            self._b._twin_navigate(st["hist"][i], side)
            self._nav = False
            self._on_path(side)

    def _on_path(self, side: str): #vers 1
        """Path changed: history, tab title, breadcrumbs, header."""
        st = self._side[side]
        path = self._b._side_path(side) or "/"
        if not self._nav and os.path.isdir(path) and (st["idx"] < 0 or st["hist"][st["idx"]] != path):
            st["hist"] = st["hist"][:st["idx"] + 1] + [path]
            st["idx"] = len(st["hist"]) - 1
        tb = st["tabbar"]
        i = tb.currentIndex()
        if i >= 0 and os.path.isdir(path) and not self._nav:
            st["tabs"][i] = path
            tb.setTabText(i, os.path.basename(path.rstrip("/")) or "/")
        self._crumbs(side)
        self._refresh_headers()
        self._tick.start()

    def _crumbs(self, side: str): #vers 1
        st = self._side[side]
        cl = st["crumb_lay"]
        while cl.count():
            w = cl.takeAt(0).widget()
            if w:
                w.deleteLater()
        path = self._b._side_path(side) or "/"
        parts = [p for p in path.split("/") if p]
        acc = ""
        items = [("/", "/")] + [(p, None) for p in parts]
        for n, (label, _x) in enumerate(items):
            if n > 0:
                acc += "/" + label
            target = acc or "/"
            last = n == len(items) - 1
            g = _small(label, target, None, 22)
            if last:
                g.setStyleSheet(f"QPushButton {{ background:{BLUE}; color:#ffffff; padding:0 3px; min-width:0; }}")
            g.clicked.connect(lambda _c=False, t=target, s=side: self._go(s, t))
            cl.addWidget(g)
        cl.addStretch()
        self._fit(side)

    def _fit(self, side: str): #vers 1
        """Hide the leftmost path buttons that do not fit; the current folder always shows."""
        st = self._side[side]
        cl = st["crumb_lay"]
        btns = [cl.itemAt(i).widget() for i in range(cl.count()) if cl.itemAt(i).widget() is not None]
        room = st["crumbs"].width()
        used = 0
        for g in reversed(btns):
            used += g.sizeHint().width() + 2
            g.setVisible(used <= room or g is btns[-1])

    def _toggle_mode(self, side: str): #vers 1
        """Switch both panels between path buttons and the text path."""
        cfg = self._host._bank._cfg
        cfg["path_text"] = not cfg.get("path_text", False)
        from apps.methods.button_bank import save_config
        save_config(cfg)
        for s in self._side:
            self._apply_mode(s)

    def _apply_mode(self, side: str): #vers 1
        st = self._side[side]
        text = (not self._enabled) or bool(self._host._bank._cfg.get("path_text", False))
        st["crumbs"].setVisible(not text)
        st["addr"].setVisible(text)
        if not text:
            self._fit(side)

    def _new_tab(self, side: str): #vers 1
        st = self._side[side]
        path = self._b._side_path(side) or "/"
        st["tabs"].append(path)
        self._nav = True
        st["tabbar"].addTab(os.path.basename(path.rstrip("/")) or "/")
        st["tabbar"].setCurrentIndex(len(st["tabs"]) - 1)
        self._nav = False

    def _close_tab(self, side: str, i: int): #vers 1
        st = self._side[side]
        if len(st["tabs"]) <= 1:
            return
        self._nav = True
        del st["tabs"][i]
        st["tabbar"].removeTab(i)
        self._nav = False
        self._tab_changed(side, st["tabbar"].currentIndex())

    def _tab_changed(self, side: str, i: int): #vers 1
        st = self._side[side]
        if self._nav or i < 0 or i >= len(st["tabs"]):
            return
        self._nav = True
        self._b._twin_navigate(st["tabs"][i], side)
        self._nav = False
        self._crumbs(side)
        self._refresh_headers()

    def _refresh_headers(self): #vers 1
        act = self._active()
        for side, st in self._side.items():
            path = self._b._side_path(side) or "/"
            try:
                u = shutil.disk_usage(path if os.path.isdir(path) else "/")
                free = f"{u.free / 2**30:.0f} GiB/{u.total / 2**30:.0f} GiB free"
            except OSError:
                free = ""
            on = side == act
            st["header"].setText(f"{'N' if on else ' '}   directory view - {free}")
            st["header"].setStyleSheet(
                f"background:{RED if on else GREY}; color:{'#ffffff' if on else '#000000'}; padding:2px;")

    def _sel_text(self, side: str) -> str: #vers 1
        tree = self._b._side_tree(side)
        sel = [i.data(0, Qt.ItemDataRole.UserRole) for i in tree.selectedItems()]
        sel = [p for p in sel if p]
        if not sel:
            return ""
        if len(sel) == 1:
            p = sel[0]
            try:
                n = os.lstat(p).st_size
            except OSError:
                n = 0
            return f"{os.path.basename(p)}: {'Dir' if _is_dir(p) else 'File'} ({n:,} bytes)"
        tot = 0
        for p in sel[:5000]:
            try:
                tot += os.lstat(p).st_size
            except OSError:
                pass
        return f"{len(sel)} selected ({tot:,} bytes)"

    def _count_text(self) -> str: #vers 1
        side = self._active()
        tree = self._b._side_tree(side)
        root = tree.topLevelItem(0)
        kids = [root.child(i) for i in range(min(root.childCount(), 20000))] if root is not None else []
        paths = [k.data(0, Qt.ItemDataRole.UserRole) for k in kids]
        paths = [p for p in paths if p]
        dirs = sum(1 for p in paths if _is_dir(p))
        files = len(paths) - dirs
        total = 0
        for p in paths:
            if not _is_dir(p):
                try:
                    total += os.lstat(p).st_size
                except OSError:
                    pass
        sel = [i.data(0, Qt.ItemDataRole.UserRole) for i in tree.selectedItems()]
        sel = [p for p in sel if p]
        sd = sum(1 for p in sel if _is_dir(p))
        sf = len(sel) - sd
        sb = 0
        for p in sel:
            if not _is_dir(p):
                try:
                    sb += os.lstat(p).st_size
                except OSError:
                    pass
        return (f"[Files {sf} / {files}  ] [Dirs {sd} / {dirs}  ] "
                f"[Bytes {sb:,} / {total:,}  ( {_fmt_size(sb)} / {_fmt_size(total)} )]")

    def _refresh(self): #vers 1
        """Counts bar, selection lines, drive buttons."""
        if not self._enabled:
            return
        self._counts.setText(self._count_text())
        for side, st in self._side.items():
            st["info"].setText(self._sel_text(side))
        self._drive_buttons()

    def _drive_buttons(self): #vers 1
        st = self._side.get("left")
        if st is None or "drive_lay" not in st:
            return
        dl = st["drive_lay"]
        sig = tuple(v.rootPath() for v in QStorageInfo.mountedVolumes())
        if st.get("drive_sig") == sig:
            return
        st["drive_sig"] = sig
        while dl.count():
            w = dl.takeAt(0).widget()
            if w:
                w.deleteLater()
        n = 0
        for v in QStorageInfo.mountedVolumes():
            root = v.rootPath()
            fs = bytes(v.fileSystemType()).decode(errors="ignore")
            if not (v.isValid() and v.isReady()) or fs in _SKIP_FS or root.startswith(("/proc", "/sys", "/dev", "/boot", "/var", "/snap")):
                continue
            name = v.displayName() or os.path.basename(root.rstrip("/")) or "/"
            if root == "/":
                name = "/"
            bg, fg = _DRIVE_COLOURS[n % len(_DRIVE_COLOURS)]
            g = _small(name[:9], f"{root}  ({fs})", 70, 24)
            g.setStyleSheet(f"QPushButton {{ background:{bg}; color:{fg}; font-weight:bold; padding:0 3px; min-width:0; }}")
            g.clicked.connect(lambda _c=False, r=root: self._go(self._active(), r))
            dl.addWidget(g)
            n += 1
            if n >= 12:
                break
        if n == 0:
            for name, root in (("/", "/"), ("Home", os.path.expanduser("~"))):
                g = _small(name, root, 70, 24)
                g.clicked.connect(lambda _c=False, r=root: self._go(self._active(), r))
                dl.addWidget(g)
        dl.addStretch()

    def set_message(self, msg: str): #vers 1
        """Dopus style message line."""
        if hasattr(self, "_msg"):
            self._msg.setText(msg)

    def set_enabled(self, on: bool): #vers 1
        """Show or hide all chrome; list colours follow."""
        self._enabled = bool(on)
        for w in self._widgets:
            w.setVisible(self._enabled)
        for side in self._side:
            self._apply_mode(side)
        for side in ("left", "right"):
            tree = self._b._side_tree(side)
            if tree is None:
                continue
            if on and side not in self._old_delegate:
                self._old_delegate[side] = tree.itemDelegate()
                self._old_style[side] = tree.styleSheet()
                tree.setItemDelegate(DirDelegate(tree))
                tree.setStyleSheet(tree.styleSheet() + f"QTreeWidget::item:selected {{ background:{ORANGE}; color:#000000; }}"
)
                self._old_hdr[side] = tree.header().styleSheet()
                tree.header().setStyleSheet(HDR_CSS)
                self._old_hbar = tree.horizontalScrollBarPolicy()
                tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
            elif not on and side in self._old_delegate:
                tree.setItemDelegate(self._old_delegate.pop(side))
                tree.setStyleSheet(self._old_style.pop(side))
                tree.header().setStyleSheet(self._old_hdr.pop(side, ""))
                tree.setHorizontalScrollBarPolicy(getattr(self, "_old_hbar", Qt.ScrollBarPolicy.ScrollBarAsNeeded))
            tree.viewport().update()
        if on and not hasattr(self, "_old_host_style"):
            self._old_host_style = self._host.styleSheet()
            self._host.setStyleSheet(self._old_host_style + TIP_CSS)
        elif not on and hasattr(self, "_old_host_style"):
            self._host.setStyleSheet(self._old_host_style)
            del self._old_host_style
        sb = getattr(self._host, "_status_bar", None)
        if sb is not None:
            sb.setStyleSheet(f"padding:2px 6px; background:{PURPLE}; color:#ffffff;" if on else "padding:2px 6px;")
        if on:
            self._refresh_headers()
            self._tick.start()
