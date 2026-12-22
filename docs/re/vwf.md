# The English text engine

`patch/text.s` (renderer), `tools/vwf.py` (font, wrap, encoder, bank), `tools/insert.py` (puts them in the ROM),
`tools/pages.py` (which box each string is drawn in). **Verified** by `tests/test_insert.py` and `tools/box_gate.py`.

## Where things go
- **No RAM is reserved.** The game loads `data/FONT.DAT` (249,288 B) into the heap once at boot and keeps it; its pointer
  is `[0x02230D2C]`, and only the old renderer read it. The build replaces that file, at the same size, with a **bank**:

  | offset | content |
  |---|---|
  | `0x0000` | u16: number of 16x16 records (over the unused widths of codes 0-1) |
  | `0x0000 + code` | advance of each one-byte character |
  | `0x0100 + code * 32` | its glyph, 16 big-endian rows |
  | `0x2100` | the 16x16 glyphs still used by Japanese text: u16 little-endian code + 32 bytes |
  | after them | the strings, NUL-terminated, equal ones stored once |

- **Pointers:** a slot holds `0x0C000000 + offset` for a string in the bank, else an ordinary ARM9 address.
- **Shogi problems** have fixed 320-byte fields and no pointers: the field holds `03` + a 24-bit bank offset. The 319-byte
  limit is gone.
- **Overflow** goes to the old story text's range in the ARM9 (`0x021BBF1C..0x021D8A0C`): about 366 KB in total. The
  Japanese takes 191 KB in this encoding.
- **Code** sits in the old renderer's own space: `0x02017AAC..0x02017E40` and `0x02017E88..0x0201824C`.

## Encoding
One byte per character: ASCII, then `A1`-`BA` (`fonts/vwf_extra.txt`). `0x2A` is still the line break, so a printed
asterisk is `A7` (write `*` in the script; `{nl}` is the break). Double-byte codes still draw the 16x16 glyph, except
full-width digits, which use the proportional ones (the game writes them itself, below).
- `【】`: speaker tag, blue and instant. `『』`: red, drawn as “ ”. `〔〕`: red parentheses. Keep them in the English.

## Renderer
`TextDraw 0x02017E88(r0 = first row, r1 = string, r2 = cells per row, r3 = 1 hanging / 0 not, [sp] = delay in ms,
[sp+4] = colour, [sp+8] = screen to refresh)` returns the next free row. Row 0 clears the canvas. The canvas (`textwin`)
is a sheet of 16x16 cells, 16 per line and 11 rows; each screen's NSCR says where the cells appear. Changed:
- a 5-cell box is drawn 8 cells wide, and lines of a non-hanging box are centred;
- a hanging message that would pass row 11 starts a new page, after a tap;
- it waits after every second letter, so a line takes about as long as the Japanese.

Wrapping is done by the build (`vwf.fit`): the renderer only follows `*`. Boxes and limits: `docs/boxes.tsv`.

## Screens
| Routine (string) | Box |
|---|---|
| `0x0213D420` (r0) | story, 15 cells; leaves a blank row after each message; row counter `0x022C9D80` |
| `0x0213D4A8` (r0) | sketchbook in the story |
| `0x0201959C` (r0) | sketchbook in a match |
| `0x02017E40` (r0) | sketchbook on menus and on the hint screen (`0x020249B0..0x02024BB8`) |
| `0x02135C48`, `0x02135CB4` (r0) | tutorial beside the teacher (8 cells), full width (15); row counter `0x022C894C` |
| `0x02018318(1, 2, 3)` | save errors, map `errmes.NSCR` |
| `0x02019450` (r0) | shogi problem text on the top screen; `s1` and `s2` |

- **The sketchbook was vertical.** `shion35/45/55.NSCR` mapped the cells as columns of 5 characters, right to left. The
  build replaces all three with `errmes.NSCR`, the horizontal 8x5 box of the save errors.
- **Tutorial box** (`k1text`, `k3text`) steps right on rows 8-10, around the teacher.
- Messages that share a page are added up by the build (`page` in `script/`, from `tools/pages.py`).

## Strings the game edits
- **Furigoma** (`ui_1595b0`, `_1595d8`, `_159600`, `_159628`): copied to a stack buffer, then the pawn count is written
  into byte 7, the second half of a full-width digit. English needs exactly 6 one-byte characters, then `０`, and at most
  39 bytes: `Pawns ０`. The build checks it.
- **Hint** (`ui_15b6d0`, `d8`, `e0`, `e8`): `sprintf` into 32 bytes with the move's name; at most 14 bytes with the `%s`.
- **Move names** come from `0x0201B244`. The hint screen's call (`0x02024AC8`) goes through a converter:
  `７六歩` -> `P-7f`, `成` -> `+`, `不成` -> `=`, and `右左上引寄直` as a word on a second line. `x` (takes) and `*` (drops)
  come from the move's record (layout under Move list), because the Japanese only writes `同` and `打` now and then.
  The other caller (`0x0201DF6C`) compares names with the opening book and must keep the Japanese.

## Test builds
`build.py --marker` (every string shows its id), `--ruler` (every row filled to its last pixel), `--qa ID=TEXT`.
`tools/box_gate.py` boots the ruler build and compares the frames with the font, pixel by pixel.
`tools/debug/solution.lua` shows a problem's solution without solving it.

## Move list
The match screen and the game record draw moves from tiles of `kifutext`. The Japanese names stay in RAM, because the
opening book is compared with them; `moverow` and `movelast` in `patch/text.s` convert them while drawing.
- `P-7f`, `Sx3c`, `B*5e`, `+` promotes, `=` does not. Where the Japanese adds 右左上引寄直, the row shows the square the
  piece came from (`G6i-5h`), at most 8 columns.
- Names: `0x0223DE94`, 20 bytes each. Moves: `0x022440D4`, 32 bytes each: from file, from rank, to file, to rank, counted
  from 1; a drop has from file 0. Byte 7 is the piece taken, 0 for none; the word at 8 points to the move before. The
  hint's move at `0x02235A18` has the same layout.
- `move_words()` in `tools/insert.py` patches the Black/White labels and moves the Resign and Repetition tiles.
- Tested by `test_move_list_row`; seen in game in a watched match and its record.
