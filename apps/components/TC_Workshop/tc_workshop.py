#!/usr/bin/env python3
#this belongs in apps/components/TC_Workshop/tc_workshop.py - Version: 2
# X-Seti - November 16 2026 - TC Workshop
"""
TC Workshop - twin panel file manager in the style of Total Commander / Directory Opus.
Copy between panels, Mirror and Clone through rsync, open archives, mount ISO / IMG.
"""

##Methods list -
# TCWorkshop._build_ribbons
# TCWorkshop._open_path
# TCWorkshop.closeEvent
# TCWorkshop._refresh_icons
# TCWorkshop.log_message
# TCWorkshop.setup_ui
# open_tc_workshop

import os
import sys

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QApplication, QVBoxLayout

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
        ml.addWidget(self.ribbon_host(self._dock_layout(self.browser, [])), 1)
        self._build_ribbons()
        self._status_widget = self._create_status_bar()
        ml.addWidget(self._status_widget)
        register_statusbar(self, self._status_widget)
        self.ribbon_restore_state()
        self._inner_mw = self._ribbon_mw
        self._apply_ribbon_layout()
        self.browser.browse_directory(self.game_root)
        self.browser._enable_twin_panel()

    def _build_ribbons(self): #vers 1
        """The browser's own toolbar buttons become the Files ribbon."""
        self.browser.adopt_toolbar(self.ribbon_toolbar("Files"))

    def _refresh_icons(self): #vers 1
        """Theme change: panel buttons and tree icons take the new colour."""
        super()._refresh_icons()
        if getattr(self, 'browser', None) is not None:
            self.browser.recolour_icons()

    def log_message(self, message: str): #vers 1
        """Browser messages go to the status bar."""
        self._set_status(message)

    def _open_path(self, path: str): #vers 1
        """Open a file with the desktop default application."""
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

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
