#this belongs in apps/gui/morosa_launcher.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Morosa Machine Launcher.

"""
Morosa Launcher - dialog to pick a machine preset, CPU, RAM, ROM and disks, then run it in a screen window.
"""

##Methods list -
# Launcher
# Launcher._browse
# Launcher._start
# Launcher.build
# open_launcher

from PyQt6.QtWidgets import (QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from apps.core.morosa_amiga import PRESETS, Amiga
from apps.gui.morosa_screen import MachineScreen

CPUS = ["Preset", "68000", "68010", "68020", "68030", "68040", "68060"]


class Launcher(QDialog):
    """Collects the choices and starts a MachineScreen."""

    def __init__(self, parent=None):  #vers 1
        super().__init__(parent)
        self.setWindowTitle("Morosa Machine")
        self.screens = []
        form = QFormLayout()
        self.preset = QComboBox()
        self.preset.addItems(list(PRESETS))
        self.cpu = QComboBox()
        self.cpu.addItems(CPUS)
        self.fast = QSpinBox()
        self.fast.setRange(0, 1024)
        self.fast.setSuffix(" MB fast RAM")
        self.video = QComboBox()
        self.video.addItems(["PAL", "NTSC"])
        self.rom, self.df0, self.hdf = QLineEdit(), QLineEdit(), QLineEdit()
        form.addRow("Machine", self.preset)
        form.addRow("CPU", self.cpu)
        form.addRow("Memory", self.fast)
        form.addRow("Video", self.video)
        for label, edit, filt in (("ROM", self.rom, "ROM (*.rom *.bin *)"), ("DF0 ADF", self.df0, "ADF (*.adf *)"),
                                  ("Hard disk HDF", self.hdf, "HDF (*.hdf *)")):
            row = QWidget()
            lay = QHBoxLayout(row)
            lay.setContentsMargins(0, 0, 0, 0)
            btn = QPushButton("Browse")
            btn.clicked.connect(lambda _=False, e=edit, f=filt: self._browse(e, f))
            lay.addWidget(edit)
            lay.addWidget(btn)
            form.addRow(label, row)
        go = QPushButton("Start")
        go.clicked.connect(self._start)
        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(go)

    def _browse(self, edit, filt: str) -> None:  #vers 1
        path, _ = QFileDialog.getOpenFileName(self, "Select file", "", filt)
        if path:
            edit.setText(path)

    def build(self):  #vers 1
        """Create the Amiga from the dialog values; raises on a missing or bad file."""
        cpu = None if self.cpu.currentIndex() == 0 else int(self.cpu.currentText())
        m = Amiga(self.preset.currentText(), self.fast.value() * 1024, self.video.currentText() == "PAL", cpu)
        if self.rom.text():
            with open(self.rom.text(), "rb") as f:
                m.load_rom(f.read())
            m.boot()
        if self.df0.text():
            with open(self.df0.text(), "rb") as f:
                m.insert_disk(f.read(), 0, True)
        if self.hdf.text():
            if m.ide is None:
                raise ValueError("this machine has no IDE; hard disk needs A600, A1200 or A4000")
            with open(self.hdf.text(), "rb") as f:
                m.attach_disk(bytearray(f.read()), 0)
        return m

    def _start(self) -> None:  #vers 1
        try:
            m = self.build()
        except (OSError, ValueError, NotImplementedError) as e:
            QMessageBox.warning(self, "Morosa Machine", str(e))
            return
        w = MachineScreen(m)
        w.setWindowTitle(f"Morosa {self.preset.currentText()}")
        w.show()
        w.start()
        self.screens.append(w)


def open_launcher(parent=None) -> Launcher:  #vers 1
    d = Launcher(parent)
    d.show()
    return d
