# Text Engine, Encoding, Pointers, and Regions

## Encoding & `data/FONT.DAT` (verified)
- **Encoding:** Standard **Shift-JIS (CP932)**, null-terminated C strings inside `arm9.bin`.
- **Font file:** `data/FONT.DAT` (249,288 bytes = `7,332 × 34` bytes, exact).
  - Each 34-byte record: `u16be sjis_code` + `32 bytes` 16×16 1bpp bitmap (2 bytes per row, MSB = leftmost pixel).
  - Sorted strictly ascending from `0x8140` (`　`) to `0xEAFC`, no duplicates, **no codes `< 0x8000`**.
  - Includes fullwidth ASCII `0x824F`..`0x829A` (75 entries: `０`–`９`, `Ａ`–`Ｚ`, `ａ`–`ｚ`), symbols `0x8140`–`0x81AC` (108 entries), hiragana/nums/latin `0x8240`–`0x82FF` (188 entries), katakana/greek/cyrillic `0x8340`–`0x83FF` (188 entries).
- **Verified** by decoding known glyphs (`0x8141` `、`, `0x8260` `Ａ`, `0x8281` `ａ`, `0x82A0` `あ`) as ASCII art and matching `0x1CA4` (`7,332`) in the renderer loop at `0x02017DAC`.

## Text Renderer (verified by capstone disassembly)
- **Main entry:** `0x02017E88` (wrapper `0x02017E40` with 8 BL callers; direct `0x02017E88` has 22 BL callers).
  - `r2`: column width in 16×16 cells (`0x0F` = 15 cells / 240 px for main dialogue; `8` = 128 px for narrow prompts/`sysmes`; `5` = 80 px for small popup/label).
- **Character loop (`0x02017EE0..0x020181E8`):**
  - Calls `is_sjis_lead(byte)` at `0x020124B8` (`0x81..0x9F` or `0xE0..0xFC`).
  - If Shift-JIS lead: checks kinsoku wrap at column edge for `、`, `。`, `？`, `）`, `」` (`0x02158D54..0x02158D64`), then calls `0x02017D10(b0, b1, textwin_obj, slot, color)`. Advances `src += 2`, `col += 1`.
  - Else if `byte == 0x2A` (`*`): **newline** (`if col != 0: row += 1; col = 0; src += 1`).
  - Else (non-SJIS, non-`*` byte): calls fallback `0x02017B54(b0, b1, textwin_obj, slot, color)` AND **advances `src += 2`**! `0x02017B54` only renders ASCII digits `0`–`9` using helper `0x02017AAC` (draws two 8×16 1bpp digits side-by-side in one 16×16 cell).
  - **Done in phase 5: see [vwf.md](vwf.md)** for the replacement renderer. What follows describes the original. English cannot use plain 1-byte ASCII with the unmodified renderer (it reads 2 bytes per step and ignores non-digits). We should hook `0x02017E88` / `0x02017D10` to add a **VWF (proportional 1-byte ASCII)** renderer writing straight into the 8bpp `textwin` tile canvas (`textwin->+0x04->+0x14`), which is trivial (`8×8` tiles, 1 byte/pixel, row stride `0x800` = 32 tiles, 16×16 glyph = 2×2 tiles at `+0x00`, `+0x40`, `+0x800`, `+0x840`).
