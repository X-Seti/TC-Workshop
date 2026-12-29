#this belongs in apps/methods/button_bank.py - Version: 7
# X-Seti - November 17 2026 - TC Workshop - Amiga Style button bank

"""
Amiga Style button bank - Directory Opus style coloured buttons under the twin panels.
"""

##Methods list -
# _active_side
# _btn
# _contrast
# _other
# _selected
# default_config
# grid_size
# pick_colour
# load_config
# resize_grid
# run_action
# save_config

##class WBPaletteDialog: -
# __init__
# _custom
# _choose

##class BankStyle: -
# amiga_css

##class BankButton: -
# paintEvent

##class ButtonBank: -
# __init__
# _bar_colour
# _click
# _edit
# _help
# _rebuild
# _size
# _switch_bank
# apply_config
# eventFilter

##class SlotButton: -
# __init__
# dragEnterEvent
# dropEvent
# mouseMoveEvent
# mousePressEvent

##class ButtonConfigDialog: -
# __init__
# _moved
# _build_grid
# _buttons
# _clear_button
# _del_bank
# _load_slot
# _new_bank
# _next_bank
# _paint_swatches
# _pick_colour
# _save_slot
# _select
# _swap
# accept
# config

import json
import os
import shlex
from pathlib import Path

from PyQt6.QtCore import QEvent, QMimeData, QPoint, QProcess, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QDrag, QFontMetrics, QPainter, QPolygon
from apps.methods.wb_palette import WB39, wb_hex
from PyQt6.QtWidgets import (QColorDialog, QComboBox, QDialog, QGridLayout, QHBoxLayout,
                             QFrame, QInputDialog, QLabel, QScrollArea, QLineEdit, QMessageBox, QPushButton, QSizePolicy,
                             QVBoxLayout, QWidget)

_DRIVE_PENS = [("#ffffff", "#000000"), ("#ff8800", "#000000"), ("#0055aa", "#ffffff"), ("#000000", "#ffffff"),
               ("#cc3344", "#ffffff"), ("#44aa66", "#000000"), ("#ffee44", "#000000")]
COLS = 6          # default grid
ROWS = 4
CONFIG_PATH = Path.home() / ".config" / "TC-Workshop" / "button_bank.json"

# id -> label shown in the config dialog
ACTIONS = {
    "": "(none)", "all": "Select all", "none": "Select none", "copy": "Copy to other panel",
    "copyback": "Copy from other panel", "move": "Move to other panel", "delete": "Delete",
    "rename": "Rename", "mkdir": "Make folder", "parent": "Parent folder", "root": "Root /",
    "home": "Home folder", "info": "Properties", "refresh": "Refresh", "search": "Search",
    "open": "Open archive / image", "eject": "Eject", "archive": "Pack into other panel", "unpack": "Unpack into other panel", "mirror": "Mirror",
    "clone": "Clone", "connect": "Connect to computer", "phone": "Open phone", "dry": "Dry run toggle",
    "verify": "Verify toggle", "compare": "Compare panels", "bulkrename": "Bulk rename",
    "checksum": "Checksum / verify", "dupes": "Find duplicates", "splitjoin": "Split / join file",
    "chmod": "Touch / chmod", "imgpeek": "IMG contents", "install": "Install to other panel (backup)",
    "rotl": "Rotate image left", "rotr": "Rotate image right", "flipx": "Flip image horizontal",
    "flipy": "Flip image vertical", "topng": "Convert image to PNG", "tojpg": "Convert image to JPG",
    "tobmp": "Convert image to BMP", "wallpaper": "Set as desktop background", "moveup": "Move to ../",
    "txdws": "Open in TXD Workshop", "colws": "Open in COL Workshop", "modelws": "Open in Model Workshop",
    "restore": "Undo last install", "macro": "Macro: actions split by ; (! = shell)", "cmd": "Run command ({F} file, {D} folder)",
}

FILE_ACTIONS = {"compare": "compare_panels", "bulkrename": "bulk_rename", "checksum": "checksum",
                "dupes": "find_duplicates", "splitjoin": "split_join", "chmod": "chmod_touch"}


IMAGE_RUN = {"rotl": ("rot", "ccw"), "rotr": ("rot", "cw"), "flipx": ("rot", "flipx"), "flipy": ("rot", "flipy"),
             "topng": ("conv", "png"), "tojpg": ("conv", "jpg"), "tobmp": ("conv", "bmp"),
             "wallpaper": ("", ""), "moveup": ("", "")}

