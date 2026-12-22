# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/vwf_en.txt | drawn for the owner's Doki Doki Majo Shinpan translation, `fonts/vwf_en.txt` there | MIT, same as repo | yes | all text boxes (ASCII) | none |
| fonts/vwf_extra.txt | drawn for this project | MIT, same as repo | yes | all text boxes (codes A1-BA: tags, dashes, quotes, symbols) | - |

Until everything is translated, the build also keeps the game's own 16x16 glyphs that the remaining Japanese uses.