- **Glyph blit (`0x02017D10` → `0x02017C5C`):**
  - Linearly scans `FONT.DAT` (`0..0x1CA3`, stride `0x22`) matching `(b0, b1)`.
  - Clamps rows at `r6 >= 0x16` (22 tiles = 11 rows of 16 px, matching `data/textwin.NCGR`'s 256×176 size).
  - Blits 4 quadrants of 8×8 pixels into the 8bpp tile buffer using color byte `color` (`0` = transparent/bg).

## Control Codes & Markup (verified from disassembly + full string scan)
- `*` (`0x2A`): line break (2,769 strings contain `*`).
- `【` (`0x8179`) .. `】` (`0x817A`): speaker tag — sets `color = 3` and disables typewriter delay (`sl = 0` when `[0x022310CC] != 0`) until `】`.
- `『` (`0x8177`) .. `』` (`0x8178`): sets `color = 0x2A` until `』` (used for choices/dialogue quotes).
- `〔` (`0x816C`) .. `〕` (`0x816D`): sets `color = 0x2A` until `〕`.
- `\t` (`0x09`): occurs rarely (control char scan across ARM9 found only `0x09` below `0x20`).
- `%s`: format specifier in `先手*%s`, `後手*%s`, `下手*%s`, `上手*%s` (`0x15B6D0..0x15B6E8`).
- Fullwidth space `\u3000` (`0x8140`): used as leading indent / blank line (e.g., `　*ココアを`, `　*詰みです`) — preserve or intentionally replace in Phase 4/6.
- `｜` (`0x8162`): used instead of `ー` (`0x815B`) in 3 UI strings (`コ｜ス`, `デ｜タ`) and 2 story strings (likely typo/author quirk; renderer is horizontal).

## Kinsoku Table (do NOT translate!)
- `0x158D48..0x158D70`: 11 separate null-terminated 2-byte strings: `【`, `『`, `〔`, `、`, `。`, `？`, `）`, `」`, `】`, `』`, `〕`. Referenced by `0x0201821C..0x02018248` in `0x02017E88` for color/delay/wrap checks. If English uses ASCII `[`/`]`/`"`/`(`, update or handle them in the VWF hook rather than overwriting these Shift-JIS constants blindly.

## Text Regions & Pointers (verified)
All pointers are **4-byte little-endian ARM9 virtual addresses** (`0x02xxxxxx`).

| Region | ARM9 Range | Count | Size | Pointer Mechanism | Notes |
|---|---|---|---|---|---|
| **1. UI / System / Save / Result** | `0x150FC8..0x15BCC7` | 29 live strings + 5 `data` kifu entries (`script/ui.json`) | ~1 KB | Individual literal pool ptrs (`0x01630C..0x0294A4`) | Includes save error/delete prompts, furigoma (`0x1595B0..0x15964F` — check `０` digit slot in Phase 5), turn/strength/checkmate/resign/sennichite/result strings, `先手*%s` etc., and two copies of `将棋の強さを設定してください` (`0x159664`, `0x15BCA8`). `0x150FC8..0x15103F` and `0x1593A8..0x15948B` (4-byte stride `strcmp` table at `0x02023F14`) are kifu notation tables (`data`, do not translate). |
| **2. Tutorial (将棋入門講座)** | `0x1B50A0..0x1BA07C` | 436 chunks: **386 JP** + **50 `data`** (`script/tutorial.json`) | 20,444 B | 4-aligned literal pool ptrs in `0x135B20..0x13CC48` | **0 unreferenced**, 1 ptr per chunk, all 4-aligned. 50 non-JP chunks (`kmenu`, `koma`, `kouza%d`, `k%dtext`, `kkachi`, `kkachi2`, and `kouza.c` assertions) marked `status: "data"`. Fixed end from `0x1BA078` → `0x1BA07C` (last string `0x1BA050..0x1BA079`). Contains 6 JP lines with even-length ASCII digits (`40`, `18`, `81`, `24`). |
| **3. Main Story Dialogue** | `0x1BBF1C..0x1D8A0C` | **2,648 chunks** across 11 clusters (`script/story_ch01..10.json`, `story_finale.json`) | 117,488 B | 4-aligned literal pool ptrs in `0x13E248..0x14A768` | **0 unreferenced**, 1 ptr per chunk, all 4-aligned. Clusters: ch01 (235), ch02 (257), ch03 (251), ch04 (272), ch05 (267), ch06 (255), ch07 (264), ch08 (263), ch09 (277), ch10 (287), finale (20). Includes 45 punctuation-only `……………………` lines (kept `status: "todo"`). Only 1-byte code is `*` (`{nl}`). |
| **4. Shogi Problem Table** | `0x1D8A0C..0x1E9014` | **86 records** × `0x30C` = 172 strings (`script/problems.json`) | 67,080 B (`0x10608`) | Base ptr `0x021D8A0C` at 6 sites (`0x01554C`, `0x01D7CC`, `0x0217C0`, `0x027CD4`, `0x13DB78`, `0x13DD04`) | Fixed-stride array; `s1`/`s2` max `0x13F` (319) usable bytes + NUL inside `0x140` slot, 0 non-zero bytes after NUL, only 1-byte code is `*` (`{nl}`). |
| *(Dead debug tags)* Shogi AI tags | `0x161340..0x1B4FA4` | 38 `[...]` tags | <1 KB | Literal pool ptrs in `0x03D6D4..0x135218` | **Verified dead** (`DebugPrint` compiled out to no-op; `r0` immediately overwritten after `ldr r0, =str`, e.g. `0x0203D170`, `0x0203DED4`, `0x0203FFDC`, `0x02130B04`, `0x02134B90`). Excluded from extraction (`DEAD_AI_DEBUG_TAG_ADDRS` in `tests/test_extract.py`). |

## Table Codec & Extraction Coverage (verified, Phase 4)
- **`tbl/jp.tbl`**: generated from `data/FONT.DAT` (6,953 unique CP932 glyphs; 370 non-CP932 slots skipped; 9 duplicate IBM symbol mappings commented so `tbl.py` preserves exact bytes via `[XX][YY]`), plus printable ASCII `0x20..0x7E`, `00={end}`, `2A={nl}`, `09={tab}`.
- **Glyph coverage:** all **1,108** unique 2-byte Shift-JIS codes used across Tutorial + Story + Problems exist in `data/FONT.DAT` (0 missing, 0 duplicate mappings used).
- **Roundtrip & coverage:** `tests/test_extract.py` verifies `tbl.encode(entry["jp"]) == raw` byte-identically for all **3,290** entries, zero `[XX]` escapes in translatable text, zero unexplained non-zero gaps inside R2/R3/R4, all pointer slots match their target addresses, zero unextracted pointer-targeted JP strings in `arm9.bin`, zero unreferenced JP strings in `0x158000..0x1BBF1C`, and 0 hits of 3+ consecutive hiragana in `arm7.bin`.

### Problem Table Struct (`0x1D8A0C`, stride `0x30C` = 780 B, 86 entries)
- `+0x000` (4 B): header metadata (e.g., `05 0B 01 36`)
- `+0x004` (`0x140` = 320 B): `s1` — problem description (null-terminated Shift-JIS; max used **288 B**)
- `+0x144` (`0x140` = 320 B): `s2` — solution / commentary (null-terminated Shift-JIS; max used **312 B**)
- `+0x284` (`0x88` = 136 B): binary board piece list (`col, row, piece_code` triples, null-terminated) + hand/extra metadata.
- **Since phase 5** a field holds `03` + a bank offset, so its English has no byte limit ([vwf.md](vwf.md)). In the original: because each text field is a **fixed 320-byte buffer** inside a stride-`0x30C` struct, 1-byte English fits comfortably in 320 chars (max JP is 312 B = ~156 JP chars). Do NOT overflow `+0x140` bytes per field without repointing/widening the struct.

## ARM7 Note
- ARM7 (`159,160 B`) shows 0 hits of 3+ consecutive Shift-JIS hiragana (`0x82 0x9F..F1`); no Japanese text is present on ARM7.
