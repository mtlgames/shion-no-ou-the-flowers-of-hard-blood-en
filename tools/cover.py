"""String-viewer coverage runner: displays every string in build/strings.tsv through the game's own TextDraw box,
logs TEXT <hex> into work/qa/cover/, and checks coverage with the skill's textcover.py.

    python -X utf8 tools/cover.py            run any missing/stale viewer blocks, then check textcover.py
    python -X utf8 tools/cover.py --force    re-run every block even if its inputs haven't changed
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402
sys.path.append(str(Path(SKILL) / "scripts"))
import pool  # noqa: E402

ROM = ROOT / "build/shion-no-ou_en.nds"
STRINGS = ROOT / "build/strings.tsv"
OUT = ROOT / "work/qa/cover"
BLOCK_SIZE = 140
FRAMES = 5800
ENGINE = ["patch/text.s", "fonts/vwf_en.txt", "fonts/vwf_extra.txt", "tools/vwf.py", "tools/insert.py",
          "tools/debug/warp.lua", "tools/cover.py"]


def load_unique_addrs():
    rows = [line.split("\t") for line in STRINGS.read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")]
    return list(dict.fromkeys(r[1].strip().upper() for r in rows))


def engine_hash():
    h = hashlib.sha256()
    for p in ENGINE:
        h.update((ROOT / p).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def run_blocks(force=False, workers=None):
    if not ROM.exists() or not STRINGS.exists():
        sys.exit("build/shion-no-ou_en.nds and build/strings.tsv must exist; run build.py first")
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(STRINGS, OUT / "strings.tsv")
    addrs = load_unique_addrs()
    blocks = {f"view_{i:02d}": addrs[i * BLOCK_SIZE:(i + 1) * BLOCK_SIZE]
              for i in range((len(addrs) + BLOCK_SIZE - 1) // BLOCK_SIZE)}
    eh = engine_hash()

    def key(name):
        if force:
            return ""
        h = hashlib.sha256(eh.encode())
        for a in blocks[name]:
            h.update(a.encode())
        return h.hexdigest()

    def marker(name):
        return OUT / name / "done"

    def job(name):
        d = OUT / name
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True, exist_ok=True)
        lst = d / "list.txt"
        lst.write_text("\n".join(blocks[name]) + "\n", encoding="utf-8")
        cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(ROM),
               "--out", str(d), "--debugger",
               "--script", "tools/debug/warp.lua",
               "--var", "SCENE='story_ch2'", "--var", "FAST=1", "--var", "VIEW_RESET=1",
               "--var", f"VIEW_FILE='{lst.relative_to(ROOT).as_posix()}'",
               "--mash", "6", "--mash-key", "a", "--frames", str(FRAMES)]
        rc = pool.run_cmd(cmd, d / "emu.log", timeout=180)
        if rc != 0:
            return rc
        log = d / "log.txt"
        if not log.exists():
            return 1
        seen = {line.split()[1].upper() for line in log.read_text(encoding="utf-8", errors="replace").splitlines()
                if line.startswith("TEXT ")}
        missing = [a for a in blocks[name] if a not in seen]
        if missing:
            print(f"{name}: {len(missing)}/{len(blocks[name])} not reached (first {missing[0]})")
            return 1
        return 0

    results = pool.run_pool(sorted(blocks), job, workers=workers, key=None if force else key, marker=marker)
    failed = [n for n, status in results.items() if status.startswith("FAIL")]
    print(f"viewer blocks: {sum(s == 'ok' for s in results.values())} ok, "
          f"{sum(s == 'skipped' for s in results.values())} skipped, {len(failed)} failed")
    if failed:
        print(f"FAILED blocks: {failed}")
        return 1
    tc = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/textcover.py"),
                         str(OUT), str(STRINGS)], cwd=ROOT)
    return tc.returncode


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--workers", type=int)
    a = ap.parse_args()
    sys.exit(run_blocks(a.force, a.workers))
