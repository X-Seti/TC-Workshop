#!/usr/bin/env python3
#this belongs in apps/components/TC_Workshop/tc_workshop.py - Version: 8
# X-Seti - November 16 2026 - TC Workshop
"""
TC Workshop - twin panel file manager in the style of Total Commander / Directory Opus.
Copy between panels, Mirror and Clone through rsync, open archives, mount ISO / IMG.
"""

##Methods list -
# TCWorkshop._build_ribbons
# TCWorkshop._open_path
# TCWorkshop._extra_settings_tab
# TCWorkshop._set_amiga
# TCWorkshop._set_status
# TCWorkshop._sync_copy_column
# TCWorkshop.closeEvent
# TCWorkshop.get_settings_contribution
# TCWorkshop._refresh_icons
# TCWorkshop.log_message
# TCWorkshop.setup_ui
# open_tc_workshop

import os
import sys

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QApplication, QCheckBox, QHBoxLayout, QLabel, QPushButton, QSpinBox,
                             QVBoxLayout, QWidget)

from apps.methods.statusbar_func import register_statusbar
from apps.methods.ribbon_system import RibbonMixin
from apps.methods.ribbon_dialog import RibbonIconsMixin
from apps.components.TC_Workshop.depends.diffcode import GUIWorkshop
from apps.components.File_Editor.directory_tree_browser import DirectoryTreeBrowser

App_name   = "TC Workshop"
App_build  = "Build 1"
config_key = "tc_workshop"


