"""Extract all text regions from Shion no Ou (NDS) arm9.bin into script/*.json.

Regions:
  1. UI / System / Save / Result strings (0x158B8C..0x15BCC7, excluding kinsoku constants)
     + kifu notation tables recorded as status="data" (0x150FC8..0x15103F, 0x1593A8..0x15948B)
  2. Tutorial script (0x1B50A0..0x1BA07C): 436 chunks (386 JP + 50 data filenames/assertions)
  3. Story dialogue (0x1BBF1C..0x1D8A0C): 2,648 chunks across 11 literal-pool clusters (ch01..ch10 + finale)
  4. Shogi problem table (0x1D8A0C..0x1E9014): 86 records x 0x30C bytes, fixed 0x140-byte s1 & s2 fields

Never clobbers existing script/*.json files unless --force is given.
"""
import argparse
import json
import re
import struct
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
from tbl import Table  # noqa: E402

ROM_PATH = ROOT / "rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds"
TBL_PATH = ROOT / "tbl/jp.tbl"
SCRIPT_DIR = ROOT / "script"

ARM9_BASE = 0x02000000

# Verified ARM9 region bounds
R2_START, R2_END = 0x1B50A0, 0x1BA07C  # Tutorial (436 chunks)
R3_START, R3_END = 0x1BBF1C, 0x1D8A0C  # Story (2,648 chunks)
R4_START, R4_STRIDE, R4_COUNT, R4_FIELD_LEN = 0x1D8A0C, 0x30C, 86, 0x140
R4_END = R4_START + R4_COUNT * R4_STRIDE  # 0x1E9014

# Known live UI strings in Region 1: (addr, box, notes)
UI_SPECS = [
    (0x158B8C, "ui_prompt", "Course selection prompt"),
    (0x158D84, "ui_save", "Save read error (leading fullwidth space)"),
    (0x158DD0, "ui_save", "Save write error (leading fullwidth space)"),
    (0x158E1C, "ui_save", "Corrupted save deleted message"),
    (0x1590A4, "ui_save", "Delete save confirmation 1"),
    (0x1590D4, "ui_save", "Delete save confirmation 2"),
    (0x1590F8, "ui_save", "Delete save complete"),
    (0x1595B0, "ui_turn", "Furigoma result: 0 pawns, player first (check digit slot ０)"),
    (0x1595D8, "ui_turn", "Furigoma result: 0 tokin, opponent first (check digit slot ０)"),
    (0x159600, "ui_turn", "Furigoma result: 0 pawns, opponent first (check digit slot ０)"),
    (0x159628, "ui_turn", "Furigoma result: 0 tokin, player first (check digit slot ０)"),
    (0x159664, "ui_prompt", "Set shogi strength prompt (copy 1)"),
    (0x159684, "ui_result", "Checkmate"),
    (0x1596A0, "ui_result", "Resignation"),
    (0x159B24, "ui_result", "Illegal pawn-drop mate (uchifuzume)"),
    (0x159B40, "ui_result", "Repetition draw (sennichite)"),
    (0x15AEA0, "ui_result", "Thank you for the game"),
    (0x15AEB8, "ui_result", "You win"),
    (0x15AECC, "ui_result", "I lost / opponent resigns"),
    (0x15AEDC, "ui_result", "You lose"),
    (0x15AEF0, "ui_result", "Draw"),
    (0x15B6A8, "ui_result", "King will be captured"),
    (0x15B6C0, "ui_result", "None / not available"),
    (0x15B6D0, "ui_turn", "Sente player format (%s)"),
    (0x15B6D8, "ui_turn", "Gote player format (%s)"),
    (0x15B6E0, "ui_turn", "Shitate (handicap lower) format (%s)"),
    (0x15B6E8, "ui_turn", "Uwate (handicap upper) format (%s)"),
    (0x15BC98, "ui_prompt", "Resign confirmation"),
    (0x15BCA8, "ui_prompt", "Set shogi strength prompt (copy 2)"),
]

# Kifu / lookup data inside Region 1 (status="data"; do NOT translate)
UI_DATA_SPECS = [
    (0x150FC8, "kifu_table", "Kifu promotion/direction lookup string (code indexes +0/+8)"),
    (0x150FDC, "kifu_table", "Kifu fullwidth file digits 1-9 (indexed by code)"),
    (0x150FF0, "kifu_table", "Kifu kanji rank digits 1-9 (indexed by code)"),
    (0x151004, "kifu_table", "Kifu piece names table (stride 4, indexed by piece id)"),
    (0x1596AC, "kifu_table", "Kifu 'same square' (同) token"),
]

