#this belongs in apps/methods/game_archive.py - Version: 1
# X-Seti - December 30 2026 - TC Workshop - Game archives as read only folders.

"""
Game Archive - opens a game's archive as a folder that can be browsed and copied from. Nothing is unpacked first.

  .img / .dir   GTA III, Vice City (dir + img), San Andreas (VER2), GTA IV (version 3, plain or encrypted table)
  .rpf          GTA IV (RPF2), GTA V (RPF7) when it is not encrypted, as modding tools save it
  .nds          Nintendo DS game, such as Chinatown Wars

Runs as its own program:  python3 -m apps.methods.game_archive mount FILE FOLDER
                          python3 -m apps.methods.game_archive list FILE
"""

##Methods list -
# aes_iv
# companion
# kind
# main
# mount
# mounts
# read_archive
# unmount
# _nds
# _rpf2
# _rpf7
# _tidy
# _v1
# _v2
# _v3

##class Entry: -
# __init__
# data

##class Folder: -
# __init__
# getattr
# open
# read
# readdir
# release
# statfs

import errno
import itertools
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import threading
import time
import zlib

SECTOR = 2048
IV_MAGIC = 0xA94E2A52
# GTA IV table key, as in IMG Factory's img_encryption.py (fastman92's IMG Console, public domain)
IV_KEY = bytes.fromhex("1ab56fed7ec3ff01227b691533975dce47d769653ff775426a96cd6d5307565d")
_ROOT = os.path.join(os.path.expanduser("~"), ".cache", "imgfactory", "game")
_APP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Entry: #vers 1
    """One file: where it is, how big it is when read, and how to turn the stored bytes into that."""
    __slots__ = ("name", "offset", "stored", "size", "how")

    def __init__(self, name, offset, stored, size=None, how=None): #vers 1
        self.name, self.offset, self.stored = name, offset, stored
        self.size, self.how = stored if size is None else size, how

    def data(self, f) -> bytes: #vers 1
        f.seek(self.offset)
        raw = f.read(self.stored)
        return self.how(raw) if self.how else raw


def aes_iv(buf: bytes) -> bytes: #vers 1
    """GTA IV: whole 16-byte blocks decrypted 16 times; a short tail is plain."""
    n = len(buf) // 16 * 16
    try:
        from Crypto.Cipher import AES
        go = AES.new(IV_KEY, AES.MODE_ECB).decrypt
    except ImportError:
        try:
            from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        except ImportError:
            raise ValueError("GTA IV archives need one more package:\nsudo pacman -S python-pycryptodome") from None
        c = Cipher(algorithms.AES(IV_KEY), modes.ECB())

        def go(b):
            d = c.decryptor()
            return d.update(b) + d.finalize()
    data = bytes(buf[:n])
    for _ in range(16):
        data = go(data) if data else data
    return data + bytes(buf[n:])


def companion(path: str, ext: str) -> str: #vers 1
    """The other half of a .dir / .img pair, whatever its case, or ''."""
    folder, want = os.path.dirname(path) or ".", os.path.splitext(os.path.basename(path))[0].lower() + ext
    for n in os.listdir(folder):
        if n.lower() == want:
            return os.path.join(folder, n)
    return ""


def _name(raw: bytes) -> str: #vers 1
    return raw.split(b"\0")[0].decode("latin-1")


def _v1(path: str) -> tuple: #vers 1
    d, img = (path, companion(path, ".img")) if path.lower().endswith(".dir") else (companion(path, ".dir"), path)
    if not d or not img:
        raise ValueError("The .dir and .img files must be side by side.")
    with open(d, "rb") as f:
        data = f.read()
    end, out = os.path.getsize(img), []
    for i in range(0, len(data) - 31, 32):
        off, size = struct.unpack_from("<II", data, i)
        if off * SECTOR > end:
            raise ValueError("This .dir is a kind that isn't known here. Try it in IMG Factory.")
        out.append(Entry(_name(data[i + 8:i + 32]), off * SECTOR, size * SECTOR))
    return img, out


def _v2(path: str) -> tuple: #vers 1
    out = []
    with open(path, "rb") as f:
        n = struct.unpack("<4sI", f.read(8))[1]
        if 8 + n * 32 > os.path.getsize(path):
            raise ValueError("The list of files is damaged.")
        data = f.read(n * 32)
    for i in range(n):
        off, a, b = struct.unpack_from("<IHH", data, i * 32)
        out.append(Entry(_name(data[i * 32 + 8:i * 32 + 32]), off * SECTOR, (a or b) * SECTOR))
    return path, out


