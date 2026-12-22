# Graphics Text Survey (Phase 1)

Every non-`bgXXchYY` `.NCGR`/`.NSCR`/`.NCER` asset (154 NCGRs + 37 multi-NSCR variants + all 5 NCER sprite sheets + all 43 `bg00..bg42` backgrounds) was rendered to PNG in `work/recon/` and visually inspected on contact sheets. Per **D5**, all Japanese graphics text is in scope (official English subtitle on the logo stays; see note below). Per **D3**, staff credits (`stuff.NCGR`) are translated to English.

## Uncompressed Nitro Format
All graphics use uncompressed standard Nitro 8bpp tiled formats (`RGCN`/`RAHC` + `RCSN`/`NRCS` + `RLCN`/`TTLP`, and `RECN`/`KBEC` for sprite sheets). Zero compressed graphics were found.

## Complete Survey of Japanese Graphics Text

| Group / Files | Size | Palette | Layer / Type | Japanese Text Content | Scope / Notes |
|---|---|---|---|---|---|
| `data/mycom.NCGR`, `.NSCR` | 256×192 | `mycom.NCLR` | BG | `マイコミ / 毎日コミュニケーションズ` | Publisher logo (confirm keep/translate; usually keep brand logo or add "Mainichi Communications"). |
| `data/op04.NCGR`, `.NSCR` | 256×192 | `op04.NCLR` | BG (opening) | Sketchbook: `ココア♡` | Translate ("Cocoa ♡"). |
| `data/opmes.NCGR`, `.NSCR` | 256×192 | `opmes.NCLR` | BG (opening) | `可憐な少女棋士 / たちの戦いが / 今始まる・・・` (vertical) | Translate. |
| `data/opb0..3.NCGR`, `opb0b..3b.NSCR` | 256×192 (tiles 32×27..30) | `opb0..3.NCLR` | BG (opening) | 4 silhouette intro cards: 安岡紫音, 斉藤 歩, 二階堂沙織, 羽仁 真 + bios | Translate (check `opb1..3` share `opb0.NCLR` or own `.NCLR`). |
| `data/opp0..3.NCGR`, `.NSCR` | 256×192 | `opp0..3.NCLR` | BG (opening) | 4 character intro cards: 久谷 徹, 安岡信次, 神園 修, 羽仁 悟 + bios | Translate. |
| `data/logo.NCGR`, `logo2.NCGR`, `.NSCR` | 256×192 | `logo.NCLR`, `logo2.NCLR` | BG | `しおんの王` + `The Flowers of Hard Blood.` (+ copyright on `logo`) | **D5 note:** logo already carries official English subtitle; redraw `しおんの王` -> English title or keep stylized logo? Translate copyright line on `logo`. |
| `data/copy.NCGR`, `.NSCR` | 256×192 | `copy.NCLR` | BG | `©かとりまさる・安藤慈朗・講談社／「しおんの王」製作委員会` | Translate. |
| `data/title.NCGR`, `titleb.NSCR`, `title2.NCGR`, `title2b.NSCR` | 512×512 (256×192 maps) | `title.NCLR`, `title2.NCLR` | BG (title) | Logo + copyright + sketchbook `下画面をタッチしてください` (+ `PRESS START` already English) | Translate JP lines. |
| `data/menu.NCGR`, `menu.NSCR`, `menu1..4.NSCR` | 256×192 | `menu.NCLR` | BG (main menu) | `メインモード / 対局モード / 入門講座 / オプション` + 4 bottom help lines (`Menu` already EN) | Translate all 4 items + 4 help lines. |
| `data/menub.NCGR`, `menub1..4.NSCR` | 256×192 (tiles 32×26) | `menu.NCLR` | BG (submenu) | `メインモード / はじめから / つづきから / ギャラリー / 初級問題集 / 上級問題集 / もどる` | Translate. |
| `data/tmenu.NCGR`, `tmenu.NSCR`, `tmenub.NSCR` | 256×192 (tiles 32×26) | `tmenu.NCLR` | BG (VS select) | `どの棋士で対局しますか？ / 対戦する棋士を選んでください / ランダム / もどる` | Translate. |
| `data/tmenu2.NCGR`, `tmenu2.NSCR`, `tmenu2b.NSCR` | 256×192 (tiles 32×28) | `tmenu.NCLR` | BG (match setup) | `手合い割 / 手番変更 / 観戦 / 対局 / もどる / つづける / やめる` | Translate. |
| `data/kmenu.NCGR`, `kmenu.NSCR`, `kmenu2.NSCR` | 256×192 | `kmenu.NCLR` | BG (tutorial menu) | `入門講座 / ■ルール編` (11 items) + `■実戦編` (6 items) + `もどる` | Translate. |
| `data/course.NCGR`, `.NSCR` | 256×192 | `course.NCLR` | BG (course select) | `ノーマルコース / ハードコース / 名人コース` + descriptions + `もどる` | Translate. |
| `data/monbg0.NCGR`, `monbg1.NCGR`, `.NSCR` | 256×192 | `monbg0/1.NCLR` | BG (problems) | `初級問題集` (`monbg0`), `上級問題集` (`monbg1`) | Translate. |
| `data/monmenu.NCGR`, `.NSCR` | 256×192 | `monmenu.NCLR` | BG (problems) | `問題を選んでください / もどる` | Translate. |
| `data/gallery.NCGR`, `.NSCR`, `galleryb.NSCR` | 256×192 | `gallery.NCLR` | BG (gallery) | `もどる` button (`gallery2.NCGR` already says `Gallery` in EN) | Translate `もどる`. |
| `data/option.NCGR`, `.NSCR` | 256×192 | `option.NCLR` | BG (options) | Sketchbook `ゲームの設定を変更できます` (`Option` already EN) | Translate sketchbook note. |
| `data/option2.NCGR`, `option2.NSCR`, `option2b.NSCR` | 256×192 | `option2.NCLR` | BG (options) | 10 option labels (`座標の表示 / 駒の利き表示 / 王手の表示 / 指手のアニメ / 棋譜の読み / 挨拶 / ＢＧＭ / 効果音 / テキスト表示 / セーブデータの消去`) + `設定` | Translate. |
| `data/optcur.NCGR`, `.NCER` | 21 cells (OBJ) | `option.NCLR` (guess; verify in-game) | OBJ sprites | Cells #1–#16, #19: `遅い / 普通 / 速い / あり / なし / 切 / １タッチ / ２タッチ / はい / いいえ` (dim + active pairs) | Translate. |
| `data/button.NCGR`, `button1..7.NSCR` (+ `b`/`c` variants) | 256×88 sheet | `menu.NCLR` (guess; verify in-game) | BG buttons | `成る / 不成 / 投了 / 待った / 観戦 / 強さ / オプション / 棋譜 / もどる / 再戦 / 終了 / 次項 / 弱い / 普通 / 強い / つづける / やめる / はい / いいえ` | Translate (check every NSCR `b`/`c` variant). |
| `data/animf0..5.NCGR`, `.NSCR` | 512×256 | `ban.NCLR` (guess; verify in-game) | BG banners | `対局開始 / 王手 / 投了 / 詰み / 千日手 / 持将棋` | Translate. |
| `data/wasu01..10.NCGR`, `.NSCR` | 256×192 | `wasu.NCLR` | BG (chapter cards) | `第一局 見知らぬ屋敷` .. `最終局 優勝決定戦` (10 cards) | Translate all 10! |
| `data/next.NCGR`, `.NSCR` | 256×192 | `next.NCLR` | BG | `つづく` | Translate ("To Be Continued"). |
| `data/hintnow.NCGR`, `.NSCR` | 256×192 | `hintnow.NCLR` | BG | `思考中` (`Hint` already EN) | Translate ("Thinking..."). |
| `data/ban.NCGR`, `ban1.NSCR`, `ban2.NSCR` | 256×192 | `ban.NCLR` | BG (board coords) | Kanji rank labels `一`–`九` (file digits `1`–`9` already Arabic) | Translate or keep? Check standard shogi notation (`1..9` / `a..i` or `1..9`). |
| `data/kifubg.NCGR`, `.NSCR` | 256×192 | `kifuw.NCLR` (guess; verify in-game) | BG (kifu) | `棋譜再生 / 棋譜` (`VS` already EN) | Translate. |
| `data/kifudata.NCGR`, `.NSCR` | 256×192 | `kifuw.NCLR` (guess; verify in-game) | BG (kifu) | `後手 / 先手` labels | Translate. |
| `data/kifutext.NCGR` | 256×80 tile font | `kifuw.NCLR` (guess; verify in-game) | BG glyph sheet | `勝敗なし 先手 後手 上下 同 歩 香 桂 銀 金 角 飛 と 成 馬 龍 玉 不 引 寄 直 打 右 左 詰み 投了 千日手 持将棋 反則手` + digits/symbols | **Important!** Engine indexes tiles here to draw move logs; redesign labels or hook kifu drawer. |
| `data/kkachi.NCGR`, `kkachi.NSCR`, `kkachi2.NSCR` | 256×192 | `kkachi.NCLR` | BG (tutorial) | `←価値が高い / 価値が低い→` (piece icons kept kanji?) | Translate arrow captions. |
| `data/mentu.NCGR`, `.NSCR` | 256×192 | `tmenu.NCLR` (guess; verify in-game) | BG (match info) | `後手 / 先手 / 手合い割 / 振り駒 / プレイヤー` (+ dynamically drawn name?) | Translate labels. |
| `data/vsdata.NCGR`, `.NSCR` | 256×192 | `vs.NCLR` | BG (VS info) | `後手 / 先手` labels | Translate. |
| `data/vsmode.NCGR`, `vsmode2.NSCR` | 256×192 | `vsmode.NCLR` | BG (VS mode) | `vsmode2`: `手合い割：駒落ち（ハンデ）の設定 / 手番設定：先手、後手、振り駒の設定` (`VS Mode` already EN) | Translate `vsmode2`. |
| `data/seiseki.NCGR`, `seiseki2..4.NSCR` | 256×192 | `monmenu.NCLR` (guess; verify in-game) | BG (records) | `対戦成績 勝 敗 / プレイヤー通算成績 勝 敗 / プレイヤー選択回数 / 達成率 %` | Translate all 4 NSCR layouts. |
| `data/chara.NCGR` | 256×256 | `bg00.NCLR` (guess; verify in-game) | BG sheet | 12 character portrait nameplates (安岡紫音, 久谷徹, 斉藤歩, 二階堂沙織, 羽仁悟, 羽仁真, 神園修, 安岡信次, 本間素生, 青山勇二, 川村一郎) | Translate all 12 nameplates. |
| `data/player0..7.NCGR`, `.NSCR` | 256×192 | `player0..7.NCLR` | BG (stat cards) | 8 character stat cards: name + `攻撃力 / 守備力 / 瞬発力 / 持久力 / 勝負術 / 意外性 / 棋風 / 戦法` + style/strategy values | Translate all 8 cards. |
| `data/vs0..10` (`u/d/ux/dx`, 38 NCGRs + NSCRs) | 256×192 | `vs.NCLR` | BG (VS portraits) | Character nameplates (安岡紫音, 斉藤歩, 二階堂沙織, 羽仁真, 久谷徹, 安岡信次, 羽仁悟, 神園修, 本間素生, 青山勇二) | Translate all 38 files (many share exact nameplate layouts!). |
| `data/koma.NCGR`, `.NCER` | 77 cells (OBJ) | `ban.NCLR` (guess; verify in-game) | OBJ sprites | **Text cells:** `#46 Xメニュー`, `#47 Yヒント`, `#48 ▷次`, `#49 ◁戻`, `#50 キャンセル` (cells `#74 L△`, `#75 R▽` already Latin/arrows). Shogi piece kanji `#0..#31`, `#55..#66` | Translate `#46–#50`! Confirm whether shogi piece kanji stay traditional kanji (standard in English shogi). |
| `data/stuff.NCGR`, `.NCER` | 77 cells (OBJ) | `ending.NCLR` (guess; verify in-game) | OBJ sprites (credits) | Full staff roll / credits (`#0`–`#76`) | Translate all 77 cells to English per **D3**. |
| `data/bg19.NCGR`, `bg19w.NCGR` | 256×192 | `bg19/19w.NCLR` | BG (story CG) | Ransom note: `安岡紫音を預かった / 逢いたければ、 / この場所に来い。` | **Important:** `bg19` and `bg19w` are **distinct files** — redraw both! |
| `data/bg25.NCGR`, `bg25w.NCGR` | 256×192 | `bg25/25w.NCLR` | BG (story CG) | Ransom note 2: `安岡紫音を預かった / 逢いたければ、 / この場所に来い。` | **Important:** `bg25` and `bg25w` are **distinct files** from each other and from `bg19` — redraw both! |
| `data/bg42.NCGR`, `bg42w.NCGR` | 256×192 | `bg42/42w.NCLR` | BG (ending CG) | Handwritten letter (vertical): `優勝、本当におめでとう、紫音…` | **Important:** `bg42` and `bg42w` are **distinct files** — redraw both! |

