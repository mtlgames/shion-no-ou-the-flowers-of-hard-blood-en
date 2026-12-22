# Visual-QA reviewer brief - Shion no Ou: The Flowers of Hard Blood (NDS)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible (except the standing non-bugs explicitly kept Japanese below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- kept Japanese brand/art logos per project decisions (D5): the stylized `しおんの王` title logo (carries official English subtitle "The Flowers of Hard Blood."), the `マイコミ` publisher logo (carries "Mainichi Communications" beneath it), and traditional kanji on the shogi pieces themselves (`歩`, `香`, `桂`, `銀`, `金`, `角`, `飛`, `玉`, `と`, etc.) — board rank coordinates are redrawn as `a`–`i` to match Western shogi notation (`P-7f`, D10/D11);
- on the opening's four silhouette cards (`opb0b`–`opb3b`), the character portrait slides across from the left during the animation and slightly grazes the left edge at the very end of the slide, matching the original's animation;
- Shion's sketchbook uses horizontal centred lines instead of the original's vertical right-to-left columns (`docs/re/vwf.md`);
- Japanese `【Speaker】`, `『Quote』` (drawn as red `“ ”`), and `〔Note〕` (drawn as red `( )`) are the engine's intentional color markup;
- `ch01_002` intentionally displays `????????` on a dark screen as Shion wakes up in the dark;
- minor 1-line frame-timing drift between EN and JP mashed dialogue routes is normal when text lengths differ, as long as the EN frame itself renders cleanly;
- on `menu1..4` and `menub1..4`, the menu items sit left-aligned in the right-hand column beside Shion's portrait (with the pink `▶` cursor to their left), matching the original's column layout;
- match banners (`Game Start!`, `Check!`, etc.) animate by sliding horizontally across the board; a banner caught mid-slide on a gameplay tour sheet (`problems_max_2`) is normal (their centred alignment is verified in `banners_animf`).

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