# Kinsoku table (0x158D48..0x158D72) - documented in docs/re/text.md, NOT extracted as text
KINSOKU_RANGE = (0x158D48, 0x158D72)
# 4-byte-stride kifu comparison table (0x1593A8..0x15948C) - used in strcmp at 0x02023F14
KIFU_STRCMP_TABLE = (0x1593A8, 0x15948C)

SPEAKER_RE = re.compile(r"^【([^】]+)】")
HAS_JP_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]")


def collect_ptrs(arm9: bytes) -> dict[int, list[int]]:
    """Map ARM9 target offset -> sorted list of 4-aligned literal-pool offsets pointing to it."""
    ptrs: dict[int, list[int]] = {}
    end = len(arm9)
    for off in range(0, end - 3, 4):
        val = struct.unpack_from("<I", arm9, off)[0]
        if ARM9_BASE <= val < ARM9_BASE + end:
            ptrs.setdefault(val - ARM9_BASE, []).append(off)
    return ptrs


def read_cstr(arm9: bytes, start: int, limit_end: int | None = None) -> bytes:
    stop = len(arm9) if limit_end is None else limit_end
    z = arm9.find(b"\x00", start, stop)
    if z == -1:
        raise ValueError(f"no NUL terminator from {start:#x} within {stop:#x}")
    return arm9[start:z]


def dump_linear_chunks(arm9: bytes, start: int, end: int) -> list[tuple[int, bytes]]:
    """Walk all non-zero NUL-terminated chunks strictly covering [start, end)."""
    chunks = []
    pos = start
    while pos < end:
        if arm9[pos] == 0:
            pos += 1
            continue
        raw = read_cstr(arm9, pos, end)
        chunks.append((pos, raw))
        pos += len(raw) + 1
    return chunks


def speaker_of(text: str) -> str:
    m = SPEAKER_RE.match(text)
    return m.group(1) if m else ""


def write_json(path: Path, obj: dict, force: bool) -> None:
    if path.exists() and not force:
        print(f"skip existing {path.relative_to(ROOT).as_posix()} (pass --force to overwrite)")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {path.relative_to(ROOT).as_posix()} ({len(obj['entries'])} entries)")


def extract_ui(arm9: bytes, tbl: Table, ptrs: dict[int, list[int]]) -> dict:
    entries = []
    for addr, box, notes in UI_SPECS:
        raw = read_cstr(arm9, addr)
        jp, _ = tbl.decode(raw, length=len(raw))
        entries.append({
            "id": f"ui_{addr:06x}",
            "addr": f"0x{addr:06x}",
            "ptr": [f"0x{p:06x}" for p in ptrs.get(addr, [])],
            "box": box,
            "speaker": speaker_of(jp),
            "max": 0,
            "jp": jp,
            "en": "",
            "status": "todo",
            "notes": notes,
        })
    for addr, box, notes in UI_DATA_SPECS:
        raw = read_cstr(arm9, addr)
        jp, _ = tbl.decode(raw, length=len(raw))
        entries.append({
            "id": f"ui_data_{addr:06x}",
            "addr": f"0x{addr:06x}",
            "ptr": [f"0x{p:06x}" for p in ptrs.get(addr, [])],
            "box": box,
            "speaker": "",
            "max": 0,
            "jp": jp,
            "en": "",
            "status": "data",
            "notes": notes,
        })
    return {
        "region": "ui",
        "range": "0x158b8c..0x15bcc7",
        "entries": entries,
    }


def extract_tutorial(arm9: bytes, tbl: Table, ptrs: dict[int, list[int]]) -> dict:
    chunks = dump_linear_chunks(arm9, R2_START, R2_END)
    entries = []
    for idx, (addr, raw) in enumerate(chunks):
        jp, _ = tbl.decode(raw, length=len(raw))
        is_text = bool(HAS_JP_RE.search(jp))
        entries.append({
            "id": f"tut_{idx:03d}_{addr:06x}",
            "addr": f"0x{addr:06x}",
            "ptr": [f"0x{p:06x}" for p in ptrs.get(addr, [])],
            "box": "tutorial" if is_text else "data",
            "speaker": speaker_of(jp) if is_text else "",
            "max": 0,
            "jp": jp,
            "en": "",
            "status": "todo" if is_text else "data",
            "notes": "" if is_text else "Non-text filename or C assertion inside tutorial pool",
        })
    return {
        "region": "tutorial",
        "range": f"0x{R2_START:06x}..0x{R2_END:06x}",
        "entries": entries,
    }