ACTION_ICONS = {
    "all": "hex_select_all_icon", "none": "select_none_icon", "copy": "copy_icon", "copyback": "copy_icon",
    "move": "export_icon", "delete": "delete_icon", "rename": "get_rename_icon", "mkdir": "get_new_folder_icon",
    "parent": "get_up_icon", "root": "folder_icon", "home": "get_home_icon", "info": "info_icon",
    "refresh": "get_refresh_icon", "search": "search_icon", "open": "open_icon", "eject": "eject_drive_icon",
    "archive": "compress_icon", "unpack": "package_icon", "mirror": "mirror_icon", "clone": "duplicate_icon", "connect": "get_link_icon", "phone": "phone_icon",
    "dry": "check_icon", "verify": "verify_disc_icon", "compare": "merge_files_icon", "bulkrename": "edit_icon",
    "checksum": "hex_hash_icon", "dupes": "duplicate_check_icon", "splitjoin": "split_faces_icon", "chmod": "lock_icon",
    "imgpeek": "package_icon", "install": "import_icon", "restore": "backup_now_icon",
    "rotl": "rotate_ccw_icon", "rotr": "rotate_cw_icon", "flipx": "flip_horz_icon", "flipy": "flip_vert_icon",
    "topng": "convert_icon", "tojpg": "convert_icon", "tobmp": "convert_icon", "wallpaper": "get_image_icon",
    "moveup": "get_up_icon", "txdws": "txd_workshop_icon", "colws": "col_workshop_icon", "modelws": "edit_model_icon",
    "macro": "get_terminal_icon", "cmd": "get_terminal_icon",
}


def WORKSHOP_BUTTONS() -> list: #vers 1
    """Default workshop buttons for the Tools bank."""
    return [_btn("TXD", wb_hex(5), "txdws", fg="#ffffff"), _btn("COL", wb_hex(5), "colws", fg="#ffffff"),
            _btn("Model", wb_hex(5), "modelws", fg="#ffffff")]


def IMAGE_BUTTONS() -> list: #vers 1
    """Default image buttons for the Tools bank."""
    b, g, o, ink = wb_hex(5), wb_hex(2), wb_hex(7), wb_hex(16)
    return [_btn("RotL", b, "rotl", fg="#ffffff"), _btn("RotR", b, "rotr", fg="#ffffff"),
            _btn("ToPNG", g, "topng", fg=ink), _btn("ToJPG", g, "tojpg", fg=ink),
            _btn("Wallpap", o, "wallpaper"), _btn("Up ../", b, "moveup", fg="#ffffff")]


def action_icon(act: str, color: str, size: int = 14): #vers 1
    """SVG icon for a bank action, or None."""
    name = ACTION_ICONS.get(act)
    if not name:
        return None
    try:
        from apps.methods.imgfactory_svg_icons import SVGIconFactory
        fn = getattr(SVGIconFactory, name, None)
        return fn(size, color) if fn else None
    except Exception:
        return None


def _btn(label, bg, act, act2="", fg=None, cmd=""): #vers 1
    return {"label": label, "fg": fg or wb_hex(16), "bg": bg, "act": act, "act2": act2, "cmd": cmd}


def default_config() -> dict: #vers 2
    """Dopus style first bank: 6 columns, 4 rows."""
    g, b, o, r, gr, y = wb_hex(0), wb_hex(3), wb_hex(9), wb_hex(142), wb_hex(115), wb_hex(86)
    w = wb_hex(2)
    ink, red = wb_hex(3), wb_hex(142)
    rows = [
        [_btn("All", b, "all", "none", w), _btn("Copy", gr, "copy", "copyback", w), _btn("MakeDir", y, "mkdir", fg=red),
         _btn("Search", g, "search", fg=ink), _btn("Open", o, "open", "eject"), _btn("Eject", g, "eject", fg=red)],
        [_btn("None", b, "none", fg=w), _btn("Move", gr, "move", fg=w), _btn("Rename", y, "rename", "info", red),
         _btn("Pack", g, "archive", "unpack", ink), _btn("Verify", g, "verify", "dry", ink), _btn("Dry", g, "dry", fg=ink)],
        [_btn("Parent", b, "parent", "root", w), _btn("Root", b, "root", fg=w), _btn("Delete", r, "delete", fg=w),
         _btn("Mirror", o, "mirror", "dry"), _btn("Clone", o, "clone", "dry"), _btn("Connect", g, "connect", fg=ink)],
        [_btn("Info", b, "info", fg=w), _btn("Home", b, "home", "refresh", w), _btn("Refresh", g, "refresh", fg=ink),
         _btn("Phone", g, "phone", fg=ink), _btn("Unpack", g, "unpack", fg=ink), _btn("", g, "")],
    ]
    tools = [_btn("Compare", b, "compare", fg=w), _btn("BulkRen", y, "bulkrename", fg=red), _btn("Checksum", g, "checksum", fg=ink),
             _btn("Dupes", o, "dupes"), _btn("Split", g, "splitjoin", fg=ink), _btn("Chmod", g, "chmod", fg=ink)]
    tools += [_btn("IMG", b, "imgpeek", fg=w), _btn("Install", o, "install"), _btn("Undo", r, "restore", fg=w)]
    tools += IMAGE_BUTTONS() + WORKSHOP_BUTTONS()
    tools += [_btn("", g, "") for _ in range(6)]
    return {"unlocked": False, "amiga": False, "bank": 0,
            "banks": [{"name": "Bank 1", "buttons": [x for row in rows for x in row]},
                      {"name": "Tools", "buttons": tools}]}


