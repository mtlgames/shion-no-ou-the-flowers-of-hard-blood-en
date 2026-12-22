# Glossary - Shion no Ou: The Flowers of Hard Blood

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Shion-san). Name order: Western (given name first).
- Romanisation source: official English names where they exist, else an earlier fan patch, else Hepburn without macrons.
- Credits: English.
- Register / flavour: docs/style-reference.md. American spelling.
- Abbreviations: full names and terms everywhere, prefer engine changes over shortening.

## Style rules
- Punctuation map: 「」 -> "...", ・・・ and …… -> ..., ！？ -> !?, ―― -> — (or ... when it only trails off)
- Colour marks stay in the English: 【Name】 (blue speaker tag), 『word』 (red, drawn as “word”), 〔note〕 (red parentheses).
- Line breaks: the build wraps to the box. Write {nl} only for a break the text itself needs (after 【Name】, a list).
- A sketch entry and the 『...』 line that repeats it are worded the same.

### Shogi notation (checked by tools/batches.py)
- Squares: file digit + rank letter, 一二三四五六七八九 = a b c d e f g h i: ５三 -> 5c.
- Moves: [▲ or △ if the JP has it] + piece + how + square + ending. Pieces: 歩 P, 香 L, 桂 N, 銀 S, 金 G, 角 B, 飛 R, 玉/王 K;
  promoted: と +P, 成香 +L, 成桂 +N, 成銀 +S, 馬 +B, 龍/竜 +R. How: `-` normal, `x` for 同, `*` for 打. Ending: 成 `+`, 不成 `=`.
- ▲７六歩 -> ▲P-7f; ▲２二角成 -> ▲B-2b+; △同歩 -> △Px2b (the square of the move just before); △４二同金 -> △Gx4b; ▲５三銀打 -> ▲S*5c;
  ▲３三桂不成 -> ▲N-3c=; ▲５八金左 -> ▲G-5h (left). 右 right, 左 left, 上 up, 引 back, 寄 sideways, 直 straight.
- A capture the JP doesn't mark with 同 stays `-`. Every move in the JP is in the English, in the same order.
- Moves the game writes itself (match screen, game record, hint) are the exception: every capture is `x`, every drop `*` (D16).
- In running text pieces are words: the bishop, a pawn, the king (玉), a dragon (龍), a horse (馬), a tokin (と金).

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 安岡紫音 | Shion Yasuoka | | F, player character, mute | Sion |
| 斉藤歩 | Ayumi Saito | | M, poses as a girl: docs/synopsis.md | Saitou, Saitoh |
| 二階堂沙織 | Saori Nikaido | | F | Nikaidou, Nikaidoh |
| 久谷徹 | Toru Hisatani | | M | Tooru, Tohru, Hisaya |
| 安岡信次 | Shinji Yasuoka | | M | Nobutsugu |
| 安岡幸子 | Sachiko Yasuoka | | F | Yukiko |
| 羽仁悟 | Satoru Hani | | M | |
| 羽仁真 | Makoto Hani | | M | Shin |
| 羽仁真名人 | Meijin Makoto Hani | | | |
| 羽仁名人 | Meijin Hani | | speaker tag | Master |
| 神園修 | Osamu Kamizono | | M | |
| 神園九段 | Kamizono 9-dan | | speaker tag | |
| 神園 | Kamizono | | | Kamisono |
| 鈴木俊男 | Toshio Suzuki | | M; late reveal, docs/synopsis.md | |
| 本間素生 | Suo Honma | | M, schoolboy | Motoo |
| 青山勇二 | Yuji Aoyama | | M | Yuuji |
| 川村一郎 | Ichiro Kawamura | | M | |
| 安岡八段 | Yasuoka 8-dan | | | |
| 安岡先生 | Yasuoka-sensei | | | |
| 神園先生 | Kamizono-sensei | | | |
| 紫音 | Shion | | | Sion |
| 沙織 | Saori | | | |
| 二階堂 | Nikaido | | | |
| 久谷 | Hisatani | | | |
| 本間 | Honma | | | |

## Terms, story
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 名人 | Meijin | | title, kept | |
| 女流棋士 | women's pro | | | |
| Ａブロック | Block A | | | |
| Ｂブロック | Block B | | | |
| 予選リーグ | Preliminary League | | any case | |
| 決勝トーナメント | Final Tournament | | any case | |
| 優勝決定戦 | Championship Game | | | |
| 準決勝 | semifinal | | | |
| 招待状 | invitation | | | |
| 将棋盤 | shogi board / board | | | |
| 奥座敷 | inner room | | | |
| 屋敷 | mansion | | | |

