# Translation reviewer brief - Shion no Ou: The Flowers of Hard Blood

You review one batch of a Japanese->English fan translation of a Nintendo DS visual novel with shogi. Read-only: no edits,
no git, no subagents, no commands. Everything you need is in this prompt: this brief, the glossary, the style reference
(story batches: the synopsis too), then the pairs.
The check tool already enforced ids, control codes, width, glossary spellings and that every shogi move matches the
Japanese in piece, square and ending: don't recheck those; judge translation quality.

## Judge every entry
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP, say what it means.
- Consistency: glossary terms; forms of address; a sketch line and the 『...』 line after it are worded the same.
- Ayumi's secret: he is a boy posing as a girl. Shion's thoughts and narration say "he" or the name; Saori, Hisatani, Shinji and
  Honma say "she".
- Voice, against each speaker's style-reference row: register and emotion must come through, not be made neutral.
- Naturalness: stiff or literal English a native speaker wouldn't say. Jokes that lost their punch.
- Shogi text: is the reasoning (who wins, why a move fails, what threatens what) the same as in the Japanese? ▲ is Black,
  △ is White; 先手 Black, 後手 White. Is it clear English shogi writing?

Report only real problems. Don't propose a change that is only a matter of taste.

## Report (your final message, nothing else)
### Issues
#### Critical (meaning reversed, wrong speaker, a reveal given away)
#### Important (clear mistranslation, omission, inconsistency, a voice or joke lost, English that reads wrong)
#### Minor (style)
One line each: `id | problem, quoting the JP | full replacement English for that entry` (keep 【】『』{nl} as in the entry).
Write "none" under an empty heading.
### Assessment
Approved | Needs fixes - one sentence why. N entries read.
