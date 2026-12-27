# Shion no Ou: The Flowers of Hard Blood (NDS) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: read `SKILL.md` in the folder `python tools/skill.py` prints). Read it before ROM, text or QA work.

## Commands (run from repo root, in a POSIX shell: Git Bash on Windows)
Set the skill path first: `SKILL=$(python tools/skill.py)`. The lines below expand it themselves, so they also run on their own.
- Setup:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 build.py`        -> build/shion-no-ou_en.nds (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this; `--full` adds pictures, story pass, box gate, build and smoke)
- Boxes:    `python -X utf8 tools/box_gate.py`  (measures every text box in game; 30 s when the renderer, font or boxes changed)
- Pictures: `python -X utf8 tools/gfx.py GROUP`  (draws `gfx/GROUP.json` beside the original into `work/gfx/out/`; `--all --quiet` checks all)
- Test text: `python -X utf8 build.py --marker` (ids), `--ruler` (full boxes), `--qa ID=TEXT`; fit one line: `tools/batches.py fit "TEXT" --box B`
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/shion-no-ou_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke` (build first)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/scene_states.py" regen tools/debug/scenes.tsv --rom "rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds" --warp tools/debug/warp.lua --out work/states --jobs 6 --frames 250 --sav-cases "work/saves/edited_*.dsv" --sav-flag 0x02230F10=0x01` (never ask the user to play to a scene)
- Release:  `python -X utf8 tools/release.py --version X.Y` (added in phase 9: patch + verify; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Emulator: this repo's own DeSmuME QA fork in `tools/desmume/` (gitignored; release `qa-5`, https://github.com/mtlgames/desmume/releases/download/qa-5/desmume-qa-f676d0d-win64.zip; `fetch_emu.py desmume --version qa-5`). Patcher: `tools/xdelta3/` (v3.1.0, `fetch_emu.py xdelta3`).
- Text: `script/` (from phase 4). Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Save the ROM through `tools/ndsrom.py` `save(rom, orig)`, never ndspy's own `save()` (not byte-exact; breaks flashcarts).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