def grid_size(cfg: dict) -> tuple: #vers 1
    """(columns, rows) of the bank grid."""
    return (max(1, min(16, int(cfg.get("cols", COLS)))), max(1, min(12, int(cfg.get("rows", ROWS)))))


def resize_grid(cfg: dict, cols: int, rows: int): #vers 1
    """Change grid size; buttons keep their row and column, new slots are empty."""
    oc, orows = grid_size(cfg)
    cols, rows = max(1, min(16, cols)), max(1, min(12, rows))
    for bank in cfg["banks"]:
        old = bank["buttons"]
        new = []
        for r in range(rows):
            for c in range(cols):
                i = r * oc + c
                new.append(old[i] if r < orows and c < oc and i < len(old) else _btn("", wb_hex(0), ""))
        bank["buttons"] = new
    cfg["cols"], cfg["rows"] = cols, rows


def load_config() -> dict: #vers 2
    """Read the saved bank config; defaults when missing or broken."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        if cfg.get("banks"):
            if not cfg.get("tools_bank"):
                cfg["tools_bank"] = True
                if not any(k.get("name") == "Tools" for k in cfg["banks"]):
                    cols, rows = grid_size(cfg)
                    new = [_btn("", wb_hex(0), "") for _ in range(cols * rows)]
                    for i, btn in enumerate(default_config()["banks"][1]["buttons"]):
                        r, c = divmod(i, COLS)
                        if r < rows and c < cols:
                            new[r * cols + c] = btn
                    cfg["banks"].append({"name": "Tools", "buttons": new})
                save_config(cfg)
            if not cfg.get("image_bank"):
                cfg["image_bank"] = True
                cols, rows = grid_size(cfg)
                for bank in cfg["banks"]:
                    if bank.get("name") == "Tools":
                        for i, btn in enumerate(IMAGE_BUTTONS(), 9):
                            r, c = divmod(i, COLS)
                            k = r * cols + c
                            if r < rows and c < cols and k < len(bank["buttons"]) and not bank["buttons"][k].get("act"):
                                bank["buttons"][k] = btn
                save_config(cfg)
            if not cfg.get("ws_bank"):
                cfg["ws_bank"] = True
                cols, rows = grid_size(cfg)
                for bank in cfg["banks"]:
                    if bank.get("name") == "Tools":
                        for i, btn in enumerate(WORKSHOP_BUTTONS(), 15):
                            r, c = divmod(i, COLS)
                            k = r * cols + c
                            if r < rows and c < cols and k < len(bank["buttons"]) and not bank["buttons"][k].get("act"):
                                bank["buttons"][k] = btn
                save_config(cfg)
            if not cfg.get("phone_bank"):                       # one Phone button, in the first empty slot
                cfg["phone_bank"] = True
                acts = [x for k in cfg["banks"] for x in k["buttons"]]
                free = next((i for i, x in enumerate(cfg["banks"][0]["buttons"])
                             if not x.get("act") and not x.get("label")), None)
                if free is not None and not any(x.get("act") == "phone" for x in acts):
                    cfg["banks"][0]["buttons"][free] = _btn("Phone", wb_hex(0), "phone", fg=wb_hex(3))
                save_config(cfg)
            if not cfg.get("pack_bank"):                        # Archive became Pack; Unpack takes an empty slot
                cfg["pack_bank"] = True
                acts = [x for k in cfg["banks"] for x in k["buttons"]]
                for x in acts:
                    if x.get("act") == "archive" and x.get("label") == "Archive":
                        x["label"] = "Pack"
                        x["act2"] = x.get("act2") or "unpack"
                free = next((x for x in cfg["banks"][0]["buttons"] if not x.get("act") and not x.get("label")), None)
                if free is not None and not any(x.get("act") == "unpack" for x in acts):
                    free.update(_btn("Unpack", wb_hex(0), "unpack", fg=wb_hex(3)))
                save_config(cfg)
            return cfg
    except (OSError, ValueError):
        pass
    return default_config()


def save_config(cfg: dict): #vers 1
    """Write the bank config."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def _active_side(b) -> str: #vers 1
    """Side of the panel last used."""
    t = getattr(b, "_active_tree", b.tree)
    return "left" if t is b.tree else "right"


def _other(side: str) -> str: #vers 1
    return "right" if side == "left" else "left"


def _selected(b, side: str) -> list: #vers 1
    """Paths selected in one panel."""
    out = []
    for it in b._side_tree(side).selectedItems():
        p = it.data(0, Qt.ItemDataRole.UserRole)
        if p:
            out.append(p)
    return out


