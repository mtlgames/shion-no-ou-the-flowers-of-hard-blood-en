"""Phase 4 extraction tests: roundtrip byte-exactness, full region coverage, and pointer integrity."""
import json
import re
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import extract  # noqa: E402
from tbl import Table  # noqa: E402

ROM_PATH = ROOT / "rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds"
SCRIPT_DIR = ROOT / "script"
TBL_PATH = ROOT / "tbl/jp.tbl"
ARM9_BASE = 0x02000000

HEX_ESCAPE_RE = re.compile(r"\[[0-9A-Fa-f]{2}\]")
JP_KANA_RE = re.compile(r"[\u3040-\u30ff]{2,}")
JP_ANY_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")

# 38 dead AI debug tags in shogi C engine (verified r0 clobbered / unused in docs/re/text.md)
DEAD_AI_DEBUG_TAG_ADDRS = {
    0x161340, 0x161350, 0x161358, 0x161368, 0x161374,
    0x16150C, 0x161594, 0x1615AC, 0x1615C4, 0x1615D8,
    0x161DC8, 0x16212C, 0x162450, 0x162E88, 0x164558,
    0x164568, 0x167550, 0x167558, 0x169020, 0x16902C,
    0x169038, 0x1B3A70, 0x1B3DF4, 0x1B40E4, 0x1B40F8,
    0x1B4100, 0x1B4118, 0x1B41A4, 0x1B41B8, 0x1B41C4,
    0x1B41E0, 0x1B41F0, 0x1B449C, 0x1B4914, 0x1B4930,
    0x1B4BB0, 0x1B4BC0, 0x1B4F94,
}


@pytest.fixture(scope="module")
def rom_arm9():
    rom = ndspy.rom.NintendoDSRom(ROM_PATH.read_bytes())
    return bytes(rom.arm9)


@pytest.fixture(scope="module")
def jp_tbl():
    return Table.load(TBL_PATH)


@pytest.fixture(scope="module")
def all_docs():
    paths = sorted(SCRIPT_DIR.glob("*.json"))
    assert paths, "no script/*.json files found"
    return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in paths}


def _covered_spans_check(arm9: bytes, start: int, end: int, entries: list[dict], label: str):
    spans = []
    for e in entries:
        addr = int(e["addr"], 16)
        z = arm9.find(b"\x00", addr, end)
        assert z != -1, f"{label} {e['id']}: missing NUL in [{start:#x}, {end:#x})"
        assert start <= addr < end, f"{label} {e['id']}: addr {addr:#x} outside range"
        spans.append((addr, z + 1, e["id"]))
    spans.sort()
    prev = start
    for a, b, eid in spans:
        assert a >= prev, f"{label} overlap at {a:#x} ({eid})"
        gap = arm9[prev:a]
        assert all(byte == 0 for byte in gap), (
            f"{label} unexplained non-zero bytes in gap {prev:#x}..{a:#x}: {gap[:16].hex()}"
        )
        prev = b
    tail = arm9[prev:end]
    assert all(byte == 0 for byte in tail), (
        f"{label} unexplained non-zero bytes in tail {prev:#x}..{end:#x}: {tail[:16].hex()}"
    )


def test_unique_ids_and_counts(all_docs):
    seen = set()
    total = 0
    for name, doc in all_docs.items():
        for e in doc["entries"]:
            assert e["id"] not in seen, f"duplicate id {e['id']} in {name}"
            seen.add(e["id"])
            total += 1
    assert len(all_docs["tutorial.json"]["entries"]) == 436
    story_total = sum(
        len(doc["entries"]) for name, doc in all_docs.items() if name.startswith("story_")
    )
    assert story_total == 2648
    assert len(all_docs["problems.json"]["entries"]) == 172
    assert len(all_docs["ui.json"]["entries"]) == 34
    assert total == 3290


def test_roundtrip_all_entries(rom_arm9, jp_tbl, all_docs):
    checked = 0
    for name, doc in all_docs.items():
        for e in doc["entries"]:
            addr = int(e["addr"], 16)
            z = rom_arm9.find(b"\x00", addr)
            assert z != -1, f"{name}:{e['id']} missing NUL"
            raw = rom_arm9[addr:z]
            decoded, used = jp_tbl.decode(rom_arm9, addr, length=len(raw))
            assert used == len(raw)
            assert decoded == e["jp"], f"{name}:{e['id']} decoded mismatch"
            assert jp_tbl.encode(e["jp"]) == raw, f"{name}:{e['id']} roundtrip bytes mismatch"
            if e["status"] != "data":
                assert not HEX_ESCAPE_RE.search(e["jp"]), (
                    f"{name}:{e['id']} contains unmapped hex escape: {e['jp']!r}"
                )
            checked += 1
    assert checked == 3290


def test_tutorial_coverage_and_ptrs(rom_arm9, all_docs):
    entries = all_docs["tutorial.json"]["entries"]
    _covered_spans_check(rom_arm9, extract.R2_START, extract.R2_END, entries, "tutorial")
    for e in entries:
        addr = int(e["addr"], 16)
        assert e["ptr"], f"tutorial {e['id']} has no pointers"
        for p_hex in e["ptr"]:
            p = int(p_hex, 16)
            assert struct.unpack_from("<I", rom_arm9, p)[0] == ARM9_BASE + addr
    # Known non-text filenames/assertions must be marked data
    data_jps = {e["jp"] for e in entries if e["status"] == "data"}
    for non_text in ("kmenu", "koma", "kouza%d", "k%dtext", "kkachi", "kkachi2", "kouza.c"):
        assert non_text in data_jps, f"{non_text!r} not marked data in tutorial.json"


