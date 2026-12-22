"""Phase 8 gate (QA in the emulator): exits 0 only when every Phase 8 done-when condition holds.

Checks:
  1. tools/check.py --full  (all tests, lint, pictures, story pass, box gate, build, smoke)
  2. qa_gate.py check       (all tour contact sheets on the current build have ok/fixed visual-QA verdicts; polish ticked)
  3. textcover.py           (all 3,235 strings reached in emulator logs, 0 failing)
  4. inkbox.py              (choice and centred boxes aligned within tolerance)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
SCRIPTS = Path(SKILL) / "scripts"

# (label, shot path relative to repo root, [rects], [extra inkbox.py flags])
INKBOX_CHECKS = [
    ("story_sketch", "work/qa/tour_raw/ch04_05/ch05_sketch/f000640.png",
     ["64,104,128,80"], ["--ink", "0,0,0", "--diff", "60"]),
    ("match_furigoma", "work/qa/tour_raw/match_play/f000480.png",
     ["64,104,128,80"], ["--ink", "0,0,0", "--diff", "60"]),
    ("match_hint", "work/qa/tour_raw/match_play/f001160.png",
     ["64,104,128,80"], ["--ink", "0,0,0", "--diff", "60"]),
    ("save_error", "work/qa/tour_raw/save_error/f000150.png",
     ["64,296,128,80"], ["--ink", "0,0,0", "--diff", "60"]),
    ("ch10_card", "work/qa/tour_raw/ch10_next/ch10_card/f000200.png",
     ["8,220,240,120"], ["--bg", "0,0,0", "--diff", "40"]),
    ("delete_sketch", "work/qa/tour_raw/options_save/final.png",
     ["32,306,128,74"], ["--ink", "0,0,0", "--diff", "60"]),
    ("delete_yesno", "work/qa/tour_raw/options_save/final.png",
     ["198,259,51,16", "198,283,51,16"], ["--ink", "255,255,255", "--diff", "10"]),
    ("match_menu_button2b", "work/qa/tour_raw/match_watch_kifu/f003870.png",
     [f"101,{192 + y + 3},51,16" for y in (24, 48, 72, 96, 120, 144)], ["--ink", "255,255,255", "--diff", "10"]),
]


def run_step(label, cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    out = (r.stdout + r.stderr).strip()
    print(f"== {label}: {'FAILED' if r.returncode else 'ok'}")
    if out:
        print(out[-4000:] if r.returncode else out[-400:])
    return r.returncode


def check_inkbox():
    bad = 0
    for label, rel, rects, extra in INKBOX_CHECKS:
        p = ROOT / rel
        if not p.exists():
            print(f"== inkbox {label}: MISSING {rel}")
            bad += 1
            continue
        rc = run_step(f"inkbox {label}", [*PY, str(SCRIPTS / "inkbox.py"), str(p), *rects, *extra])
        if rc:
            bad += 1
    return bad


def main():
    if "--inkbox" in sys.argv[1:]:  # release.py runs the other steps itself
        return 1 if check_inkbox() else 0
    failed = []
    if run_step("full check", [*PY, "tools/check.py", "--full"]):
        failed.append("full check")
    if run_step("visual QA gate", [*PY, str(SCRIPTS / "qa_gate.py"), "check",
                                   "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"]):
        failed.append("visual QA gate")
    if run_step("text coverage", [*PY, str(SCRIPTS / "textcover.py"), "work/qa/cover", "build/strings.tsv"]):
        failed.append("text coverage")
    if check_inkbox():
        failed.append("inkbox")
    print("FAILED: " + ", ".join(failed) if failed else "phase 8 qa_check passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
