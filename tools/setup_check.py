"""setup_check.py: phase 0's check, from any shell. Builds, then runs the skill's doctor.py with the smoke run. Exit 0 = pass."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SMOKE = ('python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/shion-no-ou_en.nds '
         "--out work/qa/smoke --route tools/routes/boot.txt --smoke")

if __name__ == "__main__":
    py = [sys.executable, "-X", "utf8"]
    built = subprocess.run([*py, "build.py"], cwd=ROOT).returncode
    sys.exit(built or subprocess.run([*py, str(Path(SKILL) / "scripts/doctor.py"), ".", "--guard", "--smoke", SMOKE],
                                     cwd=ROOT).returncode)