def run_action(b, act: str, cmd: str = ""): #vers 2
    """Run one bank action on the browser b."""
    side = _active_side(b)
    tree = b._side_tree(side)
    if act == "all":
        tree.selectAll()
    elif act == "none":
        tree.clearSelection()
    elif act == "copy" and not getattr(b, "_copy_forward", True):
        b._copy_selected_files(_other(side), side)
    elif act == "copy":
        b._copy_selected_files(side, _other(side))
    elif act == "copyback":
        b._copy_selected_files(_other(side), side)
    elif act == "move":
        b._copy_selected_files(side, _other(side), True)
    elif act == "delete":
        b.delete_selected()
    elif act == "rename":
        b.rename_selected()
    elif act == "mkdir":
        b.create_new_folder()
    elif act in ("parent", "root", "home"):
        cur = b._side_path(side)
        new = {"parent": os.path.dirname(cur.rstrip(os.sep)) or os.sep, "root": os.sep,
               "home": os.path.expanduser("~")}[act]
        b._twin_navigate(new, side)
    elif act == "info":
        b.show_file_properties()
    elif act == "refresh":
        b._refresh_all_panels()
    elif act == "search":
        b.show_file_search_dialog()
    elif act == "open":
        b._twin_open_item()
    elif act == "eject":
        b._twin_eject()
    elif act == "archive":
        b._twin_archive()
    elif act == "unpack":
        b._twin_unpack()
    elif act == "mirror":
        b._twin_sync("mirror")
    elif act == "clone":
        b._twin_sync("clone")
    elif act == "connect":
        b._twin_connect()
    elif act == "phone":
        b._twin_phone()
    elif act in ("dry", "verify"):
        b._copy_col._btns[act].toggle()
    elif act == "macro" and cmd:
        for step in [x.strip() for x in cmd.split(";") if x.strip()]:
            if step.startswith("!"):
                run_action(b, "cmd", step[1:].strip())
            elif step in ACTIONS and step != "macro":
                run_action(b, step)
    elif act == "imgpeek":
        from apps.methods.img_peek import peek_img
        peek_img(b)
    elif act in ("install", "restore"):
        import apps.methods.mod_install as mi
        getattr(mi, act)(b)
    elif act in ("txdws", "colws", "modelws"):
        import apps.methods.open_workshop as ow
        sel = [p for p in _selected(b, side) if os.path.isfile(p)]
        if sel:
            ow.open_in(act[:-2], sel[0], b)
    elif act in IMAGE_RUN:
        import apps.methods.image_actions as ia
        sel = _selected(b, side)
        imgs = [p for p in sel if ia.is_image(p)]
        if act == "moveup":
            ia.move_up(sel, b._refresh_all_panels, b)
        elif act == "wallpaper":
            if imgs:
                ia.set_wallpaper(imgs[0], b)
        elif imgs:
            kind, arg = IMAGE_RUN[act]
            if kind == "rot":
                ia.rotate_images(imgs, arg, b._refresh_all_panels, b)
            else:
                ia.convert_images(imgs, arg, b._refresh_all_panels, b)
    elif act in FILE_ACTIONS:
        import apps.methods.file_actions as fa
        getattr(fa, FILE_ACTIONS[act])(b)
    elif act == "cmd" and cmd:
        sel = _selected(b, side)
        f = sel[0] if sel else ""
        line = cmd.replace("{F}", shlex.quote(f)).replace("{D}", shlex.quote(b._side_path(side)))
        QProcess.startDetached("/bin/sh", ["-c", line])


def _contrast(hex_bg: str) -> str: #vers 1
    """Black or white text for a background."""
    c = QColor(hex_bg)
    return wb_hex(16) if (c.red() * 299 + c.green() * 587 + c.blue() * 114) / 1000 > 140 else "#ffffff"


