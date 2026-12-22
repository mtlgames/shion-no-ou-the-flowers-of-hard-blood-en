# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started. Phase 3 (Identity build) passed 2026-12-22.
- **Done:**
  - Phase 0 (Setup): repo wired (`rom.sha1`, DeSmuME qa-5, xdelta3), `tools/setup_check.py` passes, identity build `build/shion-no-ou_en.nds` byte-identical to dump (`tests/test_identity.py`).
  - Phase 1 (Research and recon): documented in `docs/re/README.md`, `docs/re/rom-and-memory.md`, `docs/re/text.md`, and `docs/re/graphics.md`.
    - ARM9 is **uncompressed** (2,003,896 B, `0x02000000..0x021E93B8`, BSS `0x021E9040..0x022CEF80`), 0 overlays.
    - **No nested archives, no compressed NCGR/NCLR/NSCR files** (1,148 flat files under `data/`).
    - **Text:** Shift-JIS (CP932), null-terminated inside `arm9.bin`: ~31 live UI/save/result strings (`0x150FC8..0x15BCB0`), 436 tutorial chunks (`0x1B50A0..0x1BA078`, 0 unreferenced), 2,648 story dialogue chunks (`0x1BBF1C..0x1D8A0C`, 0 unreferenced), and **86 fixed-stride `0x30C` problem records** (`0x1D8A0C..0x1E9014`, base ptr `0x021D8A0C` at 6 sites, 0/86 decode errors). Also ~38 `[...]` AI debug tags in `0x161340..0x1B4F94` to confirm in Phase 4.
    - **Font & renderer:** `data/FONT.DAT` (249,288 B = `7,332 × 34` B, sorted `0x8140..0xEAFC`, 16×16 1bpp). Main renderer `0x02017E88` (wrapper `0x02017E40`) renders into 8bpp `textwin` (`0x02230D58`, 256×176); `*` = newline, `【】` = color 3 + instant, `『』`/`〔〕` = color `0x2A`, kinsoku table at `0x158D48..0x158D70`. Non-SJIS non-`*` path (`0x02017B54`) only draws digits `0`–`9` and advances `src += 2` — Phase 5 should hook `0x02017E88`/`0x02017D10` for 1-byte VWF ASCII.
    - **Free space:** 2,728,924 B (2.60 MB) pure `0xFF` ROM tail (`0x1D65C24..0x2000000`); ~708 KB candidate RAM above ARM9 BSS (`0x022CEF80..0x02380000`, needs resident autoload block + write-watch verification).
    - **Graphics survey:** all 154 non-`bgXXchYY` NCGRs, 37 multi-NSCR variants, all 5 NCER sprite sheets (`stuff`, `optcur`, `mentucur`, `times`, `koma`), and all 43 `bg00..bg42` CGs rendered and visually inspected, plus `ocr_jp.py` backstop (99/188 flagged, all accounted for in `docs/re/graphics.md`). Caught `stuff.NCGR` (77-cell credits), `koma.NCGR` cells #46–#50, `optcur.NCGR` toggles, `kifutext.NCGR` kifu font, and story CGs `bg19`/`bg19w`, `bg25`/`bg25w`, `bg42`/`bg42w`.
  - Phase 2 (Debug tool): built `tools/debug/warp.lua`, `tools/debug/scenes.tsv`, `tools/debug/save.py`, and `tools/debug/save_layout.md`.
    - `scene_states.py regen` passed **30/30** (28 cold-boot scenes with `.dst` states & proof shots in `work/states/`: `opening`, `title`, `main_menu`, `story_ch1..ch10`, `story_ch1_match`, `story_ch10_match`, `story_finale`, `ending`, `credits`, `tutorial_menu`, `tutorial_rule`, `tutorial_practice`, `problems_beg`, `problems_adv`, `gallery_menu`, `vs_select`, `player_card`, `vs_mode`, `option`, plus 2 checksum-verified edited `.dsv` saves).
    - **Save format verified** against game-written 634 B DeSmuME `.dsv` (512 B EEPROM + 122 B footer): magic `0x12345678` at `+0x1E8`, additive 32-bit word sum at `+0x1EC`.
    - **String viewer verified** (`--debugger --var "VIEW_ADDR=0x021BBF48"` / `VIEW_LIST={...}`): swaps `arm9.r1` at `0x02017E88`, logs `TEXT 0x...`, and renders inside the game's own text box.
  - Phase 3 (Identity build): verified `build.py` produces `build/shion-no-ou_en.nds` byte-identical to the dump (33,554,432 B, SHA-1 `16fc8d13e19c6130c1b2c7ce21f55ac51cf1ecbc`); `tools/ndsrom.py` printed `identical`, `python -X utf8 -m pytest -q tests/test_identity.py` passed (`1 passed`), and `emu.py --smoke` passed (`smoke ok: final frame has content`). No nested archives or compressed NCGR/NCLR/NSCR files exist (Phase 1).
- **Next:** phase 4 (Extract all 4 text regions + roundtrip tests + `batches.py check`). Still to verify in Phase 6: runtime palette matching for the 11 shared NCGR sheets (note: `NCLR` `PLTT` chunk size offset is `idx+4`, not `idx+16`; PPU dumps already captured cleanly in `work/qa/ppu_dumps/`).
- **Open bugs:** none.
- **Waiting on the user:**
  - Non-blocking (defaults in use): keep the stylized `しおんの王` logo (already has official English subtitle "The Flowers of Hard Blood.") or redraw it? (Default: keep stylized logo, translate copyright line.)
  - Non-blocking (defaults in use): keep the `マイコミ` publisher logo (`mycom.NCGR`) as-is or add "Mainichi Communications"? (Default: keep logo or add subtitle.)
  - Non-blocking (defaults in use): keep traditional kanji on shogi pieces (`koma.NCGR`, `banw.NCGR`, `bg41.NCGR`) and board rank kanji (`ban1/ban2.NSCR`)? (Default: keep piece kanji as standard in English shogi.)
