"""The build: the new renderer sits only where the old one was, every string is reachable through its own slots, and
nothing else in the ROM changes. How it looks is tools/box_gate.py's job."""
import json
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import insert  # noqa: E402
import pages  # noqa: E402
import vwf  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the dump in rom/")
CHANGED_FILES = {"data/FONT.DAT", "data/shion35.NSCR", "data/shion45.NSCR", "data/shion55.NSCR"}
TEXT_DRAW = 0x02017E88
GAME_ROUTINES = {0x020106FC, 0x0201079C, 0x0201220C, 0x0201824C, 0x0201B244}  # time, wait/tap, clear, refresh, move name


@pytest.fixture(scope="module")
def orig():
    return build.ROM.read_bytes()


@pytest.fixture(scope="module")
def old(orig):
    return ndspy.rom.NintendoDSRom(orig)


@pytest.fixture(scope="module", params=["en", "marker", "ruler"])
def built(request, orig):
    image, report = build.build(orig, request.param)
    return image, report, ndspy.rom.NintendoDSRom(image)


def test_everything_fits(built):
    assert built[1]["errors"] == []


def test_only_the_text_files_change(built, orig, old):
    image, _, new = built
    assert len(image) == len(orig)
    assert image[:0x15C] == orig[:0x15C]  # title, offsets and sizes in the header, logo
    changed = {old.filenames.filenameOf(n) for n, (a, b) in enumerate(zip(old.files, new.files)) if a != b}
    assert changed <= CHANGED_FILES
    assert [len(f) for f in new.files] == [len(f) for f in old.files]
    assert new.arm7 == old.arm7 and len(new.arm9) == len(old.arm9)