def _v3(path: str, locked: bool) -> tuple: #vers 1
    with open(path, "rb") as f:
        head = f.read(20)
        if locked:
            head = aes_iv(head[:16]) + head[16:]
        _m, ver, n, size, item, _u = struct.unpack("<IIIIHH", head)
        if ver != 3 or item != 16:
            raise ValueError("Not a GTA IV IMG.")
        table = f.read(size)
    if locked:
        table = aes_iv(table)
    names, out = table[n * 16:].split(b"\0"), []
    for i in range(n):
        _s, _t, pos, blocks, pad = struct.unpack_from("<IIIHH", table, i * 16)
        out.append(Entry(names[i].decode("latin-1") if i < len(names) else f"file {i}", pos * SECTOR, blocks * SECTOR - (pad & 0x7FF)))
    return path, out


def _rpf2(path: str) -> tuple: #vers 1
    with open(path, "rb") as f:
        _m, size, n, _u, enc = struct.unpack("<4sIIII", f.read(20))
        f.seek(0x800)
        toc = f.read(size)
    if enc:
        toc = aes_iv(toc)
    names, folder, out = toc[n * 16:], {0: ""}, []

    def plain(packed):
        def go(raw):
            raw = aes_iv(raw) if enc else raw
            if not packed:
                return raw
            try:
                return zlib.decompress(raw)
            except zlib.error:
                return zlib.decompress(raw, -15)
        return go
    for i in range(n):
        no, a, b, c = struct.unpack_from("<IIII", toc, i * 16)
        nm = folder.get(i, "") + _name(names[no:])
        if b & 0x80000000:
            for k in range(b & 0x7FFFFFFF, (b & 0x7FFFFFFF) + c):
                folder[k] = nm + "/" if i else ""
        elif c & 0x80000000:                                         # a resource, kept with its own header
            out.append(Entry(nm, b & 0xFFFFFF00, a))
        else:
            packed = bool(c & 0x40000000)
            out.append(Entry(nm, b, c & 0x3FFFFFFF, a, plain(packed) if packed or enc else None))
    return path, out


def _rpf7(path: str) -> tuple: #vers 1
    """GTA V. A resource gets the RSC7 header that other tools expect."""
    with open(path, "rb") as f:
        _m, n, size, enc = struct.unpack("<IIII", f.read(16))
        if enc not in (0, 0x4E45504F):
            raise ValueError("This GTA V archive is encrypted, as the game ships it.\n"
                             "Archives saved by a modding tool (the 'OPEN' kind) can be opened.")
        toc, names = f.read(n * 16), f.read(size & 0x0FFFFFFF)
        folder, out = {0: ""}, []
        for i in range(n):
            a, b, c = struct.unpack_from("<QII", toc, i * 16)
            if (a >> 32) == 0x7FFFFF00:                              # a folder: its children are b .. b + c
                nm = folder.get(i, "") + _name(names[a & 0xFFFFFFFF:])
                for k in range(b, b + c):
                    folder[k] = nm + "/" if i else ""
                continue
            nm = folder.get(i, "") + _name(names[a & 0xFFFF:])
            stored, off = (a >> 16) & 0xFFFFFF, (a >> 40) & 0xFFFFFF
            if off & 0x800000:
                off = (off & 0x7FFFFF) * 512
                if stored == 0xFFFFFF:                               # too big for the table: its size is in its own header
                    f.seek(off)
                    h = f.read(16)
                    stored = h[7] | h[14] << 8 | h[5] << 16 | h[2] << 24
                ver = ((b >> 28) & 0xF) << 4 | (c >> 28) & 0xF
                out.append(Entry(nm, off, stored, stored, lambda raw, v=ver, s=b, g=c: b"RSC7" + struct.pack("<III", v, s, g) + raw[16:]))
            elif stored:
                out.append(Entry(nm, off * 512, stored, b, lambda raw: zlib.decompress(raw, -15)))
            else:
                out.append(Entry(nm, off * 512, b))
    return path, out


