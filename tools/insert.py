"""Puts the text and the renderer into a parsed ROM (build.py calls insert()). docs/re/vwf.md explains the design.

  - patch/text.s replaces the game's own renderer, in place;
  - data/FONT.DAT becomes the bank: proportional font, the few 16x16 glyphs still used, every string;
  - every pointer slot holds 0C000000 + offset in the bank; a shogi problem's fixed slot holds 03 + the offset;
  - the strings the game copies or formats before drawing (ARM9_TEXT), and any the bank has no room for, go to
    arm9.bin, in the space the old story text left;
  - the sketchbook's screen maps (5 characters down, columns right to left) become the save screen's 8x5 box;
  - the pictures gfx.py redraws replace their files, same size.
"""
import functools
import json
import re
import struct
from pathlib import Path

import capstone
import keystone

import gfx
import pages
import vwf

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
BASE = 0x02000000
BANK = 0x0C000000
ROOM = (0x1BBF1C, 0x1D8A0C)  # the old story text, nothing else in between (tests/test_extract.py)
FURIGOMA = ("ui_1595b0", "ui_1595d8", "ui_159600", "ui_159628")  # copied to a stack buffer, byte 7 = the pawn count
FORMATS = ("ui_15b6d0", "ui_15b6d8", "ui_15b6e0", "ui_15b6e8")  # sprintf'd with the hint's move
FORMAT_MAX = 14  # bytes before the NUL, %s included: the 32-byte buffer minus the longest move
FURIGOMA_MAX = 39  # the longest Japanese one
ARM9_TEXT = FURIGOMA + FORMATS
SLOT = 0x140  # problem text field

HINT_CALL = 0x02024AC8  # bl MoveName on the hint screen
PIECES = [("歩", "P"), ("香", "L"), ("桂", "N"), ("銀", "S"), ("金", "G"), ("角", "B"), ("飛", "R"), ("と", "+P"),
          ("馬", "+B"), ("龍", "+R"), ("玉", "K"), ("成", "+")]
WORDS = [("右", "right"), ("左", "left"), ("上", "up"), ("引", "back"), ("寄", "side"), ("直", "straight")]
MARKER = "The quick brown fox jumps over the lazy dog, then packs five dozen liquor jugs for Shion's next big match. "


class Patch:
    """Every write to arm9.bin goes through put(), which logs the bytes it replaces (romdiff.py --writes format)."""

    def __init__(self, arm9, file_offset):
        self.orig, self.data, self.log, self.at = bytes(arm9), bytearray(arm9), [], file_offset

    def put(self, off, data, by):
        self.log.append(f"{self.at + off:X} {self.orig[off:off + len(data)].hex()} {bytes(data).hex()} {by}")
        self.data[off:off + len(data)] = data

    def slot(self, off, expect, value, by):
        assert self.orig[off:off + 4] == struct.pack("<I", expect), f"{by}: slot {off:#x} doesn't hold {expect:#x}"
        self.put(off, struct.pack("<I", value), by)


def tables():
    pieces = b"".join(jp.encode("cp932")[::-1] + en.encode().ljust(2, b"\0") for jp, en in PIECES) + bytes(4)
    words = b"".join(jp.encode("cp932")[::-1] + en.encode().ljust(10, b"\0") for jp, en in WORDS) + bytes(12)
    assert all(len(en) < 10 for _, en in WORDS)
    return pieces, words


