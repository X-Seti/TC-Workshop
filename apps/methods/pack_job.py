#this belongs in apps/methods/pack_job.py - Version: 1
# X-Seti - December 29 2026 - TC Workshop - Packs and unpacks as its own program and says how far it is.

"""
Pack Job - runs tar or 7z and prints a status line every second: "12%  2 min left<tab>file name".

python3 pack_job.py pack KIND ARCHIVE FOLDER NAME [NAME ...]     names are inside FOLDER
python3 pack_job.py unpack ARCHIVE FOLDER [PASSWORD]
"""

##Methods list -
# main
# span
# tar_flag

##class Job: -
# __init__
# pump
# seven
# status
# stop
# tar_pack
# tar_unpack
# watch

import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time

_STEP = 1024 * 1024
_SEVEN = re.compile(r'^\s*(\d+)%(?:\s+\d+)?(?:\s+[-+=.TUR]\s+(.*))?')


def span(s: float) -> str: #vers 1
    """90 -> '1 min 30 s'."""
    s = int(s)
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60} min" + (f" {s % 60} s" if s < 600 else "")
    return f"{s // 3600} h {s % 3600 // 60} min"


def tar_flag(path: str) -> list: #vers 1
    """How a tar file is compressed, from its first bytes."""
    with open(path, "rb") as f:
        head = f.read(6)
    for magic, flag in ((b"\x1f\x8b", "-z"), (b"BZh", "-j"), (b"\xfd7zXZ", "-J"), (b"\x28\xb5\x2f\xfd", "--zstd"), (b"\x1f\x9d", "-Z")):
        if head.startswith(magic):
            return [flag]
    return []


class Job: #vers 1
    def __init__(self): #vers 1
        self.start, self.done, self.total, self.pc = time.monotonic(), 0, 0, None
        self.name, self.procs, self.errs = "", [], []
        signal.signal(signal.SIGTERM, self.stop)
        threading.Thread(target=self.status, daemon=True).start()

    def stop(self, *_): #vers 1
        for p in self.procs:
            if p.poll() is None:
                p.kill()
        os._exit(1)

    def status(self): #vers 1
        while True:
            time.sleep(1)
            gone = time.monotonic() - self.start
            pc = self.pc if self.pc is not None else (100 * self.done / self.total if self.total else None)
            if pc is None:
                print(f"{span(gone)} so far\t{self.name}", flush=True)
                continue
            left = f"about {span(gone * (100 - pc) / pc)} left" if pc >= 1 and gone > 3 else f"{span(gone)} so far"
            print(f"{min(99, int(pc))}%  {min(99, int(pc))}%   {left}\t{self.name}", flush=True)

    def run(self, cmd, **kw): #vers 1
        p = subprocess.Popen(cmd, **kw)
        self.procs.append(p)
        return p

    def watch(self, pipe, errors: bool): #vers 1
        """File names from tar -v; its messages start with 'tar: '."""
        def go():
            for raw in pipe:
                ln = raw.decode("utf-8", "replace").rstrip("\n")
                if errors and re.match(r'(\S*/)?(tar|gzip|pigz|xz|zstd|bzip2): ', ln):
                    self.errs.append(ln)
                elif ln:
                    self.name = os.path.basename(ln.rstrip("/"))
        t = threading.Thread(target=go, daemon=True)
        t.start()
        return t

    def pump(self, src, dst): #vers 1
        """Move bytes along and count them."""
        try:
            while True:
                data = src.read(_STEP)
                if not data:
                    break
                dst.write(data)
                self.done += len(data)
            dst.close()
        except BrokenPipeError:                                      # the reader stopped; its own error says why
            pass

    def tar_unpack(self, path: str, dest: str) -> int: #vers 1
        self.total = os.path.getsize(path)
        p = self.run(["tar", "-x", "-v"] + tar_flag(path) + ["-f", "-", "-C", dest],
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        ts = [self.watch(p.stdout, False), self.watch(p.stderr, True)]
        with open(path, "rb") as f:
            self.pump(f, p.stdin)
        rc = p.wait()
        for t in ts:
            t.join(2)
        return rc

    def tar_pack(self, kind: str, out: str, names: list) -> int: #vers 1
        for n in names:
            if os.path.isdir(n) and not os.path.islink(n):
                for d, ds, fs in os.walk(n):
                    self.total += 512 * (len(ds) + len(fs))
                    for f in fs:
                        try:
                            self.total += os.lstat(os.path.join(d, f)).st_size
                        except OSError:
                            pass
            else:
                self.total += os.lstat(n).st_size
        press = {"tar.gz": [shutil.which("pigz") or "gzip", "-c"], "tar.xz": ["xz", "-T0", "-c"], "tar.zst": ["zstd", "-T0", "-q", "-c"]}[kind]
        with open(out, "wb") as f:
            tar = self.run(["tar", "-c", "-v", "-f", "-", "--"] + names, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            z = self.run(press, stdin=subprocess.PIPE, stdout=f, stderr=subprocess.PIPE)
            ts = [self.watch(tar.stderr, True), self.watch(z.stderr, True)]
            self.pump(tar.stdout, z.stdin)
            self.name = "Finishing..."
            a = tar.wait() if z.poll() is None or z.returncode == 0 else 2
            b = z.wait()
        for t in ts:
            t.join(2)
        if a == 1 and all("changed as we read it" in e or "Exiting" in e for e in self.errs):
            a = 0
        return a or b

    def seven(self, args: list) -> int: #vers 1
        """7z draws its progress with backspaces, so read it raw."""
        exe = shutil.which("7z") or shutil.which("7zz")
        p = self.run([exe] + args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        rest = ""
        while True:
            raw = os.read(p.stdout.fileno(), 65536)
            if not raw:
                break
            bits = re.split(r'[\b\r\n]+', rest + raw.decode("utf-8", "replace"))
            rest = bits.pop()
            for b in bits:
                m = _SEVEN.match(b)
                if m:
                    self.pc = int(m.group(1))
                    self.name = os.path.basename(m.group(2) or "") or self.name
                elif re.search(r'error|password|denied|cannot|warning|not enough|no space', b, re.I):
                    self.errs.append(b.strip())
        return p.wait()


def main(a: list) -> int: #vers 1
    job = Job()
    if len(a) >= 5 and a[0] == "pack":
        kind, out, folder, names = a[1], a[2], a[3], a[4:]
        os.chdir(folder)
        job.name = "Looking..."
        rc = job.tar_pack(kind, out, names) if kind.startswith("tar.") else job.seven(["a", "-y", "-bsp1", "--", out] + names)
    elif len(a) in (3, 4) and a[0] == "unpack":
        path, dest = a[1], a[2]
        if re.search(r'\.(tar(\.\w+)?|tgz|tbz2|txz)$', path.lower()):
            rc = job.tar_unpack(path, dest)
        else:                                                        # a password is always given, so it never waits for one
            rc = job.seven(["x", "-y", "-bsp1", "-o" + dest, "-p" + (a[3] if len(a) == 4 else "none"), "--", path])
    else:
        print(__doc__)
        return 2
    if rc:
        for e in list(dict.fromkeys(job.errs))[-6:] or [f"stopped with {rc}"]:
            print(e, flush=True)
    return rc


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except OSError as err:
        print(err, flush=True)
        sys.exit(1)
