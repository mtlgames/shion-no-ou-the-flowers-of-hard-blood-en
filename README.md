# Shion no Ou: The Flowers of Hard Blood English translation

Unofficial English fan translation of **Shion no Ou: The Flowers of Hard Blood** (Nintendo DS, Mainichi Communications, 2008): the source text and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story: all ten chapters and the ending | Translated |
| Menus, lessons, 86 shogi problems with solutions, VS mode, options, system messages | Translated |
| Graphics with text: menus, chapter cards, match banners, player cards, letters | Redrawn in English |
| Credits roll | Translated (staff names use the usual readings of their kanji) |
| Title in the DS menu | Translated |
| Title logo, publisher's logo, kanji on the shogi pieces | Left in Japanese on purpose (the title logo has its own English subtitle) |

Shogi moves are written `P-7f` (pawn to file 7, rank f), and the board's ranks are labelled a to i to match. In a match,
`Sx3c` takes a piece, `P*2c` drops one from the hand and a `+` at the end promotes.

Known issues: see [Issues](../../issues). Tested in the DeSmuME emulator; not tested on a real DS or a flashcart. Start
from a cold boot: savestates made on the Japanese ROM or an older patch show garbled text (in-game saves are fine).

## Base ROM

The patch needs a clean dump of the Japanese game:

| | |
|---|---|
| Name | Shion no Ou - The Flowers of Hard Blood (Japan) |
| Size | 33,554,432 bytes |
| CRC32 | `E027DD17` |
| MD5 | `7b1e7277848dae4d6d55ecd0af948c8e` |
| SHA-1 | `16fc8d13e19c6130c1b2c7ce21f55ac51cf1ecbc` |

The README in the release zip lists the patched ROM's hashes.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/shion-no-ou-the-flowers-of-hard-blood-en
cd shion-no-ou-the-flowers-of-hard-blood-en
pip install ndspy pytest numpy pillow opencv-python keystone-engine unicorn
# copy your dump to: rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds
#   (33554432 bytes, SHA-1 16fc8d13e19c6130c1b2c7ce21f55ac51cf1ecbc; the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/shion-no-ou_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is the rights holders' and is included only so
the translation can be checked against it. Shion no Ou: The Flowers of Hard Blood is (c) its rights holders (the title screen credits Masaru Katori, Jiro Ando, Kodansha, the "Shion no Ou" production committee and Mainichi Communications); this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
