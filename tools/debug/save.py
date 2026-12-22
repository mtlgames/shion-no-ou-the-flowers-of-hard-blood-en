"""Save editor for Shion no Ou (NDS) DeSmuME .dsv (or raw 512 B EEPROM .sav) files.

Layout (0x1F0 bytes inside 512-byte EEPROM, verified against game-written .dsv):
  +0x000..+0x027  10 x u32le  Options (initialized to 1 on new save; preserved on story reset)
  +0x028..+0x047   8 x u32le  VS wins per character
  +0x048..+0x067   8 x u32le  VS losses per character
  +0x068..+0x087   8 x u32le  VS select counts per character
  +0x088           u32le      Story clear count
  +0x08C           u32le      Story chapter/step index (0..40)
  +0x090           u32le      Story match/sub-state
  +0x094           u32le      Story sub-flag
  +0x098..+0x0C3  11 x u32le  Gallery CG unlock flags (bg30..bg40)
  +0x0C4..+0x1A3  2x7x4 u32le Problem completion flags (stride 0x70 diff, 0x10 group)
  +0x1A4..+0x1E7  17 x u32le  Tutorial lesson completion flags
  +0x1E8           u32le      Magic = 0x12345678
  +0x1EC           u32le      Checksum = sum(u32le[0x000..0x1EC]) & 0xFFFFFFFF

Usage:
  python -X utf8 tools/debug/save.py base.dsv out.dsv --story-case 14 --unlock-gallery --unlock-tutorials
  python -X utf8 tools/debug/save.py base.dsv --dump
"""
import argparse
import struct
from pathlib import Path

SAVE_SIZE = 0x1F0
EEPROM_SIZE = 0x200
MAGIC_OFF = 0x1E8
CKSUM_OFF = 0x1EC
MAGIC = 0x12345678
DSV_FOOTER_MARKER = b"|<--Snip above here"


def split_save(data: bytes) -> tuple[bytearray, bytes]:
    idx = data.find(DSV_FOOTER_MARKER)
    if idx != -1:
        raw, footer = data[:idx], data[idx:]
    else:
        raw, footer = data, b""
    if len(raw) < SAVE_SIZE:
        raise ValueError(f"Save payload too short: {len(raw)} bytes (need >= {SAVE_SIZE})")
    return bytearray(raw), footer


def calc_checksum(raw: bytes) -> int:
    return sum(struct.unpack_from("<123I", raw, 0)) & 0xFFFFFFFF


def fix_checksum(raw: bytearray) -> None:
    struct.pack_into("<I", raw, MAGIC_OFF, MAGIC)
    struct.pack_into("<I", raw, CKSUM_OFF, calc_checksum(raw))


def dump_save(raw: bytes) -> None:
    opts = struct.unpack_from("<10I", raw, 0x000)
    wins = struct.unpack_from("<8I", raw, 0x028)
    losses = struct.unpack_from("<8I", raw, 0x048)
    picks = struct.unpack_from("<8I", raw, 0x068)
    clears, case_id, sub90, sub94 = struct.unpack_from("<4I", raw, 0x088)
    gallery = struct.unpack_from("<11I", raw, 0x098)
    probs = struct.unpack_from("<56I", raw, 0x0C4)
    tuts = struct.unpack_from("<17I", raw, 0x1A4)
    magic, cksum = struct.unpack_from("<2I", raw, MAGIC_OFF)
    expected = calc_checksum(raw)
    print(f"magic={magic:#010x} cksum={cksum:#010x} expected={expected:#010x} valid={magic == MAGIC and cksum == expected}")
    print(f"options={list(opts)}")
    print(f"vs_wins={list(wins)} vs_losses={list(losses)} vs_picks={list(picks)}")
    print(f"clears={clears} story_case={case_id} sub90={sub90} sub94={sub94}")
    print(f"gallery_unlocked={sum(1 for x in gallery if x)}/11 {list(gallery)}")
    print(f"problems_cleared={sum(1 for x in probs if x)}/56")
    print(f"tutorials_cleared={sum(1 for x in tuts if x)}/17")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="game-written base .dsv or .sav")
    ap.add_argument("dst", nargs="?", help="output path (omit with --dump)")
    ap.add_argument("--dump", action="store_true")
    ap.add_argument("--story-case", type=int, help="set story case index (0..40)")
    ap.add_argument("--clear-count", type=int, help="set story clear count")
    ap.add_argument("--text-speed", type=int, choices=[0, 1, 2], help="set save+0x20 text display option")
    ap.add_argument("--unlock-gallery", action="store_true", help="set all 11 gallery CG flags to 1")
    ap.add_argument("--unlock-problems", action="store_true", help="set all 56 problem flags to 1")
    ap.add_argument("--unlock-tutorials", action="store_true", help="set all 17 tutorial flags to 1")
    ap.add_argument("--max-vs", action="store_true", help="set VS wins/losses/picks to 99/99/99 for stress testing")
    args = ap.parse_args()

    raw, footer = split_save(Path(args.src).read_bytes())
    if args.dump:
        dump_save(raw)
        return 0
    if not args.dst:
        ap.error("dst is required unless --dump is used")

    if args.story_case is not None:
        if not (0 <= args.story_case <= 40):
            ap.error("--story-case must be 0..40")
        struct.pack_into("<III", raw, 0x08C, args.story_case, 0, 0)
    if args.clear_count is not None:
        struct.pack_into("<I", raw, 0x088, args.clear_count)
    if args.text_speed is not None:
        struct.pack_into("<I", raw, 0x020, args.text_speed)
    if args.unlock_gallery:
        struct.pack_into("<11I", raw, 0x098, *([1] * 11))
    if args.unlock_problems:
        struct.pack_into("<56I", raw, 0x0C4, *([1] * 56))
    if args.unlock_tutorials:
        struct.pack_into("<17I", raw, 0x1A4, *([1] * 17))
    if args.max_vs:
        struct.pack_into("<8I", raw, 0x028, *([99] * 8))
        struct.pack_into("<8I", raw, 0x048, *([99] * 8))
        struct.pack_into("<8I", raw, 0x068, *([99] * 8))

    fix_checksum(raw)
    out = Path(args.dst)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(bytes(raw) + footer)
    print(f"wrote {out} ({len(raw) + len(footer)} B, cksum={calc_checksum(raw):#010x})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
