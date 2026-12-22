"""Start points for the agent playtest (docs/playtester-brief.md), made with the build under test.

    python -X utf8 tools/debug/play_starts.py ROM [--out work/playtest/starts]

Per story chapter: an edited save, opened through the game's own menu (Story > Continue), so quitting a match returns to
the title as it does for a player (a story_* warp has no caller to return to: the screen stays black). Writes
chNN.dst, one shot per start in shots/ and solutions.txt (the written solution of each chapter's matches).
"""
import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
# chapter: (first story case, its matches' records in script/problems.json); docs: tools/debug/save_layout.md
CHAPTERS = {"ch01": (0, [0]), "ch02": (3, [1]), "ch03": (6, [2, 3]), "ch04": (11, [4]), "ch05": (14, [5, 6]),
            "ch06": (19, [7]), "ch07": (22, [8, 9]), "ch08": (27, [10]), "ch09": (30, [11, 12]), "ch10": (35, [13, 14]),
            "finale": (39, [])}
CONTINUE = "200 -;8 a;160 -;8 a;100 -"  # main menu: Story, then Continue (the cursor starts on it when a save has a story)


def make(name, case, rom, out):
    sav = out / f"{name}.dsv"
    subprocess.run([*PY, "tools/debug/save.py", "work/saves/base.dsv", str(sav), "--story-case", str(case),
                    "--text-speed", "2"], cwd=ROOT, check=True, capture_output=True)
    shots = out / "shots" / name
    r = subprocess.run([*PY, str(Path(SKILL) / "scripts/emu.py"), str(rom), "--out", str(shots), "--sav", str(sav),
                        "--script", "tools/debug/warp.lua", "--var", "SCENE='main_menu'", "--route-str", CONTINUE,
                        "--state-out", str(out / f"{name}.dst")], cwd=ROOT, capture_output=True, text=True)
    if r.returncode or not (out / f"{name}.dst").exists():
        return f"{name}: {r.stdout[-300:]}{r.stderr[-300:]}"
    (shots / "final.png").replace(out / "shots" / f"{name}.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("--out", default="work/playtest/starts")
    a = ap.parse_args()
    out = ROOT / a.out
    (out / "shots").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        bad = [e for e in pool.map(lambda c: make(c[0], c[1][0], ROOT / a.rom, out), CHAPTERS.items()) if e]
    data = json.loads((ROOT / "script/problems.json").read_text(encoding="utf-8"))
    entries = data if isinstance(data, list) else data["entries"]
    text = {(int(e["rec"]), e["field"]): e["en"] for e in entries}
    lines = [f"## {name}, match {n}\nProblem: {text[r, 's1']}\nSolution: {text[r, 's2']}\n"
             for name, (_, recs) in CHAPTERS.items() for n, r in enumerate(recs, 1)]
    (out / "solutions.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(bad) if bad else f"{len(CHAPTERS)} starts in {a.out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