def test_story_coverage_and_ptrs(rom_arm9, all_docs):
    story_entries = [
        e for name, doc in sorted(all_docs.items()) if name.startswith("story_") for e in doc["entries"]
    ]
    _covered_spans_check(rom_arm9, extract.R3_START, extract.R3_END, story_entries, "story")
    for e in story_entries:
        addr = int(e["addr"], 16)
        assert e["ptr"], f"story {e['id']} has no pointers"
        for p_hex in e["ptr"]:
            p = int(p_hex, 16)
            assert struct.unpack_from("<I", rom_arm9, p)[0] == ARM9_BASE + addr
    # Punctuation-only lines must remain translatable (not dropped/data)
    ellipses = [e for e in story_entries if e["jp"] == "……………………"]
    assert len(ellipses) == 45
    assert all(e["status"] == "todo" for e in ellipses)


def test_problems_layout_and_ptrs(rom_arm9, all_docs):
    entries = all_docs["problems.json"]["entries"]
    assert len(entries) == 86 * 2
    base_ptrs = {int(p, 16) for p in entries[0]["ptr"]}
    assert len(base_ptrs) == 6
    for p in base_ptrs:
        assert struct.unpack_from("<I", rom_arm9, p)[0] == ARM9_BASE + extract.R4_START
    for e in entries:
        addr = int(e["addr"], 16)
        raw = extract.read_cstr(rom_arm9, addr, addr + extract.R4_FIELD_LEN)
        assert len(raw) <= e["max"] == 0x13F
        # Everything after the NUL inside the 0x140 slot must be 0x00
        pad = rom_arm9[addr + len(raw) : addr + extract.R4_FIELD_LEN]
        assert all(b == 0 for b in pad), f"{e['id']} has non-zero trailing bytes after NUL"


def test_ui_ptrs_and_no_missed_arm9_jp(rom_arm9, all_docs):
    ui_addrs = set()
    for e in all_docs["ui.json"]["entries"]:
        addr = int(e["addr"], 16)
        ui_addrs.add(addr)
        assert e["ptr"], f"ui {e['id']} has no pointers"
        for p_hex in e["ptr"]:
            p = int(p_hex, 16)
            assert struct.unpack_from("<I", rom_arm9, p)[0] == ARM9_BASE + addr

    ptrs = extract.collect_ptrs(rom_arm9)
    missed = []
    for tgt in sorted(ptrs):
        if (
            extract.R2_START <= tgt < extract.R2_END
            or extract.R3_START <= tgt < extract.R3_END
            or extract.R4_START <= tgt < extract.R4_END
            or 0x150FC8 <= tgt < 0x151040  # kifu table (incl. +8 sub-pointer 0x150FD0)
            or extract.KINSOKU_RANGE[0] <= tgt <= extract.KINSOKU_RANGE[1]
            or extract.KIFU_STRCMP_TABLE[0] <= tgt < extract.KIFU_STRCMP_TABLE[1]
            or tgt in ui_addrs
            or tgt in DEAD_AI_DEBUG_TAG_ADDRS
        ):
            continue
        z = rom_arm9.find(b"\x00", tgt, min(len(rom_arm9), tgt + 400))
        if z == -1 or z == tgt:
            continue
        raw = rom_arm9[tgt:z]
        if not any(b >= 0x80 for b in raw):
            continue
        try:
            s = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        if any(ord(c) < 0x20 and c not in "\t\n\r" for c in s):
            continue
        if any(0x7F <= ord(c) <= 0x9F or 0xE000 <= ord(c) <= 0xF8FF for c in s):
            continue
        if tgt < 0x150000 and not JP_KANA_RE.search(s):
            continue
        if JP_ANY_RE.search(s) or (tgt >= 0x158A00 and extract.HAS_JP_RE.search(s)):
            if len(s) == 1 and 0xFF61 <= ord(s) <= 0xFF9F:
                continue
            missed.append((hex(tgt), s))
    assert not missed, f"unextracted pointer-targeted JP strings in arm9: {missed[:20]}"


def test_no_unreferenced_jp_in_data_section(rom_arm9):
    ptrs = extract.collect_ptrs(rom_arm9)
    pos = 0x158000
    hits = []
    while pos < extract.R3_START:
        if extract.R2_START <= pos < extract.R2_END:
            pos = extract.R2_END
            continue
        if rom_arm9[pos] == 0:
            pos += 1
            continue
        z = rom_arm9.find(b"\x00", pos, extract.R3_START)
        if z == -1:
            break
        raw = rom_arm9[pos:z]
        if pos not in ptrs and any(b >= 0x80 for b in raw):
            try:
                s = raw.decode("cp932")
            except UnicodeDecodeError:
                pos = z + 1
                continue
            if (
                (JP_KANA_RE.search(s) or (JP_ANY_RE.search(s) and len(s) >= 2))
                and all(ord(c) >= 0x20 or c == "\t" for c in s)
                and not any(0xE000 <= ord(c) <= 0xF8FF for c in s)
            ):
                hits.append((hex(pos), s))
        pos = z + 1
    assert not hits, f"unreferenced JP strings in 0x158000..0x1BBF1C: {hits[:20]}"
