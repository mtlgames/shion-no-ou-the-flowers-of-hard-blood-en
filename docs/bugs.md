# Bugs

Reports from the phase 9 playtest (2026-12-22): 11 agent sessions on release candidate 1 (ROM sha1 `604bde4957ba`),
one per chapter plus VS mode/options/gallery (`modes`) and lessons/problems (`lessons`). Every chapter was played to its
last card, chapter 10 through the ending and the credits; nobody met a freeze, a blocker or leftover Japanese.
Evidence: `work/playtest/<session>/NNNN.png`, presses in `log.tsv` (gitignored). Reports of the same thing are one line.

Tick a line once it is fixed and checked again, or ruled on (KEPT, with the reason).

## Pictures and text drawing
- [x] ch01 0022, ch03 0037, ch04 0010, ch07 0007 and 0043, ch08 0030, ch09 0018 and 0057, ch10 0016 and 0047, modes 0020, lessons 0024 - promotion prompt: the piece icons cover the start of "Promote" and "Don't Promote" - fixed: the labels are "Promote" / "Don't", right of the icon (`pad` in `gfx/menus.json`); tour scene `match_promo`
- [x] ch01 0050, ch06 0060, ch09 0072 - To Be Continued: purple and black specks on both buttons - fixed: that screen shows the buttons with another palette, so the cleaned metal uses only the slots the original metal uses (`metal_palette()`); tour scene `next_buttons`
- [x] ch02 0025 - Options: smudges where the Japanese labels were painted out - fixed: tighter erase
- [x] modes 0001 - Options: outline pixels left above "Delete Save Data" - fixed: larger erase
- [x] modes 0005 - Options > Delete Save Data: tan specks on "Yes" / "No" - fixed: the recipe assumed the wrong palette (`option2`, not `option`)
- [x] modes 0009 - VS Mode setup: dark dashes left on the grey band - fixed: the band is rebuilt from the clean picture, darkened as the original does
- [x] modes 0050 - Lessons: a finished lesson is greyed only in part ("Game R") - fixed: the game greys the tiles at the label's place, so `kmenu` keeps its tile order (`LIVE` in `tools/gfx.py`); tour scene `tutorial_done`
- [x] ch05 0030 - Game Replay: the cursor frame covers the "C" and "l" of "Cancel" - fixed: "Exit" (D17)
- [x] ch06 0018 - match menu: the greyed "Take Back" is hard to read - KEPT: the original's own look for a disabled entry, pixel for pixel
- [x] ch03 0055 - after Resign > No the two last-move lines are gone - KEPT: the original does the same (replayed on the Japanese ROM)

## Shogi notation
- [x] modes 0016, 0017 and 0034 - an unmarked drop reads as a normal move ("13 P-2f") - fixed: the match screen, game record and hint mark every drop `*` and every capture `x` (D16)
- [x] lessons 0044 - "▲S-5b is mate." is a drop without `*` - KEPT: written solutions and lessons keep the marks of the original (D16); the lesson now says that a match marks every one
- [x] modes 0050 - the Game Records lesson teaches "(right)", the match shows the starting square - fixed: the lesson says so
- [x] modes 0036 - "Pawns:5" has no space - fixed: "Pawns 5" (the game writes the digit at a fixed place, so there is room for one character)

## Wording
- [x] ch01 0031 - "Back" goes on with the story after a won match - KEPT: the original says もどる
- [x] ch01 0046 - "I don't know, and I'm at a loss." is stiff - fixed: "I don't know, and I don't know what to do."
- [x] ch02 0007, ch06 0011 - "(Giggles away)" - fixed: "(Giggles)", all 13 lines
- [x] ch02 0036 - "Let's go, too!" - fixed: "We should go, too!"
- [x] ch03 0025 - "Shinji went back into the mansion" - fixed: "went into"
- [x] ch03 0029 - "You'll never get a girl like that" is ambiguous - fixed: "Girls won't like you if you're like that"
- [x] ch05 0065 - "...Haah." - fixed: "...Sigh.", all 7 lines
- [x] ch06 0047 - "after all" twice in a row - fixed
- [x] ch07 0006 and 0020, ch09 0007 - "your senior pupil" reads as Shion's own pupil - fixed: "senior fellow pupil", glossary too
- [x] ch07 0051 - "I'm going for first place! ...If I may!" - fixed: "I'm going to win it all! ...I hope!", and the same phrase in chapters 8 and 9
- [x] ch07 0052 - several pieces are "it" - fixed: "them" / "they"
- [x] ch09 0043 - "Trust a young lady of her standing." - fixed: "Just what you'd expect of a young lady of her standing."
- [x] ch10 0059 - "in the room" - fixed: "in our room" (Sachiko is talking to her husband)
- [x] ch10 0069 - credits: "Assistants" over one name - fixed: "Assistant"
- [x] ch10 0070 - credits: "In Cooperation With" / "Supervision" read as one phrase - fixed: "Production Support" / "Supervision"; the original has the two headings in a row as well
- [x] modes 0055 - "Resignation." doesn't say who won - KEPT: the original says only 投了です
- [x] lessons 0009, 0017, 0033, 0040 - lesson headings differ from the menu - fixed: the headings use the menu's names
- [x] lessons 0022 - "Dropping" opens "Dropping Pieces in Hand" - KEPT: it starts with the menu's word, and the lesson needs the glossary's "pieces in hand"
- [x] lessons 0038 and 0039 - headings split over two lines - fixed
- [x] lessons 0019 - line breaks early at a dash - fixed: commas

## Seen, not reported as bugs
- [x] modes 0052 to 0055 - a watched six-piece game stood still for about 105 seconds before the resignation - KEPT: the game's own move search (98% of samples in `0x02003xxx`, code the patch doesn't touch)
- [x] ch01, ch05, ch08, ch10, lessons - Y gives no hint in story matches and problems - KEPT: the screen offers only "X Menu" there; hints belong to VS mode
