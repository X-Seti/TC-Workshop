#!/usr/bin/env python3
#this belongs in apps/components/TC_Workshop/tc_workshop.py - Version: 18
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
import subprocess
import sys

from PyQt6.QtCore import QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QKeySequence, QShortcut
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
        self._bank.setVisible(self._bank_wanted())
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
        self._chrome._info = self._info_wanted()
        self.browser.info_pairs = self._chrome._info
        self._chrome._thumbs = bool(self._bank._cfg.get("thumbs"))
        self._chrome._thumb_px = int(self._bank._cfg.get("thumb_px", 48))
        from apps.methods import kde_actions
        from apps.methods import filetypes, open_with, open_workshop

        def _ctx(m, paths):
            both = list(paths)
            if getattr(self.browser, "info_pairs", False):          # a file's .info goes with it
                both += [p + ".info" for p in paths if os.path.isfile(p + ".info") and not p.lower().endswith(".info")]
            kde_actions.extend_menu(m, both, self.browser._refresh_all_panels, self.browser)
            open_workshop.extend_menu(m, paths, self.browser)
            filetypes.extend_menu(m, paths)
            from apps.methods import archive_open
            right = self.browser._active_tree is getattr(self.browser, "_second_tree", None)
            other = self.browser._side_path("left" if right else "right")
            m.addSeparator()
            if paths and all(archive_open.can_unpack(p) for p in paths):
                m.addAction("Unpack here").triggered.connect(lambda _c=False: self.browser.unpack(paths, os.path.dirname(paths[0])))
                m.addAction("Unpack into the other panel").triggered.connect(lambda _c=False: self.browser.unpack(paths, other))
            m.addAction("Pack into the other panel...").triggered.connect(lambda _c=False: self.browser.pack(paths, other))
            m.addSeparator()
            from apps.methods import amiga_disk
            if len(paths) == 1 and amiga_disk.is_disk(paths[0]):
                d = paths[0]
                m.addSeparator()
                m.addAction("Mount as folder").triggered.connect(lambda _c=False: self.browser._open_disk_path(d, False))
                m.addAction("Mount live (FUSE)").triggered.connect(lambda _c=False: self.browser._open_disk_path(d, True))
                m.addAction("Mount live writable (FUSE)").triggered.connect(lambda _c=False: self.browser._open_disk_path(d, True, True))
                m.addSeparator()
            dirs = [p for p in paths if os.path.isdir(p)]
            if len(dirs) == 1:
                from apps.methods import nav_store
                d = dirs[0].rstrip("/") or "/"
                if d in [b["path"] for b in nav_store.load()["bookmarks"]]:
                    m.addAction("Remove bookmark button").triggered.connect(lambda _c=False: self._mark(d, False))
                else:
                    m.addAction("Bookmark as button").triggered.connect(lambda _c=False: self._mark(d, True))
                m.addAction("Open in new tab").triggered.connect(lambda _c=False: self._chrome._new_tab(self._chrome._active(), dirs[0]))
                m.addAction("Open as Icon Window").triggered.connect(lambda _c=False, d=dirs[0]: self._icon_window(d))
            open_with.extend_menu(m, paths, self.browser._refresh_all_panels, self.browser)
            from apps.methods import morosa, morosa_dialog
            if len(paths) == 1:
                from apps.methods import morosa_formats
                if morosa_formats.classify(paths[0]) in ("installer", "dos-script"):
                    m.addAction("Show installer steps").triggered.connect(lambda _c=False, p=paths[0]: morosa_dialog.show_steps(self, p))
                if morosa_formats.classify(paths[0]) == "installer":
                    m.addAction("Run installer in Morosa").triggered.connect(lambda _c=False, p=paths[0]: morosa_dialog.run_installer(self, p, [os.path.dirname(os.path.dirname(p))]))
                if morosa_formats.classify(paths[0]) == "dos-script":
                    m.addAction("Run script in Morosa").triggered.connect(lambda _c=False, p=paths[0]: morosa_dialog.run_script(self, p))
            if len(paths) == 1 and os.path.isdir(paths[0]) and morosa_dialog.find_install(paths[0]):
                m.addAction("Install Workbench to AmiSys (Morosa)").triggered.connect(lambda _c=False, p=paths[0]: morosa_dialog.install_os(self, p))
            if len(paths) == 1 and morosa.is_exe(paths[0]):
                m.addAction("Run in Morosa").triggered.connect(lambda _c=False, p=paths[0]: morosa_dialog.run(self, p))
        self.browser.extend_context_menu = _ctx
        self.browser.nav_hook = self._chrome.nav
        from apps.methods.list_zoom import ListZoom
        self._zoom = ListZoom(self._list_zoom, self)
        for sd in ("left", "right"):
            t = self.browser._side_tree(sd)
            self._zoom.install(t)
            t._mode_seen = self._show_view
            t.itemSelectionChanged.connect(self._show_view)
            if getattr(t, "_overlay", None) is not None:
                self._zoom.install(t._overlay)
                t._overlay.itemSelectionChanged.connect(self._show_view)
        self._bank.go = self._chrome._go
        self._chrome.set_enabled(bool(self._bank._cfg.get("amiga")))
        self._sync_copy_column()
        from apps.methods import kde_look
        kde_look.set_theme(kde_look.config()["icons"])
        self._chrome.restore_session()
        QApplication.instance().aboutToQuit.connect(self._chrome._save_open_folders)

    def _build_ribbons(self): #vers 4
        """The browser's own toolbar buttons become the Files ribbon, """
        rb = self.ribbon_toolbar("Files")
        self.browser.adopt_toolbar(rb)
        rb.addSeparator()
        self._thumb_btn = self.ribbon_button(rb, "get_image_icon", "Image thumbnails (S)", self._set_thumbs,
                                             checkable=True, text="S")
        self._thumb_btn.setChecked(bool(self._bank._cfg.get("thumbs")))
        rb.addSeparator()
        self._view_btns = {}
        for n, (key, ico, tip) in enumerate((("icons", "view_icons_icon", "Icons"), ("compact", "view_compact_icon", "Compact"),
                                             ("details", "view_details_icon", "Details")), 1):
            self._view_btns[key] = self.ribbon_button(rb, ico, f"{tip} view (Ctrl+{n})", lambda _c=False, k=key: self._view(k),
                                                      checkable=True)
            QShortcut(QKeySequence(f"Ctrl+{n}"), self, activated=lambda k=key: self._view(k))
        self._hidden_btn = self.ribbon_button(rb, "hidden_files_icon", "Show hidden files (Ctrl+H)", self.browser.set_show_hidden,
                                              checkable=True)
        self._hidden_btn.setChecked(self.browser.browser_settings.get("show_hidden", False))
        self.browser.hidden_seen = self._hidden_btn.setChecked
        for keys in ("Ctrl+H", "Alt+."):
            QShortcut(QKeySequence(keys), self, activated=lambda: self.browser.set_show_hidden(not self._hidden_btn.isChecked()))
        rb.addSeparator()
        self.ribbon_button(rb, "text_smaller_icon", "Smaller text (Ctrl+-)", lambda: self._list_zoom(-2))
        self.ribbon_button(rb, "text_bigger_icon", "Bigger text (Ctrl++)", lambda: self._list_zoom(2))
        for keys, fn in (("Ctrl++", lambda: self._list_zoom(2)), ("Ctrl+=", lambda: self._list_zoom(2)),
                         ("Ctrl+-", lambda: self._list_zoom(-2)), ("Ctrl+0", lambda: self._list_zoom(0)),
                         ("Alt+F5", lambda: self.browser._twin_archive()), ("Alt+F9", lambda: self.browser._twin_unpack())):
            QShortcut(QKeySequence(keys), self, activated=fn)

    def _view(self, mode: str): #vers 1
        """Dolphin style view of the panel last used."""
        from apps.methods import pane_views
        tree = self.browser._side_tree(self._chrome._active())
        pane_views.set_mode(self.browser, tree, mode)
        pane_views.sync_btns(tree)

    def _show_view(self): #vers 1
        """View buttons follow the panel last used."""
        if getattr(self, "_chrome", None) is None:
            return
        mode = getattr(self.browser._side_tree(self._chrome._active()), "_pv", {}).get("mode", "details")
        for k, b in self._view_btns.items():
            b.setChecked(k == mode)

    def _sync_copy_column(self): #vers 2
        """Centre copy column only when the bottom button bar is hidden."""
        if getattr(self, "_chrome", None) is not None:
            self._chrome._drive_buttons()
        col = getattr(self.browser, "_copy_col", None)
        if col is not None:
            hide = self._bank.isVisibleTo(self)
            col.set_suppressed(hide)
            sp = getattr(self.browser, "_twin_splitter", None)
            if sp is not None:
                sp.setSizes([500, 0, 500] if hide else [500, 96, 500])

    def _apply_theme(self): #vers 1
        """Theme styling plus SVG scroll bar arrows when Amiga Style is off."""
        super()._apply_theme()
        aps = getattr(self, "app_settings", None)
        bank = getattr(self, "_bank", None)
        if aps is not None and not (bank is not None and bank._cfg.get("amiga")):
            from apps.methods.ui_style import scroll_arrows_css
            self.setStyleSheet(self.styleSheet() + scroll_arrows_css(aps.get_theme_colors()))
        from apps.methods import kde_look
        kc = kde_look.config()
        if any(kc.values()):
            self.setStyleSheet(self.styleSheet() + kde_look.css(kc))
        if bank is not None and int(bank._cfg.get("list_pt", 0)) > 0:
            pt = int(bank._cfg["list_pt"])
            self.setStyleSheet(self.styleSheet() + f"\nQTreeView, QTreeWidget, QListWidget, QHeaderView, DirectoryTreeBrowser QLineEdit {{ font-size:{pt}pt; }}")
        if getattr(self, "_chrome", None) is not None:
            from apps.methods import column_fit, pane_views
            for sd in ("left", "right"):
                t = self.browser._side_tree(sd)
                QTimer.singleShot(0, lambda t=t: pane_views.fit_view(t))      # after the new font has settled
                column_fit.schedule(t, self.browser._side_path(sd))

    def _refresh_icons(self): #vers 1
        """Theme change: panel buttons and tree icons take the new colour."""
        super()._refresh_icons()
        if getattr(self, 'browser', None) is not None:
            self.browser.recolour_icons()
        if getattr(self, '_bank', None) is not None:
            self._bank._rebuild()
        if getattr(self, '_chrome', None) is not None:
            self._chrome.recolour()

    def _set_status(self, msg: str): #vers 1
        """Status bar text, and the Dopus message line."""
        super()._set_status(msg)
        if getattr(self, "_chrome", None) is not None:
            self._chrome.set_message(msg)

    def log_message(self, message: str): #vers 1
        """Browser messages go to the status bar."""
        self._set_status(message)

    def _mark(self, path: str, add: bool): #vers 1
        """Add or remove a folder bookmark button."""
        from apps.methods import nav_store
        (nav_store.add_bookmark if add else nav_store.remove_bookmark)(path)
        self._bank.refresh_drives(True)
        self._chrome._drive_buttons(True)

    def _icon_window(self, folder: str): #vers 1
        """Workbench style icon window of a folder."""
        from apps.methods import icon_window

        def ctx(m, paths):
            from apps.methods import filetypes, kde_actions, open_with, open_workshop
            kde_actions.extend_menu(m, paths, None, self.browser)
            open_workshop.extend_menu(m, paths, self.browser)
            open_with.extend_menu(m, paths, None, self.browser)
            filetypes.extend_menu(m, paths)
        icon_window.open_for(folder, self._open_path, ctx)

    def _open_path(self, path: str): #vers 5
        """Remembered app for the type; else IMG Factory editor when docked; else desktop default."""
        from apps.methods import open_with
        if open_with.run_default(path):
            return
        from apps.methods import morosa, morosa_dialog
        if morosa.is_exe(path):
            morosa_dialog.run(self, path)
            return
        if path.lower().endswith(('.adf', '.hdf', '.lha', '.lzh')):
            self.browser._twin_open_item()
            return
        mw = getattr(self, "main_window", None)
        if mw is not None and hasattr(mw, "load_file_unified"):
            mw.load_file_unified(path)
            return
        from apps.methods import game_archive
        if game_archive.kind(path):
            self.browser.open_game(path)
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _extra_settings_tab(self, tabs): #vers 1
        """Workshop Settings: Button Bank tab."""
        extra, apply_fn = self.get_settings_contribution()
        for label, widget in extra:
            tabs.addTab(widget, label)
        return apply_fn

    def _list_pt(self) -> int: #vers 1
        """List text size in pt; 0 follows the theme."""
        return int(self._bank._cfg.get("list_pt", 0))

    def _list_zoom(self, step: int): #vers 2
        """Bigger or smaller text, in points; 0 goes back to the theme's size."""
        from apps.methods.button_bank import save_config
        cur = self._list_pt() or int(self.fonts['table'].pointSize() if hasattr(self, 'fonts') else 10)
        self._bank._cfg["list_pt"] = max(6, min(32, cur + step)) if step else 0
        save_config(self._bank._cfg)
        self._apply_theme()
        self._bank._rebuild()
        self._set_status(f"Text {self._bank._cfg['list_pt']} pt" if step else "Text size from the theme")

    def _set_thumbs(self, on=None): #vers 1
        """S ribbon button: image thumbnails in the lists."""
        from apps.methods.button_bank import save_config
        on = self._thumb_btn.isChecked() if on is None else bool(on)
        self._bank._cfg["thumbs"] = on
        save_config(self._bank._cfg)
        self._chrome.set_thumbs(on, int(self._bank._cfg.get("thumb_px", 48)))

    def _info_wanted(self) -> bool: #vers 1
        """Show .info icons setting; follows Amiga Style until set once."""
        cfg = self._bank._cfg
        return bool(cfg.get("show_info", cfg.get("amiga")))

    def _set_info(self, on: bool): #vers 1
        """Show or hide .info icons."""
        from apps.methods.button_bank import save_config
        self._bank._cfg["show_info"] = bool(on)
        save_config(self._bank._cfg)
        self._chrome.set_info(bool(on))

    def _bank_wanted(self) -> bool: #vers 1
        """Show Button Bank setting; follows Amiga Style until set once."""
        cfg = self._bank._cfg
        return bool(cfg.get("show_bank", cfg.get("amiga")))

    def _set_bank(self, on: bool): #vers 1
        """Show or hide the button bank under the panels."""
        from apps.methods.button_bank import save_config
        self._bank._cfg["show_bank"] = bool(on)
        save_config(self._bank._cfg)
        self._bank.setVisible(bool(on))
        self._sync_copy_column()

    def _set_amiga(self, on: bool): #vers 3
        """Amiga Style on / off: App Settings look and panel chrome."""
        from apps.methods.button_bank import save_config
        aps = getattr(self, "app_settings", None)
        if aps is not None and getattr(aps, "current_settings", None) is not None:
            from apps.methods.ui_style import set_preset
            set_preset(aps, bool(on))
            self.setStyleSheet("")                         # drop palettes cached from the old theme
            self._refresh_icons()
        self._bank._cfg["amiga"] = bool(on)
        save_config(self._bank._cfg)
        self._bank._rebuild()
        self._chrome.set_enabled(bool(on))
        self._sync_copy_column()

    def get_settings_contribution(self): #vers 1
        """Settings tab: Amiga Style tick, bar colour, button config."""
        from apps.methods.button_bank import ButtonConfigDialog, grid_size, resize_grid, save_config
        w = QWidget()
        lay = QVBoxLayout(w)
        trow = QHBoxLayout()
        tick = QCheckBox("Amiga Style")
        tick.setToolTip("Amiga title bar, gadgets, theme, fonts and panel extras")
        tick.setChecked(bool(self._bank._cfg.get("amiga")))
        bank_tick = QCheckBox("Show button bank")
        bank_tick.setToolTip("Directory Opus style button bank under the panels")
        bank_tick.setChecked(self._bank_wanted())
        info_tick = QCheckBox("Show .info icons")
        info_tick.setToolTip("Amiga .info icons on files and folders that have one")
        info_tick.setChecked(self._info_wanted())
        trow.addWidget(tick)
        trow.addWidget(bank_tick)
        trow.addWidget(info_tick)
        trow.addStretch()
        lay.addLayout(trow)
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
        zrow = QHBoxLayout()
        zrow.addWidget(QLabel("List text size:"))
        zoom_sp = QSpinBox()
        zoom_sp.setRange(0, 32)
        zoom_sp.setSpecialValueText("Theme")
        zoom_sp.setSuffix(" pt")
        zoom_sp.setValue(self._list_pt())
        zoom_sp.setToolTip("Shift or Ctrl + mouse wheel over a list also changes it")
        zrow.addWidget(zoom_sp)
        zrow.addStretch()
        lay.addLayout(zrow)
        from apps.methods import kde_look
        kc = kde_look.config()
        krow = QHBoxLayout()
        k_icons, k_font, k_cols = QCheckBox("KDE icons"), QCheckBox("KDE font"), QCheckBox("KDE colours")
        for cb, key in ((k_icons, "icons"), (k_font, "font"), (k_cols, "colours")):
            cb.setChecked(kc[key])
            cb.setToolTip("Taken from ~/.config/kdeglobals")
            krow.addWidget(cb)
        krow.addStretch()
        lay.addLayout(krow)
        from apps.methods import amiga_kde
        a_tick = QCheckBox("Use Amiga icons on the system (KDE)")
        a_tick.setToolTip("Icon theme TC Amiga, .info thumbnails and file type for Dolphin and the desktop")
        a_tick.setChecked(amiga_kde.installed())
        lay.addWidget(a_tick)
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
                cfg["show_bank"] = bank_tick.isChecked()
                cfg["show_info"] = info_tick.isChecked()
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
            self._set_bank(bank_tick.isChecked())
            self._set_info(info_tick.isChecked())
            if a_tick.isChecked() != amiga_kde.installed():
                self._set_status(amiga_kde.install() if a_tick.isChecked() else amiga_kde.remove())
            nk = {"icons": k_icons.isChecked(), "font": k_font.isChecked(), "colours": k_cols.isChecked()}
            if nk != kde_look.config():
                kde_look.save(nk)
                kde_look.set_theme(nk["icons"])
                if not nk["icons"]:
                    for sd in ("left", "right"):
                        kde_look.restore_icons(self.browser._side_tree(sd))
                self._set_amiga(self._bank._cfg.get("amiga", False))
                self._chrome._tick.start()
            if zoom_sp.value() != self._list_pt():
                self._bank._cfg["list_pt"] = zoom_sp.value()
                save_config(self._bank._cfg)
                self._apply_theme()
                self._bank._rebuild()
        return [("Button Bank", w)], apply_fn

    def closeEvent(self, ev): #vers 2
        self.ribbon_save_state()
        from apps.methods import game_archive, phone_fs
        for mod, mp in [(m, p) for m in (phone_fs, game_archive) for p in m.mounts()]:
            try:
                mod.unmount(mp)
            except (OSError, RuntimeError, subprocess.SubprocessError):
                pass                                             # in use elsewhere: it closes with the phone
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
