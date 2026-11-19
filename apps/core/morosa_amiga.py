#this belongs in apps/core/morosa_amiga.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Morosa Amiga Hardware.

"""
Morosa Amiga hardware - CPU, memory map and the custom chips wired together as a machine preset.
"""

##Methods list -
# PRESETS
# Amiga
# Amiga._custom_read
# Amiga._custom_write
# Amiga._cia_read
# Amiga._cia_write
# Amiga._fast_read
# Amiga._fast_write
# Amiga._glue_read
# Amiga._ide_read
# Amiga._ide_write
# Amiga._ide_irq
# Amiga.attach_disk
# Amiga._glue_write
# Amiga._akiko_read
# Amiga._map_board
# Amiga.add_board
# Amiga._akiko_write
# Amiga._ciab_out
# Amiga._rtc_read
# Amiga._rtc_write
# Amiga._dmac_read
# Amiga._dmac_write
# Amiga.insert_disk
# Amiga._rom_read
# Amiga.framebuffer
# Amiga.boot
# Amiga.load_rom
# Amiga.reset
# Amiga.run_frame

from apps.core.morosa_akiko import AKIKO_BASE, Akiko
from apps.core.morosa_agnus import Agnus
from apps.core.morosa_blitter import Blitter
from apps.core.morosa_cia import CIA
from apps.core.morosa_cdtv import DMAC, DMAC_BASE
from apps.core.morosa_copper import Copper
from apps.core.morosa_cpu import CPU, Bus
from apps.core.morosa_denise import FB_LINES, FB_WIDTH, Denise
from apps.core.morosa_disk import DiskDMA
from apps.core.morosa_floppy import Floppy
from apps.core.morosa_gary import Gary, Gayle, Ramsey
from apps.core.morosa_ide import ATADisk, IDEChannel
from apps.core.morosa_input import Keyboard, Ports
from apps.core.morosa_lisa import Lisa
from apps.core.morosa_memory import SparseRAM
from apps.core.morosa_rtc import MSM6242B, RP5C01, RTC_BASE
from apps.core.morosa_zorro import AutoConfig, RamBoard, Z2_CONFIG, Z3_CONFIG
from apps.core.morosa_paula import Paula

# name: (cpu model, chipset, chip RAM KB, PAL by default)
PRESETS = {
    "A1000": (68000, "ocs", 256, True),
    "A500": (68000, "ocs", 512, True),
    "A2000": (68000, "ocs", 1024, True),
    "A500+": (68000, "ecs", 1024, True),
    "A600": (68000, "ecs", 1024, True),
    "A3000": (68030, "ecs", 2048, True),
    "A1200": (68020, "aga", 2048, True),
    "A4000": (68040, "aga", 2048, True),
    "A4000D": (68040, "aga", 2048, True),
    "A4000T": (68040, "aga", 2048, True),
    "CD32": (68020, "aga", 2048, True),
    "CDTV": (68000, "ocs", 1024, True),
}
CPI = 10            # CPU clocks per instruction used to share a line between CPU and chips
FAST_BASE = 0x200000
MOBO_BASE = 0x07000000    # A3000 and A4000 motherboard RAM (Ramsey)
MOBO_PRESETS = ("A3000", "A4000", "A4000D", "A4000T")
ROM_BASE = 0xF80000


