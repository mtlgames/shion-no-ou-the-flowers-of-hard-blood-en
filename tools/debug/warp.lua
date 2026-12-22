-- Debug warp for Shion no Ou (NDS): cold boot -> WaitVBlank hook inside mycom() (0x02013E34) -> any scene.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='story_ch1'" --frames 300 --sheet
--   options, each --var NAME=LUA:
--     UNLOCK=1      unlock all 11 gallery CGs (0x02230F20) + clear count + tutorial flags
--     FAST=1        set text speed option to fastest (save+0x20 = 2)
--     CASE=N        override story case index (0..40) for story_* scenes
--     LESSON=N      override tutorial lesson index (0..11 rules, 12..17 practice)
--     CG=N          override gallery CG index (0..10 = bg30..bg40, 11 = gallery grid)
--     CHARA=N       override player stat card index (1..8 = player0..player7)
--     CREDITS_Y=N   starting scroll Y for credits (default 0x180, range -99..0xD48)
--     VIEW_ADDR=0x..  string viewer (run with --debugger): swap arm9.r1 at 0x02017E88 with VIEW_ADDR
--     VIEW_LIST={..}  string viewer sequence (run with --debugger): cycle through addresses, log TEXT %08X
--     VIEW_FILE=PATH  string viewer from file (one hex address per line; run with --debugger)
--     LOG_TEXT=1      log TEXT %08X for every string drawn at 0x02017E88 (and ARM9_TEXT strcpy/sprintf; run with --debugger)
--     BANNER=0..5     force animf0..5 banner id on 0x020199C0 (run with --debugger)
--     DUMP_PPU=PREFIX dump PPU (vram/pal/oam/io) at frame DUMP_FRAME (default: 200)
--   scene_states.py regen also passes SCENE_FLAG/SCENE_VAL: logs "SCENE_OK <scene>" / "SCENE_FAIL <scene>".
--
-- Note: DeSmuME QA fork JIT misses one-shot exec hooks on NitroMain function entries AND does not redirect
-- arm9.r15 inside registerexec(0x0201197C). Instead we redirect arm9.r14 so WaitVBlank's own `pop {r3, pc}`
-- branches cleanly to the target (or call-stub setting r0 via callee-saved registers r4..r11).
-- Lua 5.1 safe.

local function peek(a) return memory.readbyte(a) end
local function peek32(a) return memory.readdword(a) end
local function poke32(a, v) return memory.writedword(a, v) end

local SAVE_BASE   = 0x02230E88
local SAVE_MAGIC  = 0x02231070
local MAGIC_VAL   = 0x12345678
local VB_ADDR     = 0x0201197C
local MYCOM_VB_LR = 0x02013E34
local MAIN_LOOP   = 0x02000C3C

local function set_story_case(n)
  return function()
    poke32(SAVE_BASE + 0x8C, n)
    poke32(SAVE_BASE + 0x90, 0)
    poke32(SAVE_BASE + 0x94, 0)
    poke32(0x022310CC, 1)
  end
end

local function unlock_all_save()
  poke32(SAVE_BASE + 0x88, 1)
  for i = 0, 10 do poke32(0x02230F20 + i * 4, 1) end
  for i = 0, 16 do poke32(0x0223102C + i * 4, 1) end
end

-- Helper: jump straight into a top-level mode or an existing caller stub that sets r0 before BL.
-- Note: r4..r11 are preserved across WaitVBlank (0x0201197C).
local SCENES = {
  mycom             = { stay = true },
  opening           = { fn = 0x02013ED4 },
  title             = { fn = 0x020148A8 },
  main_menu         = { fn = MAIN_LOOP, r4 = 1 },
  story_ch1         = { fn = 0x0213DE0C, setup = set_story_case(CASE or 0) },
  story_ch1_match   = { fn = 0x0213DE0C, setup = set_story_case(1) },
  story_ch2         = { fn = 0x0213DE0C, setup = set_story_case(3) },
  story_ch3         = { fn = 0x0213DE0C, setup = set_story_case(6) },
  story_ch4         = { fn = 0x0213DE0C, setup = set_story_case(11) },
  story_ch5         = { fn = 0x0213DE0C, setup = set_story_case(14) },
  story_ch6         = { fn = 0x0213DE0C, setup = set_story_case(19) },
  story_ch7         = { fn = 0x0213DE0C, setup = set_story_case(22) },
  story_ch8         = { fn = 0x0213DE0C, setup = set_story_case(27) },
  story_ch9         = { fn = 0x0213DE0C, setup = set_story_case(30) },
  story_ch10        = { fn = 0x0213DE0C, setup = set_story_case(35) },
  story_ch10_match  = { fn = 0x0213DE0C, setup = set_story_case(36) },
  story_finale      = { fn = 0x0213DE0C, setup = set_story_case(39) },
  ending            = { fn = 0x02017504 },
  credits           = { fn = 0x02017504, credits_skip = true },
  tutorial_menu     = { fn = 0x02135538 },
  tutorial_rule     = { fn = 0x02135AF0, r4 = LESSON or 1, sp_pad = 0x48 },
  tutorial_practice = { fn = 0x02135AFC, r4 = LESSON or 12, sp_pad = 0x48 },
  problems_beg      = { fn = 0x02016230, sp_pad = 0xA0 },
  problems_adv      = { fn = 0x02016270, sp_pad = 0xA0 },
  gallery_menu      = { fn = 0x02015EB4, sp_pad = 0xA0, setup = function() unlock_all_save() end },
  vs_select         = { fn = 0x02016338 },
  player_card       = { fn = 0x02018764, setup = function() poke32(0x0222EF64, CHARA or 1) end },
  vs_mode           = { fn = 0x020189D0, setup = function() poke32(0x02230D30, 0) end },
  vs_data           = { fn = 0x02018F30 },
  kifu              = { fn = 0x02019138 },
  option            = { fn = 0x02000C84 },
}

