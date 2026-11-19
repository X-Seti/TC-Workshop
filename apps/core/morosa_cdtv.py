#this belongs in apps/core/morosa_cdtv.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Morosa CDTV DMAC and TPI.

"""
Morosa CDTV - DMAC register file, 6525 TPI and the CD controller command port at 0xE90000.
"""

##Methods list -
# DMAC
# DMAC._raise
# DMAC._tpi_irq
# DMAC.read
# DMAC.write
# TPI
# TPI.raise_line
# TPI.read
# TPI.write

DMAC_BASE = 0xE90000
ISTR_INT_P, ISTR_FE_FLG, ISTR_FF_FLG = 0x10, 0x01, 0x02
CNTR_INTEN, CNTR_PREST = 0x10, 0x40


class TPI:
    """6525: ports A, B, C with direction registers, mode 1 interrupt latch and mask."""

    def __init__(self, irq=None):  #vers 1
        self.pa = self.pb = self.pc = 0
        self.da = self.db = self.dc = 0
        self.cr = 0
        self.imask = 0
        self.latch = 0
        self.air = 0
        self.irq = irq or (lambda on: None)
        self.pins_a = self.pins_b = 0xFF
        self.pins_c = 0xFF

    def _update(self) -> None:  #vers 1
        self.irq(bool(self.cr & 1 and self.latch & self.imask))

    def raise_line(self, n: int) -> None:  #vers 1
        """Input line n (0..4) fired; latched when mode 1."""
        if self.cr & 1:
            self.latch |= 1 << n
            self._update()

    def read(self, reg: int) -> int:  #vers 1
        if reg == 0:
            return self.pa & self.da | self.pins_a & ~self.da & 0xFF
        if reg == 1:
            return self.pb & self.db | self.pins_b & ~self.db & 0xFF
        if reg == 2:
            if self.cr & 1:
                return self.latch & 0x1F | (0x20 if self.latch & self.imask else 0) | self.pc & 0xC0
            return self.pc & self.dc | self.pins_c & ~self.dc & 0xFF
        if reg == 3:
            return self.da
        if reg == 4:
            return self.db
        if reg == 5:
            return self.imask if self.cr & 1 else self.dc
        if reg == 6:
            return self.cr
        if reg == 7:
            if self.cr & 1:
                v = self.air
                self.latch = 0
                self._update()
                return v
            return 0
        return 0

    def write(self, reg: int, v: int) -> None:  #vers 1
        v &= 0xFF
        if reg == 0:
            self.pa = v
        elif reg == 1:
            self.pb = v
        elif reg == 2:
            self.pc = v
        elif reg == 3:
            self.da = v
        elif reg == 4:
            self.db = v
        elif reg == 5:
            if self.cr & 1:
                self.imask = v & 0x1F
            else:
                self.dc = v
        elif reg == 6:
            self.cr = v
        self._update()


class DMAC:
    """Register offsets from the card base. DMA transfer needs CD data and does not run; the start strobe is recorded."""

    def __init__(self, irq=None):  #vers 1
        self.istr = 0
        self.cntr = 0
        self.wtc = self.acr = self.dawr = 0
        self.dma_on = False
        self.cmd = []
        self.irq = irq or (lambda on: None)
        self.tpi = TPI(self._tpi_irq)

    def _tpi_irq(self, on: bool) -> None:  #vers 1
        self.istr = self.istr | ISTR_INT_P if on else self.istr & ~ISTR_INT_P
        self._raise()

    def _raise(self) -> None:  #vers 1
        self.irq(bool(self.istr & ISTR_INT_P and self.cntr & CNTR_INTEN))

    def read(self, off: int) -> int:  #vers 1
        off &= 0xFFFF
        if off == 0x41:
            v = self.istr
            self.istr &= ~0x0F
            return v
        if off == 0x43:
            return self.cntr
        if 0x80 <= off < 0x84:
            return self.wtc >> (8 * (0x83 - off)) & 0xFF
        if 0x84 <= off < 0x88:
            return self.acr >> (8 * (0x87 - off)) & 0xFF
        if off in (0x8E, 0x8F):
            return self.dawr >> (8 * (0x8F - off)) & 0xFF
        if 0xB0 <= off < 0xC0:
            return self.tpi.read((off - 0xB0) >> 1) if off & 1 else 0xFF
        if off in (0xA3, 0xA5, 0xA7):
            return 0xFF
        if off == 0xA1:
            raise NotImplementedError("cdtv CD controller response: no CD media support yet")
        return 0

    def write(self, off: int, v: int) -> None:  #vers 1
        off &= 0xFFFF
        v &= 0xFF
        if off == 0x43:
            self.cntr = v
            if v & CNTR_PREST:
                self.istr = 0
                self.dma_on = False
            self._raise()
        elif 0x80 <= off < 0x84:
            sh = 8 * (0x83 - off)
            self.wtc = self.wtc & ~(0xFF << sh) | v << sh
        elif 0x84 <= off < 0x88:
            sh = 8 * (0x87 - off)
            self.acr = self.acr & ~(0xFF << sh) | v << sh
            if off == 0x87:
                self.acr &= ~1
        elif off in (0x8E, 0x8F):
            sh = 8 * (0x8F - off)
            self.dawr = self.dawr & ~(0xFF << sh) | v << sh
        elif 0xB0 <= off < 0xC0:
            if off & 1:
                self.tpi.write((off - 0xB0) >> 1, v)
        elif off in (0xE0, 0xE1):
            self.dma_on = True
        elif off in (0xE2, 0xE3):
            self.dma_on = False
        elif off in (0xE4, 0xE5):
            self.istr = 0
            self._raise()
        elif off in (0xE8, 0xE9):
            self.istr |= ISTR_FE_FLG
        elif off == 0xA1:
            self.cmd.append(v)
