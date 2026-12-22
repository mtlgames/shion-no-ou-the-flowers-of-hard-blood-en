# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/vwf_en.txt | drawn for the owner's Doki Doki Majo Shinpan translation, `fonts/vwf_en.txt` there | MIT, same as repo | yes | all text boxes (ASCII) | none |
| fonts/KaushanScript-Regular.ttf | google/fonts `ofl/kaushanscript` | OFL 1.1 (`KaushanScript-OFL.txt`) | yes | character names in pictures | none |
| fonts/MPLUSRounded1c-Black-latin.ttf | google/fonts `ofl/mplusrounded1c` | OFL 1.1 (`OFL-MPLUSRounded1c.txt`) | yes | banners, titles | Latin subset |
| fonts/Schoolbell-Regular.ttf | google/fonts `apache/schoolbell` | Apache 2.0 (`LICENSE-Schoolbell.txt`) | yes | handwriting, letter | none |
| fonts/PermanentMarker-Regular.ttf | google/fonts `apache/permanentmarker` | Apache 2.0 (`LICENSE-PermanentMarker.txt`) | yes | marker handwriting | none |
| fonts/LiberationSansNarrow-Bold.ttf | Liberation Sans Narrow 1.07.6 | GPLv2 with font exception (`LICENSE-LiberationNarrow.txt`) | yes | narrow labels | none |
| fonts/vwf_extra.txt | drawn for this project | MIT, same as repo | yes | all text boxes (codes A1-BA: tags, dashes, quotes, symbols) | - |

Until everything is translated, the build also keeps the game's own 16x16 glyphs that the remaining Japanese uses.
