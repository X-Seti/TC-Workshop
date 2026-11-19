#this belongs in apps/methods/amiga_kde.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Amiga KDE Integration.

"""
Amiga KDE Integration - installs an Amiga icon theme, .info mime type and thumbnailer for KDE file managers.
Usage: python3 -m apps.methods.amiga_kde install|remove
"""

##Methods list -
# install
# installed
# remove
# _mime_icons
# _theme
# _write_icon

import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QMimeDatabase

from apps.methods import amiga_info, amiga_thumb, def_icons

HOME = Path.home()
THEME = HOME / ".local" / "share" / "icons" / "TC-Amiga"
MIME = HOME / ".local" / "share" / "mime"
THUMB = HOME / ".local" / "share" / "thumbnailers" / "tc-amiga.thumbnailer"
SIZE = 64
# theme icon name -> def_ key
NAMED = {
    "folder": "drawer", "inode-directory": "drawer", "folder-open": "drawer", "folder-documents": "drawer",
    "folder-download": "drawer", "folder-pictures": "drawer", "folder-music": "drawer", "folder-videos": "drawer",
    "user-home": "workbench", "user-desktop": "workbench", "user-trash": "trashcan", "user-trash-full": "trashcan",
    "drive-harddisk": "harddisk", "drive-removable-media": "df0", "drive-optical": "cd1", "media-optical": "cd1",
    "application-x-executable": "tool", "application-x-shellscript": "script", "text-x-script": "script",
    "text-plain": "text", "text-x-generic": "text", "image-x-generic": "picture", "audio-x-generic": "sound",
    "video-x-generic": "movie", "package-x-generic": "archive", "application-x-archive": "archive",
    "unknown": "project", "application-octet-stream": "project", "application-x-amiga-icon": "iconx",
}
THUMB_TYPES = ("application/x-amiga-icon;application/octet-stream;text/plain;text/markdown;text/html;image/png;image/jpeg;"
               "image/gif;image/webp;image/bmp;audio/mpeg;audio/x-wav;audio/ogg;audio/flac;video/mp4;video/x-matroska;"
               "application/zip;application/x-lha;application/x-7z-compressed;application/x-rar;application/pdf;"
               "application/x-shellscript;text/x-python;application/x-executable")
MIME_XML = """<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
  <mime-type type="application/x-amiga-icon">
    <comment>Amiga icon</comment>
    <icon name="application-x-amiga-icon"/>
    <glob pattern="*.info" weight="60"/>
  </mime-type>
</mime-info>
"""


def _write_icon(name: str, key: str, ix: dict, done: set) -> None: #vers 1
    """One theme icon, mimetypes and places copies; first writer wins."""
    if name in done or key not in ix:
        return
    img = amiga_info.load_info(ix[key])
    if img is None:
        return
    out = amiga_thumb.render(img, SIZE)
    for ctx in ("mimetypes", "places", "devices", "apps"):
        d = THEME / f"{SIZE}x{SIZE}" / ctx
        d.mkdir(parents=True, exist_ok=True)
        out.save(str(d / f"{name}.png"), "PNG")
    done.add(name)


def _mime_icons() -> list: #vers 1
    """[(icon name, def_ key)] for mime types of known extensions."""
    ix = def_icons._index()
    db = QMimeDatabase()
    out = []
    for ext in list(ix) + list(def_icons.ALIAS):
        key = ext if ext in ix else def_icons.ALIAS.get(ext)
        if key not in ix:
            continue
        m = db.mimeTypeForFile(f"x.{ext}", QMimeDatabase.MatchMode.MatchExtension)
        if m.isDefault():
            continue
        out.append((m.iconName(), key))
        out.append((m.name().replace("/", "-"), key))
    return out


def _theme() -> int: #vers 1
    """Build the icon theme; returns the number of icons."""
    ix = def_icons._index()
    if THEME.exists():
        shutil.rmtree(THEME)
    done = set()
    for name, key in _mime_icons():
        _write_icon(name, key, ix, done)
    for name, key in NAMED.items():
        _write_icon(name, key, ix, done)
    (THEME / "index.theme").write_text(
        "[Icon Theme]\nName=TC Amiga\nComment=Amiga Workbench icons from TC Workshop\nInherits=breeze,Adwaita,hicolor\n"
        f"Directories={SIZE}x{SIZE}/mimetypes,{SIZE}x{SIZE}/places,{SIZE}x{SIZE}/devices,{SIZE}x{SIZE}/apps\n\n"
        + "".join(f"[{SIZE}x{SIZE}/{c}]\nSize={SIZE}\nMinSize=16\nMaxSize=256\nType=Scalable\nContext={ctx}\n\n"
                 for c, ctx in (("mimetypes", "MimeTypes"), ("places", "Places"), ("devices", "Devices"), ("apps", "Applications"))),
        encoding="utf-8")
    return len(done)


def install() -> str: #vers 1
    """Icon theme, .info mime type and thumbnailer into ~/.local/share."""
    if not def_icons._index():
        return "Env-Archive/Sys icons not found"
    n = _theme()
    (MIME / "packages").mkdir(parents=True, exist_ok=True)
    (MIME / "packages" / "tc-amiga.xml").write_text(MIME_XML, encoding="utf-8")
    THUMB.parent.mkdir(parents=True, exist_ok=True)
    thumb = Path(amiga_thumb.__file__).resolve()
    THUMB.write_text(f"[Thumbnailer Entry]\nTryExec={sys.executable}\nExec={sys.executable} {thumb} %i %o %s\nMimeType={THUMB_TYPES}\n",
                     encoding="utf-8")
    for cmd in (["update-mime-database", str(MIME)], ["gtk-update-icon-cache", "-f", "-t", str(THEME)]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    return f"Installed {n} icons. Pick 'TC Amiga' in System Settings > Icons."


def installed() -> bool: #vers 1
    return THEME.is_dir() and THUMB.is_file()


def remove() -> str: #vers 1
    """Take the integration away again."""
    shutil.rmtree(THEME, ignore_errors=True)
    for f in (THUMB, MIME / "packages" / "tc-amiga.xml"):
        try:
            f.unlink()
        except OSError:
            pass
    if shutil.which("update-mime-database"):
        subprocess.run(["update-mime-database", str(MIME)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    return "Removed"


if __name__ == "__main__":
    print(install() if sys.argv[1:] == ["install"] else remove() if sys.argv[1:] == ["remove"] else __doc__)
