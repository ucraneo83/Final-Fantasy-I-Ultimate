-- which RAM does the game touch? (run on the original ROM)
local T = dofile(os.getenv("FF1T").."/lib.lua")
local seen = {}
local function collect()
  for _, m in ipairs({{emu.memType.nesInternalRam, 0}, {emu.memType.nesSaveRam, 0x6000}}) do
    for _, c in ipairs({emu.counterType.writeCount, emu.counterType.readCount}) do
      for i, n in pairs(emu.getAccessCounters(m[1], c)) do if n > 0 then seen[m[2] + i - 1] = true end end
    end
  end
end
T.run(function()
  T.continue()
  emu.resetAccessCounters()
  T.held={left=true}; T.wait(100); T.held={}
  T.press("select"); T.wait(200); T.press("a"); T.wait(30); T.press("down"); T.press("a"); T.wait(60); T.press("b"); T.wait(200)
  T.held={select=true,b=true}; T.wait(6); T.held={}; T.wait(400); T.press("a"); T.wait(300)
  T.press("start"); T.wait(120)
  for m = 0, 4 do
    T.press("a"); T.wait(60); T.press("a"); T.wait(60); T.press("a"); T.wait(60); T.press("a"); T.wait(60)
    for _ = 1, 4 do T.press("b"); T.wait(40) end
    if T.r(0x48) then end
    T.press("start"); T.wait(150)
    for _ = 0, m do T.press("down"); T.wait(6) end
  end
  for _ = 1, 6 do T.press("b"); T.wait(40) end
  T.wait(100); T.shot("before_battle")
  for _, f in ipairs({0x00, 0x08, 0x30, 0x7A, 0x78, 0x81}) do
    T.battle(f)
    for i = 1, 90 do T.press("a"); T.wait(14); if i % 7 == 0 then T.press("down"); T.wait(8) end end
    T.shot("btl"..f)
    for i = 1, 6 do T.w(0x610A, 200); T.w(0x614A, 200); T.w(0x618A,200); T.w(0x61CA,200) end
    T.till(function() return T.r(0x4B) == 0x44 end, 900)
    for i = 1, 60 do T.press("a"); T.wait(14) end
  end
  for s = 0, 7 do T.shop(s*10+1); T.wait(200); for i=1,12 do T.press("a"); T.wait(30) end; T.shot("shop"..s); for i=1,12 do T.press("b"); T.wait(30) end end
  T.warp(8); T.wait(300); T.shot("map"); T.held={up=true}; T.wait(200); T.held={}; T.press("a"); T.wait(100); T.press("a"); T.wait(100)
  collect()
  local s, a = {}, nil
  local function range(lo, hi)
    for x = lo, hi + 1 do
      local free = x <= hi and not seen[x]
      if free and not a then a = x elseif not free and a then if x - a > 0 then s[#s+1] = string.format("%04X-%04X", a, x-1) end a = nil end
    end
  end
  range(0,0xFF); range(0x100,0x1FF); range(0x780,0x7FF); range(0x6000,0x60FF); range(0x6800,0x6FFF)
  T.log("untouched: %s", table.concat(s, " "))
end)
