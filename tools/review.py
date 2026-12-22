"""Independent reviews by the review agent (docs/decisions.md D7), everything it needs in one prompt, 6 at a time.

    python -X utf8 tools/review.py batch b008 b009 ..     pairs file -> work/review/<batch>.md
    python -X utf8 tools/review.py story [NAME ..]        chapter files in work/qa/story/chapters whose verdict is missing
                                                          (or the ones named) -> work/qa/story/reports/<name>.md
A report that exists already is kept: delete it to review again."""
import concurrent.futures
import subprocess
import sys
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
AGENT = "antigravity:gemini-4-neon-high"


def run(name, brief, docs, subject, out):
    if out.exists():
        return f"{name}: kept"
    out.parent.mkdir(parents=True, exist_ok=True)
    parts = [f"===== {p} =====\n{(ROOT / p).read_text(encoding='utf-8')}" for p in [brief, *docs]]
    parts.append(f"===== {subject.name}: review this =====\n{subject.read_text(encoding='utf-8')}")
    part = out.with_suffix(".part")
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/review_agent.py", AGENT, "--out", str(part)],
                       input="\n\n".join(parts), encoding="utf-8", capture_output=True, cwd=ROOT)
    if r.returncode or not part.exists():
        return f"{name}: FAILED {(r.stderr or r.stdout).strip()[-300:]}"
    text = part.read_text(encoding="utf-8")
    if "Assessment" not in text:
        return f"{name}: FAILED, no assessment in {part}"
    part.replace(out)
    return f"{name}: {text.split('Assessment')[-1].strip()[:160]!r}"


def main(kind, names):
    docs = ["glossary.md", "docs/style-reference.md", "docs/synopsis.md"]
    jobs = []
    if kind == "batch":
        for name in names:
            pairs = ROOT / f"work/review/{name}.txt"
            subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", name, "--out", str(pairs)], check=True, cwd=ROOT,
                           capture_output=True)
            story = "ch" in pairs.read_text(encoding="utf-8")[:4000].split(">>", 1)[-1][:6]
            jobs.append((name, "docs/reviewer-brief.md", docs if story else docs[:1], pairs, pairs.with_suffix(".md")))
    else:
        chapters = ROOT / "work/qa/story/chapters"
        for path in sorted(chapters.glob("*.txt")):
            if path.stem in names or not names and not (ROOT / f"work/qa/story/verdicts/{path.stem}.tsv").exists():
                jobs.append((path.stem, "docs/story-reviewer-brief.md", docs, path, ROOT / f"work/qa/story/reports/{path.stem}.md"))
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        done = [f.result() for f in concurrent.futures.as_completed([pool.submit(run, *j) for j in jobs])]
    print("\n".join(sorted(done)))
    return any("FAILED" in d for d in done)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("batch", "story"):
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2:]))