class TCWorkshop(RibbonIconsMixin, RibbonMixin, GUIWorkshop):  #vers 1
    App_name   = App_name
    App_build  = App_build
    App_auth   = "X-Seti"
    App_icon   = "tc_app_icon"
    config_key = config_key
    _ribbon_name = "tc_workshop"
    _RIBBON_LAYOUT_VERSION = 1

    def __init__(self, parent=None, main_window=None): #vers 1
        self._defer_setup_ui = True
        self.game_root = os.path.expanduser("~")
        super().__init__(parent, main_window)
        self.setup_ui()
        self._set_status("Twin panels: pick folders, then copy, Mirror or Clone")

    def _create_toolbar(self): #vers 1
        tb = super()._create_toolbar()
        for name in ("open_btn", "save_btn", "export_btn", "import_btn"):
            b = getattr(self, name, None)
            if b:
                b.setVisible(False)
        return tb

    def setup_ui(self): #vers 1
        ml = QVBoxLayout(self)
        ml.setContentsMargins(*self.get_content_margins())
        ml.setSpacing(self.setspacing)
        ml.addWidget(self._create_toolbar())

        self.browser = DirectoryTreeBrowser(self)
        self.browser.file_opened.connect(self._open_path)
        from apps.methods.button_bank import ButtonBank
        self._bank = ButtonBank(self.browser)
        self._bank.setVisible(bool(self._bank._cfg.get("amiga")))
        host = self.ribbon_host(self._dock_layout(self.browser, []))
        ml.addWidget(host, 1)
        ml.addWidget(self._bank)
        self._build_ribbons()
        self._status_widget = self._create_status_bar()
        ml.addWidget(self._status_widget)
        register_statusbar(self, self._status_widget)
        self.ribbon_restore_state()
        self._inner_mw = self._ribbon_mw
        self._apply_ribbon_layout()
        self.browser.browse_directory(self.game_root)
        self.browser._enable_twin_panel()
        from apps.methods.panel_chrome import PanelChrome
        self._chrome = PanelChrome(self.browser, self)
        self._chrome.attach()
        self._chrome.set_enabled(bool(self._bank._cfg.get("amiga")))
        self._sync_copy_column()

    def _build_ribbons(self): #vers 2
        """The browser's own toolbar buttons become the Files ribbon, plus copy arrows."""
        rb = self.ribbon_toolbar("Files")
        self.browser.adopt_toolbar(rb)
        from apps.methods.imgfactory_svg_icons import get_arrow_left_icon, get_arrow_right_icon
        rb.addSeparator()
        for fn, fwd, tip in ((get_arrow_right_icon, True, "Copy selected to the next panel"),
                             (get_arrow_left_icon, False, "Copy selected to the previous panel")):
            b = QPushButton()
            self.browser._tag_icon(b, fn)
            b.setToolTip(tip)
            b.setMaximumSize(32, 32)
            b.clicked.connect(lambda _c=False, f=fwd: self.browser._twin_copy(f))
            rb.addWidget(b)

    def _sync_copy_column(self): #vers 2
        """Centre copy column only when the bottom button bar is hidden."""
        col = getattr(self.browser, "_copy_col", None)
        if col is not None:
            hide = self._bank.isVisibleTo(self)
            col.set_suppressed(hide)
            sp = getattr(self.browser, "_twin_splitter", None)
            if sp is not None:
                sp.setSizes([500, 0, 500] if hide else [500, 96, 500])

    def _refresh_icons(self): #vers 1
        """Theme change: panel buttons and tree icons take the new colour."""
        super()._refresh_icons()
        if getattr(self, 'browser', None) is not None:
            self.browser.recolour_icons()

    def _set_status(self, msg: str): #vers 1
        """Status bar text, and the Dopus message line."""
        super()._set_status(msg)
        if getattr(self, "_chrome", None) is not None:
            self._chrome.set_message(msg)

    def log_message(self, message: str): #vers 1
        """Browser messages go to the status bar."""
        self._set_status(message)

    def _open_path(self, path: str): #vers 1
        """Open a file with the desktop default application."""
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _extra_settings_tab(self, tabs): #vers 1
        """Workshop Settings: Button Bank tab."""
        extra, apply_fn = self.get_settings_contribution()
        for label, widget in extra:
            tabs.addTab(widget, label)
        return apply_fn

    def _set_amiga(self, on: bool): #vers 1
        """Show or hide the Amiga Style button bank."""
        from apps.methods.button_bank import save_config
        self._bank._cfg["amiga"] = bool(on)
        save_config(self._bank._cfg)
        self._bank.setVisible(bool(on))
        self._chrome.set_enabled(bool(on))
        self._sync_copy_column()

    def get_settings_contribution(self): #vers 1
        """Settings tab: Amiga Style tick, bar colour, button config."""
        from apps.methods.button_bank import ButtonConfigDialog, grid_size, resize_grid, save_config
        w = QWidget()
        lay = QVBoxLayout(w)
        tick = QCheckBox("Amiga Style")
        tick.setToolTip("Directory Opus style button bank under the panels")
        tick.setChecked(bool(self._bank._cfg.get("amiga")))
        lay.addWidget(tick)
        colour = QPushButton("Button bar colour...")
        config = QPushButton("Button config...")
        lay.addWidget(colour)
        lay.addWidget(config)
        hrow = QHBoxLayout()
        hrow.addWidget(QLabel("Button height:"))
        height = QSpinBox()
        height.setRange(0, 80)
        height.setSpecialValueText("Auto")
        height.setSuffix(" px")
        height.setValue(int(self._bank._cfg.get("height", 0)))
        height.setToolTip("Height of every bank button; Auto fits the font")
        hrow.addWidget(height)
        hrow.addWidget(QLabel("Columns:"))
        cols_sp = QSpinBox()
        cols_sp.setRange(1, 16)
        rows_sp = QSpinBox()
        rows_sp.setRange(1, 12)
        gc, gr = grid_size(self._bank._cfg)
        cols_sp.setValue(gc)
        rows_sp.setValue(gr)
        hrow.addWidget(cols_sp)
        hrow.addWidget(QLabel("Rows:"))
        hrow.addWidget(rows_sp)
        hrow.addStretch()
        lay.addLayout(hrow)
        lay.addStretch()
        state = {"bar": self._bank._cfg.get("bar", "#909495")}

        def pick_bar():
            from apps.methods.button_bank import pick_colour
            c = pick_colour(state["bar"], w)
            if c:
                state["bar"] = c

        def open_config():
            dlg = ButtonConfigDialog(self._bank._cfg, w)
            if dlg.exec():
                cfg = dlg.config()
                cfg["amiga"] = tick.isChecked()
                self._bank.apply_config(cfg)

        colour.clicked.connect(pick_bar)
        config.clicked.connect(open_config)

        def apply_fn():
            self._bank._cfg["bar"] = state["bar"]
            self._bank._cfg["height"] = height.value()
            if (cols_sp.value(), rows_sp.value()) != grid_size(self._bank._cfg):
                resize_grid(self._bank._cfg, cols_sp.value(), rows_sp.value())
            save_config(self._bank._cfg)
            self._bank._rebuild()
            self._set_amiga(tick.isChecked())
        return [("Button Bank", w)], apply_fn

    def closeEvent(self, ev): #vers 1
        self.ribbon_save_state()
        super().closeEvent(ev)


def open_tc_workshop(main_window=None, path=None): #vers 1
    """Open TC Workshop standalone; path sets the first folder."""
    from apps.methods.imgfactory_svg_icons import SVGIconFactory
    app = QApplication.instance() or QApplication(sys.argv)
    app.setWindowIcon(SVGIconFactory.tc_app_icon(64))
    w = TCWorkshop(main_window=main_window)
    if path and os.path.isdir(path):
        w.browser._twin_navigate(path, 'left')
    w.resize(1300, 800)
    w.show()
    return w


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = open_tc_workshop(path=sys.argv[1] if len(sys.argv) > 1 else None)
    sys.exit(app.exec())
