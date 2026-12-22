"""Width gate: every text group has a box measured in the running game (the skill's scripts/boxes.py, docs/boxes.tsv).

    python -X utf8 tools/box_gate.py             check; takes the shots first when the renderer, font or boxes changed
    python -X utf8 tools/box_gate.py --shoot     take the shots again (about a minute, 6 emulators at once)

The shots come from the --ruler build, where every string fills every row of its box to the last allowed pixel. A box
passes when some frame shows every ink pixel of every row, compared with the font: a clipped column, a wrong advance or
an arrow drawn over the text fails. The torture page (all printable ASCII, runs of spaces, the extra glyphs) is compared
the same way. Results go to work/qa/shots/box_<group>.png.
"""
import argparse
import hashlib
import shutil
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import insert
import vwf
import skill

SKILL = Path(skill.SKILL)
ROOT = Path(__file__).resolve().parents[1]
BOXES = ROOT / "docs/boxes.tsv"
WORK = ROOT / "work/qa/boxes"
SHOTS = ROOT / "work/qa/shots"
STAMP = SHOTS / "boxes.stamp"
ENGINE = ["patch/text.s", "fonts/vwf_en.txt", "fonts/vwf_extra.txt", "tools/vwf.py", "tools/insert.py", "tools/pages.py",
          "tools/box_gate.py", "tools/debug/warp.lua", "tools/debug/solution.lua"]
WORKERS = 6
DARK = 90  # text ink is black; every other pixel under it is lighter
STRAY = 8  # dark pixels of the picture allowed in a text row
SCREEN = {"story": 1, "problem_desc": 1, "save": 1, "torture": 1}  # the screen a box is on: 0 top (default), 1 bottom

ASCII = "".join(map(chr, range(0x21, 0x7F)))
TORTURE_ID = "ch01_000_1bbf1c"
TORTURE = [ASCII[:32], ASCII[32:64], ASCII[64:], "a  b   c    d. e.  F!  G?   (end)",
           "\u2026 \u2014 \u201c \u201d \u2018 \u2019 \u2661 \u266a \u25b2 \u25b3 \u2192 \u00d7 \u25cb \u30fb \u25a0 \u00e9 \u2013 \u2190 \u2605",
           "WAVE Type fjord, jiggly quiz; mmm iii lll"]

TAPS = "120 -" + ";6 a;54 -" * 8  # from a warp to the first move: every message on the way is tapped through
# name -> (scene, extra emu.py arguments, groups its frames show)
RUNS = {
    "story": ("story_ch10", ["--frames", "1000", "--mash", "60", "--mash-key", "a", "--shot-every", "25"], ["story"]),
    "sketch": ("story_ch5", ["--var", "FAST=1", "--frames", "800", "--mash", "16", "--mash-key", "a", "--shot-every", "20"],
               ["sketch_story"]),
    "tutorial": ("tutorial_rule", ["--frames", "1500", "--mash", "60", "--mash-key", "a", "--shot-every", "50"],
                 ["tutorial", "tutorial_wide"]),
    "menu": ("tutorial_menu", ["--frames", "400", "--shot-every", "50"], ["sketch_menu"]),
    "problem": ("problems_beg", ["--frames", "600", "--mash", "60", "--mash-key", "a", "--shot-every", "20"],
                ["problem_desc"]),
    "solution": ("problems_beg", ["--debugger", "--script", "tools/debug/solution.lua", "--shot-every", "100", "--route-str",
                                  TAPS + ";60 -;8 x;40 -;8 t127,123;60 -;8 a;1600 -"], ["problem_sol"]),
    "resign": ("problems_beg", ["--shot-every", "40", "--route-str",
                                TAPS + ";60 -;8 x;40 -;8 t127,26;120 -;8 a;160 -"], ["sketch_match"]),
    "hint": ("vs_select", ["--shot-every", "60", "--route-str", TAPS + ";240 -;8 y;300 -"], ["sketch_hint"]),
    "save": (None, ["--sav", "work/qa/boxes/broken.dsv", "--frames", "200", "--shot-every", "25"], ["save"]),
    "torture": ("story_ch1", ["--frames", "1500", "--shot-every", "50"], ["torture"]),
}


def expected(group):
    """The lines a frame has to show, exactly."""
    if group == "torture":
        return TORTURE
    if group == "sketch_hint":  # the game's own text: the side, then the move
        return ["SideName"]
    return insert.ruler(group).split(vwf.NL)


def ink(line):
    """(ys, xs) of a line's ink, and its mask."""
    mask = np.zeros((16, vwf.width(line) + 16), bool)
    x = 0
    for char in vwf.norm(line):
        _, adv, rows = vwf.FONT[vwf.CODE[char]]
        for y, bits in enumerate(rows):
            for bit in range(16):
                if bits >> (15 - bit) & 1:
                    mask[y, x + bit] = True
        x += adv
    return mask[:, :x]


def find(line, dark):
    """Positions (x, y) where the frame shows all of the line's ink, and almost no other dark pixel inside its text
    rows (the fingers on the sketchbook and the teacher's hair touch the text by 1-3 px)."""
    mask = ink(line)[vwf.CELL_TOP:14]
    h, w = mask.shape
    if w > 256:
        return []
    ys, xs = np.nonzero(mask)
    out = []
    for y in range(384 - h + 1):
        if (y < 192) != (y + h <= 192):
            continue
        rows = dark[y:y + h]
        for x in range(256 - w + 1):
            if rows[ys[0], x + xs[0]] and rows[ys[-1], x + xs[-1]] and rows[ys, x + xs].all():
                if rows[:, x:x + w].sum() - len(ys) <= STRAY:
                    out.append((x, y - vwf.CELL_TOP))
    return out


