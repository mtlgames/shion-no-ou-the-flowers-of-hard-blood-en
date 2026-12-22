-- Playtest cheat: any end of a story match (a resignation or a loss included) moves the story on.
-- The story's match routine (0x0213D5E8) keeps the engine's result with `mov r4, r0` at 0x0213DB24; 0 sends the player
-- back to the title menu. This writes `mov r4, #1` there. RAM only: the ROM is not changed.
-- Every frame, not once: --state-in loads after this file runs, and the state brings the game's own code back.
--   play.py SESSION --rom R --state S --script tools/debug/winmatch.lua
L.on_frame(function()
  if memory.readdword(0x0213DB24) == 0xE1A04000 then
    memory.writedword(0x0213DB24, 0xE3A04001)
  end
end)