def _nds(path: str) -> tuple: #vers 1
    """Nintendo DS: folder names (FNT) and where each file is (FAT)."""
    with open(path, "rb") as f:
        head = f.read(0x200)
        fnt_o, fnt_n, fat_o, fat_n = struct.unpack_from("<IIII", head, 0x40)
        f.seek(fnt_o)
        fnt = f.read(fnt_n)
        f.seek(fat_o)
        fat = f.read(fat_n)
    out = []

    def walk(d, prefix, seen):
        if d in seen:
            raise ValueError("The list of folders is damaged.")
        at, fid, _p = struct.unpack_from("<IHH", fnt, (d & 0xFFF) * 8)
        while fnt[at]:
            k = fnt[at] & 0x7F
            nm = fnt[at + 1:at + 1 + k].decode("latin-1")
            at += 1 + k
            if fnt[at - k - 1] & 0x80:
                walk(struct.unpack_from("<H", fnt, at)[0], prefix + nm + "/", seen | {d})
                at += 2
            else:
                a, b = struct.unpack_from("<II", fat, fid * 8)
                out.append(Entry(prefix + nm, a, b - a))
                fid += 1
    walk(0xF000, "", frozenset())
    for nm, o, n in (("arm9.bin", 0x20, 0x2C), ("arm7.bin", 0x30, 0x3C)):
        out.append(Entry("_program/" + nm, struct.unpack_from("<I", head, o)[0], struct.unpack_from("<I", head, n)[0]))
    return path, out


def kind(path: str) -> str: #vers 1
    """What sort of game archive this is, or '' (a disc image is also called .img)."""
    low = path.lower()
    if not low.endswith((".img", ".dir", ".rpf", ".nds")) or not os.path.isfile(path):
        return ""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(0x200)
        if low.endswith(".rpf"):
            return {b"RPF2": "rpf2", b"7FPR": "rpf7", b"8FPR": "rpf8"}.get(head[:4], "")
        if low.endswith(".nds"):
            a, b, c, d = struct.unpack_from("<IIII", head, 0x40)
            return "nds" if len(head) == 0x200 and b and d and a + b <= size and c + d <= size else ""
        if head[:4] == b"VER2":
            return "v2"
        if len(head) >= 20 and struct.unpack_from("<I", head)[0] == IV_MAGIC:
            return "v3"
        if low.endswith(".dir"):
            return "v1" if size and size % 32 == 0 and companion(path, ".img") else ""
        d = companion(path, ".dir")
        if d and os.path.getsize(d) and os.path.getsize(d) % 32 == 0:
            return "v1"
        if len(head) >= 20:                                          # nothing says so: try the GTA IV key
            m, v = struct.unpack_from("<II", aes_iv(head[:16]))
            return "v3 locked" if m == IV_MAGIC and v == 3 else ""
    except (OSError, ValueError, struct.error):
        pass
    return ""


def _tidy(entries: list, size: int) -> dict: #vers 1
    """{path: Entry} with safe names; twins get a number; entries outside the file are left out."""
    out, low = {}, set()
    for e in entries:
        if e.offset < 0 or e.stored < 0 or e.offset + e.stored > size + SECTOR:
            continue
        parts = [p for p in re.sub(r"[\x00-\x1f\\]", "_", e.name).split("/") if p not in ("", ".", "..")] or ["no name"]
        nm = "/".join(parts)
        base, ext = os.path.splitext(nm)
        k = 2
        while nm.lower() in low:
            nm = f"{base} ({k}){ext}"
            k += 1
        low.add(nm.lower())
        out[nm] = e
    return out


def read_archive(path: str) -> tuple: #vers 1
    """(file that holds the data, {path inside: Entry}). Raises ValueError with a reason to show."""
    k = kind(path)
    if k == "rpf8":
        raise ValueError("Red Dead Redemption 2 archives are encrypted, so they can't be opened here.")
    go = {"v1": _v1, "v2": _v2, "v3": lambda p: _v3(p, False), "v3 locked": lambda p: _v3(p, True),
          "rpf2": _rpf2, "rpf7": _rpf7, "nds": _nds}.get(k)
    if go is None:
        raise ValueError("Not a game archive that is known here.")
    try:
        src, entries = go(path)
    except (struct.error, IndexError):
        raise ValueError("The list of files is damaged.") from None
    return src, _tidy(entries, os.path.getsize(src))


