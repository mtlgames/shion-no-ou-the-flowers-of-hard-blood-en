"""Which box each string is drawn in, and which page it shares: a linear scan of the ARM9's text calls.

Story and tutorial scenes are straight-line code: load a string, call the box's draw routine, wait for a tap. Each draw
starts on the row the last one ended on, until something sets that row counter back to 0 (a new picture, a sketchbook
line, the end of a page). So the calls in address order, cut at each reset, are the pages the player sees.

    python -X utf8 tools/pages.py            counts per box, pages the Japanese itself overfills
    python -X utf8 tools/pages.py story_ch01 one file's pages
    python -X utf8 tools/pages.py --write    store box, page and rows in script/ (run it after tools/extract.py --force)
"""
import json
import struct
import sys
from collections import Counter
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds"
BASE = 0x02000000
CODE = (0x02015000, 0x0214C000)
ROW_VARS = {0x022C894C, 0x022C9D80}  # next row: tutorial, story
TEXT_DRAW = 0x02017E88
DRAWS = {  # routine -> box; the string is r0
    0x0213D420: "story",
    0x0213D4A8: "sketch_story",
    0x0201959C: "sketch_match",
    0x02017E40: "sketch_menu",  # or sketch_hint, by caller
    0x02135C48: "tutorial",
    0x02135CB4: "tutorial_wide",
}
HINT = (0x020249B0, 0x02024BB8)  # the hint screen's code
DIRECT = {(8, 0): "save", (8, 1): "tutorial"}  # TextDraw called directly: (cells, hanging) -> box; the string is r1


def bl_target(word, addr):
    if word & 0xFF000000 != 0xEB000000:
        return None
    d = word & 0xFFFFFF
    return addr + 8 + 4 * (d - (1 << 24) if d >> 23 else d)


def walk(arm9, start, end):
    """Yield (addr, 'call', target, regs) and (addr, 'zero', var, regs) with regs = known constants in r0-r3."""
    regs, jumps = {}, {}
    for addr in range(start, end, 4):
        w = struct.unpack_from("<I", arm9, addr - BASE)[0]
        if addr in jumps:  # a branch over a literal pool: the pool's words are not code
            regs = jumps.pop(addr)
        if w & 0xFF800000 == 0xEA000000:
            jumps[addr + 8 + 4 * (w & 0x7FFFFF)] = dict(regs)
        rd = w >> 12 & 15
        if w & 0xFF7F0000 == 0xE51F0000:  # ldr rd, [pc, #+-imm]
            lit = addr + 8 + (w & 0xFFF if w & 0x00800000 else -(w & 0xFFF)) - BASE
            if 0 <= lit <= len(arm9) - 4:
                regs[rd] = struct.unpack_from("<I", arm9, lit)[0]
        elif w & 0xFFFF0F00 == 0xE3A00000:  # mov rd, #imm8
            regs[rd] = w & 0xFF
        elif w & 0xFFF00FFF == 0xE5800000:  # str rd, [rn]
            if regs.get(w >> 16 & 15) in ROW_VARS and regs.get(rd) == 0:
                yield addr, "zero", regs[w >> 16 & 15], regs
        elif (t := bl_target(w, addr)) is not None:
            yield addr, "call", t, regs
            regs = {r: v for r, v in regs.items() if r > 3}
        elif w & 0x0C000000 == 0 or w & 0x0C100000 == 0x04100000:  # data processing / load into rd
            regs.pop(rd, None)


def function_starts(arm9):
    """Entry points: every BL target."""
    out = set()
    for addr in range(BASE + 0x800, CODE[1], 4):
        t = bl_target(struct.unpack_from("<I", arm9, addr - BASE)[0], addr)
        if t and BASE <= t < CODE[1]:
            out.add(t)
    return sorted(out)


