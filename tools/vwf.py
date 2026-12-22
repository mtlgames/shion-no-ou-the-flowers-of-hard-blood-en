"""The English text codec: proportional font (fonts/vwf_en.txt + vwf_extra.txt), word wrap per box, string encoder, and
the FONT.DAT replacement ("bank") that patch/text.s reads. docs/re/vwf.md has the layout.

    python -X utf8 tools/vwf.py "text" [--box story]    show the text as that box wraps it, with pixel widths
"""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONTS = [ROOT / "fonts/vwf_en.txt", ROOT / "fonts/vwf_extra.txt"]
CELL_TOP = 3  # font row 0 (cap top) is drawn on row 3 of the 16 px line
NL = "{nl}"

# box -> (pixels per line, lines). Measured in game: docs/boxes.tsv. The canvas clips at 16 * stride.
BOXES = {
    "story": (240, 11),        # dialogue under the picture; a message that doesn't fit the page starts a new one
    "sketch_story": (128, 5),  # Shion's sketchbook: lines centred by the renderer
    "sketch_match": (128, 5),
    "sketch_menu": (128, 5),
    "sketch_hint": (128, 5),
    "save": (128, 5),          # the sketchbook of the save-error screens
    "tutorial": (128, 11),     # beside the teacher
    "tutorial_wide": (240, 11),
    "problem_desc": (240, 11),
    "problem_sol": (240, 11),
}
ROW_LIMITS = {
    "tutorial": [128] * 8 + [116] * 2 + [100],  # the box steps right around the teacher's shoulder
    # the page arrow sits at the end of the last row
    **{box: [240] * 10 + [222] for box in ("story", "problem_desc", "problem_sol")},
}

FULLWIDTH = {chr(0xFF01 + i): chr(0x21 + i) for i in range(0x5E)}
FULLWIDTH.pop("＊")  # the font's printed asterisk
TOKEN = re.compile(r"\{[^}\n]*\}")


def load_font(paths=FONTS):
    """{code: (char, advance, [16 rows as 16-bit ints])}"""
    font = {}
    for path in paths:
        code = None
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\[([0-9A-F]{2})\] (\S+)(.*)", line)
            if m:
                code = int(m[1], 16)
                adv = re.search(r"adv=(\d+)", m[3])
                assert code not in font, f"{path.name}: [{m[1]}] twice"
                font[code] = [" " if m[2] == "SPACE" else m[2], int(adv[1]) if adv else 0, []]
            elif code is not None and line and set(line) <= {".", "#"}:
                font[code][2].append(line)
    out = {}
    for code, (char, adv, rows) in font.items():
        ink = max((r.rfind("#") + 1 for r in rows), default=0)
        assert len(rows) <= 16 - CELL_TOP and ink <= 16, f"[{code:02X}] {len(rows)} rows, {ink} px"
        bits = [0] * CELL_TOP + [int(r.ljust(16, ".")[:16].replace(".", "0").replace("#", "1"), 2) for r in rows]
        out[code] = (char, adv or ink + 1, bits + [0] * (16 - len(bits)))
    return out


FONT = load_font()
CODE = {char: code for code, (char, _, _) in FONT.items()}
CODE["*"] = CODE["＊"]


class Sjis:
    """The dump's own 16x16 glyphs, for characters the VWF doesn't have (a shogi piece's kanji)."""

    def __init__(self, font_dat):
        font_dat = bytes(font_dat)
        self.rec = {font_dat[o:o + 2]: font_dat[o + 2:o + 34] for o in range(0, len(font_dat), 34)}
        self.used = {}

    def take(self, code):
        if code not in self.rec:
            raise ValueError(f"no glyph for {code.hex()}")
        self.used[code] = self.rec[code]


def norm(text):
    return "".join(FULLWIDTH.get(c, c) for c in text.replace("\u3000", " "))


def advance(char):
    c = FULLWIDTH.get(char, char)
    return FONT[CODE[c]][1] if c in CODE else 16