class WBPaletteDialog(QDialog): #vers 1
    """16 x 16 Amiga Workbench palette; Custom opens a free colour picker."""

    def __init__(self, current: str, parent=None): #vers 1
        super().__init__(parent)
        self.setWindowTitle("Workbench palette")
        self.chosen = None
        lay = QVBoxLayout(self)
        grid = QGridLayout()
        grid.setSpacing(1)
        for i, (r, g, b) in enumerate(WB39):
            hx = f"#{r:02x}{g:02x}{b:02x}"
            btn = QPushButton()
            btn.setFixedSize(22, 22)
            border = "2px solid #ff0000" if hx == current.lower() else "1px solid #333333"
            btn.setStyleSheet(f"background:{hx}; border:{border};")
            btn.setToolTip(f"{i}  {hx}")
            btn.clicked.connect(lambda _=False, h=hx: self._choose(h))
            grid.addWidget(btn, i // 16, i % 16)
        lay.addLayout(grid)
        row = QHBoxLayout()
        custom, cancel = QPushButton("Custom..."), QPushButton("Cancel")
        custom.clicked.connect(lambda: self._custom(current))
        cancel.clicked.connect(self.reject)
        row.addWidget(custom)
        row.addStretch()
        row.addWidget(cancel)
        lay.addLayout(row)

    def _choose(self, hx: str): #vers 1
        self.chosen = hx
        self.accept()

    def _custom(self, current: str): #vers 1
        c = QColorDialog.getColor(QColor(current), self)
        if c.isValid():
            self._choose(c.name())


def pick_colour(current: str, parent=None): #vers 1
    """Hex colour chosen from the Workbench palette, or None."""
    dlg = WBPaletteDialog(current, parent)
    return dlg.chosen if dlg.exec() else None


class BankStyle: #vers 1
    @staticmethod
    def amiga_css(fg: str, bg: str) -> str: #vers 1
        """Raised bevel button."""
        return (f"QPushButton {{ color:{fg}; background:{bg}; font-weight:bold; font-size:11px;"
                f" border:2px solid; border-color:#ffffff #333333 #333333 #ffffff; padding:1px 2px; }}"
                f"QPushButton:pressed {{ border-color:#333333 #ffffff #ffffff #333333; }}")


class BankButton(QPushButton): #vers 2
    """Bank button; right click action shows a Worker style turned-down corner."""
    bar = "#aaaaaa"
    themed = False

    def paintEvent(self, ev): #vers 3
        super().paintEvent(ev)
        if not self.property("act2"):
            return
        w, h = self.width(), self.height()
        dw = min(w // 4, int(h / 3 * 1.3))
        if dw < 4:
            return
        p = QPainter(self)
        p.setPen(Qt.PenStyle.NoPen)
        pal = self.palette()
        p.setBrush(pal.window().color() if self.themed else QColor(self.bar))
        p.drawPolygon(QPolygon([QPoint(w - dw, 0), QPoint(w, 0), QPoint(w, dw)]))
        p.setBrush(pal.light().color() if self.themed else QColor("#ffffff"))
        p.drawPolygon(QPolygon([QPoint(w - dw, 0), QPoint(w - dw, dw - 1), QPoint(w - 1, dw - 1)]))
        p.setPen(pal.mid().color() if self.themed else QColor("#333333"))
        p.drawLine(w - dw, 0, w - dw, dw - 1)
        p.drawLine(w - dw, dw - 1, w - 1, dw - 1)
        p.drawLine(w - dw, 0, w - 1, dw - 1)
        p.end()


class ButtonBank(QWidget): #vers 1
    """Grid of coloured buttons; left click runs act, right click runs act2."""

    def __init__(self, browser, parent=None): #vers 2
        super().__init__(parent)
        self._browser = browser
        self._cfg = load_config()
        self.setObjectName("ButtonBank")
        outer = QHBoxLayout(self)
        outer.setContentsMargins(3, 3, 3, 3)
        outer.setSpacing(3)
        self._drives = QScrollArea()
        self._drives.setFrameShape(QFrame.Shape.NoFrame)
        self._drives.setWidgetResizable(True)
        self._drives.setFixedWidth(84 + self._drives.verticalScrollBar().sizeHint().width())
        self._drives.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Ignored)   # a long list scrolls
        self._drives.setMinimumHeight(0)
        self._drives.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._dbox = QWidget()
        self._dlay = QVBoxLayout(self._dbox)
        self._dlay.setContentsMargins(0, 0, 0, 0)
        self._dlay.setSpacing(2)
        self._drives.setWidget(self._dbox)
        outer.addWidget(self._drives)
        cells = QWidget()
        self._grid = QGridLayout(cells)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(3)
        outer.addWidget(cells, 1)
        self.go = None
        self._dsig = None
        self._dtimer = QTimer(self)
        self._dtimer.timeout.connect(self.refresh_drives)
        self._dtimer.start(3000)
        self._rebuild()
        self.refresh_drives()

    def refresh_drives(self, force=False): #vers 1
        """Drive and bookmark buttons at the left of the bank."""
        from apps.methods import drive_list
        ents = drive_list.entries()
        am = bool(self._cfg.get("amiga"))
        sig = (tuple(e[1] for e in ents), am)
        if sig == self._dsig and not force:
            return
        self._dsig = sig
        self._drives.setFixedWidth(84 * self._pt() // 10 + self._drives.verticalScrollBar().sizeHint().width())
        while self._dlay.count():
            w = self._dlay.takeAt(0).widget()
            if w:
                w.deleteLater()
        n = 0
        for label, root, tip, kind in ents:
            g = QPushButton(label)
            g.setToolTip(tip)
            g.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self._size(g)
            g.setStyleSheet(self._theme_css(g))
            if am:
                bg, fg = ("#880088", "#ffffff") if kind == "mark" else _DRIVE_PENS[n % len(_DRIVE_PENS)]
                n += 0 if kind == "mark" else 1
                g.setStyleSheet(BankStyle.amiga_css(fg, bg))
            g.clicked.connect(lambda _c=False, r=root: self._go(r))
            if kind == "mark":
                g.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                g.customContextMenuRequested.connect(lambda _p, r=root, w=g: drive_list.mark_menu(w, r, lambda: self.refresh_drives(True)))
            self._dlay.addWidget(g)
        self._dlay.addStretch()

    def _go(self, path: str): #vers 1
        """Active panel goes to a drive or bookmark."""
        side = _active_side(self._browser)
        if self.go:
            self.go(side, path)
        else:
            self._browser._twin_navigate(path, side)

    def _rebuild(self): #vers 3
        """Draw the current bank; Amiga colours only with Amiga Style, else theme colours."""
        am = bool(self._cfg.get("amiga"))
        self._extra = None
        self.refresh_drives(True)
        self.setStyleSheet(f"#ButtonBank {{ background:{self._cfg.get('bar', wb_hex(0))}; }}" if am else "")
        while self._grid.count():
            w = self._grid.takeAt(0).widget()
            if w:
                w.deleteLater()
        banks = self._cfg["banks"]
        idx = min(self._cfg.get("bank", 0), len(banks) - 1)
        cols, rows = grid_size(self._cfg)
        for i in range(self._grid.rowCount()):
            self._grid.setRowStretch(i, 0)
        self._grid.setRowStretch(rows + 1, 1)                        # spare height goes below, not between the buttons
        for i, spec in enumerate(banks[idx]["buttons"][:cols * rows]):
            b = BankButton(spec.get("label", ""))
            b.bar = self._cfg.get('bar', wb_hex(0))
            b.themed = not am
            ico = action_icon(spec.get("act", ""), spec.get("fg", wb_hex(16)) if am else self.palette().buttonText().color().name())
            if ico is not None and spec.get("label"):
                b.setIcon(ico)
                b.setIconSize(QSize(14, 14))
            if am:
                b.setStyleSheet(BankStyle.amiga_css(spec.get("fg", wb_hex(16)), spec.get("bg", wb_hex(0))))
            else:
                b.setStyleSheet(self._theme_css(b))
            self._size(b)
            b.setProperty("act", spec.get("act", ""))
            b.setProperty("act2", spec.get("act2", ""))
            b.setProperty("cmd", spec.get("cmd", ""))
            b.installEventFilter(self)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self._grid.addWidget(b, i // cols, i % cols)
        nb = QPushButton(f"{banks[idx]['name']} >")
        self._size(nb)
        nb.setStyleSheet(BankStyle.amiga_css(wb_hex(16), wb_hex(0)) if am else self._theme_css(nb))
        nb.clicked.connect(self._switch_bank)
        tools = 3 if cols >= 5 else 0
        self._grid.addWidget(nb, rows, 0, 1, cols - tools)
        for n, (txt, tip, fn) in enumerate((("E", "Edit buttons", self._edit),
                                            ("C", "Bar colour", self._bar_colour),
                                            ("?", "Help", self._help))[:tools]):
            t = QPushButton(txt)
            t.setToolTip(tip)
            t.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self._size(t)
            t.setStyleSheet(BankStyle.amiga_css(wb_hex(16), wb_hex(0)) if am else self._theme_css(t))
            t.clicked.connect(lambda _c=False, f=fn: f())
            self._grid.addWidget(t, rows, cols - 3 + n)

    def _theme_css(self, b) -> str: #vers 2
        """Theme mode button style: small padding, exact height from Settings (beats theme min/max)."""
        h = int(self._cfg.get("height", 0))
        if h > 0:
            h = max(8, h - self._box_extra())
        hh = f"min-height:{h}px; max-height:{h}px;" if h > 0 else f"min-height:{max(22, self._text(b).height() + 6)}px;"
        return f"QPushButton {{ font-size:{self._pt()}pt; padding:0 4px; {hh} }}"

    def _pt(self) -> int: #vers 1
        """Button text follows the list text size, within what a button can hold."""
        return max(10, min(18, int(self._cfg.get("list_pt", 0) or 10)))

    def _text(self, b) -> QFontMetrics: #vers 1
        f = b.font()
        f.setPointSize(self._pt())
        return QFontMetrics(f)

    def _box_extra(self) -> int: #vers 1
        """Pixels the theme adds around min-height (borders)."""
        if getattr(self, "_extra", None) is None:
            probe = QPushButton("X", self)
            probe.setStyleSheet("QPushButton { font-size:10pt; padding:0 4px; min-height:20px; max-height:20px; }")
            probe.ensurePolished()
            self._extra = max(0, probe.sizeHint().height() - 20)
            probe.deleteLater()
        return self._extra

    def _size(self, b): #vers 1
        """Fixed height from Settings, or fitted to the font."""
        h = int(self._cfg.get("height", 0))
        if h > 0:
            b.setFixedHeight(h)
        else:
            b.setMinimumHeight(max(22, self._text(b).height() + 6))

    def _edit(self): #vers 1
        """Open the button editor."""
        dlg = ButtonConfigDialog(self._cfg, self)
        if dlg.exec():
            cfg = dlg.config()
            cfg["amiga"] = self._cfg.get("amiga", True)
            cfg["show_bank"] = self._cfg.get("show_bank", True)
            for k in ("show_info", "list_pt", "thumbs", "thumb_px"):
                if k in self._cfg:
                    cfg[k] = self._cfg[k]
            self.apply_config(cfg)

    def _bar_colour(self): #vers 1
        """Pick the bar colour."""
        c = pick_colour(self._cfg.get("bar", wb_hex(0)), self)
        if c:
            self._cfg["bar"] = c
            save_config(self._cfg)
            self._rebuild()

    def _help(self): #vers 1
        """Short how-to."""
        QMessageBox.information(self, "Button bank",
                                "Left click runs the button.\nRight click runs its second action "
                                "(buttons with a turned-down corner).\nE edits buttons, C sets the bar colour.")

    def _switch_bank(self): #vers 1
        """Next bank."""
        self._cfg["bank"] = (self._cfg.get("bank", 0) + 1) % len(self._cfg["banks"])
        save_config(self._cfg)
        self._rebuild()

    def eventFilter(self, obj, ev): #vers 1
        """Left and right click on a bank button."""
        if ev.type() == QEvent.Type.MouseButtonRelease and obj.rect().contains(ev.position().toPoint()):
            if ev.button() == Qt.MouseButton.LeftButton:
                self._click(obj, "act")
            elif ev.button() == Qt.MouseButton.RightButton:
                self._click(obj, "act2")
        return super().eventFilter(obj, ev)

    def _click(self, btn, which: str): #vers 1
        """Run the action stored on a button."""
        act = btn.property(which) or ""
        if act:
            run_action(self._browser, act, btn.property("cmd") or "")

    def apply_config(self, cfg: dict): #vers 1
        """Use a new config and redraw."""
        self._cfg = cfg
        self._rebuild()


class SlotButton(QPushButton): #vers 1
    """Config grid button; drag onto another to swap, Ctrl+drag to copy."""
    dropped = pyqtSignal(int, int, bool)

    def __init__(self, text, slot, parent=None): #vers 1
        super().__init__(text, parent)
        self.slot = slot
        self._press = None
        self.setAcceptDrops(True)

    def mousePressEvent(self, ev): #vers 1
        self._press = ev.position().toPoint()
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev): #vers 1
        if self._press is not None and (ev.position().toPoint() - self._press).manhattanLength() > 8:
            self._press = None
            mime = QMimeData()
            mime.setText(str(self.slot))
            drag = QDrag(self)
            drag.setMimeData(mime)
            drag.setPixmap(self.grab())
            drag.exec(Qt.DropAction.MoveAction | Qt.DropAction.CopyAction)
            return
        super().mouseMoveEvent(ev)

    def dragEnterEvent(self, ev): #vers 1
        if ev.mimeData().hasText():
            ev.acceptProposedAction()

    def dropEvent(self, ev): #vers 1
        try:
            src = int(ev.mimeData().text())
        except ValueError:
            return
        ctrl = bool(ev.modifiers() & Qt.KeyboardModifier.ControlModifier)
        ev.acceptProposedAction()
        self.dropped.emit(src, self.slot, ctrl)


class ButtonConfigDialog(QDialog): #vers 2
    """Dopus style bank editor: pick a button, set name, colours and actions; drag buttons to move them."""

    def __init__(self, cfg: dict, parent=None): #vers 1
        super().__init__(parent)
        self.setWindowTitle("Button bank configuration")
        self._cfg = json.loads(json.dumps(cfg))
        self._bank = min(self._cfg.get("bank", 0), len(self._cfg["banks"]) - 1)
        self._sel = 0
        self._swap_from = None
        lay = QVBoxLayout(self)
        self._grid_host = QWidget()
        self._grid = QGridLayout(self._grid_host)
        self._grid.setSpacing(3)
        lay.addWidget(self._grid_host)

        form = QGridLayout()
        self._name = QLineEdit()
        self._fg = wb_hex(16)
        self._bg = wb_hex(0)
        self._fg_btn = QPushButton("Foreground")
        self._bg_btn = QPushButton("Background")
        self._fg_btn.clicked.connect(lambda: self._pick_colour("fg"))
        self._bg_btn.clicked.connect(lambda: self._pick_colour("bg"))
        self._act = QComboBox()
        self._act2 = QComboBox()
        for k, v in ACTIONS.items():
            self._act.addItem(v, k)
            self._act2.addItem(v, k)
        self._cmd = QLineEdit()
        self._cmd.setPlaceholderText("Command for 'Run command', e.g. kate {F}")
        form.addWidget(QLabel("Name"), 0, 0)
        form.addWidget(self._name, 0, 1, 1, 2)
        form.addWidget(self._fg_btn, 1, 1)
        form.addWidget(self._bg_btn, 1, 2)
        form.addWidget(QLabel("Left click"), 2, 0)
        form.addWidget(self._act, 2, 1, 1, 2)
        form.addWidget(QLabel("Right click"), 3, 0)
        form.addWidget(self._act2, 3, 1, 1, 2)
        form.addWidget(QLabel("Command"), 4, 0)
        form.addWidget(self._cmd, 4, 1, 1, 2)
        lay.addLayout(form)

        row = QHBoxLayout()
        for text, fn in (("Next bank", self._next_bank), ("New bank", self._new_bank),
                         ("Delete bank", self._del_bank), ("Swap button", self._swap),
                         ("Clear button", self._clear_button)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        lay.addLayout(row)
        row = QHBoxLayout()
        ok, cancel = QPushButton("Okay"), QPushButton("Cancel")
        ok.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        row.addStretch()
        row.addWidget(ok)
        row.addWidget(cancel)
        lay.addLayout(row)
        self._build_grid()
        self._load_slot()

    def _buttons(self) -> list: #vers 1
        return self._cfg["banks"][self._bank]["buttons"]

    def _build_grid(self): #vers 1
        """Draw the bank being edited."""
        while self._grid.count():
            w = self._grid.takeAt(0).widget()
            if w:
                w.deleteLater()
        btns = self._buttons()
        cols, rows = grid_size(self._cfg)
        while len(btns) < cols * rows:
            btns.append(_btn("", wb_hex(0), ""))
        for i, spec in enumerate(btns[:cols * rows]):
            b = SlotButton(spec.get("label", ""), i)
            b.dropped.connect(self._moved)
            css = BankStyle.amiga_css(spec.get("fg", wb_hex(16)), spec.get("bg", wb_hex(0)))
            if i == self._sel:
                css += "QPushButton { border-color:#ff0000; }"
            b.setStyleSheet(css)
            b.setMinimumSize(70, 24)
            b.clicked.connect(lambda _=False, n=i: self._select(n))
            self._grid.addWidget(b, i // cols, i % cols)
        self.setWindowTitle(f"Button bank configuration - {self._cfg['banks'][self._bank]['name']}")

    def _moved(self, src: int, dst: int, copy: bool): #vers 1
        """Drag and drop: swap two buttons, or copy with Ctrl."""
        if src == dst:
            return
        self._save_slot()
        btns = self._buttons()
        if copy:
            btns[dst] = dict(btns[src])
        else:
            btns[src], btns[dst] = btns[dst], btns[src]
        self._sel = dst
        self._build_grid()
        self._load_slot()

    def _select(self, n: int): #vers 1
        """Pick a button; saves the previous one first."""
        if self._swap_from is not None:
            a, btns = self._swap_from, self._buttons()
            btns[a], btns[n] = btns[n], btns[a]
            self._swap_from = None
            self._sel = n
            self._build_grid()
            self._load_slot()
            return
        self._save_slot()
        self._sel = n
        self._build_grid()
        self._load_slot()

    def _load_slot(self): #vers 1
        """Show the selected button in the editor."""
        s = self._buttons()[self._sel]
        self._name.setText(s.get("label", ""))
        self._fg, self._bg = s.get("fg", wb_hex(16)), s.get("bg", wb_hex(0))
        self._act.setCurrentIndex(max(0, self._act.findData(s.get("act", ""))))
        self._act2.setCurrentIndex(max(0, self._act2.findData(s.get("act2", ""))))
        self._cmd.setText(s.get("cmd", ""))
        self._paint_swatches()

    def _paint_swatches(self): #vers 1
        self._fg_btn.setStyleSheet(f"background:{self._fg}; color:{_contrast(self._fg)};")
        self._bg_btn.setStyleSheet(f"background:{self._bg}; color:{_contrast(self._bg)};")

    def _save_slot(self): #vers 1
        """Store the editor values on the selected button."""
        self._buttons()[self._sel] = {
            "label": self._name.text(), "fg": self._fg, "bg": self._bg,
            "act": self._act.currentData(), "act2": self._act2.currentData(), "cmd": self._cmd.text()}

    def _pick_colour(self, which: str): #vers 1
        """Workbench palette first, any colour via Custom."""
        c = pick_colour(self._fg if which == "fg" else self._bg, self)
        if c:
            if which == "fg":
                self._fg = c
            else:
                self._bg = c
            self._paint_swatches()
            self._save_slot()
            self._build_grid()

    def _clear_button(self): #vers 1
        """Empty the selected button."""
        self._buttons()[self._sel] = _btn("", wb_hex(0), "")
        self._build_grid()
        self._load_slot()

    def _swap(self): #vers 1
        """Next clicked button swaps places with the selected one."""
        self._save_slot()
        self._swap_from = self._sel

    def _next_bank(self): #vers 1
        self._save_slot()
        self._bank = (self._bank + 1) % len(self._cfg["banks"])
        self._sel = 0
        self._build_grid()
        self._load_slot()

    def _new_bank(self): #vers 1
        name, ok = QInputDialog.getText(self, "New bank", "Bank name:")
        if ok and name:
            self._save_slot()
            self._cfg["banks"].append({"name": name, "buttons": [_btn("", wb_hex(0), "") for _ in range(grid_size(self._cfg)[0] * grid_size(self._cfg)[1])]})
            self._bank = len(self._cfg["banks"]) - 1
            self._sel = 0
            self._build_grid()
            self._load_slot()

    def _del_bank(self): #vers 1
        if len(self._cfg["banks"]) > 1:
            del self._cfg["banks"][self._bank]
            self._bank = 0
            self._sel = 0
            self._build_grid()
            self._load_slot()

    def accept(self): #vers 1
        """Save the edited config."""
        self._save_slot()
        self._cfg["bank"] = self._bank
        save_config(self._cfg)
        super().accept()

    def config(self) -> dict: #vers 1
        return self._cfg
