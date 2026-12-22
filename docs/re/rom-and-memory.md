# ROM Layout, Memory Map, and Asset Formats

Dump: `rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds` (SHA-1 in `rom.sha1`).
Prior work: web search found no existing English translation patch, public RE notes, or extraction tools for this game.

## Cartridge Header (verified via `ndspy`)
- **Title:** `SHION DS`
- **Game code:** `YYNJ` (`NTR-P-YYNJ`)
- **Developer code:** `H6` (Mainichi Communications / マイコミ)
- **ROM size:** `0x2000000` (33,554,432 bytes / 32 MB), capacity field `8`
- **Used ROM size (header `+0x80`):** `0x1D65C24` (30,825,508 bytes)
- **Header CRC-16 (`+0x15E`):** `0x96E4` (38,628) — must be preserved by `tools/ndsrom.py` `save(rom, orig)` for flashcarts.
- **ARM9 overlays:** 0; **ARM7 overlays:** 0.
- **ARM7:** 159,160 bytes, RAM base `0x02380000`.

## ARM9 Binary Layout (verified via `ndspy` + capstone disassembly)
- **File size:** `0x1E93B8` (2,003,896 bytes), **uncompressed** (`comp_static_end = 0x00000000`).
- **RAM address:** `0x02000000`..`0x021E93B8`, entry point `0x02000800`.
- **Module params (`2106C0DE`):** at `arm9+0xBBC` (SDK `0x04017531`):
  - `autoload_list_start`: `0x021E93A0`
  - `autoload_list_end`: `0x021E93B8`
  - `autoload_start`: `0x021E9040`
  - `bss_start`: `0x021E9040`
  - `bss_end`: `0x022CEF80` (941,888 bytes of BSS)
- **Autoload entries (2):**
  - ITCM `0x01FF8000`, size `0x300` (768 B), bss `0x0`
  - DTCM `0x027E0000`, size `0x60` (96 B), bss `0x20` (32 B)
- **Code/data map inside `arm9.bin`:**
  - `0x000000..0x150000`: ARM code and literal pools (text pointer pools sit primarily in `0x134000..0x14C000`, plus UI pools in `0x01554C..0x0294A4`).
  - `0x150FC8..0x15BCBC`: live UI, kifu, error, save-erase, and result strings (Shift-JIS), plus filename strings (`0x158A34..0x158B90`) and kinsoku punctuation (`0x158D48..0x158D70`).
  - `0x159000..0x1B5000`: shogi AI C source debug/assertion strings (`chuban.c`, `eval.c`, `joban99.c`, `kanren.c`, `sashiten.c`, `tesuji.c`, `toriaival.c`, `ttsume.c`). **Verified** as real code-referenced strings (e.g. `[打ち歩詰め]`, `[詰み]`, `[=>王手延長]`), likely debug-log output — confirm in Phase 4/5 whether any reach the player.
  - `0x1B50A0..0x1BA078`: Tutorial script (将棋入門講座), 436 null-terminated chunks.
  - `0x1BA078..0x1BBF1C`: asset filename strings (`k2text`, `logo2`, `wasu%02d`, `bg%02d`, `tmenu`, etc.) and non-text data (0 Japanese strings).
  - `0x1BBF1C..0x1D8A0C`: Main story dialogue script, 2,648 null-terminated chunks.
  - `0x1D8A0C..0x1E9014`: Shogi problem table (86 fixed records × `0x30C` bytes = `0x10608` bytes).
  - `0x1E9014..0x1E93B8`: 932 bytes of crt0/autoload data and footer.

## Free Space (verified)
- **ROM tail padding:** `0x1D65C24..0x2000000` — **2,728,924 bytes (2.60 MB)** of pure `0xFF`. Verified all `0xFF`.
- **Main RAM above ARM9 BSS is not free:** `0x022CEF80..0x02380000` (~708 KB) is the game's heap, all of it. English text and font reuse the heap buffer that `FONT.DAT` is loaded into instead ([vwf.md](vwf.md)).
- **No large `0x00`/`0xFF` gaps in ARM9** (largest zero run is 351 bytes at `0x1561FD`).

## NitroFS Layout (`data/`, 1,148 files, zero subdirectories, zero nested archives)
Verified via `ndspy`:
- `.ncgr` (388 files, 16,930,224 B): standard uncompressed Nitro `RGCN` (`RAHC` chunk, **8bpp**, `tiled=0`). **0 compressed NCGR/NCLR/NSCR files.**
- `.nscr` (424 files, 712,096 B): standard uncompressed Nitro `RCSN` (`NRCS` chunk).
- `.nclr` (303 files, 167,256 B): standard uncompressed Nitro `RLCN` (`TTLP` chunk).
- `.ncer` (5 files, 4,987 B): standard Nitro `RECN` (`KBEC` chunk): `koma`, `mentucur`, `optcur`, `stuff`, `times`.
- `.jsx` (25 files, 2,856,960 B): `Jouseki.Ext.V3..` shogi opening book / joseki databases (`2mai`, `4mai`, `6mai`, `ch00g..ch07s`, `hikyou`, `hisha`, `kaku`, `mondai`, `normal`). **Verified** no Shift-JIS text (>50 kana pairs = 0 hits).
- `data/FONT.DAT` (249,288 B): uncompressed 16×16 1bpp Shift-JIS bitmap font (see [text.md](text.md)).
- `data/t2_0.sdb` (166,215 B): binary header `SDB` + `0x000000B4` table (shogi position database; 0 Shift-JIS hiragana pairs). **guess** as to exact purpose (tsume/opening data).
- `data/sound_data.sdat` (7,013,888 B): standard Nitro SDAT audio archive (has `SYMB` block, 2,996 B — audio filenames only).
- **Compression:** None detected anywhere in ARM9 or NitroFS graphic/font files.

## Key Runtime BSS Buffers (verified from disassembly)
- `0x021EC65C`: `FONT.DAT` data pointer / load buffer (loaded from `/data/FONT.DAT` via `0x02013A68..0x02013A74`; handle stored at `0x02230D2C`).
- `0x02230D58`: `textwin` screen object (8bpp 256×176 tile canvas loaded from `data/textwin.NCGR`).
- `0x02230D60`: `kifutext` screen object (loaded from `data/kifutext.NCGR`).

## Banner (DS menu)
- Header `0x68`, version 1: icon at `+0x20` (a face, no text), palette `+0x220`, six UTF-16 titles of `0x100` bytes from `+0x240`, CRC-16 of `+0x20..0x840` at `+2`. All six were `しおんのおう` / `マイコミ`; `build.py` `set_banner()` writes the English (D15).