local function cheats()
  if FAST then poke32(SAVE_BASE + 0x20, 2) end
end

local function reset_io()
  poke32(0x0400006C, 0)
  poke32(0x0400106C, 0)
  for a = 0x04000010, 0x0400001C, 4 do poke32(a, 0) end
  for a = 0x04001010, 0x0400101C, 4 do poke32(a, 0) end
end

local warped = SCENE == nil or SCENE == ""
local spec = warped and nil or SCENES[SCENE]
if not warped and not spec then error("warp.lua: no scene " .. tostring(SCENE)) end
if spec and spec.stay then warped = true end

local credits_jumped = false
local last_vb_lr = 0

-- String viewer / text coverage hooks (run with --debugger so exec hooks always fire)
local view_list = nil
local view_idx = 1
if VIEW_FILE then
  view_list = {}
  local path = VIEW_FILE
  if ROOT and not path:match("^[A-Za-z]:") and not path:match("^/") then path = ROOT .. path end
  local f = assert(io.open(path, "r"))
  for line in f:lines() do
    local hex = line:match("([0-9A-Fa-f]+)")
    if hex then view_list[#view_list + 1] = tonumber(hex, 16) end
  end
  f:close()
elseif VIEW_LIST and #VIEW_LIST > 0 then
  view_list = VIEW_LIST
elseif VIEW_ADDR then
  view_list = { VIEW_ADDR }
end
if view_list then
  L.on_exec(0x02017E88, function()
    if view_idx <= #view_list then
      local addr = view_list[view_idx]
      memory.setregister("arm9.r1", addr)
      if VIEW_RESET then
        memory.setregister("arm9.r0", 0)
        memory.writedword(memory.getregister("arm9.r13"), 0)
      end
      L.log(string.format("TEXT %08X", addr))
      view_idx = view_idx + 1
    end
  end)
elseif LOG_TEXT then
  L.on_exec(0x02017E88, function()
    local addr = memory.getregister("arm9.r1")
    L.log(string.format("TEXT %08X", addr))
  end)
  local function log_arm9_r1()
    local addr = memory.getregister("arm9.r1")
    if addr >= 0x021BBF1C and addr < 0x021D8A0C then
      L.log(string.format("TEXT %08X", addr))
    end
  end
  L.on_exec(0x0200D744, log_arm9_r1) -- strcpy (furigoma)
  L.on_exec(0x0200D5CC, log_arm9_r1) -- sprintf (hint formats)
end

if BANNER ~= nil then
  L.on_exec(0x020199C0, function()
    memory.setregister("arm9.r0", BANNER)
    L.log(string.format("BANNER %d frame %d", BANNER, L.frame))
  end)
end

-- Diagnostic mode: track which real game state WaitVBlank returned to
L.on_exec(VB_ADDR, function()
  local lr = memory.getregister("arm9.r14")
  last_vb_lr = lr
  if not warped then
    if peek32(SAVE_MAGIC) ~= MAGIC_VAL then return end
    if lr == MYCOM_VB_LR then
      local sp_base = memory.getregister("arm9.r13") + 0x30
      if UNLOCK then unlock_all_save() end
      if spec.setup then spec.setup() end
      reset_io()
      memory.setregister("arm9.r13", sp_base - (spec.sp_pad or 0))
      if spec.r4 ~= nil then memory.setregister("arm9.r4", spec.r4) end
      memory.setregister("arm9.r14", spec.fn)
      warped = true
      L.log(string.format("WARP %s frame %d -> 0x%08x", SCENE, L.frame, spec.fn))
    end
  elseif spec and spec.credits_skip and not credits_jumped then
    if lr == 0x02017744 or lr == 0x0201774C then
      memory.setregister("arm9.r6", CREDITS_Y or 0x180)
      credits_jumped = true
      L.log(string.format("CREDITS_JUMP frame %d r6=0x%x", L.frame, CREDITS_Y or 0x180))
    end
  end
end)

local last
local dumped = false
L.on_frame(function(n)
  cheats()
  if DUMP_PPU and not dumped and n == (DUMP_FRAME or 200) then
    L.dump_ppu(DUMP_PPU)
    dumped = true
    L.log("DUMP_PPU " .. DUMP_PPU .. " frame " .. n)
  end
  if LOG_STATE and n == LOG_STATE then
    L.log(string.format(
      "STATE %s vb=0x%08x story=%d d3c=%d tl=%d pc=%d sf=%d btn=%d p0=%02x p1=%02x p4=%02x p5=%02x v0=%02x v1=%02x",
      tostring(SCENE), last_vb_lr, peek(SAVE_BASE + 0x8C), peek(0x02230D3C), peek(0x021B5018),
      peek(0x0222EF64), peek(0x022310CC), peek(0x021588E0),
      peek(0x05000002), peek(0x05000003), peek(0x05000402), peek(0x05000403),
      peek(0x06000000), peek(0x06200000)
    ))
  end
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