def shown(path, lines):
    """[(x, y)] per line when the frame shows them all, one 16 px row below another; else None."""
    dark = np.asarray(Image.open(path).convert("RGB")).max(axis=2) < DARK
    for x, y in find(lines[0], dark):
        spots = [(x, y)]
        for n, line in enumerate(lines[1:], 1):
            hit = next((p for p in find(line, dark) if p[1] == y + 16 * n), None)
            if not hit:
                break
            spots.append(hit)
        else:
            return spots
    return None


def arrow(path):
    """The story's pink page arrow is on screen, so the shot shows it clear of the text."""
    r, g, b = np.asarray(Image.open(path).convert("RGB")).astype(int)[360:384, 226:256].reshape(-1, 3).T
    return ((r > 200) & (g < 150) & (b > 100)).sum() > 20


def run(name):
    scene, args, _ = RUNS[name]
    out = WORK / name
    shutil.rmtree(out, ignore_errors=True)
    warp = ["--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'"] if scene else []
    cmd = [sys.executable, "-X", "utf8", str(SKILL / "scripts/emu.py"), "build/ruler.nds", "--out", str(out), *warp, *args]
    with open(WORK / f"{name}.log", "w", encoding="utf-8") as log:
        return subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=300).returncode


def shoot():
    WORK.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    # right magic, wrong checksum: the game reports broken save data at boot
    eeprom = bytes(0x1E8) + struct.pack("<II", 0x12345678, 1) + bytes(0x10)
    footer = (b"|<--Snip above here to create a raw sav by excluding this DeSmuME savedata footer:"
              + struct.pack("<6I", 1, len(eeprom), 1, 1, len(eeprom), 0) + b"|-DESMUME SAVE-|")
    (WORK / "broken.dsv").write_bytes(eeprom + footer)
    (WORK / "torture.tsv").write_text(TORTURE_ID + "\t" + vwf.NL.join(TORTURE) + "\n", encoding="utf-8")
    build = subprocess.run([sys.executable, "-X", "utf8", "build.py", "--ruler", "--qa-file", str(WORK / "torture.tsv")],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if build.returncode:
        sys.exit(build.stdout + build.stderr)
    with ThreadPoolExecutor(WORKERS) as pool:
        codes = dict(zip(RUNS, pool.map(run, RUNS)))
    bad = 0
    for name, (_, _, groups) in RUNS.items():
        if codes[name]:
            print(f"{name}: emu.py exit {codes[name]}, see work/qa/boxes/{name}.log")
        for group in groups:
            lines = expected(group)
            shot = SHOTS / f"box_{group}.png"
            for frame in sorted((WORK / name).glob("f*.png")):
                spots = shown(frame, lines)
                if spots and spots[0][1] // 192 == SCREEN.get(group, 0) and (group != "story" or arrow(frame)):
                    shutil.copy(frame, shot)
                    print(f"{group}: {frame.name}, {len(lines)} rows, x {'/'.join(str(x) for x in dict.fromkeys(x for x, _ in spots))}, "
                          f"y {spots[0][1]}")
                    break
            else:
                shot.unlink(missing_ok=True)
                bad += 1
                print(f"{group}: no frame shows the whole box (work/qa/boxes/{name})")
    return bad


def stamp():
    return hashlib.sha256(b"".join((ROOT / p).read_bytes().replace(b"\r\n", b"\n") for p in ENGINE)).hexdigest()


def check():
    """docs/boxes.tsv says what tools/vwf.py enforces, then the skill's gate."""
    rows = [line.split("\t") for line in BOXES.read_text(encoding="utf-8").splitlines() if line and line[0] != "#"]
    bad = 0
    for group, _, limit, *_ in rows:
        if group in vwf.BOXES and int(limit) != vwf.BOXES[group][0]:
            bad += 1
            print(f"{group}: docs/boxes.tsv says {limit} px, tools/vwf.py {vwf.BOXES[group][0]}")
    if not (SHOTS / "box_torture.png").exists():
        bad += 1
        print("no shot of the torture page")
    text = WORK / "text.tsv"
    text.parent.mkdir(parents=True, exist_ok=True)
    plain = lambda s: vwf.TOKEN.sub("", s.replace(vwf.NL, "\\n"))  # noqa: E731
    text.write_text("".join(f"{e['id']}\t{e['box']}\t{plain(e['jp'])}\t{plain(e['en'])}\n" for _, e in insert.load()),
                    encoding="utf-8")
    gate = subprocess.run([sys.executable, "-X", "utf8", str(SKILL / "scripts/boxes.py"), str(text), str(BOXES)], cwd=ROOT)
    return bad or gate.returncode


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shoot", action="store_true")
    a = ap.parse_args()
    if a.shoot or not STAMP.exists() or STAMP.read_text() != stamp():
        STAMP.unlink(missing_ok=True)
        if shoot():
            sys.exit(1)
        STAMP.write_text(stamp())
    sys.exit(1 if check() else 0)
