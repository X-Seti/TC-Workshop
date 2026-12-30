#this belongs in apps/components/File_Editor/directory_tree_browser.py - Version: 28
# X-Seti - January10 2026 - IMG Factory 1.6 - Complete Directory Tree Browser
"""
COMPLETE DIRECTORY TREE BROWSER
Single unified file browser with full functionality
NO fallback code - works or doesn't work
"""
import os
import shutil
import subprocess
import platform
import fnmatch
from typing import Dict, List, Optional
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QMenuBar, QMenu, QToolBar, QPushButton, QLineEdit, QLabel, QMessageBox,
    QInputDialog, QDialog, QFormLayout, QCheckBox, QListWidget, QSplitter
)
from PyQt6.QtCore import Qt, pyqtSignal, QSettings
try:
    try:
        from PyQt6.QtGui import QAction
    except ImportError:
        from PyQt6.QtWidgets import QAction
except ImportError:
    from PyQt6.QtWidgets import QAction
# SVG Icons
try:
    from apps.methods.imgfactory_svg_icons import (
        get_folder_icon, get_file_icon, get_img_file_icon,
        get_txd_file_icon, get_col_file_icon, get_refresh_icon,
        get_view_icon, get_edit_icon, get_image_icon,
        get_copy_icon, get_paste_icon, get_cut_icon, get_rename_icon,
        get_back_icon, get_forward_icon, get_up_icon, get_home_icon,
        get_search_icon, get_properties_icon, get_new_folder_icon,
        get_trash_icon, get_undo_icon, get_redo_icon,
        get_twin_panel_icon, get_single_panel_icon
    )
except ImportError:
    # Fallback implementations if the icons module is not available
    def get_folder_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
    
    def get_file_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_img_file_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_txd_file_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_col_file_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_refresh_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_view_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_edit_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_image_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_copy_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_paste_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_cut_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_rename_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_back_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_forward_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_up_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_home_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_search_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_properties_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_new_folder_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_trash_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_undo_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()
        
    def get_redo_icon():
        from PyQt6.QtGui import QIcon
        return QIcon()

App_name = "File_Editor"
standalone = False

##Methods list -
# apply_browser_styling
# browse_directory
# copy_files
# copy_path_to_clipboard
# count_tree_items
# create_menubar
# create_new_folder
# create_toolbar
# cut_files
# delete_selected
# file_contains_text
# get_file_type_display
# get_file_type_icon
# integrate_directory_tree_browser
# is_dark_theme
# load_browser_settings
# navigate_back
# navigate_forward
# navigate_home
# navigate_to_address
# navigate_up
# on_item_clicked
# on_item_double_clicked
# open_game
# open_in_explorer
# pack
# paste_files
# populate_tree
# populate_tree_recursive
# refresh_browser
# rename_selected
# save_browser_settings
# search_files
# set_show_hidden
# setup_connections
# setup_edit_menu
# setup_file_menu
# setup_settings_menu
# setup_tools_menu
# setup_tree_view
# setup_ui
# show_context_menu
# show_file_properties
# show_file_search_dialog
# transfer
# unpack

#TODO; The folder list folders need to be closed, until the folder is opened to show it's contents.
#Have different View options, SHow everything with icons, detailed list, short list, replicating a proper file browser.

