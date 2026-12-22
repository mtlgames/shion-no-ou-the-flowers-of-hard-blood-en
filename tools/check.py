"""check.py: the repo's one-command check (the pre-commit hook runs it). Exit 1 on any failure.

Runs side by side: each pytest file, `batches.py check` and `batches.py lint`.
tests/test_insert.py builds its own ROM and has the ROM-level checks: romdiff (docs/rom_ranges.txt), stale pointers,
Japanese left over (docs/known_jp.txt).
--translate adds what the translation phase must hold: every picture in gfx/ draws without an error, every story line is
in a chapter, and every chapter's story pass is ok or fixed on its current text (work/qa/story, polish list ticked).
--full adds to that the box gate (it takes its shots again if the renderer, font or boxes changed), the build and a
smoke boot. It needs the emulator and this folder's work/."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
CHECKS = {**{f"tests/{p.name}": [*PY, "-m", "pytest", "-q", str(p)] for p in sorted((ROOT / "tests").glob("test_*.py"))},
          "text check": [*PY, "tools/batches.py", "check"],
          "text lint": [*PY, "tools/batches.py", "lint"]}
TRANSLATE = {"pictures": [*PY, "tools/gfx.py", "--all", "--quiet"],
             "story pass": [*PY, str(Path(SKILL) / "scripts/qa_gate.py"), "check", "work/qa/story/manifest.tsv",
                            "work/qa/story/verdicts", "--polish", "docs/polish.md"]}
FULL = {"boxes": [*PY, "tools/box_gate.py"],
        "build and smoke": [*PY, "tools/setup_check.py"]}


def main():
    checks = CHECKS
    if {"--translate", "--full"} & set(sys.argv[1:]):
        checks = CHECKS | TRANSLATE | (FULL if "--full" in sys.argv[1:] else {})
        # from today's script, or the story pass would compare the verdicts with chapters of an older text
        if subprocess.run([*PY, "tools/batches.py", "chapters"], cwd=ROOT).returncode:
            return 1
    running = {name: subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
               for name, cmd in checks.items()}
    failed = []
    for name, job in running.items():
        out = job.communicate()[0].decode("utf-8", "replace").strip()
        if job.returncode:
            failed.append(name)
        print(f"== {name}: {'FAILED' if job.returncode else 'ok'}\n{out[-6000:] if job.returncode else out[-300:]}")
    print("failed: " + ", ".join(failed) if failed else "all checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