def assemble():
    """patch/text.s -> {name: (address, code, room)}"""
    source = (ROOT / "patch/text.s").read_text(encoding="utf-8")
    ks = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM)
    pieces, words = tables()
    blocks = {name: (int(start, 16), int(end, 16), body) for name, start, end, body in
              re.findall(r"^@block (\w+) (\w+) (\w+)\n(.*?)^@end", source, re.S | re.M)}
    subs, tab = blocks["subs"][0], blocks["tables"][0]
    row, last = blocks["moverow"][0], blocks["movelast"][0]
    names = {"SUB_GLYPH": subs, "SUB_MEASURE": subs + 4, "SUB_BLIT": subs + 8, "PIECES": tab, "WORDS": tab + len(pieces),
             "SUB_ROW": row + 24, "SUB_PUT": last + 24, "LETTERS": last + 88, "SUB_NEXT": last + 140}
    out = {}
    for name, (start, end, body) in blocks.items():
        body = re.sub(r";.*", "", body)
        for label, value in names.items():
            body = re.sub(rf"\b{label}\b", f"{value:#x}", body)
        code = pieces + words if name == "tables" else bytes(ks.asm(body, start)[0])
        assert len(code) <= end - start, f"{name}: {len(code)} bytes, room for {end - start}"
        out[name] = (start, code, end - start)
    return out


