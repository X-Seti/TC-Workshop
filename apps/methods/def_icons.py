#this belongs in apps/methods/def_icons.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Default Icons.

"""
Default Icons - ENVARC:Sys def_*.info icons for files and folders without their own .info.
"""

##Methods list -
# find
# folder
# _index

import os
from pathlib import Path

SYS = Path(__file__).resolve().parents[2] / "Env-Archive" / "Sys"
ALIAS = {
    "txt": "text", "md": "text", "log": "text", "nfo": "text", "cfg": "text", "ini": "text",
    "jpg": "jpeg", "jfif": "jpeg", "webp": "picture", "tga": "picture", "ico": "picture", "svg": "picture",
    "iff": "ilbm", "lbm": "ilbm", "htm": "html", "xhtml": "html",
    "mp4": "movie", "mkv": "movie", "webm": "movie", "mpg": "mpeg", "mov": "mov",
    "ogg": "sound", "flac": "sound", "m4a": "sound", "aiff": "sound", "mp2": "mp3",
    "xm": "mod", "it": "mod", "s3m": "mod",
    "rexx": "rexx", "rx": "rexx", "ttf": "truetype", "otf": "truetype",
    "7z": "archive", "rar": "archive", "tar": "archive", "gz": "gzip", "tgz": "gzip", "lzx": "lzx",
    "iso": "cd1", "pdf": "pdf", "ps": "postscript", "sh": "script", "py": "script", "lua": "amilua",
    "readme": "readme", "c": "c", "h": "c", "guide": "guide",
}
_names = {}


def _index() -> dict: #vers 1
    """{lower name without def_ and .info: file}."""
    if not _names and SYS.is_dir():
        for f in os.listdir(SYS):
            n = f.lower()
            if n.endswith(".info") and (n.startswith("def_") or n.startswith("def-")):
                _names.setdefault(n[4:-5], str(SYS / f))
    return _names


def folder() -> str: #vers 1
    """Default drawer icon file, or ''."""
    ix = _index()
    return ix.get("drawer") or ix.get("folder", "")


def find(path: str) -> str: #vers 1
    """Default .info file for a path: drawer, extension match, else project or tool."""
    ix = _index()
    if not ix:
        return ""
    if os.path.isdir(path):
        return folder()
    if not os.path.isfile(path):
        return ""
    ext = os.path.splitext(path)[1][1:].lower()
    if ext in ix:
        return ix[ext]
    if ALIAS.get(ext) in ix:
        return ix[ALIAS[ext]]
    if os.access(path, os.X_OK):
        return ix.get("tool", "")
    return ix.get("project", "")