## Checked — No Japanese Text Found
- `data/banw.NCGR` (ghosted shogi board preview, piece kanji only), `data/kouza1..3.NCGR`, `data/kifuw.NCGR`, `data/gamemes.NCGR` (blank sketchbook), `data/hintmes.NCGR` (`Hint` + blank sketchbook), `data/sysmes.NCGR` (blank sketchbook), `data/textwin.NCGR` (runtime placeholder grid `1..15 / 16..`), `data/mentucur.NCGR/.NCER` (cursor boxes `1`, `2`), `data/times.NCGR/.NCER` (digits `0..9`, `:`, arrow).
- `data/op00..03`, `op10..14`, `op20..24`, `op30..32`, `opa0..3`, `opb0..3` (base silhouettes without `b` NSCR), `opc0..3`: clean anime frames.
- `data/ending0..10.NCGR`: clean sepia CGs (no text).
- `data/bg00..bg18`, `bg20..bg24`, `bg26..bg41`: clean backgrounds/CGs (`bg29` apron already says "Bee"; `bg41` has shogi piece kanji).
- `bgXXchYY.NCGR` (148 character-on-background frames): looked at one by one on contact sheets in phase 6; no text, the sketchbooks are blank.
- **Palettes of the sheets without a same-named `.NCLR`:** in `PALETTES` of `tools/gfx.py`. `kifubg`, `kifudata` and `kifutext` use `tmenu` (verified: 0 difference from a screenshot, not `kifuw` as first guessed); the others looked right in game.

