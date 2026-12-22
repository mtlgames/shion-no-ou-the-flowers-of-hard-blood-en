# Playtester brief - Shion no Ou: The Flowers of Hard Blood (NDS)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents, no rebuilding the ROM. The moment you find an issue, append its checklist line (format under
Report) to `SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole
report as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, a start state made on the same build, a goal and a turn budget.
  Stop at the goal or the budget, whichever comes first.
- `glossary.md` for names. The first 30 lines of `docs/synopsis.md` say who is who: Shion is mute and writes on a
  sketchbook; Ayumi is a boy who passes as a girl, so "she" is right when a character who doesn't know speaks of him.
- `work/playtest/starts/solutions.txt`: the written solution of each story match.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.
- Read long files in parts (offset/limit): a whole-file read may return a stub.

## The loop (`$SKILL` = what `python tools/skill.py` prints; run from the repo root)
```
python -X utf8 $SKILL/scripts/play.py SESSION --rom ROM --state START.dst --script tools/debug/winmatch.lua --wait 120   # once
python -X utf8 $SKILL/scripts/play.py SESSION a a a a a a a a a a a a --gap 114 --every 120      # dialogue: 12 pages, one sheet
python -X utf8 $SKILL/scripts/play.py SESSION x --wait 90                                        # one press, one shot
python -X utf8 $SKILL/scripts/play.py SESSION T256,440 --wait 90                                 # tap, pixels of the 512x768 shot
python -X utf8 $SKILL/scripts/play.py SESSION --back 1                                           # undo the last step
```
Each call prints PNG paths. Read them, then decide the next press. Never read a PNG in the same batch of tool calls as
the command that makes it.
- **Dialogue:** the 12-press call above shows each page finished once. Read every tile of every sheet. A page caught
  half typed is normal; when a page's end was never shown, `--back 1` and replay with `--every 60`. Pages with an arrow
  at the bottom right wait for A.
- **Before a match** a VS card shows Continue / Quit: a batch of A presses runs on into the match, which is harmless
  (A on the board only picks up a piece; B puts it down). Then press one step at a time.
- One to four presses per call on any screen that isn't dialogue. Stuck (same screen 3 calls in a row after different
  inputs): try B, start, then `--back`. Note it if a real player would get stuck too.

## Matches
Each story match is a set position to win. The first box describes it, X opens the menu (Resign, Take Back, Strength,
Options, Problem, Record, Back). Tap a piece (or one in hand, at the side), then its square; menu rows and buttons need
two taps: the first moves the cursor, the second confirms.
1. Try the solution from `solutions.txt` for at most 15 calls: play its moves and read every message, banner and hint
   (Y or the sketchbook gives a hint). Files run 9 to 1 from the left, ranks a to i from the top; `S-3b` = silver to
   file 3, rank b; `Sx` captures, `S*` drops, `+` promotes.
2. Not won by then: X > Resign > Yes, look at the menu that follows, then Quit. A cheat is on that makes any end of a
   story match, Quit included, continue the story as if you had won (without it, Quit returns to the title). Don't
   report the cheat itself, or a character speaking as if you had won.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence without the next page going on, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the
  option does (check by choosing it), a reply that doesn't follow from the line before, a speaker tag that doesn't match
  who is talking, a line that contradicts the picture.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

Not bugs: the Japanese logo `しおんの王` and the kanji on the shogi pieces (kept on purpose), honorifics (-san), moves
written `P-7f`, ▲/△ for Black/White, sketchbook text repeated in the box below it, the `マイコミ` publisher logo.

## Report
### Route
What you reached, steps used, last step number.
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading). Quote the line exactly. Report only what you would fix, not taste.
### Notes
Controls and screens learned, matches won or resigned, for the next playtester.