def draws(arm9):
    """[(call address, string address, box, page number)] in code order."""
    starts = function_starts(arm9)
    owner = {}  # function -> it resets the row itself
    events = list(walk(arm9, *CODE))
    import bisect
    for addr, kind, _, _ in events:
        if kind == "zero":
            owner[starts[bisect.bisect_right(starts, addr) - 1]] = True
    out, page, last = [], 0, None
    events = walk(arm9, *CODE)
    for addr, kind, val, regs in events:
        func = starts[bisect.bisect_right(starts, addr) - 1]
        if func != last:
            page, last = page + 1, func
        if kind == "zero":
            page += 1
            continue
        box, text = DRAWS.get(val), regs.get(0)
        if val == TEXT_DRAW:
            box, text = DIRECT.get((regs.get(2), regs.get(3))), regs.get(1)
        if box and text and BASE < text < BASE + len(arm9):
            if box == "sketch_menu" and HINT[0] <= addr < HINT[1]:
                box = "sketch_hint"
            if box.startswith("sketch") or box == "save":
                page += 1
            out.append((addr, text, box, page))
        if val in owner:
            page += 1
    return out


def layout(arm9=None):
    """{string address: (box, page)}. Shared strings keep their first use."""
    arm9 = arm9 or bytes(ndspy.rom.NintendoDSRom(ROM.read_bytes()).arm9)
    out = {}
    for _, text, box, page in draws(arm9):
        out.setdefault(text, (box, page))
    return out


def jp_rows(jp, cells, hang):
    """Rows the game's own renderer uses for a Japanese string."""
    row = col = 0
    for part in jp.replace("{nl}", "*"):
        if part == "*":
            row, col = row + (col > 0), 0
        elif hang and col == cells:
            row += 1
            col = 0 if part in "、。？）」" else 1
        else:
            col += 1
            if not hang and col == cells:
                row, col = row + 1, 0
    return row + (col > 0)


CELLS = {"story": (15, 1), "tutorial": (8, 1), "tutorial_wide": (15, 1), "save": (8, 0),
         "problem_desc": (15, 1), "problem_sol": (15, 1),
         **{f"sketch_{s}": (5, 0) for s in ("story", "match", "menu", "hint")}}
# The game copies or formats these before it draws them, so the scan can't follow the pointer.
COPIED = {"ui_1595b0": "sketch_match", "ui_1595d8": "sketch_match", "ui_159600": "sketch_match",
          "ui_159628": "sketch_match", "ui_15b6d0": "sketch_hint", "ui_15b6d8": "sketch_hint",
          "ui_15b6e0": "sketch_hint", "ui_15b6e8": "sketch_hint"}


def place(entry, lay):
    """(box, page, rows of the Japanese) for a script entry. page: entries with the same one share a screen, in id
    order; a string alone in its box has its own id."""
    if "field" in entry:  # shogi problems: s1 before the puzzle, s2 its solution
        box, page = {"s1": "problem_desc", "s2": "problem_sol"}[entry["field"]], entry["id"]
    elif entry["id"] in COPIED:
        box, page = COPIED[entry["id"]], entry["id"]
    else:
        box, page = lay[BASE + int(entry["addr"], 16)]
    return box, page, jp_rows(entry["jp"], *CELLS[box])


if __name__ == "__main__":
    lay = layout()
    args = sys.argv[1:]
    boxes, page_rows = Counter(), Counter()
    for path in sorted((ROOT / "script").glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for e in doc["entries"]:
            if e["status"] == "data":
                continue
            e["box"], e["page"], e["rows"] = box, page, n = place(e, lay)
            boxes[box] += 1
            if path.stem in args:
                print(f"p{page} row {page_rows[page]}+{n} {box:14s} {e['id']} {e['jp']}")
            page_rows[page] += n + (box == "story")  # the story leaves a blank row after each message
        if "--write" in args:
            path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(dict(boxes))
    print("rows per page:", sorted(Counter(page_rows.values()).items()))
