-- Test base for FF1 (NES) in the headless Mesen harness (~/ff1-work/harness).
-- A test is a Lua script:   local T = dofile(os.getenv("FF1T").."/lib.lua")
--                           T.run(function() T.wait(60) T.press("start") ... end)
-- Everything in the function runs as a coroutine, one step per frame.
local T = {}
local out = os.getenv("OUT") or "."
local ram, sav = emu.memType.nesInternalRam, emu.memType.nesSaveRam
local prg = emu.memType.nesPrgRom
local logf = io.open(out .. "/log.txt", "w")
function T.log(...) logf:write(string.format(...) .. "\n"); logf:flush() end
T.fails = 0
function T.check(ok, ...)
  T.log((ok and "ok    " or "FAIL  ") .. string.format(...))
  if not ok then T.fails = T.fails + 1 end
  return ok
end
-- labels of the build (ld65 -Ln)
T.sym = {}
local lf = io.open(os.getenv("LBL") or "", "r")
if lf then
  for l in lf:lines() do
    local a, n = l:match("^al (%x+) %.(.+)$")
    if a then T.sym[n] = tonumber(a, 16) end
  end
  lf:close()
end
-- memory: cpu addresses 0000-07FF (work RAM) and 6000-7FFF (battery RAM)
function T.r(a) if a >= 0x6000 then return emu.read(a - 0x6000, sav) end return emu.read(a, ram) end
function T.w(a, v) if a >= 0x6000 then emu.write(a - 0x6000, v, sav) else emu.write(a, v, ram) end end
function T.r16(a) return T.r(a) + 256 * T.r(a + 1) end
function T.w16(a, v) T.w(a, v & 255); T.w(a + 1, v >> 8) end
function T.rom(bank, a) return emu.read(bank * 0x4000 + (a & 0x3FFF), prg) end
function T.wrom(bank, a, v) emu.write(bank * 0x4000 + (a & 0x3FFF), v, prg) end
T.frame = 0
T.held = {}
function T.wait(n) for _ = 1, n or 1 do coroutine.yield() end end
function T.press(b, hold, after)
  for x in b:gmatch("[^+]+") do T.held[x] = true end
  T.wait(hold or 3)
  T.held = {}
  T.wait(after or 3)
end
function T.shot(name)
  local png = emu.takeScreenshot()
  local fh = io.open(string.format("%s/%s.png", out, name), "wb"); fh:write(png); fh:close()
end
function T.ppu(a) return emu.read(a, emu.memType.nesPpuMemory) end
-- wait until cond() holds; false after n frames
function T.till(cond, n) for _ = 1, n or 600 do if cond() then return true end coroutine.yield() end return false end
-- fn(a) when the cpu runs address a (with bank b at $8000 if given)
function T.onexec(a, fn, bank)
  return emu.addMemoryCallback(function()
    if bank and T.r(0xF2) ~= bank then return end
    return fn()
  end, emu.callbackType.exec, a, a, emu.cpuType.nes)
end
local tasks = {}
-- savestates only work inside an exec callback: one is set for a moment
-- (an exec callback on every instruction makes the emulator ten times slower)
local function once(fn)
  local ref, done
  ref = emu.addMemoryCallback(function() if not done then done = true; fn() end end,
    emu.callbackType.exec, 0xC000, 0xFFFF, emu.cpuType.nes)
  T.till(function() return done end, 10)
  emu.removeMemoryCallback(ref, emu.callbackType.exec, 0xC000, 0xFFFF, emu.cpuType.nes)
end
function T.save(f) once(function() local fh = io.open(f, "wb"); fh:write(emu.createSavestate()); fh:close() end) end
function T.load(f) once(function() local fh = io.open(f, "rb"); emu.loadSavestate(fh:read("a")); fh:close() end) end
emu.addEventCallback(function()
  local any = false; for _ in pairs(T.held) do any = true end
  if any then emu.setInput(T.held, 0) end
end, emu.eventType.inputPolled)
function T.finish()
  T.log("%s: %d failed, frame %d", T.fails == 0 and "PASS" or "FAIL", T.fails, T.frame)
  logf:flush(); emu.stop(T.fails == 0 and 0 or 1)
end
function T.run(fn)
  local co = coroutine.create(fn)
  emu.addEventCallback(function()
    T.frame = T.frame + 1
    if coroutine.status(co) == "dead" then return end
    local ok, err = coroutine.resume(co)
    if not ok then T.fails = T.fails + 1; T.log("ERROR %s", tostring(err)); T.finish()
    elseif coroutine.status(co) == "dead" then T.finish() end
  end, emu.eventType.endFrame)
end
-- a savefile is loaded: title -> Continue -> overworld
function T.continue()
  T.wait(120); T.press("start"); T.wait(60)
  T.press("start"); T.wait(80); T.press("start"); T.wait(200)   -- Load Game, file 1
end
-- overworld shortcuts (standing still): the game's own transitions are triggered
function T.battle(f) T.w(0x6A, f); T.w(0x45, 0x40) end      -- formation f (+$80: B)
function T.warp(entr) T.w(0x45, 0x80 | entr) end            -- overworld entrance
function T.shop(id) T.w(0x51, id); T.w(0x50, 1) end          -- shop id
return T
