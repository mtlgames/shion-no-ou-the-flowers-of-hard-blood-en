"""build.py -> build/shion-no-ou_en.nds, from the dump listed in rom.sha1.

No edits are inserted yet, so the output equals the dump (the identity build, tests/test_identity.py)."""
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import ndsrom  # noqa: E402

ROM = ROOT / "rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds"
OUT = ROOT / "build/shion-no-ou_en.nds"


def build(orig):
    rom = ndspy.rom.NintendoDSRom(orig)
    return ndsrom.save(rom, orig)


if __name__ == "__main__":
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(build(ROM.read_bytes()))
    print(OUT.relative_to(ROOT).as_posix())
