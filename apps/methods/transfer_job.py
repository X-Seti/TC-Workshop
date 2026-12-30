#this belongs in apps/methods/transfer_job.py - Version: 2
# X-Seti - December 29 2026 - TC Workshop - Copy and move, here or to and from a phone, as its own program.

"""
Transfer Job - copies or moves files and folders, so the window stays usable and Cancel works.

python3 transfer_job.py JOB.json      {"serial": "", "move": false, "items": [[from, to, how], ...]}
from / to starting with "phone:" are on the phone. how, for what is already there:
  replace   put the new file in its place
  update    only files that are missing, a different size, or newer here
  skip      only files that are missing
Folders are joined; nothing in the folder there is removed. Progress lines start "12%", errors start "! ".
"""

##Methods list -
# copy_file
# human
# main
# pick

##class Here: -
# free
# look
# mkdirs
# remove

##class Job: -
# __init__
# _adb_group
# _here_file
# _open_up
# _say
# error
# item
# run
# stop

##class Phone: -
# __init__
# alive
# free
# look
# mkdirs
# remove
# sh

import json
import os
import shutil
import signal
import stat
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from apps.methods.phone_fs import FAR, adb_path, quote

_CHUNK, _FILES = 64 * 1024 * 1024, 100


def human(n: float) -> str: #vers 1
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{int(n)} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


def pick(files: dict, there: dict, how: str) -> list: #vers 1
    """Which of files {name: (size, time)} to copy, given what is there."""
    out = []
    for n, (size, t) in files.items():
        old = there.get(n)
        if old is None or how == "replace" or (how == "update" and (old[0] != size or t > old[1] + 2)):
            out.append(n)
    return out


class Here: #vers 1
    """This computer."""

    def look(self, path: str): #vers 1
        """('file' or 'folder', files, folders, links) or None."""
        if not os.path.lexists(path):
            return None
        if os.path.islink(path):
            return "file", {}, [], [""]
        if not os.path.isdir(path):
            st = os.stat(path)
            return "file", {"": (st.st_size, int(st.st_mtime))}, [], []
        files, dirs, links = {}, [], []

        def bad(e):
            raise e
        for d, ds, fs in os.walk(path, onerror=bad):
            rel = os.path.relpath(d, path)
            rel = "" if rel == "." else rel + "/"
            for x in list(ds):
                if os.path.islink(os.path.join(d, x)):
                    ds.remove(x)
                    links.append(rel + x)
                else:
                    dirs.append(rel + x)
            for x in fs:
                p = os.path.join(d, x)
                st = os.lstat(p)
                if stat.S_ISLNK(st.st_mode):
                    links.append(rel + x)
                elif stat.S_ISREG(st.st_mode):
                    files[rel + x] = (st.st_size, int(st.st_mtime))
        return "folder", files, dirs, links

    def mkdirs(self, dirs: list): #vers 1
        for d in dirs:
            os.makedirs(d, exist_ok=True)

    def remove(self, files: list, dirs: list): #vers 1
        """Delete files, then those folders that are empty."""
        for f in files:
            os.remove(f)
        for d in dirs:
            try:
                os.rmdir(d)
            except OSError:
                pass

    def free(self, path: str) -> int: #vers 1
        while not os.path.isdir(path):
            path = os.path.dirname(path)
        return shutil.disk_usage(path).free


class Phone: #vers 1
    """The phone, through adb."""

    def __init__(self, serial: str): #vers 1
        self.adb = [adb_path(), "-s", serial]

    def sh(self, line: str) -> str: #vers 1
        r = subprocess.run(self.adb + ["shell", line], capture_output=True, stdin=subprocess.DEVNULL)
        if r.returncode:
            raise OSError((r.stderr or r.stdout).decode("utf-8", "replace").strip()[-300:] or "the phone said no")
        return r.stdout.decode("utf-8", "surrogateescape").replace("\r", "")

    def alive(self) -> bool: #vers 1
        return subprocess.run(self.adb + ["get-state"], capture_output=True, text=True).stdout.strip() == "device"

    def look(self, path: str): #vers 1
        q = quote(path)
        kind = self.sh(f"if [ -d {q} ]; then echo d; elif [ -e {q} ]; then stat -c 'f %s %Y' {q}; else echo n; fi").split()
        if kind[0] == "n":
            return None
        if kind[0] == "f":
            return "file", {"": (int(kind[1]), int(kind[2]))}, [], []
        files, dirs = {}, []
        for ln in self.sh(f"cd {q} && find . -mindepth 1 -exec stat -c '%f %s %Y %n' {{}} +").split("\n"):
            a = ln.split(" ", 3)
            if len(a) == 4 and a[3].startswith("./"):
                m = int(a[0], 16)
                if stat.S_ISDIR(m):
                    dirs.append(a[3][2:])
                elif stat.S_ISREG(m):
                    files[a[3][2:]] = (int(a[1]), int(a[2]))
        return "folder", files, dirs, []

    def mkdirs(self, dirs: list): #vers 1
        for i in range(0, len(dirs), 50):
            self.sh("mkdir -p " + " ".join(quote(d) for d in dirs[i:i + 50]))

    def remove(self, files: list, dirs: list): #vers 1
        for i in range(0, len(files), 50):
            self.sh("rm -f " + " ".join(quote(f) for f in files[i:i + 50]))
        if dirs:
            self.sh("for d in " + " ".join(quote(d) for d in dirs) + "; do rmdir \"$d\" 2>/dev/null; done; true")

    def free(self, path: str) -> int: #vers 1
        return int(self.sh("df -k " + FAR).strip().splitlines()[-1].split()[3]) * 1024


