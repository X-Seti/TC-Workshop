#this belongs in apps/methods/phone_fs.py - Version: 2
# X-Seti - December 29 2026 - TC Workshop - An Android phone as a folder, over adb.

"""
Phone FS - shows the storage of an Android phone (virtual, or real over USB) as a normal folder.

The Android folder on the phone holds the apps' own files, so it can be looked at but not changed;
only Copy and Delete work there, after asking.

Runs as its own program:  python3 -m apps.methods.phone_fs mount SERIAL FOLDER
                          python3 -m apps.methods.phone_fs install SERIAL FILE.apk [...]
"""

##Methods list -
# adb_path
# delete_cmd
# devices
# far_path
# install_cmd
# is_kept
# is_locked
# is_phone
# main
# may_delete
# mount
# mounts
# quote
# serial_of
# unmount
# _delete
# _install

##class PhoneFS: -
# __init__
# _check
# _entry
# _forget
# _handle
# _list
# _run
# _watch
# create
# flush
# getattr
# mkdir
# open
# read
# readdir
# release
# rename
# rmdir
# statfs
# truncate
# unlink
# utimens
# write

import collections
import errno
import itertools
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time

FAR = "/sdcard"
LOCKED = "Android"
_ROOT = os.path.join(os.path.expanduser("~"), ".cache", "imgfactory", "phone")
_APP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_BLOCK = 2 * 1024 * 1024


def adb_path(): #vers 1
    """The adb program, or None."""
    sdk = os.path.expanduser("~/Android/Sdk/platform-tools/adb")
    return os.environ.get("TC_ADB") or (sdk if os.access(sdk, os.X_OK) else shutil.which("adb"))


def quote(s: str) -> str: #vers 1
    """One word for the phone's shell."""
    return "'" + s.replace("'", "'\\''") + "'"


def devices() -> list: #vers 1
    """[(serial, name, state)] of every phone adb can see; state 'device' means ready."""
    r = subprocess.run([adb_path(), "devices", "-l"], capture_output=True, text=True, timeout=20)
    out = []
    for ln in r.stdout.splitlines()[1:]:
        a = ln.split()
        if len(a) < 2:
            continue
        model = next((x[6:].replace("_", " ") for x in a if x.startswith("model:")), a[0])
        out.append((a[0], "Virtual phone" if a[0].startswith("emulator-") else model, a[1]))
    return out


def mounts() -> list: #vers 1
    """Folders of the phones that are open now."""
    try:
        with open("/proc/self/mounts", encoding="utf-8", errors="surrogateescape") as f:
            pts = [ln.split()[1].replace("\\040", " ") for ln in f]
    except OSError:
        return []
    return [p for p in pts if p.startswith(_ROOT + os.sep)]


def _split(path: str): #vers 1
    """(mount folder, path inside it) or None."""
    p = os.path.abspath(path)
    if not p.startswith(_ROOT + os.sep):
        return None
    name, _, inside = p[len(_ROOT) + 1:].partition(os.sep)
    return os.path.join(_ROOT, name), inside


def is_phone(path: str) -> bool: #vers 1
    """True when path is on a phone."""
    return bool(path) and _split(path) is not None


def is_locked(path: str) -> bool: #vers 1
    """True for the phone's Android folder and everything in it."""
    s = _split(path) if path else None
    return bool(s) and s[1].split(os.sep)[0].lower() == LOCKED.lower()


def serial_of(path: str) -> str: #vers 1
    """adb serial of the phone that path is on."""
    return os.path.basename(_split(path)[0]).rpartition(" @")[2].replace("_", ":")


def far_path(path: str) -> str: #vers 1
    """The same place as the phone names it."""
    inside = _split(path)[1]
    return FAR + ("/" + inside if inside else "")


def mount(serial: str, name: str) -> str: #vers 1
    """Open the phone as a folder and return the folder. Raises RuntimeError."""
    clean = re.sub(r"[^A-Za-z0-9 .-]+", " ", name).strip() or "Phone"
    mp = os.path.join(_ROOT, f"{clean} @{serial.replace(':', '_')}")
    if mp in mounts():
        try:
            os.listdir(mp)
            return mp
        except OSError:
            unmount(mp)
    os.makedirs(mp, exist_ok=True)
    log = os.path.join(_ROOT, "phone.log")
    with open(log, "w", encoding="utf-8") as f:
        p = subprocess.Popen([sys.executable, "-m", "apps.methods.phone_fs", "mount", serial, mp], cwd=_APP,
                             stdin=subprocess.DEVNULL, stdout=f, stderr=f, start_new_session=True)
    for _ in range(100):
        if mp in mounts():
            return mp
        if p.poll() is not None:
            break
        time.sleep(0.1)
    if p.poll() is None:
        p.terminate()
    with open(log, encoding="utf-8", errors="replace") as f:
        raise RuntimeError(f.read().strip()[-400:] or "The phone didn't open.")