def story_clusters(ptrs: dict[int, list[int]]) -> list[list[int]]:
    """Group all R3 literal-pool pointers into chapter clusters (pool gap > 0x100)."""
    pairs = []
    for tgt, ps in ptrs.items():
        if R3_START <= tgt < R3_END:
            for p in ps:
                pairs.append((p, tgt))
    pairs.sort()
    clusters: list[list[int]] = []
    cur: list[int] = []
    prev_p = None
    for p, tgt in pairs:
        if prev_p is not None and p - prev_p > 0x100:
            clusters.append(cur)
            cur = []
        cur.append(tgt)
        prev_p = p
    if cur:
        clusters.append(cur)
    return clusters


def extract_story(arm9: bytes, tbl: Table, ptrs: dict[int, list[int]]) -> list[tuple[str, dict]]:
    clusters = story_clusters(ptrs)
    assert len(clusters) == 11, f"expected 11 story clusters, got {len(clusters)}"
    # Verify clusters partition all R3 chunks in strictly ascending address order
    all_chunks = dump_linear_chunks(arm9, R3_START, R3_END)
    chunk_map = {addr: raw for addr, raw in all_chunks}
    seen_addrs = set()
    docs = []
    for ci, tgts in enumerate(clusters):
        name = f"story_ch{ci + 1:02d}" if ci < 10 else "story_finale"
        t_min, t_max = min(tgts), max(tgts)
        entries = []
        for idx, addr in enumerate(sorted(tgts)):
            assert addr in chunk_map, f"story ptr {addr:#x} not at chunk start"
            seen_addrs.add(addr)
            raw = chunk_map[addr]
            jp, _ = tbl.decode(raw, length=len(raw))
            entries.append({
                "id": f"{'ch' + f'{ci + 1:02d}' if ci < 10 else 'fin'}_{idx:03d}_{addr:06x}",
                "addr": f"0x{addr:06x}",
                "ptr": [f"0x{p:06x}" for p in ptrs.get(addr, [])],
                "box": "story",
                "speaker": speaker_of(jp),
                "max": 0,
                "jp": jp,
                "en": "",
                "status": "todo",
                "notes": "",
            })
        docs.append((
            f"{name}.json",
            {
                "region": name,
                "range": f"0x{t_min:06x}..0x{t_max + len(chunk_map[t_max]) + 1:06x}",
                "entries": entries,
            },
        ))
    assert seen_addrs == set(chunk_map), "story clusters do not cover every R3 chunk"
    return docs


def extract_problems(arm9: bytes, tbl: Table, ptrs: dict[int, list[int]]) -> dict:
    base_ptrs = [f"0x{p:06x}" for p in ptrs.get(R4_START, [])]
    entries = []
    for i in range(R4_COUNT):
        rec_off = R4_START + i * R4_STRIDE
        header = arm9[rec_off : rec_off + 4].hex()
        for field_name, field_off, box in (
            ("s1", 0x004, "problem_desc"),
            ("s2", 0x144, "problem_sol"),
        ):
            addr = rec_off + field_off
            raw = read_cstr(arm9, addr, addr + R4_FIELD_LEN)
            jp, _ = tbl.decode(raw, length=len(raw))
            entries.append({
                "id": f"prob_{i:02d}_{field_name}_{addr:06x}",
                "addr": f"0x{addr:06x}",
                "rec": i,
                "field": field_name,
                "header": header,
                "ptr": base_ptrs,
                "box": box,
                "speaker": "",
                "max": R4_FIELD_LEN - 1,  # 319 usable bytes + NUL inside fixed 0x140 slot
                "jp": jp,
                "en": "",
                "status": "todo",
                "notes": f"Fixed 0x140-byte field inside problem record {i} (stride 0x30C)",
            })
    return {
        "region": "problems",
        "range": f"0x{R4_START:06x}..0x{R4_END:06x}",
        "stride": f"0x{R4_STRIDE:03x}",
        "count": R4_COUNT,
        "entries": entries,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--force", action="store_true", help="Overwrite existing script/*.json files")
    args = ap.parse_args(argv)

    check_rom.check()
    rom = ndspy.rom.NintendoDSRom(ROM_PATH.read_bytes())
    arm9 = bytes(rom.arm9)
    tbl = Table.load(TBL_PATH)
    ptrs = collect_ptrs(arm9)

    write_json(SCRIPT_DIR / "ui.json", extract_ui(arm9, tbl, ptrs), args.force)
    write_json(SCRIPT_DIR / "tutorial.json", extract_tutorial(arm9, tbl, ptrs), args.force)
    for fname, doc in extract_story(arm9, tbl, ptrs):
        write_json(SCRIPT_DIR / fname, doc, args.force)
    write_json(SCRIPT_DIR / "problems.json", extract_problems(arm9, tbl, ptrs), args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