class Amiga:
    """One hardware Amiga. Chipsets that are not written yet refuse to start."""

    def __init__(self, preset: str = "A500", fast_kb: int = 0, pal: bool = True, cpu: int = None):  #vers 1
        model, chipset, chip_kb, _ = PRESETS[preset]
        model = cpu or model
        self.preset, self.chipset = preset, chipset
        self.bus = Bus(chip_kb * 1024)
        self.bus.amask = 0xFFFFFF if model < 68020 else 0xFFFFFFFF
        self.cpu = CPU(self.bus, model)
        self.fast = SparseRAM(fast_kb * 1024)
        self.fast_base = MOBO_BASE if preset in MOBO_PRESETS else FAST_BASE
        self.rom = b""
        self.paula = Paula(irq=self._irq)
        self.ciaa = CIA(irq=lambda lv: lv and self.paula.request(0x0008), port_in=self._ciaa_in)
        self.drives = [Floppy() for _ in range(4)]
        self.ciab = CIA(irq=lambda lv: lv and self.paula.request(0x2000), port_out=self._ciab_out)
        ecs = chipset == "ecs"
        self.denise = Lisa() if chipset == "aga" else Denise(ecs)
        self.blitter = Blitter(None, None, ecs=ecs)
        self.copper = Copper(None, None, ecs=ecs)
        self.agnus = Agnus(self.bus.ram, self.paula, self.denise, self.blitter, self.copper, self.ciaa, self.ciab, pal, chipset)
        self.agnus.disk = DiskDMA(self.agnus.read16, self.agnus.write16, self._spinning, self.paula.request,
                                  lambda: self.agnus.dmacon, lambda: self.paula.adkcon, self.ciaa.flag)
        self.paula.dma_read = self.agnus.read16
        self.ports = self.agnus.inp = Ports()
        self.keyboard = self.agnus.kbd = Keyboard(self.ciaa)
        self.gary = Gary()
        self.ramsey = Ramsey(preset) if preset in ("A3000", "A4000", "A4000D", "A4000T") else None
        self.gayle = Gayle(0xD1 if preset in ("A1200", "CD32") else 0xD0) if preset in ("A600", "A1200", "CD32") else None
        self.dmac = DMAC(irq=lambda on: on and self.paula.request(0x0008)) if preset == "CDTV" else None
        if self.dmac:
            b0 = self.bus
            b0.hook_range(DMAC_BASE, DMAC_BASE + 0x10000, self._dmac_read, self._dmac_write)
        self.rtc = (RP5C01() if preset in MOBO_PRESETS else MSM6242B() if preset in ("A2000", "A500+") else None)
        if self.rtc:
            self.bus.hook_range(RTC_BASE, RTC_BASE + 0x10000, self._rtc_read, self._rtc_write)
        self.z2 = AutoConfig(2, self._map_board)
        self.z3 = AutoConfig(3, self._map_board)
        self.bus.hook_range(Z2_CONFIG, Z2_CONFIG + 0x10000, lambda a, n: self.z2.read(a - Z2_CONFIG, n),
                            lambda a, n, v: self.z2.write(a - Z2_CONFIG, n, v))
        if model >= 68020:
            self.bus.hook_range(Z3_CONFIG, Z3_CONFIG + 0x10000, lambda a, n: self.z3.read(a - Z3_CONFIG, n),
                                lambda a, n, v: self.z3.write(a - Z3_CONFIG, n, v))
        self.ide = None
        if preset in ("A600", "A1200", "A4000", "A4000D", "A4000T"):
            self.ide = IDEChannel(self._ide_irq)
            if self.gayle:
                self.gayle.irq = lambda on: on and self.paula.request(0x0008)
                self.bus.hook_range(0xDA0000, 0xDB0000, self._ide_read, self._ide_write)
            else:
                self.bus.hook_range(0xDD0000, 0xDE0000, self._ide_read, self._ide_write)
        self.akiko = Akiko() if preset == "CD32" else None
        b = self.bus
        if self.akiko:
            b.hook_range(AKIKO_BASE, AKIKO_BASE + 0x10000, self._akiko_read, self._akiko_write)
        if self.ramsey or self.gayle:
            b.hook_range(0xDE0000, 0xDF0000, self._glue_read, self._glue_write)
        b.hook_range(0xDFF000, 0xE00000, self._custom_read, self._custom_write)
        b.hook_range(0xBFD000, 0xBFF000, self._cia_read, self._cia_write)
        if fast_kb:
            b.hook_range(self.fast_base, self.fast_base + fast_kb * 1024, self._fast_read, self._fast_write)
        b.hook_range(ROM_BASE, 0x1000000, self._rom_read, None)

    # ---- wiring ----
    def _irq(self, level: int) -> None:  #vers 1
        self.cpu.irq_level = level

    def _ciaa_in(self, port: int) -> int:  #vers 1
        if port:
            return 0xFF
        v = self.ports.fire_bits() | 0x03 | 0x3C
        for d in self.drives:
            v &= 0xC3 | d.status()
        return v

    def _ciab_out(self, port: int, v: int) -> None:  #vers 1
        if port == 1:
            for n, d in enumerate(self.drives):
                d.control(v, not v >> (3 + n) & 1)

    def _spinning(self):  #vers 1
        for d in self.drives:
            if d.selected and d.motor and d.image is not None:
                return d
        return None

    def insert_disk(self, data: bytes, unit: int = 0, protected: bool = True) -> None:  #vers 1
        self.drives[unit].insert(data, protected)

    def _custom_read(self, a: int, size: int) -> int:  #vers 1
        w = self.agnus.read(a & 0x1FE)
        if size == 0:
            return w & 0xFF if a & 1 else w >> 8
        if size == 1:
            return w
        return w << 16 | self.agnus.read((a + 2) & 0x1FE)

    def _custom_write(self, a: int, size: int, v: int) -> None:  #vers 1
        if size == 0:
            v = (v & 0xFF) * 0x101
        if size == 2:
            self.agnus.write(a & 0x1FE, v >> 16)
            self.agnus.write((a + 2) & 0x1FE, v & 0xFFFF)
        else:
            self.agnus.write(a & 0x1FE, v & 0xFFFF)

    def _cia_read(self, a: int, size: int) -> int:  #vers 1
        cia = self.ciaa if a & 1 else self.ciab
        return cia.read(a >> 8 & 15) & 0xFF

    def _cia_write(self, a: int, size: int, v: int) -> None:  #vers 1
        cia = self.ciaa if a & 1 else self.ciab
        cia.write(a >> 8 & 15, v & 0xFF)

    def _glue_read(self, a: int, size: int) -> int:  #vers 1
        o = a & 0xFFFF
        if self.gayle and o >= 0x1000:
            return self.gayle.read(o)
        if o < 3:
            return self.gary.read(o)
        return self.ramsey.read(o) if self.ramsey else 0

    def _glue_write(self, a: int, size: int, v: int) -> None:  #vers 1
        o = a & 0xFFFF
        if self.gayle and o >= 0x1000:
            self.gayle.write(o, v)
        elif o < 3:
            self.gary.write(o, v)
        elif self.ramsey:
            self.ramsey.write(o, v)

    def _akiko_read(self, a: int, size: int) -> int:  #vers 1
        o, n = a - AKIKO_BASE, (1, 2, 4)[size]
        return int.from_bytes(bytes(self.akiko.read(o + i) for i in range(n)), "big")

    def _akiko_write(self, a: int, size: int, v: int) -> None:  #vers 1
        o, n = a - AKIKO_BASE, (1, 2, 4)[size]
        for i, byte in enumerate(v.to_bytes(4, "big")[4 - n:]):
            self.akiko.write(o + i, byte)

    def _dmac_read(self, a: int, size: int) -> int:  #vers 1
        o, n = a - DMAC_BASE, (1, 2, 4)[size]
        return int.from_bytes(bytes(self.dmac.read(o + i) for i in range(n)), "big")

    def _dmac_write(self, a: int, size: int, v: int) -> None:  #vers 1
        o, n = a - DMAC_BASE, (1, 2, 4)[size]
        for i, byte in enumerate(v.to_bytes(4, "big")[4 - n:]):
            self.dmac.write(o + i, byte)

    def _rtc_read(self, a: int, size: int) -> int:  #vers 1
        return self.rtc.read(a & 0xFFFF) if size == 0 else self.rtc.read(a & 0xFFFF) << 8 | self.rtc.read(a + 1 & 0xFFFF)

    def _rtc_write(self, a: int, size: int, v: int) -> None:  #vers 1
        self.rtc.write(a & 0xFFFF, v & 0xFF)

    def add_board(self, board) -> None:  #vers 1
        (self.z2 if board.zorro == 2 else self.z3).add(board)

    def _map_board(self, board, base: int, size: int) -> None:  #vers 1
        self.bus.hook_range(base, base + size, board.read, board.write)

    def attach_disk(self, image: bytearray, unit: int = 0) -> None:  #vers 1
        self.ide.disks[unit] = ATADisk(image)

    def _ide_irq(self, on: bool) -> None:  #vers 1
        if self.gayle:
            self.gayle.ide_irq(on)
        elif on:
            self.ide_irqreg = 0x80
            self.paula.request(0x0008)

    def _ide_read(self, a: int, size: int) -> int:  #vers 1
        off = a & 0xFFFF
        g = self.gayle
        if g and off >= 0x8000:
            r = off & 0xF000
            if r == 0x8000:
                return 0x80
            if r == 0x9000:
                return g.irqreg
            if r == 0xA000:
                return g.inten
            return 0
        if not g and off == 0x3020:
            v, self.ide_irqreg = getattr(self, "ide_irqreg", 0), 0
            return v << 8 if size else v
        reg = (off & ~0x2020) >> 2
        if reg == 0:
            return self.ide.read(0, 2 if size == 2 else 1)
        return self.ide.read(reg & 0x7 if reg != 0x406 else reg)

    def _ide_write(self, a: int, size: int, v: int) -> None:  #vers 1
        off = a & 0xFFFF
        g = self.gayle
        if g and off >= 0x8000:
            r = off & 0xF000
            if r == 0x9000:
                g.irqreg &= v | 0x03
            elif r == 0xA000:
                g.inten = v & 0xFF
            return
        reg = (off & ~0x2020) >> 2
        if reg == 0:
            self.ide.write(0, v, 2 if size == 2 else 1)
        else:
            self.ide.write(reg & 0x7 if reg != 0x406 else reg, v)

    def _fast_read(self, a: int, size: int) -> int:  #vers 1
        return self.fast.read(a - self.fast_base, (1, 2, 4)[size])

    def _fast_write(self, a: int, size: int, v: int) -> None:  #vers 1
        n = (1, 2, 4)[size]
        self.fast.write(a - self.fast_base, n, v & (1 << 8 * n) - 1)

    def _rom_read(self, a: int, size: int) -> int:  #vers 1
        o, n = a - ROM_BASE, (1, 2, 4)[size]
        if o + n > len(self.rom):
            return 0
        return int.from_bytes(self.rom[o:o + n], "big")

    # ---- control ----
    def load_rom(self, data: bytes) -> None:  #vers 1
        """Map a ROM image so it ends at 0x1000000; a 256K image is mirrored at 0xF80000 and 0xFC0000."""
        self.rom = data * 2 if len(data) == 0x40000 else data.rjust(0x80000, b"\0")

    def boot(self) -> None:  #vers 1
        """Hardware reset: stack and start address come from the first two longs of the ROM."""
        sp, pc = int.from_bytes(self.rom[0:4], "big"), int.from_bytes(self.rom[4:8], "big")
        self.reset(pc, sp)

    def reset(self, pc: int, sp: int) -> None:  #vers 1
        self.cpu.reset(pc, sp)
        self.paula.intena = self.paula.intreq = 0

    def run_frame(self) -> None:  #vers 1
        cpu = self.cpu

        def cpu_run(cycles: int) -> None:
            for _ in range(cycles // CPI):
                if cpu.stopped and not cpu.irq_level:
                    break
                cpu.step()

        self.agnus.run_frame(cpu_run)

    def framebuffer(self):  #vers 1
        """(width, height, BGRA bytes) of the whole raster."""
        return FB_WIDTH, FB_LINES, bytes(self.denise.fb)
