# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [rom-and-memory.md](rom-and-memory.md) | Header, ARM9 layout, autoloads, free space, NitroFS asset formats | verified |
| [text.md](text.md) | Shift-JIS encoding, `FONT.DAT`, text renderer, control codes, all 4 text regions & pointers | verified; describes the original engine |
| [vwf.md](vwf.md) | The English text engine: bank in `FONT.DAT`, renderer, encoding, boxes, strings the game edits | verified by `tests/test_insert.py` and `tools/box_gate.py` |
| [graphics.md](graphics.md) | Complete Phase 1 graphics-text survey (NCGR/NSCR/NCER + BG CGs) | verified by full render + visual inspection |
| [../../tools/debug/save_layout.md](../../tools/debug/save_layout.md) | 512 B EEPROM save layout, magic, additive word checksum, story case chapter map | verified against game-written `.dsv` |