def copy_file(src: str, dst: str, step=None): #vers 1
    """One file through a hidden part file, so the old one stays whole until the new one is."""
    part = os.path.join(os.path.dirname(dst), "." + os.path.basename(dst)[:200] + ".tcpart")
    copy_file.part = part
    try:
        with open(src, "rb") as a, open(part, "wb") as b:
            left, quick = os.fstat(a.fileno()).st_size, True
            while True:
                n = 0
                if quick and left:
                    try:
                        n = os.copy_file_range(a.fileno(), b.fileno(), _CHUNK)
                    except OSError:
                        quick = False
                if not n:
                    data = os.read(a.fileno(), 4 * 1024 * 1024)
                    if not data:
                        break
                    n, view = len(data), memoryview(data)
                    while view:
                        view = view[os.write(b.fileno(), view):]
                if step:
                    step(n)
        shutil.copystat(src, part)
        os.replace(part, dst)
    except BaseException:
        if os.path.lexists(part):
            os.remove(part)
        raise
    finally:
        copy_file.part = None


copy_file.part = None


class Job: #vers 1
    def __init__(self, spec: dict): #vers 1
        self.spec, self.move = spec, bool(spec.get("move"))
        self.here = Here()
        self.phone = Phone(spec["serial"]) if spec.get("serial") else None
        self.done = self.total = self.count = 0
        self.failed, self.proc, self.said = 0, None, 0.0
        signal.signal(signal.SIGTERM, self.stop)

    def stop(self, *_): #vers 1
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()
        if copy_file.part and os.path.lexists(copy_file.part):
            os.remove(copy_file.part)
        if self.phone:                                               # what did arrive should still be usable
            for _src, dst, _how in self.spec["items"]:
                if dst.startswith("phone:"):
                    self._open_up(dst[6:])
        os._exit(1)

    def error(self, name: str, why): #vers 1
        self.failed += 1
        if self.failed <= 200:
            print(f"! {name}: {why}", flush=True)

    def _say(self, name: str, force: bool = False): #vers 1
        now = time.monotonic()
        if force or now - self.said > 0.3:
            self.said = now
            pc = min(99, int(100 * self.done / self.total)) if self.total else 0
            print(f"{pc}%  {human(self.done)} of {human(self.total)}   {name}", flush=True)

    def _open_up(self, far: str): #vers 1
        """An app can't use files that adb put in its folder until everyone may; Android hides the folder from other apps."""
        if far.lower().startswith(FAR + "/android/"):
            try:
                subprocess.run(self.phone.adb + ["shell", f"chmod -R a+rwX {quote(far)} 2>/dev/null; true"], capture_output=True,
                               stdin=subprocess.DEVNULL, timeout=600)
            except subprocess.TimeoutExpired:
                print("! The phone was too slow opening the files up for the app; copy again with Update", flush=True)

    def _side(self, path: str): #vers 1
        return (self.phone, path[6:]) if path.startswith("phone:") else (self.here, path)

    def _here_file(self, src: str, dst: str, size: int) -> bool: #vers 1
        begin = self.done

        def step(n):
            self.done += n
            self._say(os.path.basename(src))
        try:
            copy_file(src, dst, step)
            return True
        except OSError as e:
            self.error(os.path.basename(src), e.strerror or e)
            self.done = begin + size
            return False

    def _adb_group(self, up: bool, pairs: list) -> list: #vers 1
        """Copy [(from, to, size)] that share a folder there. Returns those that worked."""
        same = all(os.path.basename(a) == os.path.basename(b) for a, b, _ in pairs)
        if len(pairs) > 1 and not same:
            return [x for p in pairs for x in self._adb_group(up, [p])]
        to = pairs[0][1] if not same else os.path.dirname(pairs[0][1]) + "/"
        cmd = self.phone.adb + (["push"] if up else ["pull", "-a"]) + [a for a, _b, _s in pairs] + [to]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        text = self.proc.communicate()[0].decode("utf-8", "replace").strip()
        if self.proc.returncode == 0:
            self.done += sum(s for _a, _b, s in pairs)
            return pairs
        if not self.phone.alive():
            print("! The phone was closed or unplugged. What was copied is kept.", flush=True)
            sys.exit(1)
        if len(pairs) > 1:                                           # find the ones that won't go
            return [x for p in pairs for x in self._adb_group(up, [p])]
        self.done += pairs[0][2]
        self.error(os.path.basename(pairs[0][0]), text.splitlines()[-1][-300:] if text else "adb failed")
        return []

    def item(self, src: str, dst: str, how: str, plan: bool): #vers 1
        """plan: look and add up. Otherwise do it."""
        (a, s), (b, d) = self._side(src), self._side(dst)
        name = os.path.basename(s.rstrip("/"))
        got, there = a.look(s), b.look(d)
        if got is None:
            return plan or self.error(name, "it has gone")
        kind, files, dirs, links = got
        if there and there[0] != kind:
            return plan or self.error(name, f"there is a {there[0]} with that name")
        old = there[1] if there else {}
        todo = pick(files, old, how)
        size = sum(files[n][0] for n in todo)
        if plan:
            self.total += size
            self.need[dst.startswith("phone:")] += size - sum(old[n][0] for n in todo if n in old)
            self.count += len(todo)
            return None
        at = lambda base, n: base + "/" + n if n else base
        if self.move and there is None and a is self.here and b is self.here:
            try:
                os.rename(s, d)
                self.done += size
                return None
            except OSError:
                pass                                                 # another drive: copy, then remove
        clash = {n for n in dirs if n in old} | {n for n in files if there and n in set(there[2])}
        for n in clash:
            self.error(n, "a file and a folder have the same name")
        todo = [n for n in todo if n not in clash and not any(n.startswith(c + "/") for c in clash)]
        dirs = [n for n in dirs if n not in clash and not any(n.startswith(c + "/") for c in clash)]
        if kind == "folder":
            b.mkdirs([d] + [at(d, n) for n in dirs])
        ok = []
        if a is self.here and b is self.here:
            for n in todo:
                if self._here_file(at(s, n), at(d, n), files[n][0]):
                    ok.append(n)
            for n in links:
                p = at(d, n)
                if os.path.lexists(p):
                    if how != "replace" or (os.path.isdir(p) and not os.path.islink(p)):
                        continue
                    os.remove(p)
                os.symlink(os.readlink(at(s, n)), p)
                ok.append(n)
            for n in sorted(dirs, reverse=True) + ([""] if kind == "folder" else []):
                try:
                    if there is None:
                        shutil.copystat(at(s, n), at(d, n))
                except OSError:
                    pass
        elif a is self.phone and b is self.phone:
            for n in todo:
                try:
                    self.phone.sh(f"cp -f {quote(at(s, n))} {quote(at(d, n))} && touch -c -m -d @{files[n][1]} {quote(at(d, n))}")
                    ok.append(n)
                except OSError as e:
                    self.error(n or name, e)
                self.done += files[n][0]
                self._say(n or name)
        else:
            for n in links:
                self.error(n or name, "a link, which the phone can't hold")
            groups = {}
            for n in todo:
                groups.setdefault(os.path.dirname(n), []).append(n)
            for ns in groups.values():
                while ns:
                    part, size = [], 0
                    while ns and len(part) < _FILES and (not part or size + files[ns[0]][0] <= _CHUNK):
                        size += files[ns[0]][0]
                        part.append(ns.pop(0))
                    self._say(os.path.basename(part[0]) or name)
                    back = {at(s, n): n for n in part}
                    ok += [back[x[0]] for x in self._adb_group(b is self.phone, [(at(s, n), at(d, n), files[n][0]) for n in part])]
        if b is self.phone:
            self._open_up(d)
        if self.move:
            a.remove([at(s, n) for n in ok], [at(s, n) for n in sorted(dirs, key=len, reverse=True)] + ([s] if kind == "folder" else []))
        return None

    def run(self) -> int: #vers 1
        print("Looking...", flush=True)
        self.need = {True: 0, False: 0}
        for step in (True, False):
            for src, dst, how in self.spec["items"]:
                try:
                    self.item(src, dst, how, step)
                except OSError as e:
                    if not step:
                        self.error(os.path.basename(src), e)
            if step and not self.move:
                for side in (True, False):
                    if self.need[side]:
                        b, d = self._side(next(i[1] for i in self.spec["items"] if i[1].startswith("phone:") == side))
                        room = b.free(d)
                        if self.need[side] > room:
                            print(f"! Not enough room: {human(self.need[side])} needed, {human(room)} free. Nothing was copied.", flush=True)
                            return 1
        print(f"= {self.count - self.failed}", flush=True)
        return 1 if self.failed else 0


def main(args: list) -> int: #vers 1
    if len(args) != 1:
        print(__doc__)
        return 2
    with open(args[0], encoding="utf-8", errors="surrogateescape") as f:
        spec = json.load(f)
    os.remove(args[0])
    return Job(spec).run()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
