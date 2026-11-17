#this belongs in apps/methods/button_bank.py - Version: 5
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
import shutil
from pathlib import Path

from PyQt6.QtCore import QEvent, QMimeData, QPoint, QProcess, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QDrag, QPainter, QPolygon
from apps.methods.wb_palette import WB39, wb_hex
from PyQt6.QtWidgets import (QColorDialog, QComboBox, QDialog, QGridLayout, QHBoxLayout,
                             QInputDialog, QLabel, QLineEdit, QMessageBox, QPushButton,
                             QVBoxLayout, QWidget)

COLS = 6          # default grid
ROWS = 4
CONFIG_PATH = Path.home() / ".config" / "TC-Workshop" / "button_bank.json"

# id -> label shown in the config dialog
ACTIONS = {
    "": "(none)", "all": "Select all", "none": "Select none", "copy": "Copy to other panel",
    "copyback": "Copy from other panel", "move": "Move to other panel", "delete": "Delete",
    "rename": "Rename", "mkdir": "Make folder", "parent": "Parent folder", "root": "Root /",
    "home": "Home folder", "info": "Properties", "refresh": "Refresh", "search": "Search",
    "open": "Open archive / image", "eject": "Eject", "archive": "Archive", "mirror": "Mirror",
    "clone": "Clone", "connect": "Connect to computer", "dry": "Dry run toggle",
    "verify": "Verify toggle", "cmd": "Run command ({F} file, {D} folder)",
}


def _btn(label, bg, act, act2="", fg=None, cmd=""): #vers 1
    return {"label": label, "fg": fg or wb_hex(16), "bg": bg, "act": act, "act2": act2, "cmd": cmd}


def default_config() -> dict: #vers 1
    """Dopus style first bank: 6 columns, 4 rows."""
    g, b, o, r, gr, y = wb_hex(0), wb_hex(3), wb_hex(9), wb_hex(142), wb_hex(115), wb_hex(86)
    w = wb_hex(2)
    ink, red = wb_hex(3), wb_hex(142)
    rows = [
        [_btn("All", b, "all", "none", w), _btn("Copy", gr, "copy", "copyback", w), _btn("MakeDir", y, "mkdir", fg=red),
         _btn("Search", g, "search", fg=ink), _btn("Open", o, "open", "eject"), _btn("Eject", g, "eject", fg=red)],
        [_btn("None", b, "none", fg=w), _btn("Move", gr, "move", fg=w), _btn("Rename", y, "rename", "info", red),
         _btn("Archive", g, "archive", fg=ink), _btn("Verify", g, "verify", "dry", ink), _btn("Dry", g, "dry", fg=ink)],
        [_btn("Parent", b, "parent", "root", w), _btn("Root", b, "root", fg=w), _btn("Delete", r, "delete", fg=w),
         _btn("Mirror", o, "mirror", "dry"), _btn("Clone", o, "clone", "dry"), _btn("Connect", g, "connect", fg=ink)],
        [_btn("Info", b, "info", fg=w), _btn("Home", b, "home", "refresh", w), _btn("Refresh", g, "refresh", fg=ink),
         _btn("", g, ""), _btn("", g, ""), _btn("", g, "")],
    ]
    return {"unlocked": False, "amiga": False, "bank": 0,
            "banks": [{"name": "Bank 1", "buttons": [x for row in rows for x in row]}]}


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


