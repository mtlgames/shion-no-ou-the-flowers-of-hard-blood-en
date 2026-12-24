-- Text hook for human QA sessions (humanqa.py play --hook) on the English build: logs "TEXT <address>" for each
-- string the game draws or copies, keyed as build/strings.tsv. It changes nothing in the game.
--   emu.py build/shion-no-ou_en.nds --debugger --script tools/debug/playlog.lua   (headless check)
-- L.log keeps the recency under humanqa.py, so a line shown again counts again. Not covered: text in pictures.
local function in_text(a)
  return (a >= 0x0C000000 and a < 0x0C040000)   -- the text bank (tools/insert.py BANK)
      or (a >= 0x021BBF1C and a < 0x021EA000)   -- text left in the ARM9 (picture names lie below) and problem slots
end

local function log_r1()
  local a = memory.getregister("arm9.r1")
  if a and in_text(a) then L.log(string.format("TEXT %08X", a)) end
end

L.on_exec(0x02017E88, log_r1)  -- text renderer
L.on_exec(0x0200D744, log_r1)  -- strcpy (furigoma)
L.on_exec(0x0200D5CC, log_r1)  -- sprintf (hint formats)