## Redraws (phase 6)
Every row of the survey is redrawn in English by a recipe in `gfx/*.json`, applied to the dump's art at build time by
`tools/gfx.py` (`gfx.py GROUP` draws before/after sheets into `work/gfx/out/`, `--all --quiet` checks everything).

**Kept Japanese:** the `しおんの王` logo (it carries the official English subtitle; `logo`, `logo2`, `title`), the
`マイコミ` publisher logo (with "Mainichi Communications" under it), the kanji on the shogi pieces.

- **Tiles written by number.** The code writes tiles of `mentu`, `seiseki`, `vsdata`, `kifudata`, `chara` and `kifutext`
  into the screen map itself, so these keep their tile order (`LIVE` in `tools/gfx.py`, or a sheet recipe, name ending in
  `!`). Moving tiles there garbled the W/L labels.
- **Labels no map shows:** `mentu` (handicap names) and `seiseki` (records) hold some that only the code uses. Both are
  redrawn as sheets.
- **Credits:** `gfx/credits.json`, one line per cell of `stuff`; `store_lines()` rebuilds `stuff.NCER`/`NCGR`
  (1,552 of 1,568 tiles used). The cast is checked against published lists; no romanized staff list was found, so staff
  names use the usual Hepburn readings.
- **Letter** (`bg42`, `bg42w`): the page shows the first lines of the letter the text box reads out (`fin_004` on).
- `kmenu2` is garbage in the original as well; probably unused.