def load_config() -> dict: #vers 1
    """Read the saved bank config; defaults when missing or broken."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        if cfg.get("banks"):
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


def run_action(b, act: str, cmd: str = ""): #vers 1
    """Run one bank action on the browser b."""
    side = _active_side(b)
    tree = b._side_tree(side)
    if act == "all":
        tree.selectAll()
    elif act == "none":
        tree.clearSelection()
    elif act == "copy":
        b._copy_selected_files(side, _other(side))
    elif act == "copyback":
        b._copy_selected_files(_other(side), side)
    elif act == "move":
        dst = b._side_path(_other(side))
        paths = _selected(b, side)
        if paths and os.path.isdir(dst):
            for p in paths:
                try:
                    shutil.move(p, os.path.join(dst, os.path.basename(p)))
                except (OSError, shutil.Error) as e:
                    QMessageBox.warning(b, "Move", str(e))
                    break
            b._refresh_all_panels()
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
    elif act == "mirror":
        b._twin_sync("mirror")
    elif act == "clone":
        b._twin_sync("clone")
    elif act == "connect":
        b._twin_connect()
    elif act in ("dry", "verify"):
        b._copy_col._btns[act].toggle()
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

    def paintEvent(self, ev): #vers 2
        super().paintEvent(ev)
        if not self.property("act2"):
            return
        w, h = self.width(), self.height()
        dw = min(w // 4, int(h / 3 * 1.3))
        if dw < 4:
            return
        p = QPainter(self)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.bar))
        p.drawPolygon(QPolygon([QPoint(w - dw, 0), QPoint(w, 0), QPoint(w, dw)]))
        p.setBrush(QColor("#ffffff"))
        p.drawPolygon(QPolygon([QPoint(w - dw, 0), QPoint(w - dw, dw - 1), QPoint(w - 1, dw - 1)]))
        p.setPen(QColor("#333333"))
        p.drawLine(w - dw, 0, w - dw, dw - 1)
        p.drawLine(w - dw, dw - 1, w - 1, dw - 1)
        p.drawLine(w - dw, 0, w - 1, dw - 1)
        p.end()


class ButtonBank(QWidget): #vers 1
    """Grid of coloured buttons; left click runs act, right click runs act2."""

    def __init__(self, browser, parent=None): #vers 1
        super().__init__(parent)
        self._browser = browser
        self._cfg = load_config()
        self.setObjectName("ButtonBank")
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(3, 3, 3, 3)
        self._grid.setSpacing(3)
        self._rebuild()

    def _rebuild(self): #vers 1
        """Draw the current bank."""
        self.setStyleSheet(f"#ButtonBank {{ background:{self._cfg.get('bar', wb_hex(0))}; }}")
        while self._grid.count():
            w = self._grid.takeAt(0).widget()
            if w:
                w.deleteLater()
        banks = self._cfg["banks"]
        idx = min(self._cfg.get("bank", 0), len(banks) - 1)
        cols, rows = grid_size(self._cfg)
        for i, spec in enumerate(banks[idx]["buttons"][:cols * rows]):
            b = BankButton(spec.get("label", ""))
            b.bar = self._cfg.get('bar', wb_hex(0))
            b.setStyleSheet(BankStyle.amiga_css(spec.get("fg", wb_hex(16)), spec.get("bg", wb_hex(0))))
            self._size(b)
            b.setProperty("act", spec.get("act", ""))
            b.setProperty("act2", spec.get("act2", ""))
            b.setProperty("cmd", spec.get("cmd", ""))
            b.installEventFilter(self)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self._grid.addWidget(b, i // cols, i % cols)
        nb = QPushButton(f"{banks[idx]['name']} >")
        self._size(nb)
        nb.setStyleSheet(BankStyle.amiga_css(wb_hex(16), wb_hex(0)))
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
            t.setStyleSheet(BankStyle.amiga_css(wb_hex(16), wb_hex(0)))
            t.clicked.connect(lambda _c=False, f=fn: f())
            self._grid.addWidget(t, rows, cols - 3 + n)

    def _size(self, b): #vers 1
        """Fixed height from Settings, or fitted to the font."""
        h = int(self._cfg.get("height", 0))
        if h > 0:
            b.setFixedHeight(h)
        else:
            b.setMinimumHeight(max(24, b.fontMetrics().height() + 12))

    def _edit(self): #vers 1
        """Open the button editor."""
        dlg = ButtonConfigDialog(self._cfg, self)
        if dlg.exec():
            cfg = dlg.config()
            cfg["amiga"] = self._cfg.get("amiga", True)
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
