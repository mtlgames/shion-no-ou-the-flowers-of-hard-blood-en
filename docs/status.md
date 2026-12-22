# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Phase 0 (setup) passed 2026-12-22: `python -X utf8 tools/setup_check.py`.
- **Done:** repo wired (hook, `rom.sha1`, DeSmuME qa-5, xdelta3); `build.py` makes an unedited `build/shion-no-ou_en.nds`, byte-identical to the dump (`tests/test_identity.py`, a start on phase 3; nested archive formats are not covered yet). DeSmuME passes `--selfcheck` on the dump, and Enter = Start works in its GUI with default settings.
- **Next:** phase 1. Leads from setup:
  - Game code YYNJ, no overlays, ARM9 2,003,896 bytes, 1148 files; `data/` holds `.jsx` files (`2mai.jsx`, `4mai.jsx`...; format unknown) and loose NCGR/NCLR/NSCR graphics.
  - Japanese seen on boot, for the graphics-text survey (whether each is a graphic or font text is not checked yet): opening captions and character cards (name + biography, e.g. 安岡紫音), the sketchbook ココア♡, title logo (already carries "The Flowers of Hard Blood."), title copyright lines, the title's sketchbook 下画面をタッチしてください, main menu (メインモード, 対局モード, 入門講座, オプション) and its help line at the bottom.
  - `tools/routes/boot.txt` goes from a cold boot to the main menu in 1500 frames.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
