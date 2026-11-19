#this belongs in apps/methods/amiga_mount.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Live FUSE mount of ADF and HDF images using amifuse.

"""
Amiga Mount - mounts ADF / HDF (OFS, FFS, PFS3, SFS) as live folders through amifuse.
"""

##Methods list -
# mount
# ready
# signature
# unmount
# _partition_names

import importlib.util
import os
import subprocess
import sys

_ROOT = os.path.expanduser("~/.cache/TC-Workshop/mounts")


def ready() -> str: #vers 1
    """Empty when amifuse and FUSE are usable, else the reason."""
    if importlib.util.find_spec("amifuse") is None or importlib.util.find_spec("fuse") is None:
        return "Live mount needs amifuse and FUSE.\nRun: pip install amifuse\nand install fuse2 (libfuse.so.2)."
    return ""


def _partition_names(image: str) -> list: #vers 1
    """Partition names of an HDF with an RDB, else [None] (one volume)."""
    from apps.methods import amiga_disk
    if image.lower().endswith(".hdf"):
        with open(image, "rb") as f:
            parts = amiga_disk._partitions(f, os.path.getsize(image))
        if parts:
            return [p[0] for p in parts]
    return [None]


def mount(image: str, write: bool = False) -> dict: #vers 1
    """Mount the image; returns {'path': folder, 'mounts': [mountpoints]}. Raises RuntimeError."""
    why = ready()
    if why:
        raise RuntimeError(why)
    names = _partition_names(image)
    base = os.path.join(_ROOT, os.path.basename(image))
    done = []
    try:
        for n in names:
            mp = os.path.join(base, n) if n else base
            os.makedirs(mp, exist_ok=True)
            cmd = [sys.executable, "-m", "amifuse", "mount", image, "--mountpoint", mp]
            if n:
                cmd += ["--partition", n]
            if write:
                cmd.append("--write")
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            if r.returncode != 0 or not os.path.ismount(mp):
                raise RuntimeError((r.stderr or r.stdout or "mount failed").strip()[-400:])
            done.append(mp)
    except Exception:
        for mp in done:
            unmount(mp)
        raise
    return {"path": base, "mounts": done}


def unmount(mountpoint: str) -> None: #vers 1
    """Unmount one mountpoint and remove its empty folder."""
    import shutil
    fm = shutil.which("fusermount3") or shutil.which("fusermount")
    subprocess.run([fm, "-u", mountpoint], check=True, timeout=60)
    try:
        os.rmdir(mountpoint)
    except OSError:
        pass


def signature(folder: str) -> tuple: #vers 1
    """Sorted (path, size, mtime) of every file; differs when the folder changed."""
    out = []
    for d, _dirs, files in os.walk(folder):
        out.append((os.path.relpath(d, folder), 0, 0))
        for n in files:
            st = os.stat(os.path.join(d, n))
            out.append((os.path.relpath(os.path.join(d, n), folder), st.st_size, int(st.st_mtime)))
    return tuple(sorted(out))