def width(line):
    """Pixels the renderer advances over one line ({nl} already split)."""
    return sum(advance(c) for c in TOKEN.sub("", line))


def wrap(text, limits):
    """Word-wrap; {nl} stays a forced break. limits: px per row, or a function row -> px. Lines end up joined by {nl}.
    A line that starts with spaces keeps them. A single word wider than the box raises."""
    limit = limits if callable(limits) else lambda row: limits
    out = []
    for para in text.split(NL):
        words = re.findall(r" *[^ ]+| +$", para) or [""]
        line = ""
        for w in words:
            if line and width(line + w) > limit(len(out)):
                out.append(line)
                line = w.lstrip(" ")
            else:
                line += w
            if width(line) > limit(len(out)) and line.strip():
                raise ValueError(f"{line!r} is {width(line)} px, the box {limit(len(out))}")
        out.append(line)
    return NL.join(out)


def rows(text):
    """Rows the renderer uses: a break on an empty line does nothing (the game's own rule), so blank lines need a space."""
    return sum(1 for line in text.split(NL) if line)


def fit(box, text, first=0):
    """Wrap a string into its box, starting on row `first` of the page it shares. Returns (text, next free row,
    problems)."""
    px, most = BOXES[box]
    limits = ROW_LIMITS.get(box, [px] * most)

    def attempt(start):
        out = wrap(text, lambda row: limits[min(start + row, most - 1)])
        return out, start + rows(out)

    try:
        out, end = attempt(first)
        if box == "story" and end > most:  # the renderer starts a new page
            out, end = attempt(0)
    except ValueError as err:
        return text, first + rows(text), [str(err)]
    problems = [f"ends on row {end}, the {box} box has {most}" + (f" (the page's earlier text takes {first})" if first
                and box != "story" else "")] if end > most else []
    return out, end + (box == "story"), problems  # the story leaves a blank row after each message


def encode(text, sjis=None):
    """Script text -> bytes with the closing NUL. sjis: a Sjis, collecting the 16x16 glyphs the text needs."""
    out = bytearray()
    for part in re.split(r"(\{[^}\n]*\})", text):
        if part == NL:
            out.append(0x2A)
        elif part in ("{tab}", "{end}"):
            raise ValueError(f"{part} has no meaning in the text box")
        else:
            for char in norm(part):
                if char in CODE:
                    out.append(CODE[char])
                    continue
                code = char.encode("cp932")
                if len(code) != 2 or sjis is None:
                    raise ValueError(f"cannot encode {char!r}")
                sjis.take(code)
                out += code
    return bytes(out + b"\0")


GLYPHS, RECORDS = 0x100, 0x2100  # offsets in the bank


def bank(sjis, strings, size):
    """FONT.DAT's replacement: u16 count of 16x16 records (over the unused widths 0-1), 256 advances, 256 glyphs of 16
    big-endian rows, the records (u16 little-endian code + 32 bytes), then the strings that fit. Returns (data, {string: offset}, bytes used)."""
    recs = sorted(sjis.used.items())
    data = bytearray(RECORDS)
    struct.pack_into("<H", data, 0, len(recs))
    for code, (_, adv, bits) in FONT.items():
        data[code] = adv
        struct.pack_into(">16H", data, GLYPHS + code * 32, *bits)
    for code, bitmap in recs:
        data += code[::-1] + bitmap
    where = {}
    for s in strings:
        if s not in where and len(data) + len(s) <= size:
            where[s] = len(data)
            data += s
    return bytes(data.ljust(size, b"\0")), where, len(data)


if __name__ == "__main__":
    box = sys.argv[sys.argv.index("--box") + 1] if "--box" in sys.argv else "story"
    px, n = BOXES[box]
    lines = wrap(sys.argv[1], px).split(NL)
    for line in lines:
        print(f"{width(line):4d}  {line}")
    print(f"{len(lines)} of {n} lines, {px} px")
