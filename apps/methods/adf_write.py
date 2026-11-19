#this belongs in apps/methods/adf_write.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - ADF Writing.

"""
ADF Write - creates blank ADF floppy images and packs folders into them (uses the amitools package).
"""

##Methods list -
# available
# create_blank
# pack_folder
# write_back

import os
import shutil
import tempfile


def available() -> bool: #vers 1
    """True when the amitools package is installed."""
    try:
        import importlib
        importlib.import_module("amitools.fs.Imager")
        return True
    except ImportError:
        return False


def _pack(folder: str, image: str, name: str, ffs: bool, hd: bool): #vers 1
    from amitools.fs.ADFSVolume import ADFSVolume
    from amitools.fs.FSString import FSString
    from amitools.fs.Imager import Imager
    from amitools.fs import DosType
    im = Imager()
    im.pack_begin(folder)
    blk = im.pack_create_blkdev(folder, image, True, {"type": "adf_hd"} if hd else {"type": "adf"})
    vol = ADFSVolume(blk)
    vol.create(FSString(name), None, dos_type=DosType.DOS1 if ffs else DosType.DOS0)
    if not vol.valid:
        raise IOError("Cannot create the volume")
    try:
        im.pack_root(folder, vol)
        im.pack_end(folder, vol)
    finally:
        vol.close()
        blk.close()


def pack_folder(folder: str, image: str, name: str = "", ffs: bool = True): #vers 1
    """Pack a folder into an ADF; a 880K floppy first, a 1.76M one when it does not fit."""
    name = (name or os.path.basename(folder.rstrip(os.sep)) or "Disk")[:30]
    tmp = image + ".tmp"
    try:
        for hd in (False, True):
            try:
                _pack(folder, tmp, name, ffs, hd)
                break
            except (IOError, OSError, ValueError, Exception) as e:       # amitools raises plain errors on full disks
                if hd or "space" not in str(e).lower() and "full" not in str(e).lower() and "no free" not in str(e).lower():
                    raise
        os.replace(tmp, image)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def create_blank(image: str, name: str, ffs: bool = True, hd: bool = False): #vers 1
    """New empty ADF."""
    with tempfile.TemporaryDirectory() as d:
        tmp = image + ".tmp"
        _pack(d, tmp, name[:30] or "Empty", ffs, hd)
        os.replace(tmp, image)


def write_back(folder: str, image: str): #vers 1
    """Pack folder over image; the old image is kept once as image.bak."""
    from apps.methods import amiga_disk
    vols = amiga_disk.info(image)
    name = vols[0].get("name") or "Disk"
    ffs = "FFS" in vols[0]["type"]
    if not os.path.exists(image + ".bak"):
        shutil.copy2(image, image + ".bak")
    pack_folder(folder, image, name, ffs)
