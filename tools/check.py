"""check.py: the repo's one-command check (the pre-commit hook runs it). Exit 1 on any failure.

Runs side by side: the pytest suite, `batches.py check` and `batches.py lint`.
--translate adds what the translation phase must hold: every picture in gfx/ draws without an error, and every
chapter's story pass is ok or fixed on its current text (work/qa/story, polish list ticked)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
CHECKS = {"tests": [*PY, "-m", "pytest", "-q", "tests"], "text check": [*PY, "tools/batches.py", "check"],
          "text lint": [*PY, "tools/batches.py", "lint"]}
TRANSLATE = {"pictures": [*PY, "tools/gfx.py", "--all", "--quiet"],
             "story pass": [*PY, str(Path(SKILL) / "scripts/qa_gate.py"), "check", "work/qa/story/manifest.tsv",
                            "work/qa/story/verdicts", "--polish", "docs/polish.md"]}


def main():
    checks = CHECKS | (TRANSLATE if "--translate" in sys.argv[1:] else {})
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
