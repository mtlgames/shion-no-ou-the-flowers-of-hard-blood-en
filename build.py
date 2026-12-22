"""build.py -> build/shion-no-ou_en.nds, from the dump listed in rom.sha1.

    python -X utf8 build.py                      English where script/ has it, the original text elsewhere
    python -X utf8 build.py --marker             build/marker.nds: every string is "[id] The quick brown fox..."
    python -X utf8 build.py --ruler              build/ruler.nds: every string fills its box to the measured limit
    python -X utf8 build.py --qa ID=TEXT ...    build/qa.nds: the normal build with these strings replaced ({nl} breaks)
    python -X utf8 build.py --qa-file FILE       the same from a file, one ID<TAB>TEXT per line
Text that doesn't fit its box fails the build (--marker and --qa only report it)."""
import argparse
import struct
import sys
from pathlib import Path

import ndspy.rom
from ndspy import _common

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import insert  # noqa: E402
import ndsrom  # noqa: E402

ROM = ROOT / "rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds"
OUT = ROOT / "build/shion-no-ou_en.nds"


TITLE = "Shion no Ou\nThe Flowers of Hard Blood\nMainichi Communications"  # in the DS menu


def set_banner(rom, orig):
    """The title the DS menu shows, once per console language (all six were Japanese). Returns the write log lines."""
    banner = bytearray(rom.iconBanner)
    assert struct.unpack_from("<H", banner)[0] == 1  # version 1: six titles of 128 UTF-16 characters, one CRC
    banner[0x240:0x840] = TITLE.encode("utf-16le").ljust(0x100, b"\0") * 6
    struct.pack_into("<H", banner, 2, _common.crc16(banner[0x20:0x840]))
    rom.iconBanner = bytes(banner)
    at = struct.unpack_from("<I", orig, 0x68)[0]
    return [f"{at + lo:X} {orig[at + lo:at + hi].hex()} {banner[lo:hi].hex()} banner {name}"
            for lo, hi, name in ((2, 4, "CRC"), (0x240, 0x840, "titles"))]


def build(orig, mode="en", override=None):
    """(image, insert()'s report). mode "none" rebuilds the dump unchanged (the identity test)."""
    rom = ndspy.rom.NintendoDSRom(orig)
    report = None
    if mode != "none":
        report = insert.insert(rom, mode, override)
        report["writes"] += set_banner(rom, orig)
    return ndsrom.save(rom, orig), report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--ruler", action="store_true")
    ap.add_argument("--qa", nargs="+", default=[], metavar="ID=TEXT")
    ap.add_argument("--qa-file")
    a = ap.parse_args()
    override = dict(q.split("=", 1) for q in a.qa)
    if a.qa_file:
        rows = Path(a.qa_file).read_text(encoding="utf-8").splitlines()
        override.update(r.split("\t", 1) for r in rows if r)
    check_rom.check()
    mode = "marker" if a.marker else "ruler" if a.ruler else "en"
    image, report = build(ROM.read_bytes(), mode, override)
    unknown = set(override) - set(report["text"])
    if unknown:
        sys.exit(f"no such id: {sorted(unknown)}")
    for error in report["errors"][:40]:
        print(error)
    print(f"{len(report['errors'])} text errors, text: {report['bank']} bytes in the bank, {report['arm9']} in the ARM9")
    if report["errors"] and mode == "en" and not override:
        sys.exit(1)
    out = OUT.with_name(f"{mode}.nds") if mode != "en" else OUT.with_name("qa.nds") if override else OUT
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(image)
    out.with_suffix(".writes.txt").write_text("\n".join(report["writes"]) + "\n", encoding="utf-8")
    if mode == "en" and not override:
        (out.parent / "strings.tsv").write_text(
            "# id\taddr\n" + "".join(f"{i}\t{a:08X}\n" for i, a in report["addrs"].items()), encoding="utf-8")
        esc = lambda s: s.replace("\t", " ").replace("\n", "\\n")  # noqa: E731
        (out.parent / "text.tsv").write_text(
            "id\tgroup\tjp\ten\n" + "".join(
                f"{e['id']}\t{e['box']}\t{esc(e['jp'])}\t{esc(report['text'][e['id']][1])}\n"
                for _, e in insert.load()), encoding="utf-8")
    print(out.relative_to(ROOT).as_posix())
