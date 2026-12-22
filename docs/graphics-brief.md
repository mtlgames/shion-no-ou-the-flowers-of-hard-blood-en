# Graphics brief - Shion no Ou: The Flowers of Hard Blood (Nintendo DS)

You redraw Japanese text drawn as graphics (cards, name plates, menus, labels) in English for a fan patch.
Work only on the group named in your dispatch. Do all the drawing yourself; do not dispatch subagents.

## How pictures are made here
No image is edited or committed. `gfx/<group>.json` holds a recipe per screen (clear this area, write this text here) and
`tools/gfx.py` applies it to the game's own art. Read its header first (`python -X utf8 tools/gfx.py --help`): it lists every
step, fill and style key. The finished pilot is `gfx/menus.json`; shared styles are in `gfx/styles.json`.

- `python -X utf8 tools/gfx.py --show SCREEN .. --grid` writes the original, 4x, ruled every 16 px, to `work/gfx/out/show/`: look at it
  (Read the PNG) before writing a recipe, and take coordinates from it.
- `python -X utf8 tools/gfx.py GROUP [--only SCREEN ..]` checks and draws; Read `work/gfx/out/GROUP/sheet*.png` (Japanese left,
  English right). For small text zoom one picture:
  `python -X utf8 "$(python tools/skill.py)/scripts/sheet.py" work/gfx/out/GROUP/NAME.png --compare work/gfx/out/GROUP/jp/NAME.png --zoom 3 --out work/gfx/GROUP_zoom.png`
- Bright green in the pictures is transparent: clear lettering on it with `"fill": "key"`.
- Many screens share tiles, listed as an error when they don't fit ("out of tiles"): give shared backgrounds the same recipe.
- Screens of one tile file that you leave out follow the ones you edit. Check them in the sheet by giving them a recipe too
  (`"=other"` repeats another screen's steps) when they show the same lettering.

## Read first
1. `work/gfx/<group>.txt`: your screens and the English to use.
2. `tools/gfx.py --help`, `gfx/styles.json`, `gfx/menus.json`.
3. `glossary.md`: names exactly as there.

## You may write only
`gfx/<group>.json` (with your file-write/edit tools) and files under `work/gfx/`. Don't edit `tools/`, `gfx/styles.json`, `gfx/menus.json`,
the build, `glossary.md` or another group's file; don't run the build or an emulator; don't commit. If shared code needs
a change, describe it in your report.

## Style
- Same class of label, same style: use the shared styles; put your own in the group's "defaults" only when none fits.
- Every trace of the Japanese goes: outlines, shadows, dakuten. Clear with "ink" + "inpaint" on artwork, "merge:" when
  another screen has the same background, a plain colour or "key" on flat areas.
- Keep the original's place, colour and feel; vertical Japanese becomes horizontal English in the same area.
- Full words. Make it fit by wrapping, a smaller size or `xscale` (not under 0.75) before shortening. Small text on art needs
  its outline. Pixel text ("vwf") is always readable; TrueType under size 12 is not.
- Look at every picture zoomed before you call it done: readable letters, nothing touching a face or an edge, no smear.

## Report (your final message)
Screens done, screens not done and why, wording you changed, shared-code changes you need.
