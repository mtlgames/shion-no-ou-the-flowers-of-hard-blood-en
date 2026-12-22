# Save Format Layout (`0x02230E88`, `0x1F0` bytes inside 512 B EEPROM)

Verified against a genuine game-written DeSmuME `.dsv` save (634 B = 512 B EEPROM + 122 B DeSmuME footer) and disassembly of `0x020139F4` (load), `0x02013B78` (init), `0x02013CC0` (save), and `0x0200FE60` (checksum).

| Offset | Size | Type | Field | Notes |
|---|---|---|---|---|
| `+0x000` | `0x28` | `10 × u32le` | Options | All initialized to `1` by `0x02013B78(1)`; preserved across story reset `0x02013B78(0)`. `+0x020` = text display speed. |
| `+0x028` | `0x20` | `8 × u32le` | VS wins | Indexed by player character (`0..7`). |
| `+0x048` | `0x20` | `8 × u32le` | VS losses | Indexed by player character (`0..7`). |
| `+0x068` | `0x20` | `8 × u32le` | VS select counts | Indexed by player character (`0..7`). |
| `+0x088` | `0x04` | `u32le` | Clear count | Incremented by ending (`0x0214A6D8..0x0214A6E8`). |
| `+0x08C` | `0x04` | `u32le` | Story case index | `0..40` (`0x00..0x28`), switched on by `0x0213DE0C`. |
| `+0x090` | `0x04` | `u32le` | Story sub-state | Match/dialogue progress inside current case. |
| `+0x094` | `0x04` | `u32le` | Story sub-flag | Cleared before ending. |
| `+0x098` | `0x2C` | `11 × u32le` | Gallery unlocks | CGs `bg30..bg40` (`0x02230F20`). |
| `+0x0C4` | `0xE0` | `2×7×4 × u32le` | Problem clears | `0x02230F4C`, stride `0x70` per difficulty (`0` beg, `1` adv), `0x10` per opponent (`0..6`). |
| `+0x1A4` | `0x44` | `17 × u32le` | Tutorial clears | `0x0223102C`, lessons `0..16`. |
| `+0x1E8` | `0x04` | `u32le` | Magic | Must equal `0x12345678` (`0x02231070`). |
| `+0x1EC` | `0x04` | `u32le` | Checksum | `sum(u32le[0x000..0x1EC]) & 0xFFFFFFFF` (`0x0200FE60`). |

## Story Case Index (`+0x08C`) Chapter Map
- `0`: Ch 1 (`wasu01` after intro dialogue), `1`: Ch 1 match (`mentu`)
- `3`: Ch 2 (`wasu02`), `6`: Ch 3 (`wasu03`), `11`: Ch 4 (`wasu04`), `14`: Ch 5 (`wasu05`)
- `19`: Ch 6 (`wasu06`), `22`: Ch 7 (`wasu07`), `27`: Ch 8 (`wasu08`), `30`: Ch 9 (`wasu09`)
- `35`: Ch 10 (`wasu10`), `36`: Ch 10 match, `39`: Finale dialogue -> `0x02017504` (ending + credits)
