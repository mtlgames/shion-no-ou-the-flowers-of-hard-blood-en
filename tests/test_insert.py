"""The build: the new renderer sits only where the old one was, every string is reachable through its own slots, and
nothing else in the ROM changes. How it looks is tools/box_gate.py's job."""
import bisect
import json
import struct
import subprocess
import sys
from pathlib import Path

import ndspy.rom
import pytest
from ndspy._common import crc16

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import pages  # noqa: E402
import romdiff  # noqa: E402
import vwf  # noqa: E402
from skill import SKILL  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the dump in rom/")
TEXT_FILES = {"data/FONT.DAT", "data/shion35.NSCR", "data/shion45.NSCR", "data/shion55.NSCR"}
RESIZED = {"data/stuff.NCER"}  # the credits' cells need fewer sprites than the Japanese ones
TEXT_DRAW = 0x02017E88
DATA = 0x150000  # arm9.bin is code before this: random bytes there read as kanji (all its strings: tests/test_extract.py)
# time, wait/tap, draw a tile block, clear, refresh, move name
GAME_ROUTINES = {0x020106FC, 0x0201079C, 0x020120C4, 0x0201220C, 0x0201824C, 0x0201B244}


@pytest.fixture(scope="module")
def orig():
    return build.ROM.read_bytes()


@pytest.fixture(scope="module")
def old(orig):
    return ndspy.rom.NintendoDSRom(orig)


@pytest.fixture(scope="module")
def drawn():
    return gfx.build()


@pytest.fixture(scope="module", params=["en", "marker", "ruler"])
def built(request, orig, drawn):
    with pytest.MonkeyPatch.context() as patch:  # the pictures are the same in every mode: 13 s to draw, once
        patch.setattr(gfx, "build", lambda: drawn)
        image, report = build.build(orig, request.param)
    return image, report, ndspy.rom.NintendoDSRom(image)


def test_everything_fits(built):
    assert built[1]["errors"] == []


@pytest.fixture(scope="module")
def pictures(drawn):
    files, _, errors = drawn
    assert not errors
    return {name if name.startswith("data/") else "data/" + name for name in files}


def test_only_text_and_redrawn_files_change(built, orig, old, pictures):
    image, _, new = built
    assert len(image) == len(orig)
    assert image[:0x15C] == orig[:0x15C]  # title, offsets and sizes in the header, logo
    changed = {old.filenames.filenameOf(n) for n, (a, b) in enumerate(zip(old.files, new.files)) if a != b}
    assert changed <= TEXT_FILES | pictures
    resized = {old.filenames.filenameOf(n) for n, (a, b) in enumerate(zip(old.files, new.files)) if len(a) != len(b)}
    assert resized <= RESIZED
    assert new.arm7 == old.arm7 and len(new.arm9) == len(old.arm9)


def test_screens_without_a_recipe_keep_their_picture(drawn):
    """Tiles are shared: opb0 (the bare silhouette) must not get pieces of the text drawn on opb0b."""
    files, screens, errors = drawn
    assert not errors
    now, edited, checked = {**gfx.nitro.files(), **files}, {s for _, s in screens}, set()
    for tiles in {gfx.tiles_of(s) for s in edited} - gfx.LIVE:  # LIVE: labels the code picks by number, edited in place
        for s in set(gfx.family(tiles)) - edited:
            shown = gfx.nitro.Nscr(now[s + ".NSCR"]).draw(gfx.nitro.Ncgr(now[tiles + ".NCGR"]))
            assert (shown == gfx.original(s)).all(), s
            checked.add(s)
    assert {"opb0", "opb1", "opb2", "opb3", "titleb"} <= checked


def ranges():
    """[(first, last, name)] of docs/rom_ranges.txt"""
    rows = [line.split(" ", 1) for line in (ROOT / "docs/rom_ranges.txt").read_text(encoding="utf-8").splitlines()
            if line and line[0] != "#"]
    return [(*(int(n, 16) for n in span.split("-")), name) for span, name in rows]


