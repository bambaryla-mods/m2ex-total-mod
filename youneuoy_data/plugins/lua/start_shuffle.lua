-- Randomized AI starts (2026-12-18): factions of one group swap their whole start holdings at a new campaign.
-- Loaded by luapluginscript.lua before start_panel.lua (the panel shows the on/off row, _G.ss63Shuffle.enabled).
-- Data: start_shuffle/data.lua, descr_strat_default.txt and campaign_script_default.txt, from _session_tools/gen_start_shuffle.py.
--   newGameStart  (Start Campaign pressed, nothing built yet): draw the shuffle, write the shuffled descr_strat and the
--                 campaign_script with the moved factions' reinforcements, heirs and surges in their new homes
--   newGameLoaded (the world is built): write both defaults back, so the files on disk stay the default
-- script/ss63/start_shuffle.nut reads who holds which home at turn 0 and fixes cores, faiths and garrisons.

local function here()
  local ok, info = pcall(debug.getinfo, 1, "S")
  local src = ok and info and info.source or ""
  return src:gsub("\\", "/"):match("^@(.*/)[^/]*$") or "mods/SS6.3/youneuoy_data/plugins/lua/"
end
local DIR = here()
local MOD = DIR:match("^(.*/)youneuoy_data/plugins/lua/$") or "mods/SS6.3/"
local CAMP = MOD .. "data/world/maps/campaign/imperial_campaign/"
local FILES = {   -- live file, its stored default
  { CAMP .. "descr_strat.txt", DIR .. "start_shuffle/descr_strat_default.txt" },
  { CAMP .. "campaign_script.txt", DIR .. "start_shuffle/campaign_script_default.txt" },
}
local MARK = ";;; SHUFFLED START"

local function say(msg)
  print("ss63.start_shuffle: " .. msg)
end

_G.ss63Shuffle = _G.ss63Shuffle or { enabled = true, last = "" }
local S = _G.ss63Shuffle

local function readAll(path)
  local f = io.open(path, "rb")
  if not f then return nil end
  local t = f:read("*a")
  f:close()
  return t
end

local function writeAll(path, text)
  local f = io.open(path, "wb")
  if not f then return false end
  f:write(text)
  f:close()
  return true
end

local okData, D = pcall(dofile, DIR .. "start_shuffle/data.lua")
if not okData then
  say("data unavailable: " .. tostring(D))
  D = nil
end

-- a crash between Start and the built world (or a Start that went back to the menu) leaves the shuffled files: put
-- the defaults back; run at plugin load and before every draw
local function restoreMarked()
  for _, fp in ipairs(FILES) do
    local live = readAll(fp[1])
    if live and live:sub(1, #MARK) == MARK then
      local def = readAll(fp[2])
      if def and writeAll(fp[1], def) then say("restored the default " .. fp[1] .. " (left shuffled by an earlier start)") end
    end
  end
end
restoreMarked()

local function replacePlain(s, old, new)
  local i, j = s:find(old, 1, true)
  if not i then return s, false end
  return s:sub(1, i - 1) .. new .. s:sub(j + 1), true
end

-- faction -> the faction whose home it takes
local function draw()
  local took = {}
  for _, g in ipairs(D.groups) do
    local fs = g.factions
    if g.kind == "perm" then
      local homes = {}
      for i, f in ipairs(fs) do homes[i] = f end
      for i = #homes, 2, -1 do
        local j = math.random(1, i)
        homes[i], homes[j] = homes[j], homes[i]
      end
      for i, f in ipairs(fs) do took[f] = homes[i] end
    else
      local k = math.random(1, #fs)          -- 1 = the first faction stays, else it swaps with fs[k]
      if k > 1 then
        took[fs[1]] = fs[k]
        took[fs[k]] = fs[1]
      end
    end
  end
  return took
end

local wrote = false

local function restore()
  if not wrote then return end
  local n = 0
  for _, fp in ipairs(FILES) do
    local def = readAll(fp[2])
    if def and writeAll(fp[1], def) then n = n + 1 end
  end
  say("default files written back: " .. n .. " of " .. #FILES)
  wrote = false
end

-- the default campaign_script with the spawns of every moved faction put in the home it took; nil if a line is stale
local function shuffledScript(def, took)
  local L, n = {}, 0
  for l in (def .. "\n"):gmatch("(.-)\n") do n = n + 1; L[n] = l end
  for f, h in pairs(took) do
    if f ~= h then
      for _, r in ipairs((D.spawns[f] or {})[h] or {}) do
        if L[r[1]] ~= r[2] then return nil end
        L[r[1]] = r[3]
      end
    end
  end
  return table.concat(L, "\n", 1, n)
end

local function shuffle()
  wrote = false
  restoreMarked()
  if not S.enabled then S.last = "fixed"; say("off: default homes"); return end
  if not D then say("no data: default homes"); return end
  local def, sdef = readAll(FILES[1][2]), readAll(FILES[2][2])
  for i, fp in ipairs(FILES) do
    local live, d = readAll(fp[1]), (i == 1 and def or sdef)
    if not d or not live then say("cannot read " .. fp[1] .. " or its default: default homes"); return end
    if live ~= d then
      say(fp[1] .. " differs from its start_shuffle default (re-run gen_start_shuffle.py): default homes")
      return
    end
  end
  math.randomseed(os.time() + math.floor((os.clock() or 0) * 1000))
  local took = draw()
  local out, moved, parts = def, 0, {}
  for f, h in pairs(took) do
    if f ~= h then
      local v = D.variant[f] and D.variant[f][h]
      local ok
      if v then out, ok = replacePlain(out, D.body[f], v) end
      if ok then
        moved = moved + 1
        parts[#parts + 1] = f .. "->" .. h
      else
        say("no variant " .. f .. " -> " .. h .. ": default homes")
        return
      end
    end
  end
  if moved == 0 then S.last = "no swaps"; say("drew no swaps"); return end
  local script = shuffledScript(sdef, took)
  if not script then say("campaign_script spawn lines do not match the data (re-run gen_start_shuffle.py): default homes"); return end
  table.sort(parts)
  S.last = table.concat(parts, " ")
  local head = MARK .. " (start_shuffle.lua, restored once the world is built): " .. S.last .. "\n"
  wrote = true                                   -- from here on restore() puts the defaults back whatever happens
  if not (writeAll(FILES[1][1], head .. out) and writeAll(FILES[2][1], head .. script)) then
    say("cannot write the shuffled files: default homes")
    restore()
    return
  end
  say("shuffled " .. moved .. ": " .. S.last)
end

local prevStart = onNewGameStart
function onNewGameStart(...)
  local ok, err = pcall(shuffle)
  if not ok then say("shuffle failed: " .. tostring(err)) end
  if prevStart then return prevStart(...) end
end

local prevLoaded = onNewGameLoaded
function onNewGameLoaded(...)
  local ok, err = pcall(restore)
  if not ok then say("restore failed: " .. tostring(err)) end
  if prevLoaded then return prevLoaded(...) end
end

say("ready" .. (D and "" or " (no data)"))
