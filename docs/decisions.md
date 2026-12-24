# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 come from the owner's standing answers in the harness prompt (one set for every game), not from a question about
this game.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-22 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). |
| D2 | 2026-12-22 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-22 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-22 | Abbreviations | engine work first (default), abbreviate | Skill default, not ruled on by the owner: full names and terms, engine work before shortening. |
| D5 | 2026-12-22 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The original Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-22 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. Questions that don't block go in `docs/status.md`. |
| D7 | 2026-12-22 | Review agent | claude, codex, opencode, antigravity | `claude:claude-opus-5-6:high` through the skill's `review_agent.py` since phase 9 (the harness's setting, wins over this file; before: `antigravity:gemini-4-neon-high` in phases 6-8, `gemini-helium-high` until the phase 6 re-review). |
| D8 | 2026-12-22 | Existing saves or savestates | - | None provided; build the debug tool as usual. |
| D9 | 2026-12-22 | Publishing | - | Commit and push to main at each phase end. Never `gh release create`, never change the repo's visibility: the run ends at a built and verified release zip. |
| D10 | 2026-12-22 | Shogi move notation | `P-7f` (file digit, rank letter), `P-76` (two digits), Japanese | Default, not ruled on by the owner: `P-7f`, the usual English form. The hint screen converts the game's own move names (`docs/re/vwf.md`), so the script and graphics must match it. |
| D11 | 2026-12-22 | Rank labels on the board | redraw as a-i, keep 一-九 | Default, not ruled on by the owner: redraw as a-i, or `P-7f` can't be found on the board. The kanji on the pieces stay. |
| D12 | 2026-12-22 | Move list | origin square, words (`G-5h right`) | Default, not ruled on by the owner: `G6i-5h` where the Japanese says which piece moved; the list has 8 columns. The hint screen has room and keeps the words. |
| D13 | 2026-12-22 | Staff names in the credits | Hepburn (default), Japanese | Default, not ruled on by the owner: no published romanization was found, so the usual readings are used. A wrong reading is possible. |
| D14 | 2026-12-22 | Handicap names | `Two-Piece`, `Rook+Lance`, .. | Default, not ruled on by the owner: the usual English shogi names, short enough for the match screen. |
| D15 | 2026-12-22 | Title in the DS menu (banner) | English in all six languages (default), Japanese | Default, not ruled on by the owner: `Shion no Ou` / `The Flowers of Hard Blood` / `Mainichi Communications`, in every console language, as the original had one Japanese title in all six. |
| D16 | 2026-12-22 | `x` and `*` in the move list and hint | mark every capture and drop, only those the Japanese marks | Default, not ruled on by the owner: mark every one. A playtester read an unmarked drop (`P-2f`) as a normal move. The written solutions and hints in the script keep the marks of the original (`glossary.md`). |
| D17 | 2026-12-22 | Button that leaves the game record (キャンセル) | `Exit`, `Cancel` | Default, not ruled on by the owner: `Exit`. The button is 32 pixels wide and its cursor frame covered the first and last letter of `Cancel`. |
| D18 | 2026-12-24 | Publish v1.0 | - | The owner played the release build in a human QA session, filed no reports, said "all good" and asked to publish. Replaces D9: repo public, GitHub release v1.0. They were shown the defaults for `P-7f`, the Japanese title logo, the piece kanji and the staff names (D10, D13) before playing and raised no objection. |
