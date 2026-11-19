#this belongs in apps/methods/panel_chrome.py - Version: 9
# X-Seti - November 17 2026 - TC Workshop - Worker / Dopus style panel chrome

"""
Panel chrome - counts bar, panel headers, breadcrumbs, tabs, path buttons, selection lines, drives.
"""

##Methods list -
# _save_session
# _save_open_folders
# restore_session
# nav
# _fmt_size
# _is_dir

##class HeaderPaint: -
# eventFilter
# paintEvent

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
# _del_tabset
# _disk_back
# _disk_new
# _disk_pack
# _disk_ready
# _opened_disk
# _drop
# _foot_text
# _grab
# _go
# recolour
# set_info
# set_thumbs
# _load_tabset
# _nav_menu
# _save_tabset
# _set_sync
# _snap
# _sync_other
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

from PyQt6.QtCore import QEvent, QObject, QRect, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import (QFileDialog, QHBoxLayout, QInputDialog, QLabel, QMenu, QMessageBox, QPushButton, QSizePolicy, QStyledItemDelegate,
                             QTabBar, QTreeWidgetItemIterator, QVBoxLayout, QWidget)

from apps.methods import amiga_info, drive_list, wb_palette, filetypes, folder_state, nav_store, pane_views, snapshot, thumbs
from apps.methods.wb_palette import wb_hex

RED = wb_hex(142)
BLUE = wb_hex(3)
GREY = "#aaaaaa"
PURPLE = "#880088"
HDR_CSS = (f"QHeaderView::section {{ color:#000000; background:{GREY}; padding:2px 4px; border:2px solid;"
           " border-color:#ffffff #555555 #555555 #ffffff; }")
TIP_CSS = "QToolTip { background:#ffffaa; color:#000000; border:1px solid #000000; padding:2px; }"
ORANGE = "#f0a030"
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



