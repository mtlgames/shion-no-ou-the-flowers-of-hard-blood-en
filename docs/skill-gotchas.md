# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `references/setup.md`: checking DeSmuME's GUI keyboard input from a script: `PrintWindow` returns a blank game area (capture the window's rect from the screen instead), and an Alt tap to win the foreground opens the menu bar.
- `references/emulator-qa.md`: DeSmuME QA fork JIT missed one-shot `L.on_exec` hooks on NitroMain function entries and ignored `arm9.r15` writes inside `registerexec(WaitVBlank)`; hooking every-frame WaitVBlank and writing `arm9.r14` redirected its `pop {r3, pc}` cleanly at full JIT speed (still use `--debugger` for the string viewer hook on `0x02017E88`).
- `references/platform-nds.md`: a font file the game loads whole into the heap at boot is a ready-made text bank: same size, same pointer, no arena patch. Check first that only the replaced renderer reads it. The "free" RAM above BSS was the heap itself.
- `references/platform-nds.md`: vertical text can live in the screen map alone (NSCR cells listed as right-to-left columns): the renderer writes rows as usual, so swapping the NSCR makes the box horizontal.
- `references/pipeline.md` (width gate): a "ruler" build (every string fills every row to its last allowed pixel, closing with a bar) plus a pixel compare of the frames against the font measures all boxes in one 30 s run, and catches clipping and arrows over text without reading shots by eye.
- `references/pipeline.md` (width gate): when matching dark ink in a frame, count extra dark pixels too: a black fade frame contains every glyph.
- `references/emulator-qa.md`: DeSmuME ignores a raw 512-byte `.sav` given to `--sav`; add the 122-byte `.dsv` footer (`tools/box_gate.py` writes one).
- `references/pipeline.md` (insert): strings the game copies and then patches at a fixed byte (a count digit) break when the encoding gets shorter: search for `strb` to a stack copy after each `strcpy`, and test the byte position in the built ROM.
- `references/graphics.md` (re-import): packing redrawn tiles into a new order breaks screens whose map the code writes by tile number. Compare the map in VRAM with the NSCR, or keep the tile order of any sheet with labels that change at run time.
- `references/graphics.md` (survey): a survey rendered through the screen maps misses labels that no map shows. List the inked tiles that no NSCR uses.
- `references/graphics.md` (palettes): to find the palette of a sheet without its own, draw it with every NCLR and compare with a screenshot: the right one differs by 0.
- `references/graphics.md` (re-import): when an edited screen shares tiles with one that has no recipe, never let the other one follow the edit: a bare background (the silhouette before its text fades in) gets pieces of the lettering. Keep it as it was, fail when tiles run out, and test that every screen without a recipe draws identically.
- `references/translation.md` §Review: `batches.py chapters` makes an empty chapter of a synopsis heading without `scripts:` and always exits 1 when menus or tutorial text are in script/. This repo skips such headings and has a `not story: GLOB ..` line (`tools/batches.py` `story()`).
- `references/platform-nds.md` (recon, checks): the DS menu title is UTF-16 in the banner (header 0x68, titles from +0x240, CRC-16 at +2), outside arm9.bin and every file, so a Shift-JIS scan and `jp_left.py --sjis` never see it. This game's was still Japanese after the translation phase. Put it on the survey list.
- `references/pipeline.md` (checks): pytest prints fixture values when a test fails; with a 32 MB ROM as fixture each failure costs about 10 s.
- `references/emulator-qa.md`: `textcover.py` matches `^TEXT ([0-9A-Fa-f]+)` with no `0x` prefix; logging `TEXT 0x021BBF48` parses as `0` and silently fails coverage. Always log `TEXT %08X`.
- `references/emulator-qa.md`: 6-tile 1x dual-screen NDS sheets (512x1152) paired EN|JP by `vqa.py` exceed 900 px wide so `vqa.py` skips zooming, making 8 px fonts unreadable at sheet scale; generate tour sheets at `--zoom 2` (2 dual-screen or 4 single-screen tiles per sheet).