def test_nothing_changes_outside_the_write_log_and_the_listed_files(built, orig, tmp_path):
    """Every write found the original bytes it expected, none overlap or were overwritten, and any other changed byte
    is in a file docs/rom_ranges.txt names."""
    image, report, _ = built
    log = tmp_path / "writes.txt"
    log.write_text("\n".join(report["writes"]), encoding="utf-8")
    errors, _ = romdiff.check(orig, image, [range(lo, hi + 1) for lo, hi, _ in ranges()], romdiff.load_writes(log))
    assert errors == []


def test_listed_ranges_are_the_files_they_name(orig, old):
    fat = struct.unpack_from("<I", orig, 0x48)[0]
    for lo, hi, name in ranges():
        end_of = name.startswith("FAT end of ")
        entry = fat + 8 * old.filenames.idOf(name.removeprefix("FAT end of "))
        assert (lo, hi + 1) == ((entry + 4, entry + 8) if end_of else struct.unpack_from("<II", orig, entry)), name


def test_no_pointer_to_the_old_text_is_left(old):
    """Every word of the original ARM9 that points into a string the build moves or clears is a slot it rewrites."""
    arm9, spans, slots = bytes(old.arm9), [], set()
    for stem, e in insert.load():
        if stem != "problems":  # fixed slots: they stay where they are
            off = int(e["addr"], 16)
            spans.append((off, arm9.index(0, off)))
            slots |= {int(s, 16) for s in e["ptr"]}
    spans.sort()
    starts = [lo for lo, _ in spans]
    found = set()
    for at, (value,) in enumerate(struct.iter_unpack("<I", arm9[:len(arm9) & ~3])):
        n = bisect.bisect_right(starts, value - insert.BASE) - 1
        if n >= 0 and value - insert.BASE <= spans[n][1]:
            found.add(4 * at)
    assert found == slots


def test_no_japanese_left_in_the_arm9(built, orig, tmp_path):
    """The skill's jp_left.py, names in kanji alone included. Runs kept on purpose: docs/known_jp.txt, with reasons."""
    rom = tmp_path / "rom.nds"
    rom.write_bytes(built[0])
    start, size = struct.unpack_from("<I", orig, 0x20)[0], len(built[2].arm9)
    scan = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/jp_left.py"), str(rom), "--sjis",
                           "--range", f"{start + DATA:X}-{start + size - 1:X}", "--kanji-runs", "--min", "2",
                           "--known", str(ROOT / "docs/known_jp.txt")], capture_output=True, text=True, encoding="utf-8")
    assert scan.returncode == 0, scan.stdout + scan.stderr


def test_banner(built):
    banner = built[2].iconBanner
    titles = {banner[at:at + 0x100].decode("utf-16le").rstrip("\0") for at in range(0x240, 0x840, 0x100)}
    assert titles == {build.TITLE} and build.TITLE.isascii() and build.TITLE.count("\n") == 2
    assert struct.unpack_from("<H", banner, 2)[0] == crc16(banner[0x20:0x840])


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


# "jp": the move's name; the game marks a drop (from file 0) and a capture (byte 7: the piece taken) in the move's record
@pytest.mark.parametrize("jp, origin, taken, en", [
    ("７六歩", 7, 0, "P-7f"), ("同　銀", 4, 0x47, "Sx3c"), ("同銀成", 4, 0x47, "Sx3c+"), ("５五角打", 0, 0, "B*5e"),
    ("３一角", 0, 0, "B*3a"), ("２二角成", 8, 0x42, "Bx2b+"), ("２二角成", 8, 0, "B-2b+"), ("４二銀左", 5, 0x47, "Sx4b{nl}left"),
    ("３三桂不成", 4, 0, "N-3c="), ("４八金右", 3, 0, "G-4h{nl}right"), ("５八金左上", 6, 0, "G-5h{nl}left up"),
    ("９一龍", 9, 0, "+R-9a"), ("１九馬引", 2, 0, "+B-1i{nl}back"), ("８二と寄", 7, 0, "+P-8b{nl}side"),
    ("６七成銀直", 6, 0, "+S-6g{nl}straight"), ("５九玉", 5, 0, "K-5i")])
def test_hint_moves(jp, origin, taken, en, old):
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
    cpu.mem_write(info, struct.pack("<8BI", origin, 1, 0, 0, 0, 0, 0, taken, before))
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


LIST = dict(enumerate("0123456789abcdefghi")) | {
    19: "-", 20: "x", 21: "+", 22: "=", 23: "*", 24: "P", 25: "L", 26: "N", 27: "S", 28: "G", 29: "B", 30: "R", 31: "K"}