class HeaderPaint(QWidget): #vers 1
    """Transparent overlay: draws header cells and text, stylesheet-independent."""
    def __init__(self, tree):
        super().__init__(tree.header())
        self._t = tree
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        h = tree.header()
        h.installEventFilter(self)
        h.sectionResized.connect(lambda *_: self.update())
        h.sectionMoved.connect(lambda *_: self.update())
        tree.horizontalScrollBar().valueChanged.connect(lambda *_: self.update())
        self.setGeometry(h.rect())
        self.raise_()

    def eventFilter(self, o, e):
        if e.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self.setGeometry(o.rect())
            self.raise_()
        return False

    def paintEvent(self, ev):
        from PyQt6.QtGui import QPainter, QColor
        h = self._t.header()
        it = self._t.headerItem()
        p = QPainter(self)
        p.setFont(h.font())
        for i in range(h.count()):
            if h.isSectionHidden(i):
                continue
            x, w = h.sectionViewportPosition(i), h.sectionSize(i)
            r = QRect(x, 0, w, self.height())
            p.fillRect(r, QColor(GREY))
            p.setPen(QColor("#ffffff"))
            p.drawLine(r.left(), r.top(), r.right(), r.top())
            p.drawLine(r.left(), r.top(), r.left(), r.bottom())
            p.setPen(QColor("#555555"))
            p.drawLine(r.left(), r.bottom(), r.right(), r.bottom())
            p.drawLine(r.right(), r.top(), r.right(), r.bottom())
            p.setPen(QColor("#000000"))
            p.drawText(r.adjusted(5, 0, -3, 0), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                       it.text(i) if it is not None else "")
        p.end()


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
        self._syncing = False
        self._info = False
        self._restored = False
        self._thumbs = False
        self._thumb_px = 48
        self._sync = bool(nav_store.load().get("sync"))
        self._old_delegate = {}
        self._old_style = {}
        self._old_hdr = {}
        self._hp = {}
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
        st = {"hist": [], "idx": -1, "tabs": [addr.text() or "/"], "tview": [{}], "cur": 0, "widgets": []}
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
        nav = _small("B", "Bookmarks, recent folders, tab sets, panel sync", 22)
        nav.clicked.connect(lambda: self._nav_menu(side, nav))
        addr_lay.addWidget(nav)
        st["widgets"] += [crumbs, mode, nav]
        pane_views.add_buttons(b, tree, addr_lay, _small)
        if side == "left":
            self._dir_toggle(addr_lay)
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
        pane_views.attach(b, tree, h)
        st["corner"] = []
        for icon, tip, fn in reversed((("get_up_icon", "Parent folder", lambda: self._go(side, os.path.dirname(addr.text().rstrip("/")) or "/")),
                             ("folder_icon", "Root /", lambda: self._go(side, "/")),
                             ("get_home_icon", "Home folder", lambda: self._go(side, os.path.expanduser("~"))),
                             ("hex_select_all_icon", "Select all", lambda: tree.selectAll()),
                             ("select_none_icon", "Select none", lambda: tree.clearSelection()))):
            g = _small("", tip, 20, 18)
            g.clicked.connect(fn)
            st["corner"].append((g, icon))
            tree.addScrollBarWidget(g, Qt.AlignmentFlag.AlignRight)
        tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.recolour()
        lay.insertWidget(idx, wrap, 1)

        info = QLabel("")
        info.setStyleSheet("padding:2px 4px;")
        lay.addWidget(info)
        st["info"] = info
        st["widgets"].append(info)
        foot = QLabel("")
        foot.setStyleSheet("padding:1px 4px;")
        lay.addWidget(foot)
        st["foot"] = foot

        addr.textChanged.connect(lambda _t, s=side: self._on_path(s))
        tree.itemSelectionChanged.connect(self._tick.start)
        tree.itemExpanded.connect(lambda *_: self._tick.start())
        tree.installEventFilter(self)
        tree.viewport().installEventFilter(self)
        tree._overlay.installEventFilter(self)
        tree._overlay.viewport().installEventFilter(self)
        self._widgets += st["widgets"]

    def eventFilter(self, obj, ev): #vers 3
        if ev.type() == QEvent.Type.Resize:
            for side, st in self._side.items():
                if obj is st["crumbs"]:
                    self._fit(side)
            return False
        if ev.type() == QEvent.Type.FocusIn or ev.type() == QEvent.Type.MouseButtonPress:
            for side in ("left", "right"):
                t = self._b._side_tree(side)
                ov = getattr(t, "_overlay", None)
                if obj is t or obj is t.viewport() or (ov is not None and (obj is ov or obj is ov.viewport())):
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

    def _on_path(self, side: str): #vers 2
        """Path changed: history, tab title, breadcrumbs, header."""
        st = self._side[side]
        path = self._b._side_path(side) or "/"
        prev = st.get("last")
        tree = self._b._side_tree(side)
        if prev and prev != path and os.path.isdir(prev) and tree is not None and tree.topLevelItemCount():
            folder_state.put(prev, **folder_state.capture(tree))
        if not self._nav and os.path.isdir(path) and (st["idx"] < 0 or st["hist"][st["idx"]] != path):
            st["hist"] = st["hist"][:st["idx"] + 1] + [path]
            st["idx"] = len(st["hist"]) - 1
        tb = st["tabbar"]
        i = tb.currentIndex()
        if i >= 0 and os.path.isdir(path) and not self._nav:
            st["tabs"][i] = path
            tb.setTabText(i, os.path.basename(path.rstrip("/")) or "/")
        if not self._nav and os.path.isdir(path):
            nav_store.add_recent(path)
            self._sync_other(side, st)
        st["last"] = path
        if os.path.isdir(path):
            snapshot.apply(self._b._side_tree(side), path)
            saved = folder_state.get(path)
            if saved.get("open") or saved.get("sel") or saved.get("scroll"):
                QTimer.singleShot(150, lambda t=self._b._side_tree(side), sv=saved: folder_state.restore(self._b, t, sv))
            self._save_session()
        self._crumbs(side)
        self._refresh_headers()
        self._tick.start()

    def _sync_other(self, side: str, st: dict): #vers 1
        """Panel sync: the other panel follows folder steps in or out."""
        if not self._sync or self._syncing:
            return
        old, new = st.get("last"), self._b._side_path(side)
        if not old or not new or old == new:
            return
        other = "right" if side == "left" else "left"
        op = self._b._side_path(other)
        if new.startswith(old.rstrip("/") + "/"):
            tgt = os.path.join(op, new[len(old.rstrip("/")) + 1:])
        elif old.startswith(new.rstrip("/") + "/"):
            tgt = os.path.dirname(op.rstrip("/")) or "/"
        else:
            return
        if os.path.isdir(tgt):
            self._syncing = True
            self._b._twin_navigate(tgt, other)
            self._syncing = False

    def _nav_menu(self, side: str, btn): #vers 1
        """Menu: bookmarks, recent folders, tab sets, sync."""
        d = nav_store.load()
        m = QMenu(self._b)
        here = self._b._side_path(side) or "/"
        m.addAction("Add bookmark here", lambda: (nav_store.add_bookmark(here), self._drive_buttons(True)))
        bm = m.addMenu("Bookmarks")
        for b in d["bookmarks"]:
            bm.addAction(b["path"], lambda _c=False, p=b["path"]: self._go(side, p))
        rm = m.addMenu("Remove bookmark")
        for b in d["bookmarks"]:
            rm.addAction(b["path"], lambda _c=False, p=b["path"]: (nav_store.remove_bookmark(p), self._drive_buttons(True)))
        rc = m.addMenu("Recent folders")
        for p in d["recent"]:
            rc.addAction(p, lambda _c=False, p=p: self._go(side, p))
        m.addSeparator()
        m.addAction("Save tab set...", self._save_tabset)
        ts = m.addMenu("Load tab set")
        for n in d["tabsets"]:
            ts.addAction(n, lambda _c=False, n=n: self._load_tabset(n))
        td = m.addMenu("Delete tab set")
        for n in d["tabsets"]:
            td.addAction(n, lambda _c=False, n=n: self._del_tabset(n))
        m.addSeparator()
        snap = m.addMenu("Snapshot")
        snap.addAction("Snapshot this folder (columns)", lambda: self._snap(side, True))
        fg = snap.addAction("Forget snapshot of this folder", lambda: self._snap(side, False))
        fg.setEnabled(snapshot.has(here))
        dk = m.addMenu("Disk images")
        dk.addAction("New blank ADF...", lambda: self._disk_new(side))
        dk.addAction("Pack this folder to ADF...", lambda: self._disk_pack(side))
        wb = dk.addAction("Write opened disk back", lambda: self._disk_back(side))
        wb.setEnabled(self._opened_disk(side) is not None)
        pm = m.addMenu("Icon palette (classic .info)")
        for key, label in wb_palette.NAMES.items():
            act = pm.addAction(label, lambda _c=False, k=key: self._set_palette(k))
            act.setCheckable(True)
            act.setChecked(wb_palette.current_name() == key)
        m.addAction("Icon window for this folder", lambda: self._host._icon_window(here))
        m.addAction("File types...", lambda: filetypes.edit_dialog(self._b))
        m.addSeparator()
        a = m.addAction("Panel sync")
        a.setCheckable(True)
        a.setChecked(self._sync)
        a.toggled.connect(self._set_sync)
        m.exec(btn.mapToGlobal(btn.rect().bottomLeft()))

    def _snap(self, side: str, save: bool): #vers 1
        """Snapshot or forget the panel's folder."""
        path = self._b._side_path(side)
        if save:
            snapshot.save_tree(self._b._side_tree(side), path)
        else:
            snapshot.forget(path)
        self.set_message("Snapshot " + ("saved" if save else "forgotten"))

    def _opened_disk(self, side: str): #vers 1
        """Opened ADF whose extracted folder holds this panel's folder, or None."""
        here = os.path.realpath(self._b._side_path(side) or "/")
        for it in getattr(self._b, "_opened_items", []):
            if it.get("image", "").lower().endswith(".adf") and \
                    (here == os.path.realpath(it["path"]) or here.startswith(os.path.realpath(it["path"]) + os.sep)):
                return it
        return None

    def _disk_ready(self) -> bool: #vers 1
        from apps.methods import adf_write
        if adf_write.available():
            return True
        QMessageBox.warning(self._b, "Disk images", "Writing ADF needs the amitools package.\nRun: pip install amitools")
        return False

    def _disk_new(self, side: str): #vers 1
        """Create an empty ADF in the panel's folder."""
        if not self._disk_ready():
            return
        from apps.methods import adf_write
        here = self._b._side_path(side) or os.path.expanduser("~")
        out, _ = QFileDialog.getSaveFileName(self._b, "New ADF", os.path.join(here, "blank.adf"), "ADF (*.adf)")
        if not out:
            return
        name, ok = QInputDialog.getText(self._b, "New ADF", "Disk name", text=os.path.splitext(os.path.basename(out))[0])
        if ok and name.strip():
            try:
                adf_write.create_blank(out, name.strip())
            except Exception as e:
                QMessageBox.warning(self._b, "New ADF", str(e))
            self._b._refresh_all_panels()

    def _disk_pack(self, side: str): #vers 1
        """Pack the panel's folder into an ADF next to it."""
        if not self._disk_ready():
            return
        from apps.methods import adf_write
        folder = self._b._side_path(side)
        if not os.path.isdir(folder):
            return
        out, _ = QFileDialog.getSaveFileName(self._b, "Pack to ADF", folder.rstrip(os.sep) + ".adf", "ADF (*.adf)")
        if out:
            try:
                adf_write.pack_folder(folder, out)
            except Exception as e:
                QMessageBox.warning(self._b, "Pack to ADF", str(e))
            self._b._refresh_all_panels()

    def _disk_back(self, side: str): #vers 1
        """Write the opened (extracted) disk back into its ADF image."""
        it = self._opened_disk(side)
        if it is None or not self._disk_ready():
            return
        from apps.methods import adf_write
        if QMessageBox.question(self._b, "Write back", f"Write changes into {os.path.basename(it['image'])}?\n"
                                "The old image is kept as .bak.") != QMessageBox.StandardButton.Yes:
            return
        try:
            adf_write.write_back(it["path"], it["image"])
            self.set_message("Disk written")
        except Exception as e:
            QMessageBox.warning(self._b, "Write back", str(e))

    def _dir_toggle(self, addr_lay): #vers 1
        """One arrow right of the Go button; click flips copy direction."""
        from apps.methods.imgfactory_svg_icons import get_arrow_left_icon, get_arrow_right_icon
        go = next((addr_lay.itemAt(i).widget() for i in range(addr_lay.count())
                   if addr_lay.itemAt(i).widget() is not None and addr_lay.itemAt(i).widget().toolTip() == "Go"), None)
        b = self._b
        b._copy_forward = True
        t = _small("", "Copy direction: first panel to second (click to flip)", 24)
        b._tag_icon(t, get_arrow_right_icon, 16)

        def flip():
            b._copy_forward = not b._copy_forward
            b._tag_icon(t, get_arrow_right_icon if b._copy_forward else get_arrow_left_icon, 16)
            t.setToolTip("Copy direction: " + ("first panel to second" if b._copy_forward else "second panel to first")
                         + " (click to flip)")
        t.clicked.connect(flip)
        addr_lay.insertWidget(addr_lay.indexOf(go) + 1 if go is not None else addr_lay.count(), t)

    def _set_sync(self, on: bool): #vers 1
        self._sync = bool(on)
        d = nav_store.load()
        d["sync"] = self._sync
        nav_store.save(d)
        self.set_message("Panel sync " + ("on" if on else "off"))

    def _save_tabset(self): #vers 1
        name, ok = QInputDialog.getText(self._b, "Tab set", "Name")
        if ok and name.strip():
            nav_store.save_tabset(name.strip(), self._side["left"]["tabs"], self._side["right"]["tabs"])
            self.set_message(f"Saved tab set {name.strip()}")

    def _del_tabset(self, name: str): #vers 1
        d = nav_store.load()
        d["tabsets"].pop(name, None)
        nav_store.save(d)

    def _load_tabset(self, name: str): #vers 1
        """Replace the tabs of both panels."""
        ts = nav_store.load()["tabsets"].get(name)
        if not ts:
            return
        for side in ("left", "right"):
            st = self._side[side]
            paths = [p for p in ts.get(side, []) if os.path.isdir(p)] or ["/"]
            self._nav = True
            while st["tabbar"].count():
                st["tabbar"].removeTab(0)
            st["tabs"] = list(paths)
            st["tview"] = [{} for _ in paths]
            st["cur"] = 0
            for p in paths:
                st["tabbar"].addTab(os.path.basename(p.rstrip("/")) or "/")
            st["tabbar"].setCurrentIndex(0)
            self._b._twin_navigate(paths[0], side)
            self._nav = False
            self._crumbs(side)
            self._refresh_headers()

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

    def _new_tab(self, side: str, path=None): #vers 2
        """New tab at the pane's folder, or at path."""
        st = self._side[side]
        path = path or self._b._side_path(side) or "/"
        self._grab(side)
        st["tabs"].append(path)
        st["tview"].append({})
        self._nav = True
        st["tabbar"].addTab(os.path.basename(path.rstrip("/")) or "/")
        st["tabbar"].setCurrentIndex(len(st["tabs"]) - 1)
        st["cur"] = len(st["tabs"]) - 1
        self._nav = False
        if path != self._b._side_path(side):
            self._b._twin_navigate(path, side)
        self._on_path(side)

    def nav(self, kind: str): #vers 1
        """Ribbon back, forward, up, home act on the active pane only."""
        side = self._active()
        if kind in ("back", "forward"):
            self._hist(side, -1 if kind == "back" else 1)
        elif kind == "up":
            self._go(side, os.path.dirname((self._b._side_path(side) or "/").rstrip("/")) or "/")
        else:
            self._go(side, os.path.expanduser("~"))

    def _save_session(self): #vers 2
        """Tabs and current tab of both panes (after the last session was reopened)."""
        if not self._restored:
            return
        folder_state.save_session({sd: {"tabs": st["tabs"], "cur": max(0, st.get("cur", 0))}
                                   for sd, st in self._side.items()})

    def _save_open_folders(self): #vers 1
        """View state of both current folders (on exit)."""
        for sd, st in self._side.items():
            path, tree = self._b._side_path(sd), self._b._side_tree(sd)
            if path and os.path.isdir(path) and tree is not None and tree.topLevelItemCount():
                folder_state.put(path, **folder_state.capture(tree))

    def restore_session(self): #vers 2
        """Reopen the tabs and folders of the last session."""
        sess = folder_state.load_session()
        self._restored = False
        for sd, st in self._side.items():
            tabs = [t for t in sess.get(sd, {}).get("tabs", []) if os.path.isdir(t)]
            if not tabs:
                continue
            cur = min(max(0, sess[sd].get("cur", 0)), len(tabs) - 1)
            self._nav = True
            tb = st["tabbar"]
            while tb.count():
                tb.removeTab(0)
            for t in tabs:
                tb.addTab(os.path.basename(t.rstrip("/")) or "/")
            st["tabs"], st["tview"], st["cur"] = tabs, [{} for _ in tabs], cur
            tb.setCurrentIndex(cur)
            self._nav = False
            self._b._twin_navigate(tabs[cur], sd)
            self._on_path(sd)
        self._restored = True
        self._save_session()

    def _close_tab(self, side: str, i: int): #vers 1
        st = self._side[side]
        if len(st["tabs"]) <= 1:
            return
        self._nav = True
        del st["tabs"][i]
        del st["tview"][i]
        st["tabbar"].removeTab(i)
        self._nav = False
        st["cur"] = -1
        self._tab_changed(side, st["tabbar"].currentIndex())

    def _tab_changed(self, side: str, i: int): #vers 1
        st = self._side[side]
        if self._nav or i < 0 or i >= len(st["tabs"]):
            return
        self._grab(side)
        self._nav = True
        self._b._twin_navigate(st["tabs"][i], side)
        self._nav = False
        st["cur"] = i
        self._drop(side, st["tview"][i])
        self._crumbs(side)
        self._refresh_headers()

    def _grab(self, side: str): #vers 1
        """Remember sort, selection and scroll of the tab being left."""
        st = self._side[side]
        i = st.get("cur", -1)
        if not 0 <= i < len(st["tview"]):
            return
        tree = self._b._side_tree(side)
        h = tree.header()
        st["tview"][i] = {
            "sort": (h.sortIndicatorSection(), h.sortIndicatorOrder()) if h.isSortIndicatorShown() else None,
            "sel": [it.data(0, Qt.ItemDataRole.UserRole) for it in tree.selectedItems()],
            "scroll": tree.verticalScrollBar().value()}

    def _drop(self, side: str, v: dict): #vers 1
        """Restore sort, selection and scroll of a tab."""
        if not v:
            return
        tree = self._b._side_tree(side)
        if v.get("sort"):
            tree.sortByColumn(*v["sort"])
        want = set(v.get("sel") or [])
        if want:
            tree.clearSelection()
            walk = QTreeWidgetItemIterator(tree)
            while walk.value():
                if walk.value().data(0, Qt.ItemDataRole.UserRole) in want:
                    walk.value().setSelected(True)
                walk += 1
        tree.verticalScrollBar().setValue(v.get("scroll", 0))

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
        sel = [i.data(0, Qt.ItemDataRole.UserRole) for i in tree.selectedItems() if not i.isHidden()]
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
        sel = [i.data(0, Qt.ItemDataRole.UserRole) for i in tree.selectedItems() if not i.isHidden()]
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

    def _foot_text(self): #vers 1
        """Bottom line of each pane: size, used and free space of its drive."""
        for side, st in self._side.items():
            path = self._b._side_path(side) or "/"
            try:
                u = shutil.disk_usage(path if os.path.isdir(path) else "/")
                st["foot"].setText(f"Size {_fmt_size(u.total)}   Used {_fmt_size(u.used)}   "
                                   f"Free {_fmt_size(u.free)} ({u.free * 100 // max(u.total, 1)}%)")
            except OSError:
                st["foot"].setText("")

    def _refresh(self): #vers 2
        """Counts bar, selection lines, drive buttons, .info icons."""
        for side in self._side:
            tree = self._b._side_tree(side)
            if tree is not None and self._info:
                amiga_info.apply_icons(tree)
                amiga_info.install_mates(tree)
            if tree is not None:
                from apps.methods import kde_look
                if kde_look.config()["icons"]:
                    kde_look.apply_icons(tree)
            if tree is not None and self._thumbs:
                if thumbs.apply_thumbs(tree, self._thumb_px):
                    self._tick.start()
        self._foot_text()
        if not self._enabled:
            return
        self._counts.setText(self._count_text())
        for side, st in self._side.items():
            st["info"].setText(self._sel_text(side))
        self._drive_buttons()

    def set_thumbs(self, on: bool, px: int = 48): #vers 1
        """Show or hide image thumbnails in the lists."""
        self._thumbs, self._thumb_px = bool(on), int(px)
        for side in self._side:
            tree = self._b._side_tree(side)
            if tree is not None:
                thumbs.apply_thumbs(tree, self._thumb_px) if self._thumbs else thumbs.restore_thumbs(tree)
        if self._thumbs:
            self._tick.start()

    def set_info(self, on: bool): #vers 1
        """Show or hide .info icons in the lists."""
        self._info = bool(on)
        self._b.info_pairs = self._info
        for side in self._side:
            tree = self._b._side_tree(side)
            if tree is not None:
                if self._info:
                    amiga_info.apply_icons(tree)
                    amiga_info.install_mates(tree)
                else:
                    amiga_info.restore_icons(tree)
                    amiga_info.uninstall_mates(tree)

    def _set_palette(self, key: str): #vers 1
        """Choose the classic .info palette and redraw the icons."""
        wb_palette.choose(key)
        if self._info:
            self.set_info(False)
            self.set_info(True)
        self.set_message("Icon palette: " + wb_palette.NAMES[key])

    def recolour(self): #vers 1
        """Corner button SVG icons take the button text colour."""
        for st in self._side.values():
            for g, name in st.get("corner", []):
                col = g.palette().buttonText().color().name()
                try:
                    from apps.methods.imgfactory_svg_icons import SVGIconFactory
                    g.setIcon(getattr(SVGIconFactory, name)(12, col))
                    g.setIconSize(QSize(12, 12))
                except Exception:
                    pass

    def _drive_buttons(self, force=False): #vers 3
        """Left drive column (only when the button bank is hidden)."""
        st = self._side.get("left")
        if st is None or "drive_lay" not in st:
            return
        bank = getattr(self._host, "_bank", None)
        st["drives"].setVisible(self._enabled and not (bank is not None and bank.isVisibleTo(self._host)))
        dl = st["drive_lay"]
        ents = drive_list.entries()
        sig = tuple(e[1] for e in ents)
        if st.get("drive_sig") == sig and not force:
            return
        st["drive_sig"] = sig
        while dl.count():
            w = dl.takeAt(0).widget()
            if w:
                w.deleteLater()
        n = 0
        for label, root, tip, kind in ents:
            g = _small(label, tip, 70, 24)
            if kind == "mark":
                bg, fg = PURPLE, "#ffffff"
            else:
                bg, fg = _DRIVE_COLOURS[n % len(_DRIVE_COLOURS)]
                n += 1
            g.setStyleSheet(f"QPushButton {{ background:{bg}; color:{fg}; font-weight:bold; padding:0 3px; min-width:0; }}")
            g.clicked.connect(lambda _c=False, r=root: self._go(self._active(), r))
            if kind == "mark":
                g.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                g.customContextMenuRequested.connect(lambda _p, r=root, w=g: drive_list.mark_menu(w, r, lambda: self._drive_buttons(True)))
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
                self._hp[side] = HeaderPaint(tree)
                self._hp[side].show()
            elif not on and side in self._old_delegate:
                tree.setItemDelegate(self._old_delegate.pop(side))
                tree.setStyleSheet(self._old_style.pop(side))
                tree.header().setStyleSheet(self._old_hdr.pop(side, ""))
                hp = self._hp.pop(side, None)
                if hp is not None:
                    hp.hide()
                    hp.deleteLater()
            tree.viewport().update()
        ss = self._host.styleSheet()
        if on and TIP_CSS not in ss:
            self._host.setStyleSheet(ss + TIP_CSS)
        elif not on and TIP_CSS in ss:
            self._host.setStyleSheet(ss.replace(TIP_CSS, ""))
        sb = getattr(self._host, "_status_bar", None)
        if sb is not None:
            sb.setStyleSheet(f"padding:2px 6px; background:{PURPLE}; color:#ffffff;" if on else "padding:2px 6px;")
        self._drive_buttons(True)
        if on:
            self._refresh_headers()
            self._tick.start()
