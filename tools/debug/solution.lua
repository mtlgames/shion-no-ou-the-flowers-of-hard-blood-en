-- Shogi problems: show the solution text (field s2) wherever the match menu would show the problem (s1), so its box
-- can be seen without solving the puzzle. Both go through ShowText 0x02019450; s2 sits 0x140 after s1.
--   emu.py ROM --debugger --script tools/debug/warp.lua --script tools/debug/solution.lua --var "SCENE='problems_beg'"
L.on_exec(0x02019450, function()
  local a = memory.getregister("arm9.r0")
  local off = a - 0x021D8A0C
  if off >= 0 and off < 86 * 0x30C and off % 0x30C == 4 then
    memory.setregister("arm9.r0", a + 0x140)
    L.log(string.format("SOLUTION problem %d at 0x%08x", math.floor(off / 0x30C), a + 0x140))
  end
end)