class DirectoryTreeBrowser(QWidget):
    """Complete directory tree browser widget"""
    # Signals
    file_selected = pyqtSignal(str)
    file_opened = pyqtSignal(str)
    directory_changed = pyqtSignal(str)

    def __init__(self, parent=None): #vers 2
        super().__init__(parent)
        self.main_window = parent
        self.standalone = standalone
        self.undo_stack = []  # List of {'action': 'cut'/'delete'/'rename', 'src': ..., 'dest': ...}
        self.redo_stack = []

        self.current_path = None
        self.clipboard_files = []
        self.clipboard_operation = None
        self.navigation_history = []
        self.history_index = -1
        self.browser_settings = self.load_browser_settings()
        self._set_initial_path()
        self.setup_ui()
        self.setup_connections()


    def setup_ui(self): #vers 4
        """Setup complete browser UI - toolbar then single container (address bar + tree)"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        if self.standalone:
            self.menubar = self.create_menubar()
            layout.addWidget(self.menubar)

        self.toolbar = self.create_toolbar()
        layout.addWidget(self.toolbar)

        # Single panel container - hide/show as one unit when toggling twin view
        self._single_container = QWidget()
        sc_layout = QVBoxLayout(self._single_container)
        sc_layout.setContentsMargins(0, 0, 0, 0)
        sc_layout.setSpacing(0)

        addr_layout = QHBoxLayout()
        addr_layout.setContentsMargins(2, 2, 2, 2)
        from apps.methods.short_path import ShortPathEdit
        self.address_bar = ShortPathEdit()
        self.address_bar.setPlaceholderText("Path...")
        self.address_bar.returnPressed.connect(self.navigate_to_address)
        addr_layout.addWidget(self.address_bar)
        from apps.methods.imgfactory_svg_icons import get_go_icon
        go_btn = QPushButton()
        self._tag_icon(go_btn, get_go_icon, 16)
        go_btn.setFixedSize(24, 24)
        go_btn.setToolTip("Go")
        go_btn.clicked.connect(self.navigate_to_address)
        addr_layout.addWidget(go_btn)
        sc_layout.addLayout(addr_layout)

        self.tree = QTreeWidget()
        self._setup_tree_columns(self.tree)
        self.setup_tree_view()
        sc_layout.addWidget(self.tree)

        from apps.methods.view_modes import ViewModeController
        self.view_modes = ViewModeController(self.tree, 'dirtree', self._icon_color())   # buttons live in the DAT Browser header

        layout.addWidget(self._single_container)
        layout.setStretchFactor(self._single_container, 1)


    # Column indices
    COL_NAME     = 0
    COL_TYPE     = 1
    COL_SIZE     = 2
    COL_CREATED  = 3
    COL_MODIFIED = 4
    COL_PERMS    = 5

    def _setup_tree_columns(self, tree, label='Name'): #vers 2
        """Set columns: Name, Type, Size, Created, Modified, Perms, RW Ver"""
        from PyQt6.QtWidgets import QHeaderView
        cols = [label or 'Name', 'Type', 'Size', 'Created', 'Modified', 'Perms']
        tree.setColumnCount(len(cols))
        tree.setHeaderLabels(cols)
        hdr = tree.header()
        for i in range(len(cols)):
            hdr.setSectionResizeMode(i, QHeaderView.ResizeMode.Interactive)
        hdr.setStretchLastSection(False)
        hdr.resizeSection(0, 220)
        hdr.resizeSection(1, 160)
        hdr.resizeSection(2, 70)
        hdr.resizeSection(3, 130)
        hdr.resizeSection(4, 130)
        hdr.resizeSection(5, 50)
        hdr.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        hdr.customContextMenuRequested.connect(
            lambda pos, t=tree: self._show_column_toggle_menu(t, pos))
        if not hasattr(self, '_hidden_columns'):
            self._hidden_columns = set()
        for col in self._hidden_columns:
            tree.setColumnHidden(col, True)
        self._restore_column_widths(tree)
        hdr.sectionResized.connect(lambda idx, old, new: self._save_column_widths(tree))

    def _show_column_toggle_menu(self, tree, pos): #vers 2
        """Right-click header to show/hide columns."""
        from PyQt6.QtWidgets import QMenu
        labels = ['Name', 'Type', 'Size', 'Created', 'Modified', 'Perms']
        menu = QMenu(tree)
        for i, lbl in enumerate(labels):
            if i == 0:
                continue
            act = menu.addAction(lbl)
            act.setCheckable(True)
            act.setChecked(not tree.isColumnHidden(i))
            act.toggled.connect(lambda checked, col=i: self._toggle_column(col, checked))
        menu.exec(tree.header().mapToGlobal(pos))

    def _toggle_column(self, col, visible): #vers 1
        """Toggle column visibility on all trees."""
        if not hasattr(self, '_hidden_columns'):
            self._hidden_columns = set()
        if visible:
            self._hidden_columns.discard(col)
        else:
            self._hidden_columns.add(col)
        for t in [getattr(self, 'tree', None),
                  getattr(self, '_second_tree', None)]:
            if t:
                t.setColumnHidden(col, not visible)

    def _read_rw_version(self, file_path: str) -> str: #vers 1
        """Read RW version from first 12 bytes of DFF/TXD file."""
        try:
            with open(file_path, 'rb') as f:
                data = f.read(12)
            if len(data) < 12:
                return ''
            import struct
            version_word = struct.unpack_from('<I', data, 8)[0]
            if version_word == 0:
                return ''
            major = (version_word >> 14) & 0x3FF
            minor = (version_word >> 6) & 0xFF
            if major == 0:
                return ''
            return f'{major}.{minor:02d}'
        except Exception:
            return ''

    def setup_tree_view(self): #vers 2
        """Setup tree widget"""
        self.tree.setAlternatingRowColors(True)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)
        self.tree.itemClicked.connect(self.on_item_clicked)
        self.tree.itemDoubleClicked.connect(self.on_item_double_clicked)
        # Lazy-loading (Aug 20 2026,  "The folder list
        # folders need to be closed, until the folder is opened to
        # show it's contents") - populate_tree_recursive only ever
        # fills in one level plus lazy placeholders now; this is what
        # actually fires when a placeholder's own parent folder gets
        # expanded, swapping the placeholder for that folder's real
        # contents (see _on_tree_item_expanded's own docstring).
        self.tree.itemExpanded.connect(self._on_tree_item_expanded)
        self.tree._browser = self
        self._setup_tree_dragdrop(self.tree, 'left')

    def _setup_tree_dragdrop(self, tree, side='left'): #vers 1
        """Wire drag/drop onto a tree widget"""
        try:
            from apps.methods.dragdrop_functions import setup_tree_drag_drop, setup_tree_as_extract_target
            mw = getattr(self, 'main_window', None)
            setup_tree_drag_drop(tree, mw, side)
            setup_tree_as_extract_target(tree, mw)
        except Exception as e:
            print(f"Tree drag/drop setup error: {e}")


    def apply_browser_styling(self): #vers 1
        """Apply theme-aware styling"""
        if self.is_dark_theme():
            stylesheet = """
            QTreeWidget {
                background-color: palette(base);
                color: palette(buttonText);
                border: 1px solid palette(mid);
            }
            QTreeWidget::item:selected {
                background-color: palette(highlight);
            }
            QTreeWidget::item:hover {
                background-color: palette(base);
            }
            """
        else:
            stylesheet = """
            QTreeWidget {
                background-color: palette(buttonText);
                color: palette(windowText);
                border: 1px solid palette(mid);
            }
            QTreeWidget::item:selected {
                background-color: palette(highlight);
                color: palette(buttonText);
            }
            QTreeWidget::item:hover {
                background-color: palette(light);
            }
            """
        self.tree.setStyleSheet(stylesheet)


    def is_dark_theme(self) -> bool: #vers 1
        """Detect if dark theme is active"""
        bg_color = self.palette().color(self.backgroundRole())
        return bg_color.lightness() < 128


    def setup_connections(self): #vers 1
        """Setup signal connections"""
        pass


    def create_menubar(self): #vers 1
        """Create menu bar"""
        menubar = QMenuBar()
        file_menu = menubar.addMenu("File")
        self.setup_file_menu(file_menu)
        edit_menu = menubar.addMenu("Edit")
        self.setup_edit_menu(edit_menu)
        tools_menu = menubar.addMenu("Tools")
        self.setup_tools_menu(tools_menu)
        settings_menu = menubar.addMenu("Settings")
        self.setup_settings_menu(settings_menu)
        return menubar


    def setup_file_menu(self, menu): #vers 1
        """Setup File menu"""
        new_folder_action = QAction("New Folder", self)
        self._tag_icon(new_folder_action, get_new_folder_icon)
        new_folder_action.triggered.connect(self.create_new_folder)
        menu.addAction(new_folder_action)
        menu.addSeparator()
        properties_action = QAction("Properties", self)
        self._tag_icon(properties_action, get_properties_icon)
        properties_action.triggered.connect(self.show_file_properties)
        menu.addAction(properties_action)


    def setup_edit_menu(self, menu): #vers 1
        """Setup Edit menu"""
        cut_action = QAction("Cut", self)
        self._tag_icon(cut_action, get_cut_icon)
        cut_action.triggered.connect(self.cut_files)
        menu.addAction(cut_action)
        copy_action = QAction("Copy", self)
        self._tag_icon(copy_action, get_copy_icon)
        copy_action.triggered.connect(self.copy_files)
        menu.addAction(copy_action)
        paste_action = QAction("Paste", self)
        self._tag_icon(paste_action, get_paste_icon)
        paste_action.triggered.connect(self.paste_files)
        menu.addAction(paste_action)
        menu.addSeparator()
        delete_action = QAction("Delete", self)
        self._tag_icon(delete_action, get_trash_icon)
        delete_action.triggered.connect(self.delete_selected)
        menu.addAction(delete_action)
        rename_action = QAction("Rename", self)
        self._tag_icon(rename_action, get_rename_icon)
        rename_action.triggered.connect(self.rename_selected)
        menu.addAction(rename_action)


    def setup_tools_menu(self, menu): #vers 1
        """Setup Tools menu"""
        search_action = QAction("Search Files", self)
        self._tag_icon(search_action, get_search_icon)
        search_action.triggered.connect(self.show_file_search_dialog)
        menu.addAction(search_action)


    def setup_settings_menu(self, menu): #vers 1
        """Setup Settings menu"""
        refresh_action = QAction("Refresh", self)
        self._tag_icon(refresh_action, get_refresh_icon)
        refresh_action.triggered.connect(self._refresh_all_panels)
        menu.addAction(refresh_action)


    def _icon_color(self): #vers 1
        """Icon colour from the host window or the app theme (None = icon default)."""
        mw = self.main_window
        fn = getattr(mw, '_get_icon_color', None)
        if callable(fn):
            return fn()
        cs = getattr(getattr(mw, 'app_settings', None), 'get_theme_colors', None)
        if callable(cs):
            return (cs() or {}).get('text_primary')
        return None

    def _themed(self, fn, size: int = 24): #vers 1
        """Icon from a hub icon function in the theme colour."""
        return fn(size, self._icon_color())

    def _tag_icon(self, widget, fn, size: int = 24): #vers 1
        """Set a themed icon and remember it for recolour_icons."""
        widget.setIcon(self._themed(fn, size))
        widget._icon_fn, widget._icon_size = fn, size
        if not hasattr(self, '_icon_widgets'):
            self._icon_widgets = []
        if widget not in self._icon_widgets:
            self._icon_widgets.append(widget)

    def recolour_icons(self): #vers 1
        """Theme change: give the tagged buttons their icons in the new colour."""
        for w in getattr(self, '_icon_widgets', []):
            try:
                w.setIcon(self._themed(w._icon_fn, w._icon_size))
            except RuntimeError:
                pass
        if hasattr(self, 'view_modes'):
            self.view_modes.recolour(self._icon_color())

    def adopt_toolbar(self, ribbon): #vers 1
        """Move every toolbar button into a ribbon QToolBar; the old bar row is hidden."""
        from PyQt6.QtWidgets import QSizePolicy
        lay = self.toolbar.layout()
        parts = []                                    # snapshot: moving a widget edits the layout
        for i in range(lay.count()):
            item = lay.itemAt(i)
            if item.widget() is not None:
                parts.append(item.widget())
            elif item.spacerItem() is not None:
                expanding = item.spacerItem().sizePolicy().horizontalPolicy() == QSizePolicy.Policy.Expanding
                parts.append(None if expanding else 'sep')
        for part in parts:
            if part == 'sep':
                ribbon.addSeparator()
            elif part is not None:
                act = ribbon.addWidget(part)
                if part is self.layout_cycle_btn:
                    self._cycle_act = act
                    act.setVisible(False)
        self.toolbar.hide()

    def _set_cycle_visible(self, on: bool): #vers 1
        """Show the twin-layout cycle button (a ribbon action once adopted)."""
        act = getattr(self, '_cycle_act', None)
        if act is not None:
            act.setVisible(on)
        else:
            self.layout_cycle_btn.setVisible(on)

    def create_toolbar(self): #vers 1
        """Create toolbar - ICONS ONLY"""
        toolbar = QWidget()
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)

        back_btn = QPushButton()
        self._tag_icon(back_btn, get_back_icon)
        back_btn.setToolTip("Back")
        back_btn.setMaximumSize(32, 32)
        back_btn.clicked.connect(self.navigate_back)
        layout.addWidget(back_btn)

        forward_btn = QPushButton()
        self._tag_icon(forward_btn, get_forward_icon)
        forward_btn.setToolTip("Forward")
        forward_btn.setMaximumSize(32, 32)
        forward_btn.clicked.connect(self.navigate_forward)
        layout.addWidget(forward_btn)

        up_btn = QPushButton()
        self._tag_icon(up_btn, get_up_icon)
        up_btn.setToolTip("Up")
        up_btn.setMaximumSize(32, 32)
        up_btn.clicked.connect(self.navigate_up)
        layout.addWidget(up_btn)

        home_btn = QPushButton()
        self._tag_icon(home_btn, get_home_icon)
        home_btn.setToolTip("Home")
        home_btn.setMaximumSize(32, 32)
        home_btn.clicked.connect(self.navigate_home)
        layout.addWidget(home_btn)

        layout.addSpacing(10)

        new_folder_btn = QPushButton()
        self._tag_icon(new_folder_btn, get_new_folder_icon)
        new_folder_btn.setToolTip("New Folder")
        new_folder_btn.setMaximumSize(32, 32)
        new_folder_btn.clicked.connect(self.create_new_folder)
        layout.addWidget(new_folder_btn)

        cut_btn = QPushButton()
        self._tag_icon(cut_btn, get_cut_icon)
        cut_btn.setToolTip("Cut")
        cut_btn.setMaximumSize(32, 32)
        cut_btn.clicked.connect(self.cut_files)
        layout.addWidget(cut_btn)

        copy_btn = QPushButton()
        self._tag_icon(copy_btn, get_copy_icon)
        copy_btn.setToolTip("Copy")
        copy_btn.setMaximumSize(32, 32)
        copy_btn.clicked.connect(self.copy_files)
        layout.addWidget(copy_btn)

        paste_btn = QPushButton()
        self._tag_icon(paste_btn, get_paste_icon)
        paste_btn.setToolTip("Paste")
        paste_btn.setMaximumSize(32, 32)
        paste_btn.clicked.connect(self.paste_files)
        layout.addWidget(paste_btn)

        rename_btn = QPushButton()
        self._tag_icon(rename_btn, get_rename_icon)
        rename_btn.setToolTip("Rename")
        rename_btn.setMaximumSize(32, 32)
        rename_btn.clicked.connect(self.rename_selected)
        layout.addWidget(rename_btn)

        delete_btn = QPushButton()
        self._tag_icon(delete_btn, get_trash_icon)
        delete_btn.setToolTip("Delete")
        delete_btn.setMaximumSize(32, 32)
        delete_btn.clicked.connect(self.delete_selected)
        layout.addWidget(delete_btn)

        undo_btn = QPushButton()
        self._tag_icon(undo_btn, get_undo_icon)
        undo_btn.setToolTip("Undo")
        undo_btn.setMaximumSize(32, 32)
        undo_btn.clicked.connect(self.undo_selected)
        layout.addWidget(undo_btn)

        redo_btn = QPushButton()
        self._tag_icon(redo_btn, get_redo_icon)
        redo_btn.setToolTip("Redo")
        redo_btn.setMaximumSize(32, 32)
        redo_btn.clicked.connect(self.redo_selected)
        layout.addWidget(redo_btn)

        layout.addStretch()

        search_btn = QPushButton()
        self._tag_icon(search_btn, get_search_icon)
        search_btn.setToolTip("Search")
        search_btn.setMaximumSize(32, 32)
        search_btn.clicked.connect(self.show_file_search_dialog)
        layout.addWidget(search_btn)

        refresh_btn = QPushButton()
        self._tag_icon(refresh_btn, get_refresh_icon)
        refresh_btn.setToolTip("Refresh")
        refresh_btn.setMaximumSize(32, 32)
        refresh_btn.clicked.connect(self._refresh_all_panels)
        layout.addWidget(refresh_btn)

        layout.addSpacing(6)

        self.panel_toggle_btn = QPushButton()
        self._tag_icon(self.panel_toggle_btn, get_twin_panel_icon)
        self.panel_toggle_btn.setToolTip("Switch to twin panel view")
        self.panel_toggle_btn.setMaximumSize(32, 32)
        self.panel_toggle_btn.clicked.connect(self._toggle_panel_mode)
        layout.addWidget(self.panel_toggle_btn)

        from apps.methods.imgfactory_svg_icons import get_layout_w1left_icon
        self.layout_cycle_btn = QPushButton()
        self._tag_icon(self.layout_cycle_btn, get_layout_w1left_icon)
        self.layout_cycle_btn.setToolTip("W1 left | W2 right")
        self.layout_cycle_btn.setMaximumSize(32, 32)
        self.layout_cycle_btn.clicked.connect(self._cycle_layout)
        self.layout_cycle_btn.hide()  # only visible in twin mode (see _set_cycle_visible)
        self._layout_state = 0
        layout.addWidget(self.layout_cycle_btn)

        # Panel toggle button - cycles tabs-full / split / tree-full
        from apps.methods.imgfactory_svg_icons import get_panel_toggle_icon
        self.maximise_btn = QPushButton()
        self._tag_icon(self.maximise_btn, get_panel_toggle_icon, 20)
        self.maximise_btn.setToolTip("Toggle: tabs full / split / tree full")
        self.maximise_btn.setMaximumSize(32, 32)
        self.maximise_btn.clicked.connect(self._toggle_tree_maximise)
        layout.addWidget(self.maximise_btn)

        return toolbar


    def _toggle_tree_maximise(self): #vers 7
        """Toggle: own-full <-> split"""
        try:
            mw = self.main_window
            if not mw:
                return
            splitter = getattr(getattr(mw, 'gui_layout', None), 'content_splitter', None)
            if not splitter or splitter.count() < 2:
                return
            total = sum(splitter.sizes()) or 10000

            # Identify own index by direct widget comparison
            tree_idx = -1
            for i in range(splitter.count()):
                if splitter.widget(i) is self:
                    tree_idx = i
                    break
            if tree_idx == -1:
                tree_idx = 1  # fallback

            sizes = splitter.sizes()
            if sizes[tree_idx] >= total * 0.9:
                splitter.setSizes([total // 2, total // 2])
            else:
                s = [0, 0]
                s[tree_idx] = total
                splitter.setSizes(s)
        except Exception as e:
            if self.main_window:
                self.main_window.log_message(f"Panel toggle error: {str(e)}")

    def _toggle_panel_mode(self): #vers 1
        """Toggle between single and twin panel view"""
        if hasattr(self, '_twin_container') and self._twin_container:
            self._enable_single_panel()
        else:
            self._enable_twin_panel()

    def _cycle_layout(self): #vers 1
        """Cycle through 4 twin panel layout states"""
        from apps.methods.imgfactory_svg_icons import (
            get_layout_w1left_icon, get_layout_w1top_icon,
            get_layout_w2left_icon, get_layout_w2top_icon
        )
        if not hasattr(self, '_twin_splitter') or not self._twin_splitter:
            return

        self._layout_state = (self._layout_state + 1) % 4
        state = self._layout_state

        if state == 0:  # W1 left | W2 right
            self._twin_splitter.setOrientation(Qt.Orientation.Horizontal)
            self._twin_splitter.insertWidget(0, self._left_panel)
            self._twin_splitter.insertWidget(1, self._right_panel)
            self._tag_icon(self.layout_cycle_btn, get_layout_w1left_icon)
            self.layout_cycle_btn.setToolTip("W1 left | W2 right → click: W1 top / W2 bottom")
        elif state == 1:  # W1 top / W2 bottom
            self._twin_splitter.setOrientation(Qt.Orientation.Vertical)
            self._twin_splitter.insertWidget(0, self._left_panel)
            self._twin_splitter.insertWidget(1, self._right_panel)
            self._tag_icon(self.layout_cycle_btn, get_layout_w1top_icon)
            self.layout_cycle_btn.setToolTip("W1 top / W2 bottom → click: W2 left | W1 right")
        elif state == 2:  # W2 left | W1 right
            self._twin_splitter.setOrientation(Qt.Orientation.Horizontal)
            self._twin_splitter.insertWidget(0, self._right_panel)
            self._twin_splitter.insertWidget(1, self._left_panel)
            self._tag_icon(self.layout_cycle_btn, get_layout_w2left_icon)
            self.layout_cycle_btn.setToolTip("W2 left | W1 right → click: W2 top / W1 bottom")
        elif state == 3:  # W2 top / W1 bottom
            self._twin_splitter.setOrientation(Qt.Orientation.Vertical)
            self._twin_splitter.insertWidget(0, self._right_panel)
            self._twin_splitter.insertWidget(1, self._left_panel)
            self._tag_icon(self.layout_cycle_btn, get_layout_w2top_icon)
            self.layout_cycle_btn.setToolTip("W2 top / W1 bottom → click: W1 left | W2 right")

        self._twin_splitter.insertWidget(1, self._copy_col)
        self._copy_col.set_horizontal(self._twin_splitter.orientation() == Qt.Orientation.Horizontal)
        self._twin_splitter.setSizes([500, 96, 500])

    def _enable_twin_panel(self): #vers 4
        """Split into two independent panels - each with own address bar and tree"""
        try:
            if hasattr(self, '_twin_container') and self._twin_container:
                return
            self.view_modes.set_mode('detailed', save=False)   # twin panels need the tree

            from apps.methods.imgfactory_svg_icons import get_arrow_right_icon, get_go_icon, get_single_panel_icon
            layout = self.layout()

            # Hide single panel widgets (keep references alive)
            self._single_container.hide()

            # --- Left panel ---
            left_panel = QWidget()
            left_layout = QVBoxLayout(left_panel)
            left_layout.setContentsMargins(0, 0, 0, 0)
            left_layout.setSpacing(2)

            left_addr_layout = QHBoxLayout()
            left_addr_layout.setContentsMargins(2, 2, 2, 2)
            left_addr_layout.addWidget(QLabel("L:"))
            self._left_addr = QLineEdit()
            self._left_addr.setText(self.current_path or "")
            self._left_addr.returnPressed.connect(lambda: self._twin_navigate(self._left_addr.text(), 'left'))
            left_addr_layout.addWidget(self._left_addr)
            left_go = QPushButton()
            self._tag_icon(left_go, get_go_icon, 16)
            left_go.setFixedSize(24, 24)
            left_go.setToolTip("Go")
            left_go.clicked.connect(lambda: self._twin_navigate(self._left_addr.text(), 'left'))
            left_addr_layout.addWidget(left_go)

            left_layout.addLayout(left_addr_layout)

            self.tree.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)
            self.tree.setParent(left_panel)
            left_layout.addWidget(self.tree)

            # --- Right panel ---
            right_panel = QWidget()
            right_layout = QVBoxLayout(right_panel)
            right_layout.setContentsMargins(0, 0, 0, 0)
            right_layout.setSpacing(2)

            right_addr_layout = QHBoxLayout()
            right_addr_layout.setContentsMargins(2, 2, 2, 2)
            right_addr_layout.addWidget(QLabel("R:"))
            self._right_addr = QLineEdit()
            self._right_addr.setText(self.current_path or "")
            self._right_addr.returnPressed.connect(lambda: self._twin_navigate(self._right_addr.text(), 'right'))
            right_addr_layout.addWidget(self._right_addr)
            right_go = QPushButton()
            self._tag_icon(right_go, get_go_icon, 16)
            right_go.setFixedSize(24, 24)
            right_go.setToolTip("Go")
            right_go.clicked.connect(lambda: self._twin_navigate(self._right_addr.text(), 'right'))
            right_addr_layout.addWidget(right_go)
            right_layout.addLayout(right_addr_layout)

            self._second_tree = QTreeWidget()
            self._setup_tree_columns(self._second_tree)
            self._second_tree.setAlternatingRowColors(True)
            self._second_tree.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)
            self._second_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            self._second_tree.customContextMenuRequested.connect(self.show_context_menu)
            # Lazy-loading (Aug 20 2026) - the main tree's own signal
            # (wired in setup_tree_view) only ever covers that one
            # widget; _populate_second_tree reuses populate_tree/
            # populate_tree_recursive via a temporary self.tree swap,
            # so this panel already gets the same lazy placeholders,
            # but without its OWN itemExpanded connection those
            # placeholders would sit there forever, never actually
            # populating when this panel's own folders get expanded.
            # _on_tree_item_expanded itself is tree-agnostic (works
            # from the clicked item directly, never touches self.tree),
            # so it's safe to reuse the exact same handler here.
            self._second_tree.itemExpanded.connect(self._on_tree_item_expanded)
            self._second_tree._browser = self
            from apps.methods import pane_views
            self._second_tree.itemDoubleClicked.connect(lambda it, _c: pane_views.activate(self, self._second_tree, it))
            self._setup_tree_dragdrop(self._second_tree, 'right')
            right_layout.addWidget(self._second_tree)

            # --- Twin container ---
            self._twin_container = QWidget()
            twin_layout = QVBoxLayout(self._twin_container)
            twin_layout.setContentsMargins(0, 0, 0, 0)
            self._left_panel = left_panel
            self._right_panel = right_panel
            self._layout_state = 0
            self._twin_splitter = QSplitter(Qt.Orientation.Horizontal)
            self._twin_splitter.addWidget(left_panel)
            self._twin_splitter.addWidget(right_panel)
            from apps.methods.twin_copy_column import CopyColumn
            self._copy_col = CopyColumn()
            self._copy_col.copy_fwd.connect(lambda: self._twin_copy(True))
            self._copy_col.copy_back.connect(lambda: self._twin_copy(False))
            self._copy_col.mirror_fwd.connect(lambda: self._twin_sync('mirror'))
            self._copy_col.clone_fwd.connect(lambda: self._twin_sync('clone'))
            self._copy_col.archive_fwd.connect(self._twin_archive)
            self._copy_col.connect_remote.connect(self._twin_connect)
            self._copy_col.open_phone.connect(self._twin_phone)
            self._copy_col.unpack_fwd.connect(self._twin_unpack)
            self._copy_col.open_item.connect(self._twin_open_item)
            self._copy_col.eject_item.connect(self._twin_eject)
            self._twin_splitter.insertWidget(1, self._copy_col)
            self._twin_splitter.setCollapsible(1, False)
            self._twin_splitter.setSizes([500, 96, 500])
            twin_layout.addWidget(self._twin_splitter)

            layout.addWidget(self._twin_container)
            layout.setStretchFactor(self._twin_container, 1)
            layout.setStretchFactor(self._single_container, 0)

            if self.current_path:
                self._populate_second_tree(self.current_path)
                self._right_addr.setText(self.current_path)

            from apps.methods.imgfactory_svg_icons import get_layout_w1left_icon
            self._tag_icon(self.panel_toggle_btn, get_single_panel_icon)
            self.panel_toggle_btn.setToolTip("Switch to single panel view")
            self._tag_icon(self.layout_cycle_btn, get_layout_w1left_icon)
            self.layout_cycle_btn.setToolTip("W1 left | W2 right → click: W1 top / W2 bottom")
            self._set_cycle_visible(True)

        except Exception as e:
            import traceback
            traceback.print_exc()

    def _twin_sides(self): #vers 1
        """(first, second) panel sides by position: 'left' = W1, 'right' = W2."""
        sp = self._twin_splitter
        if sp.indexOf(self._left_panel) < sp.indexOf(self._right_panel):
            return 'left', 'right'
        return 'right', 'left'

    def _side_tree(self, side: str): #vers 1
        """Tree widget of a panel side."""
        return self.tree if side == 'left' else self._second_tree

    def _side_path(self, side: str) -> str: #vers 1
        """Address text of a panel side."""
        return (self._left_addr if side == 'left' else self._right_addr).text()

    def _refresh_side(self, side: str): #vers 1
        """Reload one panel from its address."""
        path = self._side_path(side)
        if side == 'left':
            self.browse_directory(path)
        else:
            self._populate_second_tree(path)

    def _twin_copy(self, forward: bool): #vers 1
        """Copy selected items first to second panel, or back."""
        first, second = self._twin_sides()
        if forward:
            self._copy_selected_files(first, second)
        else:
            self._copy_selected_files(second, first)

    def _copy_selected_files(self, src_side: str = 'left', dst_side: str = 'right', move: bool = False): #vers 6
        """Copy or move the selection from one panel to the other."""
        dst_path = self._side_path(dst_side)
        if not os.path.isdir(dst_path):
            QMessageBox.warning(self, "Copy", f"Destination not valid:\n{dst_path}")
            return
        self.transfer([i.data(0, Qt.ItemDataRole.UserRole) for i in self._side_tree(src_side).selectedItems()], dst_path, move)

    def transfer(self, paths: list, dst_path: str, move: bool = False, after=None): #vers 2
        """Copy or move paths into a folder; after() runs at the end, also when nothing was done."""
        if not self._transfer(paths, dst_path, move, after) and after:
            after()

    def _transfer(self, paths: list, dst_path: str, move: bool, after) -> bool: #vers 1
        """Here or on a phone. Asks about anything already there. True when a job was started."""
        from apps.methods import phone_fs, transfer_ask
        from apps.methods.dragdrop_functions import unique_name
        title = "Move" if move else "Copy"
        paths = [p for p in paths if p and os.path.lexists(p)]
        if not paths:
            return
        if getattr(self, '_transfer_on', False):
            QMessageBox.information(self, title, "Another copy is still running.")
            return
        locked = phone_fs.is_locked(dst_path)
        if move and any(phone_fs.is_locked(p) for p in paths):
            QMessageBox.information(self, title, "The phone's Android folder holds the apps' own files.\nCopy them instead.")
            return
        if locked:                                                   # an app's own files
            names = "\n".join(os.path.basename(p.rstrip(os.sep)) for p in paths[:10])
            yes = QMessageBox.StandardButton.Yes
            if QMessageBox.question(self, title, f"This is where the phone's apps keep their own files.\n\n{names}\n\ngoes into  "
                                    f"{phone_fs.far_path(dst_path)}\n\nClose the game or app on the phone first. Go ahead?",
                                    yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) != yes:
                return
        apks = [p for p in paths if p.lower().endswith(".apk") and os.path.isfile(p) and not phone_fs.is_phone(p)]
        if apks and not locked and phone_fs.is_phone(dst_path):
            box = QMessageBox(self)
            box.setWindowTitle("Phone")
            box.setText("Install on the phone, or only copy the file?\n\n" + "\n".join(os.path.basename(p) for p in apks[:10]))
            inst = box.addButton("Install", QMessageBox.ButtonRole.AcceptRole)
            only = box.addButton(title, QMessageBox.ButtonRole.ActionRole)
            box.addButton(QMessageBox.StandardButton.Cancel)
            box.exec()
            if box.clickedButton() is inst:
                rest = [p for p in paths if p not in apks]

                def installed(rc, err, lines):
                    if rc == 0:
                        self.log_message(f"Installed {len(apks)} app(s) on the phone")
                        self.transfer(rest, dst_path, move, after)
                        return
                    if rc > 0:
                        QMessageBox.warning(self, "Install", f"It would not install:\n{err}")
                    if after:
                        after()
                self._run_job(phone_fs.install_cmd(phone_fs.serial_of(dst_path), apks), "Installing...", installed)
                return True
            if box.clickedButton() is not only:
                return
        real, items, clash, taken = os.path.realpath(dst_path), [], [], set()
        for p in paths:
            src = os.path.join(os.path.realpath(os.path.dirname(p.rstrip(os.sep))), os.path.basename(p.rstrip(os.sep)))
            if (real + os.sep).startswith(src + os.sep):
                QMessageBox.warning(self, title, f"{os.path.basename(src)}\ncan't go into itself.")
                return
            d = os.path.join(dst_path, os.path.basename(src))
            if d in taken or (move and os.path.dirname(src) == real):
                continue
            taken.add(d)
            if os.path.dirname(src) == real:                         # copied beside itself
                items.append((p, unique_name(d), "new"))
            elif os.path.lexists(d):
                clash.append((p, d))
            else:
                items.append((p, d, "new"))
        same = ""
        for n, (p, d) in enumerate(clash):
            how = same
            if not how:
                how, rest = transfer_ask.ask(self, p, d, len(clash) - n - 1, not locked)
                if not how:
                    return
                same = how if rest else ""
            if how == "both":
                items.append((p, unique_name(d), "new"))
            elif how != "skip" or os.path.isdir(p):
                items.append((p, d, how))
        if not items:
            self.log_message("Nothing to copy")
            return

        def fin(rc, err, lines):
            self._transfer_on = False
            bad = [ln[2:] for ln in lines if ln.startswith("! ")]
            count = next((ln[2:] for ln in lines if ln.startswith("= ")), "")
            fresh = [d for _p, d, how in items if how == "new" and os.path.lexists(d)]
            if fresh and not move and rc == 0:
                self.undo_stack.append({'action': 'copy', 'paths': fresh})
                self.redo_stack.clear()
            for folder in {dst_path} | {os.path.dirname(p.rstrip(os.sep)) for p, _d, _h in items}:
                if phone_fs.is_phone(folder):                         # adb worked behind the folder's back
                    try:
                        os.utime(folder)
                    except OSError:
                        pass
            self._refresh_all_panels()
            if rc > 0:
                more = f"\n... and {len(bad) - 8} more" if len(bad) > 8 else ""
                QMessageBox.warning(self, title, (f"{len(bad)} could not be done. The rest was.\n\n" if count else "")
                                    + ("\n".join(bad[:8]) + more if bad else err))
            elif rc == 0:
                self.log_message(f"{'Moved' if move else 'Copied'} {count} file(s) → {dst_path}")
            else:
                self.log_message(f"{title} stopped; what was finished is kept")
            if after:
                after()
        self._transfer_on = True
        self._run_job(transfer_ask.command(items, move), "Moving..." if move else "Copying...", fin)
        return True

    def _twin_paths_ok(self, title: str): #vers 1
        """(src, dst, second side) of the two panels, or None after a warning."""
        from PyQt6.QtWidgets import QMessageBox
        first, second = self._twin_sides()
        src, dst = self._side_path(first), self._side_path(second)
        if not os.path.isdir(src) or not os.path.isdir(dst):
            QMessageBox.warning(self, title, "Both panels need a valid folder.")
            return None
        rs, rd = os.path.realpath(src), os.path.realpath(dst)
        if rs == rd or rd.startswith(rs + os.sep) or rs.startswith(rd + os.sep):
            QMessageBox.warning(self, title, "Panels must be separate folders, not inside each other.")
            return None
        return src, dst, second

    def _ask_remove(self, title: str, text: str): #vers 1
        """Trash / Delete / Cancel: None = cancel, True = delete permanently."""
        from PyQt6.QtWidgets import QMessageBox
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setText(text)
        trash = box.addButton("Move to Trash", QMessageBox.ButtonRole.AcceptRole)
        perm = box.addButton("Delete permanently", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        if box.clickedButton() is trash:
            return False
        if box.clickedButton() is perm:
            return True
        return None

    def _run_job(self, cmd, label: str, done_cb, cwd=None): #vers 3
        """Run a command in a thread with a cancellable busy dialog."""
        from PyQt6.QtWidgets import QProgressDialog
        from apps.methods.dir_sync import SyncJob
        dlg = QProgressDialog(label, "Cancel", 0, 0, self)
        dlg.setWindowTitle("Working")
        dlg.setWindowModality(Qt.WindowModality.WindowModal)
        dlg.setMinimumDuration(0)
        job = SyncJob(cmd, self, cwd)
        dlg.setAutoReset(False)
        dlg.setMinimumWidth(420)

        def show(t):
            pc, sign, rest = t.partition("%  ")
            if sign and pc.isdigit():
                dlg.setRange(0, 100)
                dlg.setValue(int(pc))
                t = rest
            dlg.setLabelText(label + "\n" + "\n".join(x[:90] for x in t.split("\t")))
            dlg.setWindowTitle(f"{pc}% - {label}" if sign and pc.isdigit() else "Working")
        job.line.connect(show)
        dlg.canceled.connect(job.cancel)

        def fin(rc, err, lines):
            dlg.canceled.disconnect()
            dlg.close()
            done_cb(rc, err, lines)
        job.done.connect(fin)
        self._sync_job = job
        dlg.show()
        job.start()

    def _twin_sync(self, mode: str): #vers 1
        """Mirror or Clone first panel folder to second panel through rsync."""
        from PyQt6.QtWidgets import QMessageBox
        from apps.methods.dir_sync import rsync_path
        if rsync_path() is None:
            QMessageBox.warning(self, mode.title(), "rsync is not installed.")
            return
        ok = self._twin_paths_ok(mode.title())
        if not ok:
            return
        src, dst, second = ok
        self._sync = {'mode': mode, 'src': src, 'dst': dst, 'second': second,
                      'root': False, 'delete': False}
        self._sync_step('plan')

    def _sync_step(self, step: str): #vers 1
        """Run the dry run ('plan') or the real rsync ('run')."""
        from apps.methods.dir_sync import rsync_cmd
        c = self._sync
        cmd = rsync_cmd(c['src'], c['dst'], c['mode'], dry=(step == 'plan'), delete=c['delete'],
                        root=c['root'], remote=self._is_remote(c['src']) or self._is_remote(c['dst']),
                        verify=self._copy_col.verify())
        label = "Scanning folders..." if step == 'plan' else f"{c['mode'].title()} in progress..."
        self._run_job(cmd, label, lambda rc, err, lines: self._sync_done(step, rc, err, lines))

    def _sync_done(self, step: str, rc: int, err: str, lines: list): #vers 2
        """Dry run result asks the user; real run result refreshes the panel."""
        from PyQt6.QtWidgets import QMessageBox
        from apps.methods.dir_sync import parse_plan, top_level, remove_paths
        c = self._sync
        title = c['mode'].title()
        if rc == -1:
            return
        if rc != 0:
            if not c['root'] and rc not in (126, 127) and 'ermission denied' in (err + ''.join(lines)):
                if QMessageBox.question(self, title, "Permission denied.\nRetry as root (pkexec)?") \
                        == QMessageBox.StandardButton.Yes:
                    c['root'] = True
                    self._sync_step(step)
                return
            QMessageBox.warning(self, title, f"rsync failed ({rc}):\n{err}")
            return
        if step == 'run':
            self.log_message(f"{title}: {c['src']} → {c['dst']}")
            self._refresh_side(c['second'])
            return
        copies, new, extras = parse_plan(lines, c['dst'])
        if not copies and not extras:
            QMessageBox.information(self, title, "Already up to date.")
            return
        over = len(copies) - new
        if self._copy_col.dry_run():
            box = QMessageBox(self)
            box.setWindowTitle(title + " - dry run")
            box.setText(f"Nothing changed.\n{new} new, {over} overwritten, {len(extras)} extra item(s) would be removed.")
            lines = [f"+ {n}" for n in copies[:400]] + [f"- {os.path.relpath(x, c['dst'])}" for x in extras[:400]]
            box.setDetailedText("\n".join(lines))
            box.exec()
            return
        if c['mode'] == 'clone':
            head = f"{c['dst']}\nbecomes an exact copy of\n{c['src']}\n"
        else:
            head = f"Update older files in\n{c['dst']}\nfrom\n{c['src']}\n"
        head += f"{new} new, {over} overwritten, {len(extras)} extra item(s) removed."
        if extras:
            permanent = self._ask_remove(title, head)
            if permanent is None:
                return
            if permanent:
                c['delete'] = True
            else:
                tops = top_level(extras)
                if remove_paths(tops, False) < len(tops):
                    QMessageBox.warning(self, title, "Some extras could not be moved to Trash.\nUse Delete permanently.")
                    return
        elif c['mode'] == 'clone' and over:
            if QMessageBox.question(self, title, head + "\nContinue?") != QMessageBox.StandardButton.Yes:
                return
        self._sync_step('run')

    def _is_remote(self, path: str) -> bool: #vers 2
        """True when path is inside an sshfs connection or on a phone."""
        from apps.methods import phone_fs
        return phone_fs.is_phone(path) or any(i['method'] == 'sshfs' and path.startswith(i['path'])
                   for i in getattr(self, '_opened_items', []))

    def _twin_archive(self): #vers 2
        """Pack the selection of the panel last used, or its whole folder, into the other panel."""
        side = 'right' if getattr(self, '_active_tree', None) is getattr(self, '_second_tree', 0) else 'left'
        src_dir, dst_dir = self._side_path(side), self._side_path('left' if side == 'right' else 'right')
        paths = [i.data(0, Qt.ItemDataRole.UserRole) for i in self._side_tree(side).selectedItems()]
        self.pack([p for p in paths if p] or [src_dir], dst_dir)

    def pack(self, paths: list, dst_dir: str): #vers 1
        """Ask for a name and kind, pack paths and put the archive in dst_dir."""
        from apps.methods import archive_open, pack_ask
        paths = [p.rstrip(os.sep) for p in paths if p and os.path.lexists(p)]
        if not paths or not os.path.isdir(dst_dir):
            QMessageBox.warning(self, "Pack", "Both panels need a valid folder.")
            return
        cwd = os.path.dirname(paths[0])
        if any(os.path.dirname(p) != cwd for p in paths):
            QMessageBox.information(self, "Pack", "Pick things from one folder at a time.")
            return
        names = [os.path.basename(p) for p in paths]
        name, fmt = pack_ask.ask(self, names, os.path.basename(cwd) if len(names) > 1 else names[0], dst_dir)
        if not name:
            return
        self._pack_run(fmt, f"{name}.{fmt}", names, cwd, dst_dir, archive_open.work_dir(dst_dir), False)

    def _pack_run(self, fmt, file, names, cwd, dst_dir, work, root): #vers 1
        from apps.methods import archive_open
        cmd = archive_open.archive_cmd(fmt, os.path.join(work, file), names, cwd, root)
        clean = lambda: shutil.rmtree(work, ignore_errors=True)
        if cmd is None:
            clean()
            QMessageBox.warning(self, "Pack", "7z is not installed.")
            return

        def fin(rc, err, lines):
            if rc == 0:
                self.transfer([os.path.join(work, file)], dst_dir, True, clean)
                return
            clean()
            if rc > 0 and not root and rc not in (126, 127) and 'ermission denied' in (err + ''.join(lines)):
                if QMessageBox.question(self, "Pack", "Permission denied.\nRetry as root (pkexec)?") \
                        == QMessageBox.StandardButton.Yes:
                    self._pack_run(fmt, file, names, cwd, dst_dir, archive_open.work_dir(dst_dir), True)
            elif rc > 0:
                QMessageBox.warning(self, "Pack", f"Packing failed ({rc}):\n{err}")
        self._run_job(cmd, f"Packing {file}...", fin, cwd=cwd)

    def _twin_unpack(self): #vers 1
        """Unpack the archives selected in the panel last used into the other panel."""
        side = 'right' if getattr(self, '_active_tree', None) is getattr(self, '_second_tree', 0) else 'left'
        self.unpack([i.data(0, Qt.ItemDataRole.UserRole) for i in self._side_tree(side).selectedItems()],
                    self._side_path('left' if side == 'right' else 'right'))

    def unpack(self, paths: list, dst_dir: str, password: str = ""): #vers 1
        """Unpack archives one after the other. Loose files get a folder named after the archive."""
        from PyQt6.QtWidgets import QInputDialog, QLineEdit
        from apps.methods import archive_open
        paths = [p for p in paths if p and archive_open.can_unpack(p)]
        if not paths or not os.path.isdir(dst_dir):
            QMessageBox.information(self, "Unpack", "Select one or more archives (zip, 7z, rar, tar, lha).\nADF and HDF disks open with Open.")
            return
        path, rest = paths[0], paths[1:]
        file, work = os.path.basename(path), archive_open.work_dir(dst_dir)
        inside = os.path.join(work, archive_open.stem(file))
        os.mkdir(inside)
        clean = lambda: shutil.rmtree(work, ignore_errors=True)
        cmd = archive_open.unpack_cmd(path, inside, password)
        if cmd is None:
            clean()
            QMessageBox.warning(self, "Unpack", "7z is not installed.")
            return

        def done():
            clean()
            if rest:
                self.unpack(rest, dst_dir)

        def fin(rc, err, lines):
            if rc == 0:
                got = os.listdir(inside)
                self.transfer([os.path.join(inside, got[0])] if len(got) == 1 else [inside], dst_dir, True, done)
                return
            clean()
            if rc > 0 and "password" in " ".join(lines).lower():
                word, ok = QInputDialog.getText(self, "Unpack", ("Wrong password for " if password else "Password for ") + file,
                                                QLineEdit.EchoMode.Password)
                if ok and word:
                    self.unpack(paths, dst_dir, word)
            elif rc > 0:
                QMessageBox.warning(self, "Unpack", f"{file}\ncould not be unpacked:\n{err}")
        self._run_job(cmd, f"Unpacking {file}...", fin)

    def _twin_connect(self): #vers 1
        """Mount user@host:/path with sshfs in the second panel (ssh key or agent login)."""
        from PyQt6.QtWidgets import QInputDialog, QMessageBox
        from apps.methods import archive_open
        if archive_open.sshfs_cmd('x@x:/') is None:
            QMessageBox.warning(self, "Connect", "sshfs is not installed.")
            return
        st = QSettings("TC-Workshop", "TC-Workshop")
        recent = st.value("recent_remotes", [], type=list)
        target, ok = QInputDialog.getItem(
            self, "Connect", "user@host:/folder   (ssh key or agent login)", recent, 0, True)
        target = target.strip()
        if not ok or not target:
            return
        cmd, mp = archive_open.sshfs_cmd(target)
        first, second = self._twin_sides()
        prev = self._side_path(second)

        def fin(rc, err, lines):
            if rc != 0:
                QMessageBox.warning(self, "Connect", f"Could not connect ({rc}):\n{err}")
                return
            st.setValue("recent_remotes", [target] + [r for r in recent if r != target][:9])
            self._opened(second, prev, mp, 'sshfs')
        self._run_job(cmd, f"Connecting to {target}...", fin)

    def _twin_phone(self): #vers 1
        """Open a running virtual phone, or a real one on USB, in the next panel."""
        from PyQt6.QtWidgets import QApplication, QInputDialog, QMessageBox
        from apps.methods import phone_fs
        if phone_fs.adb_path() is None:
            QMessageBox.warning(self, "Phone", "adb is not installed.\nIt comes with the Android SDK, or the android-tools package.")
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            found = phone_fs.devices()
        except (OSError, subprocess.SubprocessError) as e:
            found = str(e)
        finally:
            QApplication.restoreOverrideCursor()
        if isinstance(found, str):
            QMessageBox.warning(self, "Phone", f"Could not look for a phone:\n{found}")
            return
        ready = [d for d in found if d[2] == "device"]
        if not ready:
            if any(d[2] == "unauthorized" for d in found):
                QMessageBox.information(self, "Phone", "Look at the phone's screen and allow this computer,\nthen press Phone again.")
            elif found:
                QMessageBox.information(self, "Phone", "The phone is still starting. Press Phone again in a moment.")
            else:
                start = os.path.expanduser("~/.local/bin/android-games")
                if os.access(start, os.X_OK):
                    if QMessageBox.question(self, "Phone", "No phone is running.\nStart the virtual phone?") \
                            == QMessageBox.StandardButton.Yes:
                        subprocess.Popen([start], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                         stderr=subprocess.DEVNULL, start_new_session=True)
                        self.log_message("Starting the virtual phone; press Phone again when it is up")
                else:
                    QMessageBox.information(self, "Phone", "No phone found.\nStart the virtual phone, or plug one in with USB debugging on.")
            return
        serial, name, _state = ready[0]
        if len(ready) > 1:
            names = [f"{d[1]}  ({d[0]})" for d in ready]
            pick, ok = QInputDialog.getItem(self, "Phone", "Which phone?", names, 0, False)
            if not ok:
                return
            serial, name, _state = ready[names.index(pick)]
        second = self._twin_sides()[1]
        prev = self._side_path(second)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            folder, why = phone_fs.mount(serial, name), ""
        except (OSError, RuntimeError) as e:
            folder, why = "", str(e)
        finally:
            QApplication.restoreOverrideCursor()
        if not folder:
            QMessageBox.warning(self, "Phone", f"Could not open the phone:\n{why}")
            return
        if any(i['path'] == folder for i in getattr(self, '_opened_items', [])):
            self._twin_navigate(folder, second)
            return
        self._opened(second, os.path.expanduser("~") if phone_fs.is_phone(prev) else prev, folder, 'phone')

    def open_game(self, path: str, side: str = ''): #vers 1
        """Show a game archive as a read only folder in the panel it is in."""
        from PyQt6.QtWidgets import QApplication, QMessageBox
        from apps.methods import game_archive
        side = side or ('right' if getattr(self, '_active_tree', None) is getattr(self, '_second_tree', 0) else 'left')
        prev = self._side_path(side)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            folder, why = game_archive.mount(path), ""
        except (OSError, RuntimeError) as e:
            folder, why = "", str(e)
        finally:
            QApplication.restoreOverrideCursor()
        if not folder:
            QMessageBox.warning(self, "Open", f"{os.path.basename(path)}\n\n{why}")
            return
        self._opened(side, prev, folder, 'game')

    def _twin_open_item(self): #vers 3
        """Open the selected archive (extracted copy) or mount the selected ISO / IMG."""
        from PyQt6.QtWidgets import QApplication, QMessageBox
        from apps.methods import archive_open
        first, second = self._twin_sides()
        side, path = None, None
        for sd in (first, second):
            items = self._side_tree(sd).selectedItems()
            if items:
                side, path = sd, items[0].data(0, Qt.ItemDataRole.UserRole)
                break
        prev = self._side_path(side)
        from apps.methods import amiga_disk
        if path and amiga_disk.is_disk(path):                 # ADF / HDF read in code
            self._open_disk(side, prev, path, False, False)
            return
        from apps.methods import game_archive
        if path and game_archive.kind(path):                  # GTA .img / .rpf, DS game: a folder, nothing unpacked
            self.open_game(path, side)
            return
        k = 'archive' if path and path.lower().endswith('.lha') else (archive_open.kind(path) if path else None)
        if k is None:
            QMessageBox.information(self, "Open",
                                    "Select an archive (zip, 7z, rar, tar, lha), an ISO / IMG image, an ADF / HDF disk\n"
                                    "or a game archive (GTA .img, .dir, .rpf, or a DS .nds).")
            return
        if k == 'archive':
            got = archive_open.extract_cmd(path)
            if got is None:
                QMessageBox.warning(self, "Open", "7z is not installed.")
                return
            cmd, dest = got

            def fin(rc, err, lines):
                if rc != 0:
                    QMessageBox.warning(self, "Open", f"Extract failed:\n{err}")
                    return
                inner = [n for n in os.listdir(dest)]
                if len(inner) == 1 and inner[0].lower().endswith('.tar'):
                    tar = os.path.join(dest, inner[0])
                    self._run_job([cmd[0], 'x', '-y', '-o' + dest, tar], "Extracting...",
                                  lambda r, e, l: (os.remove(tar), self._opened(side, prev, dest, 'cache'))
                                  if r == 0 else QMessageBox.warning(self, "Open", f"Extract failed:\n{e}"))
                    return
                self._opened(side, prev, dest, 'cache')
            self._run_job(cmd, f"Extracting {os.path.basename(path)}...", fin)
            return
        try:
            info = archive_open.mount_image(path)
        except RuntimeError as e:
            if 'ermission denied' in str(e) or 'ot authorized' in str(e) or 'not installed' in str(e):
                if QMessageBox.question(self, "Open", f"{e}\nRetry as root (pkexec)?") \
                        != QMessageBox.StandardButton.Yes:
                    return
                try:
                    info = archive_open.mount_image(path, root=True)
                except RuntimeError as e2:
                    QMessageBox.warning(self, "Open", f"Mount failed:\n{e2}")
                    return
            else:
                QMessageBox.warning(self, "Open", f"Mount failed:\n{e}")
                return
        self._opened(side, prev, info['path'], info['method'], info.get('dev'))

    def _open_disk_path(self, path: str, live: bool, write: bool = False): #vers 1
        """Open an ADF / HDF as folder copy or live FUSE mount; side found by its folder."""
        folder = os.path.realpath(os.path.dirname(path))
        for sd in self._twin_sides():
            if os.path.realpath(self._side_path(sd) or "") == folder:
                self._open_disk(sd, self._side_path(sd), path, live, write)
                return
        first = self._twin_sides()[0]
        self._open_disk(first, self._side_path(first), path, live, write)

    def _open_disk(self, side: str, prev: str, path: str, live: bool, write: bool): #vers 1
        """Folder copy (extract) or live amifuse mount of a disk image into a panel."""
        from PyQt6.QtWidgets import QApplication, QMessageBox
        from apps.methods import amiga_disk, amiga_mount, archive_open
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            if live:
                got = amiga_mount.mount(path, write)
                self._opened(side, prev, got['path'], 'amifuse')
                self._opened_items[-1].update(image=path, mounts=got['mounts'])
                return
            dest = os.path.join(archive_open._CACHE, 'archives', os.path.basename(path))
            shutil.rmtree(dest, ignore_errors=True)
            amiga_disk.extract(path, dest)
        except (amiga_disk.DiskError, OSError, RuntimeError) as e:
            QApplication.restoreOverrideCursor()
            if not live and "live mount" in str(e) and not amiga_mount.ready():
                if QMessageBox.question(self, "Open", f"{e}\nMount live now?") == QMessageBox.StandardButton.Yes:
                    self._open_disk(side, prev, path, True, False)
                return
            QMessageBox.warning(self, "Open", f"{'Mount' if live else 'Read'} failed:\n{e}")
            return
        finally:
            QApplication.restoreOverrideCursor()
        self._opened(side, prev, dest, 'cache')
        self._opened_items[-1]['image'] = path
        self._opened_items[-1]['sig'] = amiga_mount.signature(dest)

    def _opened(self, side: str, prev: str, folder: str, method: str, dev=None): #vers 1
        """Remember what was opened and show it in the panel."""
        self._opened_items = getattr(self, '_opened_items', [])
        self._opened_items.append({'side': side, 'prev': prev, 'path': folder, 'method': method, 'dev': dev})
        self._twin_navigate(folder, side)
        self.log_message(f"Opened {folder}")

    def _twin_eject(self): #vers 1
        """Unmount opened images, remove extracted archives, return panels to earlier folders."""
        from PyQt6.QtWidgets import QMessageBox
        from apps.methods import archive_open
        items = getattr(self, '_opened_items', [])
        if not items:
            QMessageBox.information(self, "Eject", "Nothing opened.")
            return
        for info in list(items):
            try:
                self._twin_navigate(info['prev'], info['side'])
                self._eject_disk(info)
                archive_open.eject(info)
                items.remove(info)
            except Exception as e:
                QMessageBox.warning(self, "Eject", f"{info['path']}\n{e}")
        self.log_message("Ejected")

    def _eject_disk(self, info: dict): #vers 1
        """Unmount live disks; offer to write a changed ADF folder back."""
        from PyQt6.QtWidgets import QMessageBox
        from apps.methods import adf_write, amiga_mount
        if info['method'] == 'amifuse':
            for mp in info['mounts']:
                amiga_mount.unmount(mp)
            info['method'] = 'done'
        elif info.get('sig') is not None and info['image'].lower().endswith('.adf') \
                and amiga_mount.signature(info['path']) != info['sig'] and adf_write.available():
            if QMessageBox.question(self, "Eject", f"Write changes into {os.path.basename(info['image'])}?") \
                    == QMessageBox.StandardButton.Yes:
                adf_write.write_back(info['path'], info['image'])

    def _twin_navigate(self, path: str, side: str): #vers 1
        """Navigate a specific twin panel side to a path"""
        if not os.path.isdir(path):
            return
        if side == 'left':
            self.browse_directory(path)
            self._left_addr.setText(path)
        else:
            self._populate_second_tree(path)
            self._right_addr.setText(path)

    def _enable_single_panel(self): #vers 3
        """Restore single panel view"""
        try:
            if not hasattr(self, '_twin_container') or not self._twin_container:
                return

            from apps.methods.imgfactory_svg_icons import get_twin_panel_icon
            layout = self.layout()

            # Move primary tree back into single container before destroying twin
            sc_layout = self._single_container.layout()
            self.tree.setParent(self._single_container)
            sc_layout.addWidget(self.tree)

            layout.removeWidget(self._twin_container)
            self._twin_container.deleteLater()
            self._twin_container = None
            self._twin_splitter = None
            self._second_tree = None

            self.tree.setSelectionMode(QTreeWidget.SelectionMode.SingleSelection)
            self._single_container.show()
            layout = self.layout()
            layout.setStretchFactor(self._single_container, 1)

            self._tag_icon(self.panel_toggle_btn, get_twin_panel_icon)
            self.panel_toggle_btn.setToolTip("Switch to twin panel view")
            self._set_cycle_visible(False)
            self._left_panel = None
            self._right_panel = None

        except Exception as e:
            import traceback
            traceback.print_exc()

    def _populate_second_tree(self, path: str): #vers 3
        """Populate the second panel tree with the given path"""
        original_tree = self.tree
        try:
            if not hasattr(self, '_second_tree') or not self._second_tree:
                return
            self._right_current_path = path
            self._right_addr.setText(path)
            self._second_tree.clear()
            self._setup_tree_columns(self._second_tree, label=os.path.basename(path))
            self.tree = self._second_tree
            self.populate_tree(path)
            from apps.methods import column_fit
            column_fit.schedule(self._second_tree, path)
        except Exception as e:
            print(f"Second tree populate error: {e}")
        finally:
            self.tree = original_tree

    def browse_directory(self, path: str): #vers 2
        """Browse to specific directory"""
        if os.path.exists(path) and os.path.isdir(path):
            self.current_path = path
            self.address_bar.setText(path)
            if getattr(self, '_left_addr', None) is not None:
                self._left_addr.setText(path)
            self.populate_tree(path)
            from apps.methods import column_fit
            column_fit.schedule(self.tree, path)
            self.directory_changed.emit(path)
            if self.history_index < len(self.navigation_history) - 1:
                self.navigation_history = self.navigation_history[:self.history_index + 1]

            self.navigation_history.append(path)
            self.history_index = len(self.navigation_history) - 1

            # Save the current path to settings so it persists
            from PyQt6.QtCore import QSettings
            settings = QSettings("TC-Workshop", "TC-Workshop")
            settings.setValue("game_root", path)

            self.log_message(f"Browsing: {path}")


    def _set_initial_path(self):
        """Set the initial path based on project manager or other sources"""
        # Second priority: Check if main window has a game_root attribute
        if hasattr(self.main_window, 'game_root') and self.main_window.game_root:
            if os.path.exists(self.main_window.game_root):
                self.current_path = self.main_window.game_root
                self.log_message(f"Using game_root from main window: {self.main_window.game_root}")
                return

        # Third priority: Check QSettings for saved root
        from PyQt6.QtCore import QSettings
        settings = QSettings("TC-Workshop", "TC-Workshop")
        saved_root = settings.value("game_root", "", type=str)
        if saved_root and os.path.exists(saved_root):
            self.current_path = saved_root
            self.log_message(f"Using saved game root from settings: {saved_root}")
            return

        # Last resort: Use workspace directory
        workspace_dir = os.getcwd()
        self.current_path = workspace_dir
        self.log_message(f"Using workspace directory as fallback: {workspace_dir}")


    def populate_tree(self, root_path: str): #vers 3
        """Populate tree with directory contents. Lazy-loading (Aug
        20 2026  own TODO comment: "The folder list
        folders need to be closed, until the folder is opened to show
        it's contents") - only the root's own direct children are
        populated eagerly now; every folder that has any real
        contents gets a single placeholder child instead of its real
        contents being walked immediately, and only gets genuinely
        populated the first time it's actually expanded (see _on_
        tree_item_expanded). Was eagerly recursing 3 whole levels deep
        on every single load before this - for a large real game
        install's own directory tree, that could mean walking and
        building thousands of tree items the person may never even
        look at, every single time a root path was set."""
        try:
            self.tree.clear()
            root_item = QTreeWidgetItem(self.tree)
            root_item.setText(0, os.path.basename(root_path) or root_path)
            root_item.setData(0, Qt.ItemDataRole.UserRole, root_path)
            root_item.setIcon(0, self._themed(get_folder_icon))
            self.populate_tree_recursive(root_item, root_path)
            #  fix (Aug 20 2026,  "the other bug with dir
            # tree is all the folders are open, they need to start
            # colapsed") - every folder below the root already starts
            # collapsed (via the lazy-loading placeholder above), but
            # the root item itself was still force-expanded here,
            # immediately showing its own direct children regardless -
            # left uncalled now, so the whole real tree genuinely
            # starts fully collapsed, root included.
            # root_item.setExpanded(True)
            from apps.methods import pane_views
            pane_views.after(self, self.tree, root_path)
            self.log_message(f"Loaded: {root_path}")
        except Exception as e:
            self.log_message(f"Error populating tree: {str(e)}")

    def _on_tree_item_expanded(self, item): #vers 1
        """Populate a folder's real contents the first time it's
        actually expanded (Aug 20 2026  own lazy-loading
        request - see populate_tree's own docstring for the full
        reasoning). Detects "not populated yet" by checking for the
        single dummy placeholder child _add_lazy_placeholder left
        behind (marked via a dedicated UserRole+1 flag, not by text
        content, so a real folder or file that happens to be named
        the same as the placeholder text is never mistaken for one) -
        removes it, then populates this folder's own real, direct
        children the same way populate_tree_recursive already always
        has, each of THOSE getting their own fresh placeholder if they
        have contents of their own, so expanding stays lazy at every
        depth, not just the first level."""
        if item.childCount() != 1:
            return
        child = item.child(0)
        if not child.data(0, Qt.ItemDataRole.UserRole + 1):
            return   # a real child, not the placeholder - already populated
        item.removeChild(child)
        dir_path = item.data(0, Qt.ItemDataRole.UserRole)
        if dir_path:
            self.populate_tree_recursive(item, dir_path)

    def _add_lazy_placeholder(self, parent_item, dir_path): #vers 1
        """Add a single, cheap placeholder child to parent_item so its
        own expand arrow shows, without actually reading dir_path's
        real contents yet (Aug 20 2026  own lazy-loading
        request). Uses os.scandir's own iterator directly rather than
        os.listdir - only needs to know whether at least one entry
        exists at all, not build a full list of them, so this stays
        cheap even for a folder with thousands of real entries inside
        it that won't actually be read until it's genuinely expanded."""
        try:
            with os.scandir(dir_path) as it:
                every = self.browser_settings.get('show_hidden', False)
                has_contents = any(every or not e.name.startswith('.') for e in it)
        except (PermissionError, OSError):
            has_contents = False
        if not has_contents:
            return
        placeholder = QTreeWidgetItem(parent_item)
        placeholder.setText(0, "Loading...")
        placeholder.setData(0, Qt.ItemDataRole.UserRole + 1, True)

    def count_tree_items(self, item): #vers 1
        """Count total items in tree"""
        if not item:
            return 0
        count = 1
        for i in range(item.childCount()):
            count += self.count_tree_items(item.child(i))
        return count


    def populate_tree_recursive(self, parent_item: QTreeWidgetItem,
                                dir_path: str): #vers 2
        """Populate parent_item with dir_path's own direct children
        only - one level, not recursive any more despite the method's
        own name (kept for every existing external caller rather than
        renamed, and because it still recurses conceptually via lazy
        placeholders + _on_tree_item_expanded, just spread out over
        real user interaction instead of all at once upfront). Each
        folder child that has any real contents of its own gets a
        single lazy placeholder (see _add_lazy_placeholder) instead of
        being walked immediately - see populate_tree's own docstring
        for the full reasoning behind this Aug 20 2026 change."""
        try:
            all_items = os.listdir(dir_path)
            if not self.browser_settings.get('show_hidden', False):
                filtered_items = [item for item in all_items if not item.startswith('.')]
            else:
                filtered_items = all_items[:]
            directories = []
            files = []
            for item in filtered_items:
                item_path = os.path.join(dir_path, item)
                try:
                    if os.path.isdir(item_path):
                        directories.append(item)
                    elif os.path.isfile(item_path):
                        files.append(item)
                except (PermissionError, OSError):
                    continue
            directories.sort(key=str.lower)
            files.sort(key=str.lower)
            from datetime import datetime
            import stat as _stat

            def _perms_str(mode: int) -> str:
                """Return e.g. '755  rwxr-xr-x' from a stat st_mode value."""
                octal = oct(_stat.S_IMODE(mode))[2:]
                flags = (
                    (_stat.S_IRUSR, 'r'), (_stat.S_IWUSR, 'w'), (_stat.S_IXUSR, 'x'),
                    (_stat.S_IRGRP, 'r'), (_stat.S_IWGRP, 'w'), (_stat.S_IXGRP, 'x'),
                    (_stat.S_IROTH, 'r'), (_stat.S_IWOTH, 'w'), (_stat.S_IXOTH, 'x'),
                )
                rwx = ''.join(c if mode & bit else '-' for bit, c in flags)
                return f"{octal}  {rwx}"

            for directory in directories:
                item_path = os.path.join(dir_path, directory)
                tree_item = QTreeWidgetItem(parent_item)
                tree_item.setText(0, directory)
                tree_item.setData(0, Qt.ItemDataRole.UserRole, item_path)
                tree_item.setIcon(0, self._themed(get_folder_icon))
                tree_item.setText(self.COL_TYPE, 'Folder')
                try:
                    st = os.stat(item_path)
                    tree_item.setText(self.COL_CREATED,
                        datetime.fromtimestamp(st.st_ctime).strftime('%d %b %Y %H:%M'))
                    tree_item.setText(self.COL_MODIFIED,
                        datetime.fromtimestamp(st.st_mtime).strftime('%d %b %Y %H:%M'))
                    tree_item.setText(self.COL_PERMS, _perms_str(st.st_mode))
                except Exception:
                    pass
                self._add_lazy_placeholder(tree_item, item_path)
            for file in files:
                item_path = os.path.join(dir_path, file)
                tree_item = QTreeWidgetItem(parent_item)
                tree_item.setText(0, file)
                tree_item.setData(0, Qt.ItemDataRole.UserRole, item_path)
                file_ext = os.path.splitext(file)[1].lower()
                tree_item.setIcon(0, self.get_file_type_icon(file_ext))
                type_label = self.get_file_type_display(file_ext)
                if file_ext in ('.dff', '.txd'):
                    rw = self._read_rw_version(item_path)
                    if rw and not rw.startswith('Unknown'):
                        type_label = f'{type_label} {rw}'
                tree_item.setText(self.COL_TYPE, type_label)
                try:
                    st = os.stat(item_path)
                    sz = st.st_size
                    if sz >= 1048576:
                        tree_item.setText(self.COL_SIZE, f'{sz/1048576:.1f} MB')
                    elif sz >= 1024:
                        tree_item.setText(self.COL_SIZE, f'{sz/1024:.1f} KB')
                    else:
                        tree_item.setText(self.COL_SIZE, f'{sz} B')
                    tree_item.setText(self.COL_CREATED,
                        datetime.fromtimestamp(st.st_ctime).strftime('%d %b %Y %H:%M'))
                    tree_item.setText(self.COL_MODIFIED,
                        datetime.fromtimestamp(st.st_mtime).strftime('%d %b %Y %H:%M'))
                    tree_item.setText(self.COL_PERMS, _perms_str(st.st_mode))
                except Exception:
                    pass

        except Exception:
            pass


    def get_file_type_icon(self, file_ext: str): #vers 2
        """Get icon for file type - SVG for known types, system icon for others"""
        icon_map = {
            '.img': get_img_file_icon,
            '.txd': get_txd_file_icon,
            '.col': get_col_file_icon,
            '.dff': get_image_icon,
            '.ide': get_edit_icon,
            '.ipl': get_view_icon,
            '.dat': get_file_icon,
            '.hxd': get_file_icon,
            '.mxd': get_file_icon,
            '.agr': get_file_icon,
            '.lvz': get_file_icon,
        }
        if file_ext in icon_map:
            return self._themed(icon_map[file_ext])
        # Fall back to system icon provider for everything else
        try:
            from PyQt6.QtWidgets import QFileIconProvider
            from PyQt6.QtCore import QFileInfo
            provider = QFileIconProvider()
            # We only have the extension, use a dummy filename
            return provider.icon(QFileInfo(f'dummy{file_ext}'))
        except Exception:
            return self._themed(get_file_icon)


    def get_file_type_display(self, file_ext: str) -> str: #vers 2
        """Get display name for file type"""
        type_map = {
            '.img': 'IMG Archive',
            '.txd': 'Texture Dictionary',
            '.col': 'Collision File',
            '.dff': '3D Model',
            '.ide': 'Item Definition',
            '.ipl': 'Item Placement',
            '.dat': 'Data File',
            '.hxd': 'Bully Anim Data',
            '.mxd': 'Bully Motion Data',
            '.agr': 'Bully Anim Group',
            '.lvz': 'LVZ Archive',
            '.py':  'Python Script',
            '.exe': 'Executable',
            '.bmp': 'Bitmap Image',
            '.png': 'PNG Image',
            '.jpg': 'JPEG Image',
            '.txt': 'Text File',
            '.xml': 'XML File',
            '.cfg': 'Config File',
            '.ini': 'Config File',
            '.lua': 'Lua Script',
            '.dff': '3D Model (DFF)',
        }
        return type_map.get(file_ext, f'{file_ext[1:].upper()} File' if file_ext else 'File')


    def on_item_clicked(self, item, column): #vers 2
        """Handle item click - store selected path on main_window"""
        file_path = item.data(0, Qt.ItemDataRole.UserRole)
        if file_path and os.path.isfile(file_path):
            self.file_selected.emit(file_path)
            # Store on main_window so toolbar buttons can use it
            w = self.parent()
            while w and not hasattr(w, 'log_message'):
                w = w.parent()
            if w:
                w._dir_tree_selected_file = file_path


    def on_item_double_clicked(self, item, column): #vers 6
        """Handle item double-click — routes to smart editor for known data files."""
        from apps.methods import pane_views
        if item.data(0, pane_views.ROLE_UP):
            pane_views.activate(self, self.tree, item)
            return
        file_path = item.data(0, Qt.ItemDataRole.UserRole)
        if os.path.isdir(file_path):
            self.browse_directory(file_path)
        elif os.path.isfile(file_path):
            self.file_opened.emit(file_path)


    def show_context_menu(self, position): #vers 11
        """Show context menu - tracks which tree triggered it"""
        # Identify which tree sent the signal
        sender = self.sender()
        active_tree = sender if sender in (self.tree, getattr(self, '_second_tree', None)) else self.tree
        self._active_tree = active_tree

        item = active_tree.itemAt(position)
        if not item or (item.data(0, Qt.ItemDataRole.UserRole) is None and not item.isHidden()
                        and item.data(0, Qt.ItemDataRole.UserRole + 50)):
            self._pane_menu(active_tree, getattr(self, '_ctx_global', None) or active_tree.mapToGlobal(position))
            return
        menu = QMenu(self)
        file_path = item.data(0, Qt.ItemDataRole.UserRole)
        if os.path.isfile(file_path):
            open_action = QAction("Open", self)
            self._tag_icon(open_action, get_folder_icon)
            open_action.triggered.connect(lambda: self.file_opened.emit(file_path))
            menu.addAction(open_action)

            if os.path.splitext(file_path)[1].lower() in ('.wav', '.mp3', '.ogg', '.flac'):
                play_action = QAction("Play", self)
                play_action.triggered.connect(
                    lambda _=False, p=file_path: self._play_audio_file(p))
                menu.addAction(play_action)
            if os.path.splitext(file_path)[1].lower() in ('.txt', '.cfg', '.ini', '.log', '.md', '.json', '.xml', '.sh', '.py'):
                edit_action = QAction(f"Edit  {os.path.basename(file_path)}", self)
                edit_action.triggered.connect(
                    lambda _=False, p=file_path: self._edit_text_file(p))
                menu.addAction(edit_action)

            menu.addSeparator()
        copy_action = QAction("Copy", self)
        self._tag_icon(copy_action, get_copy_icon)
        copy_action.triggered.connect(self.copy_files)
        menu.addAction(copy_action)
        cut_action = QAction("Cut", self)
        self._tag_icon(cut_action, get_cut_icon)
        cut_action.triggered.connect(self.cut_files)
        menu.addAction(cut_action)
        paste_action = QAction("Paste", self)
        self._tag_icon(paste_action, get_paste_icon)
        paste_action.triggered.connect(self.paste_files)
        menu.addAction(paste_action)
        menu.addSeparator()
        # Move to parent directory
        if file_path and os.path.exists(file_path):
            parent_dir = os.path.dirname(os.path.dirname(file_path))
            if parent_dir and os.path.isdir(parent_dir):
                move_up_action = QAction(f"Move to /{os.path.basename(parent_dir) or '..'}", self)
                self._tag_icon(move_up_action, get_folder_icon)
                move_up_action.triggered.connect(
                    lambda: self._move_selected_to_parent(file_path))
                menu.addAction(move_up_action)
        menu.addSeparator()
        delete_action = QAction("Delete", self)
        self._tag_icon(delete_action, get_trash_icon)
        delete_action.triggered.connect(self.delete_selected)
        menu.addAction(delete_action)
        rename_action = QAction("Rename", self)
        self._tag_icon(rename_action, get_rename_icon)
        rename_action.triggered.connect(self.rename_selected)
        menu.addAction(rename_action)
        menu.addSeparator()
        copy_path_action = QAction("Copy Path", self)
        self._tag_icon(copy_path_action, get_copy_icon)
        copy_path_action.triggered.connect(lambda: self.copy_path_to_clipboard(file_path))
        menu.addAction(copy_path_action)
        explorer_action = QAction("Open in File Manager", self)
        self._tag_icon(explorer_action, get_folder_icon)
        explorer_action.triggered.connect(lambda: self.open_in_explorer(file_path))
        menu.addAction(explorer_action)
        menu.addSeparator()
        props_action = QAction("Properties", self)
        self._tag_icon(props_action, get_properties_icon)
        props_action.triggered.connect(self.show_file_properties)
        menu.addAction(props_action)
        hook = getattr(self, "extend_context_menu", None)       # host adds its own entries
        if hook:
            hook(menu, [i.data(0, Qt.ItemDataRole.UserRole) for i in active_tree.selectedItems() if not i.isHidden()] or [file_path])
        menu.exec(getattr(self, '_ctx_global', None) or active_tree.mapToGlobal(position))

    def _get_mini_player(self): #vers 1
        """Get (creating once, first time it's needed) the shared
        MiniAudioPlayer widget (Aug 20 2026,  "maybe a
        tooltip player, showing just the name, and a progress bar,
        stop, start") - one real widget instance reused for every
        real file played from Dir Tree, shown as a real, small,
        floating window rather than a modal dialog so   can keep
        browsing while something plays."""
        player = getattr(self, '_mini_player', None)
        if player is not None:
            return player
        try:
            from apps.methods.audioparser import MiniAudioPlayer
        except ImportError as e:
            self.log_message(f"Couldn't load the mini player: {e}")
            return None
        player = MiniAudioPlayer(self)
        player.setWindowTitle("Audio Preview")
        player.setWindowFlags(Qt.WindowType.Tool)
        player.resize(320, 90)
        self._mini_player = player
        return player

    def _play_audio_file(self, path): #vers 2
        """Play a standard audio file directly (Aug 20 2026, per
         : "dir tree shows audio files, so we can now right click
        them to play").

         fix (Aug 20 2026,  "wav plays. mp3 doesn't seen
        to work.") - switched from QSoundEffect to the shared
        MiniAudioPlayer's own QMediaPlayer. QSoundEffect is built for
        short, low-latency, uncompressed-or-Ogg sound effects and does
        not decode MP3 at all - that mismatch was the real, direct
        cause of the bug, not anything wrong with the MP3 files
        themselves. QMediaPlayer is Qt's own real, full media pipeline
        and decodes MP3 correctly, plus gives the real name/progress
        bar/stop/start mini player   also asked for."""
        player = self._get_mini_player()
        if player is None:
            return
        player.load_and_play(path)
        player.show()
        player.raise_()
        self.log_message(f"Playing: {os.path.basename(path)}")

    def _edit_text_file(self, file_path: str): #vers 3
        """Open a text file in the desktop default editor."""
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
        self.log_message(f"Edit: {os.path.basename(file_path)}")

    def _move_selected_to_parent(self, file_path): #vers 1
        """Move selected items up one directory level."""
        import shutil
        active_tree = getattr(self, '_active_tree', self.tree)
        selected = active_tree.selectedItems()
        if not selected:
            selected = [active_tree.itemAt(active_tree.viewport().mapFromGlobal(
                active_tree.cursor().pos()))]
        parent_dir = os.path.dirname(os.path.dirname(file_path))
        if not parent_dir or not os.path.isdir(parent_dir):
            return
        moved = 0
        for item in selected:
            if not item:
                continue
            src = item.data(0, Qt.ItemDataRole.UserRole)
            if not src or not os.path.exists(src):
                continue
            dst = os.path.join(parent_dir, os.path.basename(src))
            try:
                shutil.move(src, dst)
                moved += 1
            except Exception as e:
                self.log_message(f"Move error: {e}")
        if moved:
            self.log_message(f"Moved {moved} item(s) → {parent_dir}")
            self.browse_directory(self.current_path)

    def _save_column_widths(self, tree): #vers 1
        """Save column widths to QSettings."""
        from PyQt6.QtCore import QSettings
        s = QSettings("TC-Workshop", "TC-Workshop")
        widths = [tree.columnWidth(i) for i in range(tree.columnCount())]
        s.setValue("dirtree/col_widths", widths)

    def _restore_column_widths(self, tree): #vers 1
        """Restore column widths from QSettings."""
        from PyQt6.QtCore import QSettings
        s = QSettings("TC-Workshop", "TC-Workshop")
        widths = s.value("dirtree/col_widths", None)
        if not widths:
            return
        try:
            for i, w in enumerate(widths):
                if i < tree.columnCount() and int(w) > 0:
                    tree.setColumnWidth(i, int(w))
        except Exception:
            pass

    def navigate_back(self): #vers 2
        """Navigate back in history"""
        if getattr(self, 'nav_hook', None):
            self.nav_hook('back')
            return
        if self.history_index > 0:
            self.history_index -= 1
            path = self.navigation_history[self.history_index]
            self.current_path = path
            self.address_bar.setText(path)
            self.populate_tree(path)


    def navigate_forward(self): #vers 2
        """Navigate forward in history"""
        if getattr(self, 'nav_hook', None):
            self.nav_hook('forward')
            return
        if self.history_index < len(self.navigation_history) - 1:
            self.history_index += 1
            path = self.navigation_history[self.history_index]
            self.current_path = path
            self.address_bar.setText(path)
            self.populate_tree(path)


    def navigate_up(self): #vers 2
        """Navigate to parent directory"""
        if getattr(self, 'nav_hook', None):
            self.nav_hook('up')
            return
        if self.current_path:
            parent = os.path.dirname(self.current_path)
            if parent != self.current_path:
                self.browse_directory(parent)


    def navigate_home(self): #vers 2
        """Navigate to home directory"""
        if getattr(self, 'nav_hook', None):
            self.nav_hook('home')
            return
        home_path = os.path.expanduser("~")
        self.browse_directory(home_path)


    def navigate_to_address(self): #vers 1
        """Navigate to address bar path"""
        path = self.address_bar.text()
        if os.path.exists(path):
            self.browse_directory(path)
        else:
            QMessageBox.warning(self, "Invalid Path", f"Path does not exist: {path}")


    def create_new_folder(self): #vers 2
        """Create new folder in the active pane"""
        base = self._active_dir()
        if not base:
            QMessageBox.warning(self, "No Directory", "Navigate to a directory first")
            return
        name, ok = QInputDialog.getText(self, "New Folder", "Folder name:")
        if ok and name:
            new_path = os.path.join(base, name)
            try:
                os.makedirs(new_path, exist_ok=False)
                self._refresh_all_panels()
                self.log_message(f"Created folder: {name}")
            except FileExistsError:
                QMessageBox.warning(self, "Exists", f"Folder '{name}' already exists")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to create folder: {str(e)}")


    def _active_dir(self) -> str: #vers 1
        """Folder shown in the pane last used."""
        t = getattr(self, '_active_tree', self.tree)
        if getattr(self, '_left_addr', None) is None:
            return self.current_path
        return self._side_path('right' if t is getattr(self, '_second_tree', None) else 'left')

    def _clip_selection(self, op: str): #vers 1
        """Remember the active pane's selection for copy or cut."""
        tree = getattr(self, '_active_tree', self.tree)
        paths = [i.data(0, Qt.ItemDataRole.UserRole) for i in tree.selectedItems()]
        paths = [p for p in paths if p]
        if paths:
            self.clipboard_files = paths
            self.clipboard_operation = op
            self.log_message(f"{'Copied' if op == 'copy' else 'Cut'} {len(paths)} item(s)")

    def copy_files(self): #vers 2
        """Copy selected files to clipboard"""
        self._clip_selection('copy')

    def cut_files(self): #vers 3
        """Cut selected files; the move happens on paste."""
        self._clip_selection('cut')

    def paste_files(self): #vers 4
        """Paste into the folder of the pane last used."""
        dest_dir = self._active_dir()
        if not self.clipboard_files or not dest_dir or not os.path.isdir(dest_dir):
            return
        files, cut = self.clipboard_files[:], self.clipboard_operation == 'cut'
        if cut:
            self.clipboard_files = []
        self.transfer(files, dest_dir, cut)

    def set_show_hidden(self, on: bool): #vers 1
        """Show or hide names that start with a dot, in both panels; remembered."""
        self.browser_settings['show_hidden'] = bool(on)
        self.save_browser_settings()
        self._refresh_all_panels()
        self.log_message("Hidden files shown" if on else "Hidden files hidden")
        if getattr(self, 'hidden_seen', None):
            self.hidden_seen(bool(on))

    def _pane_menu(self, tree, global_pos): #vers 2
        """Menu for empty space in a pane: paste, new folder, select all, refresh."""
        self._active_tree = tree
        menu = QMenu(self)
        paste = menu.addAction("Paste")
        paste.setEnabled(bool(self.clipboard_files))
        paste.triggered.connect(self.paste_files)
        menu.addAction("New Folder", self.create_new_folder)
        menu.addSeparator()
        menu.addAction("Select All", tree.selectAll)
        hid = menu.addAction("Show hidden files")
        hid.setCheckable(True)
        hid.setChecked(self.browser_settings.get('show_hidden', False))
        hid.triggered.connect(self.set_show_hidden)
        menu.addAction("Refresh", self._refresh_all_panels)
        menu.exec(global_pos)


    def delete_selected(self): #vers 9
        active_tree = getattr(self, '_active_tree', self.tree)
        selected_items = active_tree.selectedItems()
        if not selected_items:
            return
        from apps.methods import delete_dialog
        from apps.methods import amiga_info
        from PyQt6.QtWidgets import QApplication
        own = QApplication.windowIcon()
        shown = [(it.data(0, Qt.ItemDataRole.UserRole), it.icon(0) if it.data(0, amiga_info._ROLE_DONE) else own)
                 for it in selected_items if not it.isHidden()]
        shown = [e for e in shown if e[0]]
        from apps.methods import phone_fs
        paths = [it.data(0, Qt.ItemDataRole.UserRole) for it in selected_items]
        paths = [p for p in paths if p]
        if paths and phone_fs.is_phone(paths[0]):
            self._phone_delete(paths, shown)
            return
        how = delete_dialog.ask(self, shown, len(selected_items) - len(shown))
        if not how:
            return
        try:
            if how == 'trash':
                from send2trash import send2trash
            for path in paths:
                if path and os.path.lexists(path):
                    if how == 'trash':
                        send2trash(path)
                    elif os.path.isdir(path) and not os.path.islink(path):
                        shutil.rmtree(path)
                    else:
                        os.remove(path)
            self._refresh_all_panels()
            self.log_message(f"{'Moved to trash' if how == 'trash' else 'Deleted'} {len(paths)} item(s)")
            if how == 'trash':
                self.undo_stack.append({'action': 'trash', 'paths': paths})
                self.redo_stack.clear()
        except ImportError:
            QMessageBox.critical(self, "Missing Dependency", "send2trash not installed.\nRun: pip install send2trash")
        except Exception as e:
            QMessageBox.critical(self, "Delete Error", f"Error: {str(e)}")


    def _phone_delete(self, paths: list, shown: list): #vers 1
        """Delete on a phone, which has no wastebin."""
        from apps.methods import delete_dialog, phone_fs
        kept = [p for p in paths if phone_fs.is_kept(p)]
        if kept:
            QMessageBox.information(self, "Delete", f"{phone_fs.far_path(kept[0])}\n\nAndroid needs this folder itself.\n"
                                    "Open it and delete what is inside.")
            return
        note = "A phone has no wastebin, so this deletes for good."
        if any(phone_fs.is_locked(p) for p in paths):
            note += "\nThese are apps' own files. An app that is still installed may lose its settings or have to download again."
        if delete_dialog.ask(self, shown, 0, False, note) != 'delete':
            return
        folders = {os.path.dirname(p.rstrip(os.sep)) for p in paths}

        def fin(rc, err, lines):
            for folder in folders:
                try:
                    os.utime(folder)                                  # read its list again
                except OSError:
                    pass
            self._refresh_all_panels()
            if rc > 0:
                QMessageBox.warning(self, "Delete", "Not everything could be deleted:\n" + "\n".join(
                    ln for ln in lines if ": " in ln and " of " not in ln.split(": ")[0])[-900:])
            elif rc == 0:
                self.log_message(f"Deleted {len(paths)} item(s) on the phone")
        self._run_job(phone_fs.delete_cmd(paths), "Deleting...", fin)

    def rename_selected(self): #vers 5
        first = getattr(self, '_active_tree', self.tree)
        for tree in (first, self.tree, getattr(self, '_second_tree', None)):
            selected_items = [i for i in tree.selectedItems() if not i.isHidden() and i.data(0, Qt.ItemDataRole.UserRole)] if tree else []
            if selected_items:
                break
        if not selected_items:
            return
        item = selected_items[0]
        old_path = item.data(0, Qt.ItemDataRole.UserRole)
        old_name = os.path.basename(old_path)
        new_name, ok = QInputDialog.getText(self, "Rename", "New name:", text=old_name)
        if ok and new_name and new_name != old_name:
            try:
                new_path = os.path.join(os.path.dirname(old_path), new_name)
                os.rename(old_path, new_path)
                if getattr(self, 'info_pairs', False) and not old_path.lower().endswith('.info') \
                        and os.path.isfile(old_path + '.info') and not os.path.exists(new_path + '.info'):
                    os.rename(old_path + '.info', new_path + '.info')       # .info follows its file
                self._refresh_all_panels()
                self.log_message(f"Renamed: {old_name} → {new_name}")
                self.undo_stack.append({'action': 'rename', 'old': old_path, 'new': new_path})
                self.redo_stack.clear()
            except Exception as e:
                QMessageBox.critical(self, "Rename Error", f"Error: {str(e)}")


    def undo_selected(self): #vers 2
        if not self.undo_stack:
            self.log_message("Nothing to undo")
            return
        action = self.undo_stack.pop()
        self.redo_stack.append(action)
        try:
            if action['action'] in ('paste', 'copy'):
                # Remove copied/pasted items
                for dest in action.get('destinations', action.get('paths', [])):
                    if os.path.isdir(dest):
                        shutil.rmtree(dest)
                    elif os.path.isfile(dest):
                        os.remove(dest)
                self.log_message(f"Undid {action['action']}")
            elif action['action'] == 'trash':
                QMessageBox.information(self, "Undo Trash",
                    "Items were moved to trash.\nRestore them manually from your system trash.")
            elif action['action'] == 'rename':
                os.rename(action['new'], action['old'])
                self.log_message(f"Undid rename: {os.path.basename(action['new'])} → {os.path.basename(action['old'])}")
            self.refresh_browser()
        except Exception as e:
            self.log_message(f"Undo failed: {str(e)}")


    def redo_selected(self): #vers 2
        if not self.redo_stack:
            self.log_message("Nothing to redo")
            return
        action = self.redo_stack.pop()
        self.undo_stack.append(action)
        try:
            if action['action'] in ('paste', 'copy'):
                op = action.get('operation', 'copy')
                sources = action.get('sources', [])
                parent = action.get('parent', '')
                # If sources/parent available re-copy, else inform
                if sources and parent:
                    for src in sources:
                        dest = os.path.join(parent, os.path.basename(src))
                        if op == 'cut':
                            shutil.move(src, dest)
                        else:
                            if os.path.isdir(src):
                                shutil.copytree(src, dest)
                            else:
                                shutil.copy2(src, dest)
                    self.log_message(f"Redid {action['action']}")
                else:
                    self.log_message(f"Cannot redo {action['action']} - source info unavailable")
            elif action['action'] == 'trash':
                QMessageBox.information(self, "Redo Trash",
                    "Cannot redo trash - items are in system trash.")
            elif action['action'] == 'rename':
                os.rename(action['old'], action['new'])
                self.log_message(f"Redid rename: {os.path.basename(action['old'])} → {os.path.basename(action['new'])}")
            self.refresh_browser()
        except Exception as e:
            self.log_message(f"Redo failed: {str(e)}")


    def copy_path_to_clipboard(self, file_path: str): #vers 1
        """Copy file path to clipboard"""
        try:
            from PyQt6.QtWidgets import QApplication
            clipboard = QApplication.clipboard()
            clipboard.setText(file_path)
            self.log_message(f"Path copied: {file_path}")
        except Exception as e:
            self.log_message(f"Error copying path: {str(e)}")


    def open_in_explorer(self, file_path: str): #vers 1
        """Open file in system file manager"""
        try:
            system = platform.system()
            if system == "Linux":
                subprocess.Popen(['xdg-open', os.path.dirname(file_path)])
            elif system == "Darwin":
                subprocess.Popen(['open', '-R', file_path])
            elif system == "Windows":
                subprocess.run(['explorer', '/select,', file_path])
        except Exception as e:
            self.log_message(f"Error opening file manager: {str(e)}")


    def show_file_properties(self): #vers 2
        """Properties: icon, OS file data and .info data."""
        active_tree = getattr(self, '_active_tree', self.tree)
        selected_items = [i for i in active_tree.selectedItems() if not i.isHidden()] or active_tree.selectedItems()
        if not selected_items:
            return
        from apps.methods import amiga_props
        amiga_props.show(self, selected_items[0].data(0, Qt.ItemDataRole.UserRole), self._refresh_all_panels)


    def show_file_search_dialog(self): #vers 2
        """Show file search dialog"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Search Files")
        dialog.setModal(True)
        layout = QVBoxLayout(dialog)
        filename_input = QLineEdit()
        filename_input.setPlaceholderText("Filename pattern (e.g., *.img)")
        options_layout = QHBoxLayout()
        options_layout.addWidget(QLabel("Filename:"))
        options_layout.addWidget(filename_input)
        layout.addLayout(options_layout)
        exact_match = QCheckBox("Exact match only")
        layout.addWidget(exact_match)
        recursive = QCheckBox("Search subfolders (recursive)")
        recursive.setChecked(True)
        layout.addWidget(recursive)
        in_dirs = QCheckBox("Match folder names too")
        layout.addWidget(in_dirs)
        side = 'right' if getattr(self, '_active_tree', self.tree) is getattr(self, '_second_tree', None) else 'left'
        root = self._side_path(side) if hasattr(self, '_left_addr') and self._left_addr is not None else self.current_path
        layout.addWidget(QLabel(f"In: {root}"))
        results_list = QListWidget()
        layout.addWidget(results_list)
        button_layout = QHBoxLayout()
        search_btn = QPushButton("Search")
        self._tag_icon(search_btn, get_search_icon)
        button_layout.addWidget(search_btn)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dialog.accept)
        button_layout.addWidget(close_btn)
        layout.addLayout(button_layout)
        def perform_search():
            results_list.clear()
            pattern = filename_input.text().strip()
            if not pattern:
                QMessageBox.warning(dialog, "No Pattern", "Enter a filename pattern")
                return
            results = self.search_files(root, pattern, exact_match.isChecked(), recursive.isChecked(), in_dirs.isChecked())
            if results:
                for file_path in results:
                    results_list.addItem(file_path)
                    self.log_message(f"Search found {len(results)} files matching '{pattern}'")

                for file_path in results:
                    self.log_message(f"  • {file_path}")

                # Also send to main window's activity window if available
                if hasattr(self.main_window, 'log_message'):
                    self.main_window.log_message(f"Directory search found {len(results)} files matching '{pattern}'")
                    for file_path in results[:10]:  # Limit to first 10 to avoid flooding
                        self.main_window.log_message(f"  Found: {file_path}")
                    if len(results) > 10:
                        self.main_window.log_message(f"  ... and {len(results)-10} more files")
            else:
                results_list.addItem("No files found")
                self.log_message(f"No files found matching '{pattern}'")
                if hasattr(self.main_window, 'log_message'):
                    self.main_window.log_message(f"Directory search: No files found matching '{pattern}'")

        search_btn.clicked.connect(perform_search)
        filename_input.returnPressed.connect(perform_search)

        def go_to(item):
            p = item.text()
            if os.path.exists(p):
                self._twin_navigate(p if os.path.isdir(p) else os.path.dirname(p), side)
                dialog.accept()
        results_list.itemDoubleClicked.connect(go_to)
        dialog.exec()


    def search_files(self, search_path: str, pattern: str, exact_match: bool,
                     recursive: bool = True, include_dirs: bool = False) -> List[str]: #vers 2
        """Search names in a folder, with or without subfolders."""
        found_files = []
        pat = pattern.lower()

        def hit(name):
            return name.lower() == pat if exact_match else fnmatch.fnmatch(name.lower(), pat)
        try:
            for root, dirs, files in os.walk(search_path):
                if include_dirs:
                    found_files += [os.path.join(root, d) for d in dirs if hit(d)]
                found_files += [os.path.join(root, f) for f in files if hit(f)]
                if not recursive:
                    break
        except Exception as e:
            self.log_message(f"Search error: {str(e)}")
        return found_files


    def file_contains_text(self, file_path: str, search_text: str) -> bool: #vers 1
        """Check if file contains text"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                return search_text.lower() in content.lower()
        except Exception:
            return False


    def refresh_browser(self): #vers 1
        """Refresh current view"""
        if self.current_path:
            self.populate_tree(self.current_path)
            self.log_message("Refreshed")

    def _tree_state(self, tree) -> dict: #vers 1
        """Expanded folders, selection and scroll position of a panel tree."""
        st = {'open': [], 'sel': [], 'scroll': tree.verticalScrollBar().value()}
        stack = [tree.topLevelItem(i) for i in range(tree.topLevelItemCount())]
        while stack:
            it = stack.pop()
            p = it.data(0, Qt.ItemDataRole.UserRole)
            if it.isExpanded() and p:
                st['open'].append(p)
            if it.isSelected() and p:
                st['sel'].append(p)
            stack += [it.child(k) for k in range(it.childCount())]
        return st

    def _restore_tree_state(self, tree, st: dict): #vers 1
        from PyQt6.QtCore import QTimer
        """Re-open folders top down (lazy folders fill as they open), then selection and scroll."""
        todo = sorted(st['open'], key=len)
        for _ in range(12):
            items, stack = {}, [tree.topLevelItem(i) for i in range(tree.topLevelItemCount())]
            while stack:
                it = stack.pop()
                items[it.data(0, Qt.ItemDataRole.UserRole)] = it
                stack += [it.child(k) for k in range(it.childCount())]
            nxt = []
            for p in todo:
                it = items.get(p)
                if it is None:
                    nxt.append(p)
                elif not it.isExpanded():
                    it.setExpanded(True)
            if len(nxt) == len(todo) and not any(p in items for p in todo):
                break
            todo = nxt
            if not todo:
                break
        stack = [tree.topLevelItem(i) for i in range(tree.topLevelItemCount())]
        while stack:
            it = stack.pop()
            if it.data(0, Qt.ItemDataRole.UserRole) in st['sel']:
                it.setSelected(True)
            stack += [it.child(k) for k in range(it.childCount())]
        QTimer.singleShot(0, lambda: tree.verticalScrollBar().setValue(st['scroll']))

    def _refresh_all_panels(self): #vers 3
        """Refresh both panels in place: same folders, same open folders, same scroll."""
        left = self._side_path('left') if getattr(self, '_left_addr', None) is not None else self.current_path
        trees = [(self.tree, left, self.populate_tree)]
        if hasattr(self, '_second_tree') and self._second_tree:
            right = getattr(self, '_right_current_path', None) or (self._right_addr.text() if hasattr(self, '_right_addr') else None)
            trees.append((self._second_tree, right, self._populate_second_tree))
        for tree, path, fill in trees:
            if path and os.path.isdir(path):
                st = self._tree_state(tree)
                fill(path)
                self._restore_tree_state(tree, st)


    def load_browser_settings(self) -> dict: #vers 1
        """Load browser settings"""
        settings = QSettings("TC-Workshop", "FileBrowser")
        return {
            'show_hidden': settings.value('show_hidden', False, type=bool),
        }


    def save_browser_settings(self): #vers 1
        """Save browser settings"""
        settings = QSettings("TC-Workshop", "FileBrowser")
        for key, value in self.browser_settings.items():
            settings.setValue(key, value)


    def log_message(self, message: str): #vers 2
        """Send log to main window if available, else print"""
        if hasattr(self.main_window, 'log_message'):
            self.main_window.log_message(message)
        else:
            print(f"[DirectoryBrowser] {message}")
