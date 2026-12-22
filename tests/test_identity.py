"""Unpack and repack with no edits gives back the dump byte for byte."""
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import ndsrom  # noqa: E402

ROM = ROOT / "rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds"


@pytest.mark.skipif(not ROM.is_file(), reason="needs the dump in rom/")
def test_rom_rebuild_is_identical():
    orig = ROM.read_bytes()
    # not assert ==: pytest would diff 32 MB on a failure
    assert (ndsrom.save(ndspy.rom.NintendoDSRom(orig), orig) == orig) is True