def test_the_write_log_explains_every_arm9_change(built, orig):
    image, report, new = built
    start = struct.unpack_from("<I", orig, 0x20)[0]
    replay = bytearray(orig[start:start + len(new.arm9)])
    for line in report["writes"]:
        off, _, data, _ = line.split(" ", 3)
        replay[int(off, 16) - start:int(off, 16) - start + len(data) // 2] = bytes.fromhex(data)
    assert (bytes(replay) == bytes(new.arm9)) is True


def test_every_string_is_reached_through_its_slots(built):
    _, report, new = built
    arm9, bank = bytes(new.arm9), new.files[new.filenames.idOf("data/FONT.DAT")]
    for stem, e in insert.load():
        if e["id"] in insert.FURIGOMA:  # its count is a full-width digit: test_furigoma_count
            continue
        want = vwf.encode(report["text"][e["id"]][1], AnyGlyph())
        off = int(e["addr"], 16)
        if stem == "problems":
            assert arm9[off] == 3
            slots = [insert.BANK + int.from_bytes(arm9[off + 1:off + 4], "little")]
        else:
            slots = [struct.unpack_from("<I", arm9, int(s, 16))[0] for s in e["ptr"]]
        for value in slots:
            data, at = (bank, value - insert.BANK) if value >= insert.BANK else (arm9, value - insert.BASE)
            assert data[at:at + len(want)] == want, e["id"]


class AnyGlyph:
    def take(self, code):
        pass


def test_furigoma_count(built):
    """The game copies the string and writes the digit's second byte at offset 7."""
    arm9 = bytes(built[2].arm9)
    for _, e in insert.load():
        if e["id"] in insert.FURIGOMA:
            at = struct.unpack_from("<I", arm9, int(e["ptr"][0], 16))[0] - insert.BASE
            assert arm9[at + 6:at + 8] == b"\x82\x4F" and arm9.index(0, at) - at <= insert.FURIGOMA_MAX


def test_the_renderer_only_replaces_the_old_one(old):
    arm9 = bytes(old.arm9)
    blocks = insert.assemble()
    spans = [(start, start + room) for start, _, room in blocks.values()]
    for name, (start, code, _) in blocks.items():
        outside = {t for t in insert.calls(start, code) if not any(lo <= t < hi for lo, hi in spans)}
        assert outside <= GAME_ROUTINES, name
    entries = set()
    for addr in range(insert.BASE + 0x800, pages.CODE[1], 4):  # b/bl of any condition into the replaced code
        word = struct.unpack_from("<I", arm9, addr - insert.BASE)[0]
        if word >> 28 == 15 or word >> 25 & 7 != 5 or any(lo <= addr < hi for lo, hi in spans):
            continue
        dest = pages.bl_target(0xEB000000 | word & 0xFFFFFF, addr)
        if any(lo <= dest < hi for lo, hi in spans):
            entries.add(dest)
    assert entries == {TEXT_DRAW}


def test_script_boxes_match_the_code(old):
    lay = pages.layout(bytes(old.arm9))
    for path in sorted((ROOT / "script").glob("*.json")):
        for e in json.loads(path.read_text(encoding="utf-8"))["entries"]:
            if e["status"] != "data":
                assert [e["box"], e["page"], e["rows"]] == list(pages.place(e, lay)), e["id"]


@pytest.mark.parametrize("jp, en", [
    ("７六歩", "P-7f"), ("同　銀", "Sx3c"), ("同銀成", "Sx3c+"), ("５五角打", "B*5e"), ("２二角成", "B-2b+"),
    ("３三桂不成", "N-3c="), ("４八金右", "G-4h{nl}right"), ("５八金左上", "G-5h{nl}left up"), ("９一龍", "+R-9a"),
    ("１九馬引", "+B-1i{nl}back"), ("８二と寄", "+P-8b{nl}side"), ("６七成銀直", "+S-6g{nl}straight"), ("５九玉", "K-5i")])
def test_hint_moves(jp, en, old):
    """The converter from patch/text.s, run on the names the game's own routine writes. The move before went to 3c."""
    uc = pytest.importorskip("unicorn")
    import keystone
    from unicorn import arm_const as reg
    cpu = uc.Uc(uc.UC_ARCH_ARM, uc.UC_MODE_ARM)
    cpu.mem_map(0x02000000, 0x400000)
    cpu.mem_map(0x03000000, 0x10000)
    cpu.mem_write(0x02000000, bytes(old.arm9))
    for start, code, _ in insert.assemble().values():
        cpu.mem_write(start, code)
    name, info, before, out, stop = 0x03000000, 0x03000100, 0x03000200, 0x03000300, 0x03000800
    stub = "ldr r0, [pc, #20]; mov r1, #20; loop: ldrb r3, [r0], #1; strb r3, [r2], #1; subs r1, r1, #1; bne loop; bx lr"
    code = bytes(keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM).asm(stub, 0x0201B244)[0])
    cpu.mem_write(0x0201B244, code + struct.pack("<I", name))
    cpu.mem_write(name, jp.encode("cp932").ljust(24, b"\0"))
    cpu.mem_write(info, struct.pack("<3I", 0, 0, before))
    cpu.mem_write(before, bytes([0, 0, 3, 3]))
    cpu.mem_write(out, b"\xEE" * 32)
    saved = {reg.UC_ARM_REG_R4 + n: 0x1000 + n for n in range(7)}
    for r, value in {**saved, reg.UC_ARM_REG_R1: info, reg.UC_ARM_REG_R2: out, reg.UC_ARM_REG_SP: 0x03008000,
                     reg.UC_ARM_REG_LR: stop}.items():
        cpu.reg_write(r, value)
    cpu.emu_start(insert.assemble()["subs"][0] + 12, stop, count=20000)
    assert cpu.reg_read(reg.UC_ARM_REG_PC) == stop and cpu.reg_read(reg.UC_ARM_REG_SP) == 0x03008000
    assert {r: cpu.reg_read(r) for r in saved} == saved
    result = bytes(cpu.mem_read(out, 32))
    assert result[:result.index(0) + 1] == vwf.encode(en)
    assert result[24:] == b"\xEE" * 8  # the caller's buffer


def test_wrap():
    text, end, problems = vwf.fit("sketch_menu", "one two  three " * 6)
    assert not problems and end == vwf.rows(text) and all(vwf.width(line) <= 128 for line in text.split(vwf.NL))
    assert vwf.fit("sketch_menu", "word " * 200)[2] and vwf.fit("sketch_menu", "M" * 60)[2]
    assert vwf.fit("story", "a{nl}b", 10)[1] == 3  # no room left: a new page, then the blank row after a message