def unmount(mp: str) -> None: #vers 1
    """Close the phone's folder."""
    fm = shutil.which("fusermount3") or shutil.which("fusermount")
    if mp in mounts():
        r = subprocess.run([fm, "-u", mp], capture_output=True, text=True, timeout=30)
        if r.returncode:
            raise RuntimeError(r.stderr.strip() or "still in use")
    try:
        os.rmdir(mp)
    except OSError:
        pass


def is_kept(path: str) -> bool: #vers 1
    """True for the folders Android itself needs: the storage, Android, and its data, obb and media."""
    s = _split(path) if path else None
    return bool(s) and s[1].strip(os.sep).lower() in ("", "android", "android/data", "android/obb", "android/media")


def delete_cmd(paths: list) -> list: #vers 1
    """Command that deletes files and folders on the phone for good."""
    return [sys.executable, os.path.abspath(__file__), "delete", serial_of(paths[0])] + [far_path(p) for p in paths]


def install_cmd(serial: str, files) -> list: #vers 1
    """Command that installs .apk files on the phone."""
    return [sys.executable, os.path.abspath(__file__), "install", serial] + list(files)


def may_delete(far: str) -> bool: #vers 1
    """Only something inside the phone's storage, and none of the folders Android needs."""
    parts = far.split("/")
    if not far.startswith(FAR + "/") or "" in parts[1:] or "." in parts or ".." in parts:
        return False
    return "/".join(parts[2:]).lower() not in ("android", "android/data", "android/obb", "android/media")


def _delete(serial: str, files: list) -> int: #vers 1
    bad = 0
    for i, f in enumerate(files, 1):
        if not may_delete(f):
            print(f"{f}: not deleted", flush=True)
            return 1
        print(f"{i} of {len(files)}: {os.path.basename(f)}", flush=True)
        r = subprocess.run([adb_path(), "-s", serial, "shell", f"rm -rf {quote(f)} && [ ! -e {quote(f)} ]"], capture_output=True,
                           text=True, errors="replace", stdin=subprocess.DEVNULL)
        if r.returncode:
            bad += 1
            text = (r.stderr or r.stdout).strip()
            print(f"{os.path.basename(f)}: {text.splitlines()[0][-200:] if text else 'the phone would not delete it'}", flush=True)
    return 1 if bad else 0


def _install(serial: str, files: list) -> int: #vers 1
    for f in files:
        print(f"Installing {os.path.basename(f)}", flush=True)
        r = subprocess.run([adb_path(), "-s", serial, "install", "-r", f], capture_output=True, text=True)
        if r.returncode or "Success" not in r.stdout:
            print(f"{os.path.basename(f)}: {(r.stderr or r.stdout).strip()[-300:]}", flush=True)
            return 1
    return 0