class Folder: #vers 1
    """The archive as a read only folder."""
    use_ns = True

    def __init__(self, path: str): #vers 1
        self.src, self.files = read_archive(path)
        self.dirs = {"/": set()}
        for nm in self.files:
            parts = ("/" + nm).split("/")
            for i in range(1, len(parts)):
                up = "/".join(parts[:i]) or "/"
                self.dirs.setdefault(up, set()).add(parts[i])
        st = os.stat(self.src)
        self.ns, self.total = st.st_mtime_ns, st.st_size
        self.f, self.lock = open(self.src, "rb"), threading.Lock()
        self.fhs, self.next = {}, itertools.count(1)

    def getattr(self, path, fh=None): #vers 1
        own = {"st_uid": os.getuid(), "st_gid": os.getgid(), "st_mtime": self.ns, "st_ctime": self.ns, "st_atime": self.ns}
        if path in self.dirs:
            return dict(own, st_mode=stat.S_IFDIR | 0o755, st_nlink=2)
        e = self.files.get(path[1:])
        if e is None:
            raise OSError(errno.ENOENT, path)
        return dict(own, st_mode=stat.S_IFREG | 0o644, st_nlink=1, st_size=e.size)

    def readdir(self, path, fh): #vers 1
        return [".", ".."] + sorted(self.dirs[path])

    def open(self, path, flags): #vers 1
        if flags & (os.O_WRONLY | os.O_RDWR):
            raise OSError(errno.EROFS, path)
        fh = next(self.next)
        self.fhs[fh] = None
        return fh

    def read(self, path, size, offset, fh): #vers 1
        e = self.files[path[1:]]
        if e.how is None:
            return os.pread(self.f.fileno(), max(0, min(size, e.size - offset)), e.offset + offset)
        with self.lock:
            if self.fhs.get(fh) is None:                             # packed or encrypted: turned into plain once per opening
                try:
                    data = e.data(self.f)
                except (zlib.error, ValueError) as err:
                    raise OSError(errno.EIO, str(err))
                self.fhs[fh] = data[:e.size].ljust(e.size, b"\0")
            return self.fhs[fh][offset:offset + size]

    def release(self, path, fh): #vers 1
        self.fhs.pop(fh, None)
        return 0

    def statfs(self, path): #vers 1
        return {"f_bsize": 4096, "f_frsize": 4096, "f_blocks": self.total // 4096, "f_bfree": 0, "f_bavail": 0, "f_namemax": 255}


def mounts() -> list: #vers 1
    """Folders of the archives that are open now."""
    with open("/proc/self/mounts", encoding="utf-8", errors="surrogateescape") as f:
        pts = [re.sub(r"\\(\d{3})", lambda m: chr(int(m[1], 8)), ln.split()[1]) for ln in f]
    return [p for p in pts if p.startswith(_ROOT + os.sep)]


def mount(path: str) -> str: #vers 1
    """Open the archive and return its folder. Raises RuntimeError with a reason to show."""
    try:
        read_archive(path)
    except (OSError, ValueError) as e:
        raise RuntimeError(str(e)) from None
    base = re.sub(r"[/\\\x00-\x1f]", " ", os.path.basename(path))
    for k in itertools.count(1):
        mp = os.path.join(_ROOT, base if k == 1 else f"{base} ({k})")
        if mp not in mounts():
            break
    os.makedirs(mp, exist_ok=True)
    log = os.path.join(_ROOT, "game.log")
    with open(log, "w", encoding="utf-8") as f:
        p = subprocess.Popen([sys.executable, "-m", "apps.methods.game_archive", "mount", os.path.abspath(path), mp], cwd=_APP,
                             stdin=subprocess.DEVNULL, stdout=f, stderr=f, start_new_session=True)
    for _ in range(150):
        if mp in mounts():
            return mp
        if p.poll() is not None:
            break
        time.sleep(0.1)
    if p.poll() is None:
        p.terminate()
    with open(log, encoding="utf-8", errors="replace") as f:
        raise RuntimeError(f.read().strip()[-400:] or "It didn't open.")


def unmount(mp: str) -> None: #vers 1
    """Close the archive's folder."""
    fm = shutil.which("fusermount3") or shutil.which("fusermount")
    if mp in mounts():
        r = subprocess.run([fm, "-u", mp], capture_output=True, text=True, timeout=30)
        if r.returncode:
            raise RuntimeError(r.stderr.strip() or "still in use")
    try:
        os.rmdir(mp)
    except OSError:
        pass


def main(a: list) -> int: #vers 1
    if len(a) == 2 and a[0] == "list":
        try:
            _src, files = read_archive(a[1])
        except (OSError, ValueError) as e:
            print(e)
            return 1
        for nm, e in files.items():
            print(f"{e.size:>12}  {nm}")
        print(f"{len(files)} files, {kind(a[1])}")
        return 0
    if len(a) == 3 and a[0] == "mount":
        from apps.utils.depends import mfusepy

        class Show(Folder, mfusepy.Operations):
            pass
        mfusepy.FUSE(Show(a[1]), a[2], foreground=True, ro=True, fsname="game")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