def move_words():
    """[(address, new word, old word)] for the move list's labels, drawn from tiles of kifutext (gfx/kifu.json).

    Sente/gote (and the handicap game's shitate/uwate) were a 2-tile character each and a shared second one; Black and
    White are 4 tiles in one go, so the second half's calls become nops. English moves never need a second row."""
    out = [(0x0201BCF4, 0xEA000000, 0x9A000000)]
    for at in (0x02017008, 0x0201703C, 0x02018D14, 0x02018D48, 0x02018E64, 0x02018E98):
        out.append((at, 0xE1A00000, 0xEB000000 | (0x020120C4 - at - 8) // 4 & 0xFFFFFF))
    labels = []
    sente, gote, shitate, uwate =(0x18, 0), (0x1A, 0), (0x1C, 2), (0x12, 6)
    for at, was in ((0x020170B4, sente), (0x020170E8, gote), (0x02017120, shitate), (0x02017154, uwate),
                    (0x0201719C, gote), (0x020171D0, sente), (0x02017208, uwate), (0x0201723C, shitate),
                    (0x02018C34, sente), (0x02018C68, gote), (0x02018CA0, uwate), (0x02018CD4, shitate),
                    (0x02018D84, gote), (0x02018DB8, sente), (0x02018DF0, shitate), (0x02018E24, uwate)):
        labels.append((at, ((0x18, 0) if was in (sente, shitate) else (0x18, 2)) + (4,), was + (2,)))  # Black, White
    for at in (0x02024028, 0x02024368):  # how the game ended: Resign and Repetition are wider than the Japanese
        labels.append((at, (0, 6, 5), (4, 8, 4)))
    for at in (0x02024088, 0x020243D0):
        labels.append((at, (5, 6, 8), (8, 8, 6)))
    for at, now, was in labels:  # mov r1, column; mov r2, row; mov r3, width
        for n, (new, old) in enumerate(zip(now, was)):
            out.append((at + 4 * n, 0xE3A00000 | (n + 1) << 12 | new, 0xE3A00000 | (n + 1) << 12 | old))
    return out


def calls(start, code):
    """Addresses a block calls, read back from the assembled bytes (tests check them)."""
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    md.skipdata = True
    return {int(i.op_str.lstrip("#"), 16) for i in md.disasm(code, start) if i.mnemonic == "bl"}


def load():
    """[(file stem, entry)] of the strings that get inserted."""
    return [(p.stem, e) for p in sorted(SCRIPT.glob("*.json"))
            for e in json.loads(p.read_text(encoding="utf-8"))["entries"] if e["status"] != "data"]


def short_id(e):
    return re.sub(r"_[0-9a-f]{6}$", "", e["id"]) if not e["id"].startswith("ui_") else e["id"]


def wrap_jp(text, limit):
    """Japanese has no spaces to wrap at: break before the character that doesn't fit."""
    out = []
    for para in text.split(vwf.NL):
        line = ""
        for char in para:
            if vwf.width(line + char) > limit:
                out.append(line)
                line = ""
            line += char
        out.append(line)
    return vwf.NL.join(out)


def marker(e):
    """[id] and pangram: full lines, at least one, up to the Japanese's row count; in the story also up to its byte
    count, because every row full would be 390 KB, more than the bank."""
    if e["id"] in FORMATS:
        return "SideName{nl}%s"
    if e["id"] in FURIGOMA:
        return "Pawns:\uFF10" + vwf.NL + "[" + e["id"] + "]" + vwf.NL + "MWMWMW"
    tag = re.match(r"(【[^】]*】)\{nl\}", e["jp"])
    head = "【Shinji Yasuoka】" + vwf.NL if tag else ""
    px, most = vwf.BOXES[e["box"]]
    text = vwf.wrap(f"[{short_id(e)}] " + MARKER * (1 + e["rows"] * px // 400), min(vwf.ROW_LIMITS.get(e["box"], [px])))
    lines = text.split(vwf.NL)[:max(1, min(e["rows"], most) - bool(tag))]
    if e["box"] == "story":
        while len(lines) > 1 and len(head + "".join(lines)) > 2 * len(vwf.TOKEN.sub("", e["jp"])):
            lines.pop()
    return head + vwf.NL.join(lines)


@functools.cache
def ruler(box):
    """Every row of the box, each filled to its last allowed pixel, ending in a bar: measures the box on a shot."""
    px, most = vwf.BOXES[box]
    lines = []
    for row, limit in enumerate(vwf.ROW_LIMITS.get(box, [px] * most)):
        line = f"{row:X}|"
        left = limit - vwf.width(line + "|")
        m, dash, dot = vwf.width("M"), vwf.width("-"), vwf.width(".")
        fill = next((n, d, p) for n in range(left // m, -1, -1) for d in range(4) for p in range(4)
                    if n * m + d * dash + p * dot == left)
        lines.append(line + "M" * fill[0] + "-" * fill[1] + "." * fill[2] + "|")
        assert vwf.width(lines[-1]) == limit
    return vwf.NL.join(lines)


def insert(rom, mode="en", override=None):
    """mode: en (English where there is some, else Japanese), marker, ruler. override: {id: text}, drawn as given (wrapped).
    Returns {"writes": log lines, "bank": used bytes, "text": {id: (box, wrapped text)}, "errors": [...]}."""
    override = override or {}
    header = struct.unpack_from("<I", bytes(rom.save()), 0x20)[0]  # arm9's place in the image, for the write log
    patch = Patch(rom.arm9, header)
    font_id = rom.filenames.idOf("data/FONT.DAT")
    sjis = vwf.Sjis(rom.files[font_id])
    size = len(rom.files[font_id])

    drawn, errors, used_rows = {}, [], {}
    for stem, e in load():
        box, page = e["box"], e["page"]
        if mode != "en" and e["id"] not in override:
            text = marker(e)
        else:
            text = override.get(e["id"]) or e["en"] or wrap_jp(e["jp"], vwf.BOXES[box][0])
        if mode == "ruler" and e["id"] not in ARM9_TEXT and e["id"] not in override:
            text, problems = ruler(box), []
        else:
            sketch = vwf.BOXES[box][1] == 5 and e["en"] and mode == "en" and e["id"] not in ARM9_TEXT
            if sketch:  # the script's own blank rows placed the vertical Japanese
                text = re.sub(r"^(?:\s*\{nl\})+", "", text).lstrip()
            text, used_rows[page], problems = vwf.fit(box, text, used_rows.get(page, 0))
            if sketch:  # centred on the page; the renderer skips an empty line, not one with a space
                text = f" {vwf.NL}" * ((5 - vwf.rows(text)) // 2) + text
        if e["en"] or e["id"] in override:  # the Japanese was never written for the English lines
            errors += [f"{e['id']}: {p}" for p in problems]
        if e["id"] in FURIGOMA and mode == "en" and not (e["en"] or e["id"] in override):  # the game's own bytes
            for char in e["jp"].replace(vwf.NL, ""):
                sjis.take(char.encode("cp932"))
            raw = e["jp"].replace(vwf.NL, "*").encode("cp932") + b"\0"
        elif e["id"] in FURIGOMA:  # the count stays a two-byte digit: the game writes its second byte
            raw = b"\x82\x4F".join(vwf.encode(part, sjis)[:-1] for part in text.split("\uFF10")) + b"\0"
        else:
            raw = vwf.encode(text, sjis)
        drawn[e["id"]] = (box, text, raw)
    entries = {e["id"]: (stem, e) for stem, e in load()}

    # The problems' slots can only name a bank offset, so they come first; what the bank can't hold goes to the ARM9.
    order = sorted((i for i in drawn if i not in ARM9_TEXT), key=lambda i: entries[i][0] != "problems")
    data, where, used = vwf.bank(sjis, [drawn[i][2] for i in order], size)
    rom.files[font_id] = data

    for name, (start, code, room) in assemble().items():
        patch.put(start - BASE, code.ljust(room, b"\0"), f"text.s:{name}")
    subs = assemble()["subs"][0]
    old = struct.unpack_from("<I", patch.orig, HINT_CALL - BASE)[0]
    assert pages.bl_target(old, HINT_CALL) == 0x0201B244
    patch.put(HINT_CALL - BASE, struct.pack("<I", 0xEB000000 | (subs + 12 - HINT_CALL - 8) // 4 & 0xFFFFFF), "hint call")

    for at, new, old in move_words():
        assert struct.unpack_from("<I", patch.orig, at - BASE)[0] == old, f"{at:#x}: not the instruction expected"
        patch.put(at - BASE, struct.pack("<I", new), "move list")

    room, there = bytearray(), {}
    for i in ARM9_TEXT:
        raw = drawn[i][2]
        most = FORMAT_MAX if i in FORMATS else FURIGOMA_MAX
        if len(raw) - 1 > most:
            errors.append(f"{i}: {len(raw) - 1} bytes, the game's buffer takes {most}")
        if i in FURIGOMA and raw[6:8] != b"\x82\x4F":
            errors.append(f"{i}: the game writes the count into bytes 6-7: the text needs 6 characters, then \uFF10")
        if raw not in there:
            there[raw] = BASE + ROOM[0] + len(room)
            room += raw
    for i in order:
        raw = drawn[i][2]
        if raw not in where and raw not in there:
            assert entries[i][0] != "problems", "the shogi problems alone overfill the bank"
            there[raw] = BASE + ROOM[0] + len(room)
            room += raw
    if len(room) > ROOM[1] - ROOM[0]:
        raise ValueError(f"text {len(room) - (ROOM[1] - ROOM[0])} bytes over the bank and the ARM9's text area")
    patch.put(ROOM[0], room.ljust(ROOM[1] - ROOM[0], b"\0"), "arm9 text")
    # The rest of the old text goes too: nothing points at it, and what stays would look like missed Japanese.
    addrs = {}
    for i, (stem, e) in entries.items():
        off = int(e["addr"], 16)
        raw = drawn[i][2]
        if stem == "problems":
            patch.put(off, b"\x03" + where[raw].to_bytes(3, "little") + bytes(SLOT - 4), i)
            addrs[i] = BASE + off
            continue
        target = BANK + where[raw] if raw in where else there[raw]
        addrs[i] = target
        for slot in e["ptr"]:
            patch.slot(int(slot, 16), BASE + off, target, i)
        if not ROOM[0] <= off < ROOM[1]:
            patch.put(off, bytes(patch.orig.index(0, off) - off), i)
    rom.arm9 = bytes(patch.data)

    box_map = rom.getFileByName("data/errmes.NSCR")
    for name in ("shion35", "shion45", "shion55"):
        rom.setFileByName(f"data/{name}.NSCR", box_map)
    pictures, _, gfx_errors = gfx.build()
    errors += gfx_errors
    for name, data in pictures.items():
        rom.setFileByName(f"data/{name}", data)
    return {"writes": patch.log, "bank": used, "arm9": len(room), "errors": errors,
            "text": {i: d[:2] for i, d in drawn.items()}, "addrs": addrs}
