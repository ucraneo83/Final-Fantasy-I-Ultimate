-- Mesen: the script on the real screens: dialogue with pages, every menu, shops,
-- battle, the bridge scene, Chaos and the whole ending (pictures to look at)
local T = dofile(os.getenv("FF1T").."/lib.lua")
local n = 0
local function shot(name) n = n + 1; T.shot(string.format("%02d_%s", n, name)) end
local function kill()                       -- all monsters down to 1 HP, the party cannot die
  for i = 0, 8 do T.w16(0x6BD3 + 20 * i + 2, 1) end
  for c = 0, 3 do T.w16(0x610A + 0x40 * c, 900) end
end
T.run(function()
  T.continue()
  local part = os.getenv("PART") or "menus"
  if part == "menus" then
    T.press("start"); T.wait(80); shot("main")
    T.press("a"); T.wait(80); shot("items"); T.press("a"); T.wait(60); shot("item_text"); T.press("b"); T.wait(80); T.press("b"); T.wait(80)
    T.press("down"); T.press("a"); T.wait(20); T.press("right"); T.press("a"); T.wait(80); shot("magic"); T.press("b"); T.wait(80)
    T.press("down"); T.press("down"); T.press("a"); T.wait(20); T.press("a"); T.wait(150); T.press("a"); T.wait(120); shot("equip")
    T.press("b"); T.wait(120); T.press("b"); T.wait(80)
    T.press("up"); T.press("a"); T.wait(20); T.press("a"); T.wait(80); shot("status"); T.press("b"); T.wait(80); T.press("b"); T.wait(80)
    for _, i in ipairs({1, 11, 21, 51, 61}) do
      T.w(0x51, i); T.w(0x50, 1); T.wait(200); T.press("a"); T.wait(120); shot("shop" .. i)
      T.press("b"); T.wait(80); T.press("b"); T.wait(80); T.press("a"); T.wait(80); T.press("a"); T.wait(200)
    end
  elseif part == "new" then                 -- save in a dungeon, Config, best gear, amounts
    T.press("start"); T.wait(80)
    for _ = 1, 5 do T.press("down"); T.wait(10) end
    T.press("a"); T.wait(80); T.press("right"); T.wait(20); shot("config"); T.press("b"); T.wait(80)
    for _ = 1, 2 do T.press("down"); T.wait(10) end
    T.press("a"); T.wait(20); T.press("a"); T.wait(150); T.press("select"); T.wait(200); shot("best")
    T.press("b"); T.wait(80); T.press("b"); T.wait(100)
    T.w(0x51, 1); T.w(0x50, 1); T.wait(200); T.press("a"); T.wait(120); T.press("down"); T.wait(10); T.press("a"); T.wait(120)
    T.press("right"); T.wait(40); shot("amount"); T.press("a"); T.wait(150); shot("bought")
    T.press("b"); T.wait(80); T.press("b"); T.wait(200)
    T.w(0x45, 0x8E); T.wait(300); shot("cave")
    T.press("start"); T.wait(80); T.press("up"); T.wait(10); T.press("a"); T.wait(60); shot("save"); T.press("a"); T.wait(80); shot("file"); T.press("a"); T.wait(80); shot("saved")
    T.press("a"); T.wait(80); T.press("b"); T.wait(150); shot("cave")
    emu.reset(); T.wait(200); shot("title"); T.press("start"); T.wait(80); T.press("start"); T.wait(80); shot("load"); T.press("start"); T.wait(300); shot("continued")
  elseif part == "items" then               -- shop comparison, items, Equip in battle
    for i = 0, 42 do T.w(0x6036 + i, 3) end
    T.w(0x6061 + 38, 1); T.w(0x6061 + 40, 1); T.w(0x60A1 + 26, 1)
    T.w(0x51, 3); T.w(0x50, 1); T.wait(200); T.press("a"); T.wait(120); T.press("down"); T.wait(60); shot("shop")
    T.press("a"); T.wait(100); shot("amount"); T.press("b"); T.wait(60); T.press("b"); T.wait(60); T.press("b"); T.wait(200)
    T.w(0x51, 21); T.w(0x50, 1); T.wait(260); shot("magic"); T.press("b"); T.wait(200)
    T.press("start"); T.wait(80); T.press("a"); T.wait(120); shot("items"); T.press("a"); T.wait(100); shot("target")
    T.press("b"); T.wait(100); T.press("b"); T.wait(100); T.press("b"); T.wait(150)
    T.w(0x6A, 0x0A); T.w(0x45, 0x40); T.wait(2200); shot("commands")
    for _ = 1, 2 do T.press("down"); T.wait(12) end
    T.press("a"); T.wait(90); shot("battle_items"); T.press("b"); T.wait(90)
    for _ = 1, 3 do T.press("down"); T.wait(12) end
    T.press("a"); T.wait(90); shot("equip"); T.press("a"); T.wait(90); shot("gear"); T.press("down"); T.wait(12); T.press("a"); T.wait(90); shot("changed")
    T.press("b"); T.wait(90); for i = 1, 8 do T.press("a"); T.wait(50) end
    for i = 1, 5 do T.wait(60); shot("round") end
  elseif part == "beasts" then              -- key items, forgetting a spell, the bestiary
    for i = 0, 15 do T.w(0x6E80 + i, 0xFF) end
    T.press("start"); T.wait(80); T.press("a"); T.wait(80); shot("items"); T.press("select"); T.wait(80); shot("key_items"); T.press("b"); T.wait(80)
    T.press("down"); T.wait(10); T.press("a"); T.wait(20); T.press("down"); T.wait(10); T.press("a"); T.wait(90); shot("magic")
    T.press("select"); T.wait(60); shot("forget"); T.press("a"); T.wait(90); shot("forgotten"); T.press("b"); T.wait(80); T.press("b"); T.wait(80)
    T.press("start"); T.wait(80); for _ = 1, 5 do T.press("down"); T.wait(10) end
    T.press("a"); T.wait(80); T.press("up"); T.wait(10); T.press("a"); T.wait(80); shot("bestiary"); T.press("a"); T.wait(80)
    for _, b in ipairs({0, 0x1B, 0x33, 0x55, 0x76, 0x77, 0x78, 0x79, 0x7D}) do
      T.w(0x344, b == 0 and 126 or b - 1); T.press("right"); T.wait(60); shot("beast")
    end
    T.press("b"); T.wait(80); T.press("b"); T.wait(80); shot("config"); T.press("b"); T.wait(80); shot("menu"); T.press("b"); T.wait(150); shot("map")
  elseif part == "soul" then                -- Soul of Chaos: a save made on a floor or beside a boss (SAV=...)
    shot("floor")
    if os.getenv("BOSS") then
      T.press("up", 3); T.wait(20); T.press("a"); T.wait(150); shot("words"); for _ = 1, 4 do T.press("a"); T.wait(40) end
      T.wait(420); shot("boss"); for _ = 1, 8 do T.press("a"); T.wait(40) end
      for _ = 1, 8 do T.wait(70); shot("round") end
      for _ = 1, 900 do T.press("a"); T.wait(6) end
      T.wait(200); shot("after")
    else
      local d = {"left", "right", "up", "down"}
      for k = 1, 160 do T.press(d[(k // 2) % 4 + 1], 12); T.wait(6); if T.r(0x6EAC) == 1 then break end end
      T.wait(420); shot("battle"); for _ = 1, 8 do T.press("a"); T.wait(40) end
      for _ = 1, 4 do T.wait(100); shot("round") end
      for _ = 1, 700 do T.press("a"); T.wait(6) end
      T.wait(200); shot("after")
    end
  elseif part == "talk" then
    T.w(0x620B, T.r(0x620B) | 2)             -- (the party understands Lufenian: long texts)
    T.w(0x45, 0x88); T.wait(300); shot("town")
    T.press("up", 60); T.wait(20)
    local k = 0
    for _, d in ipairs({"up", "left", "right", "up", "left", "up", "right", "down"}) do
      T.press(d, 20); T.wait(20); T.press("a"); T.wait(90)
      shot("talk_" .. d); T.press("a", 2, 1); for f = 1, 3 do T.wait(2); shot("turn" .. f) end
      T.wait(60); shot("page2"); for _ = 1, 4 do T.press("a"); T.wait(60) end
    end
  elseif part == "battle" then
    T.w(0x6A, 0x6E); T.w(0x45, 0x40); T.wait(480); shot("commands")
    T.press("down"); T.wait(10); T.press("a"); T.wait(80); shot("magic"); T.press("b"); T.wait(80)
    T.press("down"); T.press("down"); T.wait(10); T.press("a"); T.wait(80); shot("items"); T.press("b"); T.wait(80)
    for _ = 1, 8 do T.press("a"); T.wait(40) end
    for i = 1, 14 do T.wait(45); shot("round") end
  elseif part == "bridge" then
    T.w(0x6016, 1)
    for i = 1, 24 do T.wait(150); shot("bridge") end
  else                                      -- Chaos, then the whole ending
    for k = 1, 2 do                           -- three games are saved; they have to be there after THE END
      for i = 0, 666 do T.w(0x6400 + 667 * k + i, T.r(0x6400 + i)) end
    end
    local function files() local t = {}; for a = 0x6400, 0x6BD0 do t[#t + 1] = T.r(a) end; return t end
    local f0 = files()
    T.w(0x45, 0x88); T.wait(300)              -- from a map: only there the game goes on to the ending
    T.w(0x6A, 0x7B); T.w(0x44, 0x20)
    T.wait(480); shot("chaos")
    for r = 1, 40 do
      kill(); T.press("a"); T.wait(30)
      if r % 10 == 0 then shot("fight") end
    end
    for i = 1, 48 do T.wait(260); shot("ending") end
    for i = 1, 16 do T.wait(300); shot("theend") end
    local f1, d = files(), 0
    for i = 1, #f0 do if f0[i] ~= f1[i] then d = d + 1 end end
    T.check(d == 0, "the three save files after THE END: %d bytes changed", d)
  end
end)