class PhoneFS: #vers 1
    """The folder itself. Folder lists are kept for a few seconds; a changed file is sent when it is closed."""
    use_ns = True
    KEEP = 3.0

    def __init__(self, serial: str, mp: str): #vers 1
        self.adb, self.mp = [adb_path(), "-s", serial], mp
        self.lists, self.lock = {}, threading.RLock()
        self.fhs, self.next = {}, itertools.count(1)
        self.tmp = tempfile.mkdtemp(prefix="tc-phone-")
        threading.Thread(target=self._watch, daemon=True).start()

    def _watch(self): #vers 1
        """Close the folder when the phone goes away."""
        bad = 0
        while bad < 3:
            time.sleep(5)
            try:
                ok = subprocess.run(self.adb + ["get-state"], capture_output=True, text=True, timeout=15).stdout.strip() == "device"
            except (OSError, subprocess.TimeoutExpired):
                ok = False
            bad = 0 if ok else bad + 1
        fm = shutil.which("fusermount3") or shutil.which("fusermount")
        subprocess.run([fm, "-uz", self.mp], capture_output=True)
        shutil.rmtree(self.tmp, ignore_errors=True)
        try:
            os.rmdir(self.mp)
        except OSError:
            pass
        os._exit(0)

    def _run(self, *args, timeout=30, raw=False): #vers 1
        """Output of an adb command; its error becomes the matching file error."""
        try:
            r = subprocess.run(self.adb + list(args), capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise OSError(errno.EIO, "the phone didn't answer")
        if r.returncode:
            t = (r.stderr + (b"" if raw else r.stdout)).decode("utf-8", "replace")
            for word, code in (("No such file", errno.ENOENT), ("ermission denied", errno.EACCES), ("not permitted", errno.EPERM),
                               ("not empty", errno.ENOTEMPTY), ("File exists", errno.EEXIST), ("No space", errno.ENOSPC),
                               ("Not a directory", errno.ENOTDIR)):
                if word in t:
                    raise OSError(code, t.strip()[-200:])
            print("adb:", t.strip()[-300:], flush=True)
            raise OSError(errno.EIO, t.strip()[-200:])
        return r.stdout if raw else r.stdout.decode("utf-8", "surrogateescape")

    def _list(self, folder: str) -> dict: #vers 1
        """{name: (is folder, size, time)}"""
        with self.lock:
            got = self.lists.get(folder)
            if got and time.monotonic() - got[0] < self.KEEP:
                return got[1]
        q = quote(FAR + folder.rstrip("/") + "/.")
        text = self._run("shell", f"cd {q} && {{ find . -mindepth 1 -maxdepth 1 -exec stat -c '%f %s %Y %n' {{}} + 2>/dev/null; echo END; }}")
        out = {}
        for ln in text.replace("\r", "").split("\n"):
            a = ln.split(" ", 3)
            if len(a) == 4 and a[3].startswith("./"):
                out[a[3][2:]] = (stat.S_ISDIR(int(a[0], 16)), int(a[1]), int(a[2]))
        with self.lock:
            self.lists[folder] = (time.monotonic(), out)
        return out

    def _entry(self, path: str): #vers 1
        folder, name = os.path.split(path)
        e = self._list(folder).get(name)
        if e is None:
            raise OSError(errno.ENOENT, path)
        return e

    def _forget(self, *paths): #vers 1
        with self.lock:
            for p in paths:
                self.lists.pop(os.path.dirname(p), None)
                for k in [k for k in self.lists if k == p or k.startswith(p + "/")]:
                    del self.lists[k]

    def _check(self, *paths): #vers 1
        """The Android folder is look only; the phone gets no wastebin of its own."""
        for p in paths:
            top = p.split("/")[1]
            if top.lower() == LOCKED.lower() or top.startswith(".Trash"):
                raise OSError(errno.EPERM, "The phone's Android folder can't be changed")

    def _handle(self, path: str): #vers 1
        """The newest open-for-writing handle of a file."""
        with self.lock:
            hs = [h for h in self.fhs.values() if h["path"] == path and h.get("file")]
        return hs[-1] if hs else None

    # what the folder can do

    def getattr(self, path, fh=None): #vers 1
        own = {"st_uid": os.getuid(), "st_gid": os.getgid()}
        if path == "/":
            return dict(own, st_mode=stat.S_IFDIR | 0o755, st_nlink=2)
        h = self._handle(path)
        if h:
            st = os.fstat(h["file"].fileno())
            is_dir, size, t = False, st.st_size, int(st.st_mtime)
        else:
            is_dir, size, t = self._entry(path)
        ns = t * 10 ** 9
        return dict(own, st_mode=(stat.S_IFDIR | 0o755) if is_dir else (stat.S_IFREG | 0o644), st_nlink=2 if is_dir else 1,
                    st_size=0 if is_dir else size, st_mtime=ns, st_atime=ns, st_ctime=ns)

    def readdir(self, path, fh): #vers 1
        return [".", ".."] + list(self._list(path))

    def statfs(self, path): #vers 1
        a = self._run("shell", "df -k " + FAR).strip().splitlines()[-1].split()
        total, free = int(a[1]), int(a[3])
        return {"f_bsize": 1024, "f_frsize": 1024, "f_blocks": total, "f_bfree": free, "f_bavail": free, "f_namemax": 255}

    def open(self, path, flags): #vers 1
        h = {"path": path, "blocks": collections.OrderedDict(), "lock": threading.Lock()}
        if flags & (os.O_WRONLY | os.O_RDWR):
            self._check(path)
            f = tempfile.NamedTemporaryFile(dir=self.tmp, delete=False)
            if not flags & os.O_TRUNC and self._entry(path)[1]:
                self._run("pull", FAR + path, f.name, timeout=7200)
                f.close()
                f = open(f.name, "r+b")
            h.update(file=f, dirty=bool(flags & os.O_TRUNC))
        else:
            h["size"] = self._entry(path)[1]
        fh = next(self.next)
        with self.lock:
            self.fhs[fh] = h
        return fh

    def create(self, path, mode, fi=None): #vers 1
        self._check(path)
        if not self._list(os.path.dirname(path)) and os.path.dirname(path) != "/":
            self._entry(os.path.dirname(path))
        fh = next(self.next)
        with self.lock:
            self.fhs[fh] = {"path": path, "lock": threading.Lock(), "dirty": True,
                            "file": tempfile.NamedTemporaryFile(dir=self.tmp, delete=False)}
        return fh

    def read(self, path, size, offset, fh): #vers 1
        h = self.fhs[fh]
        with h["lock"]:
            if h.get("file"):
                h["file"].flush()
                return os.pread(h["file"].fileno(), size, offset)
            out, end = b"", min(offset + size, h["size"])
            while offset < end:
                n = offset // _BLOCK
                if n not in h["blocks"]:
                    b = self._run("exec-out", f"dd if={quote(FAR + path)} bs={_BLOCK} skip={n} count=1 2>/dev/null", raw=True)
                    if len(b) != min(_BLOCK, h["size"] - n * _BLOCK):
                        raise OSError(errno.EIO, "short read")
                    h["blocks"][n] = b
                    while len(h["blocks"]) > 4:
                        h["blocks"].popitem(last=False)
                part = h["blocks"][n][offset - n * _BLOCK:end - n * _BLOCK]
                out += part
                offset += len(part)
            return out

    def write(self, path, data, offset, fh): #vers 1
        h = self.fhs[fh]
        with h["lock"]:
            h["file"].flush()
            h["dirty"] = True
            return os.pwrite(h["file"].fileno(), data, offset)

    def truncate(self, path, length, fh=None): #vers 1
        self._check(path)
        h = self.fhs.get(fh) if fh else self._handle(path)
        if h and h.get("file"):
            with h["lock"]:
                os.ftruncate(h["file"].fileno(), length)
                h["dirty"] = True
            return 0
        self._run("shell", f"truncate -s {int(length)} {quote(FAR + path)}")
        self._forget(path)
        return 0

    def flush(self, path, fh): #vers 1
        """Send a changed file when it is closed, so a failed copy is reported to the program that made it."""
        h = self.fhs[fh]
        if not h.get("file"):
            return 0
        with h["lock"]:
            if h["dirty"]:
                h["file"].flush()
                self._run("push", h["file"].name, FAR + h["path"], timeout=7200)
                h["dirty"] = False
                self._forget(h["path"])
        return 0

    def fsync(self, path, datasync, fh): #vers 1
        return self.flush(path, fh)

    def release(self, path, fh): #vers 1
        with self.lock:
            h = self.fhs.pop(fh, None)
        if h and h.get("file"):
            h["file"].close()
            os.unlink(h["file"].name)
        return 0

    def unlink(self, path): #vers 1
        self._check(path)
        self._run("shell", "rm " + quote(FAR + path))
        self._forget(path)
        return 0

    def mkdir(self, path, mode): #vers 1
        self._check(path)
        self._run("shell", "mkdir " + quote(FAR + path))
        self._forget(path)
        return 0

    def rmdir(self, path): #vers 1
        self._check(path)
        self._run("shell", "rmdir " + quote(FAR + path))
        self._forget(path)
        return 0

    def rename(self, old, new, flags=0): #vers 1
        self._check(old, new)
        there = self._list(os.path.dirname(new)).get(os.path.basename(new))
        if there and there[0]:                                       # mv would put it inside the folder
            self._run("shell", "rmdir " + quote(FAR + new))
        self._run("shell", f"mv -f {quote(FAR + old)} {quote(FAR + new)}")
        with self.lock:
            for h in self.fhs.values():
                if h["path"] == old:
                    h["path"] = new
        self._forget(old, new)
        return 0

    def utimens(self, path, times=None): #vers 1
        if path == "/" or path in self.lists:                        # a folder: only read its list again
            self._forget(path)
            return 0
        self._check(path)
        t = (times[1] if times else time.time_ns()) // 10 ** 9
        h = self._handle(path)
        if h:
            os.utime(h["file"].name, (t, t))
        else:
            self._run("shell", f"touch -c -m -d @{t} {quote(FAR + path)}")
            self._forget(path)
        return 0

    def chmod(self, path, mode): #vers 1
        return 0

    def chown(self, path, uid, gid): #vers 1
        return 0


def main(args: list) -> int: #vers 1
    if len(args) >= 3 and args[0] == "delete":
        return _delete(args[1], args[2:])
    if len(args) >= 3 and args[0] == "install":
        return _install(args[1], args[2:])
    if len(args) == 3 and args[0] == "mount":
        from apps.utils.depends import mfusepy

        class Folder(PhoneFS, mfusepy.Operations):
            pass
        fs = Folder(args[1], args[2])
        try:
            mfusepy.FUSE(fs, args[2], foreground=True, fsname="phone")
        finally:
            shutil.rmtree(fs.tmp, ignore_errors=True)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
