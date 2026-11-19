#this belongs in apps/methods/info_edit.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Amiga Info Data.

"""
Info Data - reads and writes default tool, tool types and stack of classic Amiga .info files.
"""

##Methods list -
# read
# type_name
# write
# _layout

import os
import struct

TYPES = {1: "Disk", 2: "Drawer", 3: "Tool", 4: "Project", 5: "Trashcan", 6: "Device", 7: "Kick", 8: "App icon"}


def type_name(n: int) -> str: #vers 1
    """Workbench icon type name."""
    return TYPES.get(n, f"Type {n}")


def _layout(d: bytes): #vers 1
    """Offsets of the default tool, tool types and the end of the tool types, or None."""
    if len(d) < 78 or d[:2] != b"\xe3\x10":
        return None
    u32 = lambda o: struct.unpack_from(">I", d, o)[0]
    pos = 78 + (56 if u32(66) else 0)
    for ptr in (u32(22), u32(26)):
        if ptr:
            if pos + 20 > len(d):
                return None
            w, h, dep = struct.unpack_from(">hhh", d, pos + 4)
            pos += 20 + ((w + 15) // 16 * 2) * h * dep
    out = {"tool_at": None, "tt_at": None}
    if u32(50):
        out["tool_at"] = pos
        pos += 4 + u32(pos)
    out["tool_end"] = pos
    if u32(54):
        out["tt_at"] = pos
        cnt = u32(pos) // 4 - 1
        pos += 4
        for _ in range(cnt):
            pos += 4 + u32(pos)
    out["end"] = pos
    return out if pos <= len(d) else None


def read(path: str): #vers 1
    """dict of the .info data, or None when it is not a classic DiskObject."""
    try:
        d = open(path, "rb").read()
    except OSError:
        return None
    lay = _layout(d)
    if lay is None:
        return None
    u32 = lambda o: struct.unpack_from(">I", d, o)[0]
    tool = ""
    if lay["tool_at"] is not None:
        tool = d[lay["tool_at"] + 4:lay["tool_at"] + 4 + u32(lay["tool_at"])].rstrip(b"\0").decode("latin-1")
    tts = []
    if lay["tt_at"] is not None:
        pos = lay["tt_at"]
        cnt = u32(pos) // 4 - 1
        pos += 4
        for _ in range(cnt):
            ln = u32(pos)
            tts.append(d[pos + 4:pos + 4 + ln].rstrip(b"\0").decode("latin-1"))
            pos += 4 + ln
    x, y = struct.unpack_from(">ii", d, 58)
    drawer = struct.unpack_from(">hhhh", d, 78) if u32(66) else None
    return {"type": d[48], "tool": tool, "tooltypes": tts, "stack": u32(74), "x": x, "y": y,
            "drawer": drawer, "glow": b"FORM" in d[lay["end"]:] and b"ICON" in d[lay["end"]:], "size": len(d)}


def write(path: str, tool: str, tooltypes: list, stack: int): #vers 1
    """Replace default tool, tool types and stack; everything else is kept byte for byte."""
    d = open(path, "rb").read()
    lay = _layout(d)
    if lay is None:
        raise ValueError("not a classic .info file")
    head = bytearray(d[:lay["tool_at"] if lay["tool_at"] is not None else lay["tool_end"]])
    tool_b = tool.encode("latin-1", "replace") + b"\0" if tool else b""
    body = struct.pack(">I", len(tool_b)) + tool_b if tool else b""
    tts = [t.encode("latin-1", "replace") + b"\0" for t in tooltypes if t.strip()]
    tt_b = b""
    if tts:
        tt_b = struct.pack(">I", (len(tts) + 1) * 4) + b"".join(struct.pack(">I", len(t)) + t for t in tts)
    for off, on in ((50, bool(tool)), (54, bool(tts))):
        old = struct.unpack_from(">I", head, off)[0]
        struct.pack_into(">I", head, off, (old or 1) if on else 0)
    struct.pack_into(">I", head, 74, int(stack))
    out = bytes(head) + body + tt_b + d[lay["end"]:]
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(out)
    os.replace(tmp, path)