# "squares": from file, from rank, to file, to rank, as in the records of a played match (a drop: 0 and the piece)
@pytest.mark.parametrize("jp, squares, taken, en", [
    ("７六歩", (7, 7, 7, 6), 0, "P-7f"), ("同　銀", (4, 4, 3, 3), 0x47, "Sx3c"), ("同銀成", (4, 4, 3, 3), 0x47, "Sx3c+"),
    ("５五角打", (0, 2, 5, 5), 0, "B*5e"), ("２三歩", (0, 8, 2, 3), 0, "P*2c"), ("２二角成", (8, 8, 2, 2), 0x42, "Bx2b+"),
    ("３三桂不成", (4, 5, 3, 3), 0, "N-3c="), ("５八金左上", (6, 9, 5, 8), 0, "G6i-5h"),
    ("５八成銀左", (6, 9, 5, 8), 0x27, "+S6ix5h"), ("９一龍", (9, 9, 9, 1), 0, "+R-9a"),
    ("６七成銀直", (6, 8, 6, 7), 0, "+S6h-6g"), ("８二と寄", (7, 2, 8, 2), 0, "+P7b-8b")])
def test_move_list_row(jp, squares, taken, en, old):
    """SUB_ROW in patch/text.s: the tiles it asks the game to draw for one move of the match screen and the replay."""
    uc = pytest.importorskip("unicorn")
    from unicorn import arm_const as reg
    cpu = uc.Uc(uc.UC_ARCH_ARM, uc.UC_MODE_ARM)
    cpu.mem_map(0x02000000, 0x400000)
    cpu.mem_map(0x03000000, 0x10000)
    cpu.mem_write(0x02000000, bytes(old.arm9))
    blocks = insert.assemble()
    for start, code, _ in blocks.values():
        cpu.mem_write(start, code)
    cpu.mem_write(0x020120C4, struct.pack("<I", 0xE12FFF1E))  # the tile drawing: bx lr, its arguments read below
    move, stop = 3, 0x03000800
    cpu.mem_write(0x0223DE94 + 20 * move, jp.encode("cp932").ljust(20, b"\0"))
    cpu.mem_write(0x022440D4 + 32 * move, bytes([*squares, 0, 0, 0, taken]))
    drawn = []

    def tile(cpu, address, size, _):
        if address == 0x020120C4:
            column, row = struct.unpack("<2I", cpu.mem_read(cpu.reg_read(reg.UC_ARM_REG_SP) + 8, 8))
            drawn.append((cpu.reg_read(reg.UC_ARM_REG_R1), column, row))
    cpu.hook_add(uc.UC_HOOK_CODE, tile)
    saved = {reg.UC_ARM_REG_R4 + n: 0x1000 + n for n in range(7)}
    for r, value in {**saved, reg.UC_ARM_REG_R0: move, reg.UC_ARM_REG_R1: 20, reg.UC_ARM_REG_R2: 6,
                     reg.UC_ARM_REG_R3: 0x022310AC, reg.UC_ARM_REG_SP: 0x03008000, reg.UC_ARM_REG_LR: stop}.items():
        cpu.reg_write(r, value)
    cpu.emu_start(blocks["moverow"][0] + 24, stop, count=20000)
    assert cpu.reg_read(reg.UC_ARM_REG_PC) == stop and cpu.reg_read(reg.UC_ARM_REG_SP) == 0x03008000
    assert {r: cpu.reg_read(r) for r in saved} == saved
    assert "".join(LIST.get(t, f"<{t}>") for t, _, _ in drawn) == en
    assert [(c, r) for _, c, r in drawn] == [(20 + n, 6) for n in range(len(en))] and len(en) <= 8


def test_wrap():
    text, end, problems = vwf.fit("sketch_menu", "one two  three " * 6)
    assert not problems and end == vwf.rows(text) and all(vwf.width(line) <= 128 for line in text.split(vwf.NL))
    assert vwf.fit("sketch_menu", "word " * 200)[2] and vwf.fit("sketch_menu", "M" * 60)[2]
    assert vwf.fit("story", "a{nl}b", 10)[1] == 3  # no room left: a new page, then the blank row after a message