Not in the table, so not checked: 師匠 Master (as address) or teacher; 弟子 pupil; 兄弟子 senior fellow pupil; お兄ちゃん Onii-chan; 棋士 player, pro;
対局 game; 試合 match; 平手 even game; 棋譜 game record; 負けました "I resign."; 大会委員 tournament committee; 主催者 organizer;
スポンサー sponsor; 八段 / 九段 8-dan / 9-dan; 若獅子 young lion.

## Terms, shogi (tutorial and problems)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 将棋 | shogi | | | chess |
| 詰将棋 | tsume shogi / mating problem | | | |
| 王手 | check | | | |
| 必死 | brinkmate / desperate | | hisshi: mate can't be stopped; in everyday talk, desperate(ly) | |
| 詰めろ | threatmate | | threatens mate next move | |
| 千日手 | repetition | | sennichite | |
| 持将棋 | impasse | | jishogi | |
| 先手玉 | Black's king | | | |
| 後手玉 | White's king | | | |
| 持ち駒 | pieces in hand / piece in hand / in hand | | | |
| 駒台 | piece stand | | | |
| 敵陣 | enemy camp / promotion zone | | | |
| 打ち歩詰め | pawn-drop mate | | | |
| 居飛車 | Static Rook | | | |
| 相居飛車 | Double Static Rook | | | |
| 振り飛車 | Ranging Rook | | | |
| 相振り飛車 | Double Ranging Rook | | | |
| 四間飛車 | Fourth-File Rook | | | |
| 三間飛車 | Third-File Rook | | | |
| 中飛車 | Central Rook | | | |
| 向かい飛車 | Opposing Rook | | | |
| 角換わり | Bishop Exchange | | | |
| 相掛かり | Double Wing Attack | | | |
| 横歩取り | Side Pawn Capture | | | |
| 矢倉 | Yagura | | | |
| 穴熊 | Anaguma | | | |
| 美濃囲い | Mino castle | | | |
| 左美濃 | Left Mino | | | |
| 銀冠 | Silver Crown | | | |
| 舟囲い | Boat castle | | | |
| 棒銀 | Climbing Silver | | | |
| 急戦 | quick attack / rapid attack | | | |
| 持久戦 | slow game / slow-game / slow battle | | | |
| 大駒 | major piece | | | |
| 小駒 | minor piece | | | |
| 十枚落ち | ten-piece handicap | | | |
| 六枚落ち | six-piece handicap | | | |

Not checked: 先手 / 後手 Black / White (▲ / △; the side that moves first / second; on screen labels too); 上手 / 下手 handicap giver / receiver;
二歩 two pawns (nifu); 平手 even game; 終盤 endgame; 中盤 middlegame; 序盤 opening; 攻防手 a move that attacks and defends; 妙手 brilliant move; 好手 strong move;
即詰み forced mate; 頭金 gold at the head; 一手一手 "every move leads to mate"; 以下詰み "and mate follows"; 受けなし "no defense";
【他の手だと】 / 【他の手では】 = 【Other moves】; 【△６九龍まで】 = 【Last move: △+R-6i】; ヒント＝角を生かす = Hint: make use of the bishop.

## Decisions from earlier batches
- 上手 / 下手 on the hint screen are White / Black, like every other label.
- 脅迫状 threatening letter; 犯人 culprit; 大会役員 tournament official(s); 会場 venue; 見取り図 floor plan; 対局部屋 game room; 個室 private room;
  記録係 game recorder; くじ引き the draw; 襖 sliding door; ふくさ silk cloth; 温泉 hot spring; 探偵ごっこ playing detective; 賞状 certificate.
- 目指せ優勝 "I'm going to win it all!"; 三人で勝ちましょう "Let's win, all three of us!"; 負けた数だけ強くなれる "Every game you lose makes
  you stronger."; 安岡門下の若獅子 the young lion of the Yasuoka school; 自慢のお父さんです "My dad is my pride and joy."
- Shogi: 力戦 freestyle (fight); 空中戦 aerial battle; 石田流 Ishida; 腰掛け銀 Reclining Silver; 両王手 double check; 逆王手 counter-check;
  玉頭 the king's head; 勝負手 gamble; 決め手 decisive move; トン死 sudden mate; 定跡 standard theory; 手筋 classic technique; 勝勢 / 敗勢 winning / losing position; 自陣 own camp; 居玉 king on
  its starting square; 攻めが切れる the attack runs dry; さばく free one's pieces; 囲い castle; 合い駒 block; 駒得 winning material;
  成る promote; 打つ drop; 取る take; 反則 illegal move; 突き歩詰め pawn-push mate; 連続王手の千日手 repetition with perpetual check.
- A drop the Japanese doesn't mark with 打 is written `-`, as there.
