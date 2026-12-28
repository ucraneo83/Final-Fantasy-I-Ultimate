-- Mesen: the extra dungeons on the console's own timing: every kind of floor, walking about, the bosses, the ride in the barrel
local T = dofile(os.getenv("FF1T").."/lib.lua")
local S = T.sym
local n = 0
local function shot(name) n = n + 1; T.shot(string.format("%02d_%s", n, name)) end
local CAVE = {{134, 141}, {95, 60}, {98, 162}, {204, 179}}
local function script(...)
  for i, v in ipairs({...}) do T.w(0x6CC0 + i - 1, v) end
  T.w(0x6CC0 + select("#", ...), 0); T.w16(S.soc_ev, 0x6CC0)
end
local function live() for c = 0, 3 do T.w16(0x610A + 0x40 * c, 900) end end
local moved, floors = 0, 0
T.run(function()
  T.continue()
  T.w(S.item_canoe, 1); T.w(S.item_floater, 1); T.w(S.item_oxyale, 1)
  for _, o in ipairs({"orb_earth", "orb_fire", "orb_water", "orb_air"}) do T.w(S[o], 1) end
  local part = os.getenv("PART") or "floors"
  if part == "ride" then
    T.w(0x45, 0x80 + tonumber(os.getenv("ONRAC"))); T.wait(300); T.check(T.r(S.cur_map) == 6, "in Onrac")
    T.w(S.u_ride, 1); T.w(S.tileprop, 0x80); T.w(S.tileprop + 1, 32); T.press("down", 10, 0)
    T.w(S.tileprop, 0x80); T.w(S.tileprop + 1, 32)
    T.check(T.till(function() return T.r(S.tune_on) ~= 0 end, 400), "the ride begins"); 
    for i = 1, 8 do T.wait(85); shot("ride") end
    T.till(function() return T.r(S.u_ride) == 0 end, 400); T.wait(150); shot("shrine")
    T.check(T.r(S.cur_map) == 44, "in the Sunken Shrine: map %d", T.r(S.cur_map))
    return
  end
  local d = tonumber(os.getenv("CAVE")) + 1
  T.w(S.ow_scroll_x, CAVE[d][1] - 7); T.w(S.ow_scroll_y, CAVE[d][2] + 1 - 7)
  if d == 3 then T.w(S.vehicle, 4); T.w(S.vehicle_next, 4); T.w(S.ship_vis, 1); T.w(S.ship_x, CAVE[d][1]); T.w(S.ship_y, CAVE[d][2] + 1) end
  T.press("start"); T.wait(80); T.press("b"); T.wait(120); T.press("up", 10); T.wait(220)
  T.check(T.r(S.cur_map) >= 0x80, "in cave %d: map %02X", d - 1, T.r(S.cur_map)); shot("entrance")
  for f in os.getenv("FLOORS"):gmatch("%d+") do
    f = tonumber(f)
    T.w(S.soc_floor, 3); script(12, f, 0); T.wait(260); live(); T.w(S.battlerate, 0)       -- (no battles by chance)
    T.check(T.r(S.cur_map) == 0x80 + f, "floor %d", f); if os.getenv("FIRST") then shot("first" .. f) end
    local a, b = T.r(S.sm_scroll_x), T.r(S.sm_scroll_y)
    for _, k in ipairs({"up", "left", "down", "right"}) do
      T.press(k, 60, 20); if T.r(S.sm_scroll_x) ~= a or T.r(S.sm_scroll_y) ~= b then moved = moved + 1; a, b = T.r(S.sm_scroll_x), T.r(S.sm_scroll_y) end
      if T.r(S.cur_map) ~= 0x80 + f then break end
    end
    if T.r(S.cur_map) ~= 0x80 + f then T.log("   (through a door to map %02X)", T.r(S.cur_map)); T.wait(120) end
    floors = floors + 1; shot("floor" .. f)
  end
  T.check(moved > floors, "the party walks: %d times on %d floors", moved, floors)
end)
