#this belongs in apps/methods/morosa.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Morosa Subsystem.

"""
Morosa Subsystem - AmiSys: folder handling and hunk executable check for the Morosa libraries.
"""

##Methods list -
# amisys_dir
# ensure_amisys
# is_exe
# set_amisys

import json
import os
from pathlib import Path

CONFIG = Path.home() / ".config" / "TC-Workshop" / "morosa.json"
ROOT = Path(__file__).resolve().parents[2]


def _load() -> dict: #vers 1
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def amisys_dir() -> str: #vers 1
    """Host folder that AmiSys: points to; AmiSys beside the program root by default."""
    return _load().get("amisys") or str(ROOT / "AmiSys")


def set_amisys(path: str): #vers 1
    """Choose the host folder behind AmiSys:."""
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    d = _load()
    d["amisys"] = path
    CONFIG.write_text(json.dumps(d, indent=1), encoding="utf-8")


def ensure_amisys() -> str: #vers 2
    """Create the AmiSys folder with the standard drawers; returns its path."""
    base = Path(amisys_dir())
    for d in ("C", "S", "L", "Libs", "Devs", "Fonts", "T", "Prefs", "Work", "Tools", "Utilities", "System", "Storage",
              "WBStartup", "Expansion", "Locale/Help", "Classes/Datatypes"):
        (base / d).mkdir(parents=True, exist_ok=True)
    return str(base)


def is_exe(path: str) -> bool: #vers 1
    """True for an Amiga hunk executable (m68k)."""
    try:
        with open(path, "rb") as f:
            return f.read(4) == b"\x00\x00\x03\xf3" and not path.lower().endswith(".info")
    except OSError:
        return False
