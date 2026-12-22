# Translator brief - Shion no Ou: The Flowers of Hard Blood (Nintendo DS, 2008)

You translate part of the Japanese script into English for a fan patch. The game is a visual novel with shogi matches: a
gentle mystery around Shion, a mute middle-school girl who plays professional shogi and talks through a sketchbook. The
same card also holds a shogi tutorial and 86 shogi problems.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself, reading and thinking about each line; do not dispatch subagents, do not script the
translation. Read files over ~4 KB in parts (Read with offset/limit, about 40 lines); a whole read comes back cut.

## Read first
1. `docs/style-reference.md` - who is speaking, character voices, forms of address, fixed gestures, example pairs.
2. `glossary.md` - rulings, style rules, names, terms and the move notation. Binding.
3. Story batches: `docs/synopsis.md` - plot, who is who, the late reveals. Don't give a reveal away early (Ayumi is a boy:
   some characters never learn it; Suzuki's lines stay harmless until chapter 10).

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. Lines are in story order. The speaker column says who talks:
a name, "(X goes on)", "(narration or Shion's thought)", "(Shion's sketchbook)". `{nl}` is a line break in the box; the
Japanese breaks mid-sentence, so read the line as a whole.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order.
- The build wraps the lines. Write `{nl}` only after a speaker tag, or where the text itself needs a break (a list, a
  heading, two separate statements). Never to make a line fit.
- Copy the tag as `【Shion Yasuoka】{nl}` + text. Keep every 【】 『』 〔〕 (they switch the text colour).
- Characters: ASCII, plus — ♡ ♪ ▲ △ → ← × ○ ■ ★ é where the Japanese has them. Straight quotes, `...` for ……/…/・・・.
  A line that is only 「……………………」 after the tag is `...`.
- Never write Japanese, a tab inside a line, or an empty English.

## Boxes (the check measures the pixels)
| Box | Room |
|---|---|
| story | 240 px x 11 rows: about 45 characters a row. Keep a message under ~4 rows |
| sketch_story, sketch_menu, sketch_match, sketch_hint, save | 128 px x 5 rows, centred: under ~45 characters reads best |
| tutorial | 128 px x 11 rows (lower rows shorter). Several entries share one page: keep each short, about the Japanese length |
| tutorial_wide | 240 px x 11 rows, also shared by several entries |
| problem_desc, problem_sol | 240 px x 11 rows, the last 222 px |

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK. It also
compares every shogi move with the Japanese. Dry-run a line: `python -X utf8 tools/batches.py fit "text" --box story`.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Natural spoken English with contractions. Not word for word: 仕方ない is not always "it can't be helped", さすが not
  always "as expected", 頑張って not always "do your best".
- Keep the speaker audible (docs/style-reference.md): a line any speaker could have said is a mistake.
- Names and terms exactly as in the glossary, never abbreviated. Honorifics stay, Western name order.
- Drop the Japanese habit of repeating dots: one `...` where the pause matters, none where it's only typography.
- Gestures in parentheses use the fixed English in the style reference.
- Shogi problems: clear and brisk, like a newspaper shogi column. Tutorial: a friendly teacher (Saori or Ayumi explains;
  polite, simple words), second person, for someone who has never played.

## Consistency
Never edit `glossary.md`, `script/` or `tools/`. For a recurring term not in the glossary, pick a form, use it
consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
