"""build.py -> build/shion-no-ou_en.nds, from the dump listed in rom.sha1.

    python -X utf8 build.py                      English where script/ has it, the original text elsewhere
    python -X utf8 build.py --marker             build/marker.nds: every string is "[id] The quick brown fox..."
    python -X utf8 build.py --ruler              build/ruler.nds: every string fills its box to the measured limit
    python -X utf8 build.py --qa ID=TEXT ...    build/qa.nds: the normal build with these strings replaced ({nl} breaks)
    python -X utf8 build.py --qa-file FILE       the same from a file, one ID<TAB>TEXT per line
Text that doesn't fit its box fails the build (--marker and --qa only report it)."""
import argparse
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import insert  # noqa: E402
import ndsrom  # noqa: E402

ROM = ROOT / "rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds"
OUT = ROOT / "build/shion-no-ou_en.nds"


def build(orig, mode="en", override=None):
    """(image, insert()'s report). mode "none" rebuilds the dump unchanged (the identity test)."""
    rom = ndspy.rom.NintendoDSRom(orig)
    report = insert.insert(rom, mode, override) if mode != "none" else None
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
    print(out.relative_to(ROOT).as_posix())
