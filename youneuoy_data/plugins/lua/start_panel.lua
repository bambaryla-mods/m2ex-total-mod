-- Start randomizer: the front-end panel (2026-12-04, plan docs/superpowers/plans/2026-12-03-start-randomizer.md,
-- Task 4). Loaded by luapluginscript.lua. A small ImGui window, shown while no campaign or battle runs (the engine
-- cannot tell the front-end screens apart, so it shows on the main menu too), where the player chooses where the
-- Commonwealth begins: Poland (default), Random: World, Random: <part>, or Pick a region.
--
-- The choice crosses to Quirrel (script/ss63/start_move.nut) as three event counters, set in onNewGameLoaded, which
-- runs before Quirrel's newGameLoaded. Never set a counter in the front end: setScriptCounter there crashes the engine.
--   ss63_start_mode   0 Poland, 1 Random: World, 2 Random: <part>, 3 Pick
--   ss63_start_index  1-based part (mode 2) or region (mode 3), in start_pool_data.nut order
--   ss63_start_seed   the random draw's seed
-- The pool is read from script/ss63/start_pool_data.nut itself (one source: the generator writes only that file).

-- the mod root, from this file's own path (<mod>/youneuoy_data/plugins/lua/start_panel.lua, as luapluginscript.lua
-- loads it); the working directory is the game root (probe 2026-12-04)
local function modRoot()
  local ok, info = pcall(debug.getinfo, 1, "S")
  local src = ok and info and info.source or ""
  local root = src:gsub("\\", "/"):match("^@(.*/)youneuoy_data/plugins/lua/[^/]*$")
  return root or "mods/SS6.3/"
end
local POOL_FILE = modRoot() .. "script/ss63/start_pool_data.nut"

local function say(msg)
  print("ss63.start_panel: " .. msg)
end

-- { parts = { "Europe", ... }, regions = { { id, name, part, land }, ... } } in file order, or nil + reason
local function readPool()
  local f = io.open(POOL_FILE, "r")
  if not f then return nil, "cannot open " .. POOL_FILE end
  local text = f:read("*a")
  f:close()
  local pool = { parts = {}, regions = {} }
  local partsLine = text:match("\n%s*parts = %[([^\n]*)%]")
  if not partsLine then return nil, "no parts line" end
  for p in partsLine:gmatch('"([^"]+)"') do pool.parts[#pool.parts + 1] = p end
  for id, name, part, land in text:gmatch('\n%s*{ id = "([^"]+)", name = "([^"]+)", part = "([^"]+)", land = "([^"]+)"') do
    pool.regions[#pool.regions + 1] = { id = id, name = name, part = part, land = land }
  end
  if #pool.parts == 0 or #pool.regions == 0 then return nil, "empty pool" end
  return pool
end

local pool, poolErr = readPool()
if pool then
  say("pool: " .. #pool.parts .. " parts, " .. #pool.regions .. " regions")
else
  say("pool unavailable (" .. tostring(poolErr) .. "): only Poland can be chosen")
end

-- the parts that have candidates, with their 1-based index into pool.parts
local partRows = {}
if pool then
  for i, p in ipairs(pool.parts) do
    local n = 0
    for _, r in ipairs(pool.regions) do if r.part == p then n = n + 1 end end
    if n > 0 then partRows[#partRows + 1] = { index = i, name = p, count = n } end
  end
end

-- the choice: mode 0..3 as in the counters, index as in ss63_start_index (0 = none)
local mode, index = 0, 0
local inCampaign = false
local lastBattleFrame = -1000
local frame = 0

local function reset()
  mode, index = 0, 0
end

local function describe()
  if mode == 1 then return "Random: World" end
  if mode == 2 then return "Random: " .. pool.parts[index] end
  if mode == 3 then
    local r = pool.regions[index]
    return r.name .. " - " .. r.land
  end
  return "Poland"
end

local function seed()
  -- seconds since the epoch mixed with the process clock: differs between campaigns, fits a 31-bit counter
  return math.floor((os.time() * 1000 + math.floor(os.clock() * 1000)) % 2147483647)
end

local function setCounter(name, value)
  local ok, err = pcall(M2TWEOP.setScriptCounter, name, value)
  if not ok then say("setScriptCounter " .. name .. " failed: " .. tostring(err)) end
end

local function hidden()
  return inCampaign or frame - lastBattleFrame < 30 or type(ImGui) ~= "table"
end

local SCALE = 1.6   -- the game runs at desktop resolution; ImGui's default font is tiny there

local openWin, openChild = false, false   -- what an error inside panel() leaves to close

local function pickList()
  -- width 0 = as wide as the window; the window auto-fits the option rows above
  local child = ImGui.BeginChild and ImGui.BeginChild("ss63_start_pick", 0, 360 * SCALE, true)
  openChild = ImGui.BeginChild ~= nil
  if ImGui.SetWindowFontScale then ImGui.SetWindowFontScale(SCALE) end
  for _, pr in ipairs(partRows) do
    ImGui.Text(pr.name)
    for i, r in ipairs(pool.regions) do
      if r.part == pr.name then
        if ImGui.Selectable("   " .. r.name .. " - " .. r.land .. "##ss63r" .. i, mode == 3 and index == i) then
          mode, index = 3, i
        end
      end
    end
  end
  if ImGui.BeginChild then ImGui.EndChild() end
  openChild = false
  return child
end

local picking = false

-- the screen's width in pixels, or nil when this ImGui binding cannot tell
local function displayWidth()
  local ok, w = pcall(function() return ImGui.GetIO().DisplaySize.x end)
  if ok and type(w) == "number" and w > 0 then return w end
  ok, w = pcall(function() return ImGui.GetMainViewport().Size.x end)
  if ok and type(w) == "number" and w > 0 then return w end
  return nil
end

local WIDTH = 520           -- about the panel's width at SCALE, Pick list open
local FIRST_USE_EVER = 4    -- ImGuiCond_FirstUseEver: place it once, then the player may drag it anywhere
local placed = false

local function place()
  if placed or not ImGui.SetNextWindowPos then return end
  local w = displayWidth()
  local x = w and math.max(20, w - WIDTH - 40) or 20   -- top right when the width is known, else top left
  if not pcall(ImGui.SetNextWindowPos, x, 40, FIRST_USE_EVER) then
    ImGui.SetNextWindowPos(x, 40)   -- an older binding without the condition: set once, here
  end
  placed = true
end

local function panel()
  place()
  -- size 0 = auto-fit, every frame, so opening and closing the Pick list resizes the window
  if ImGui.SetNextWindowSize then ImGui.SetNextWindowSize(0, 0) end
  local show = ImGui.Begin("Where the Commonwealth begins")
  openWin = true
  if ImGui.SetWindowFontScale then ImGui.SetWindowFontScale(SCALE) end
  if show ~= false then
    if ImGui.Selectable("Poland##ss63m0", mode == 0) then reset(); picking = false end
    if pool then
      if ImGui.Selectable("Random: World##ss63m1", mode == 1) then mode, index = 1, 0; picking = false end
      for _, pr in ipairs(partRows) do
        if ImGui.Selectable("Random: " .. pr.name .. "##ss63p" .. pr.index, mode == 2 and index == pr.index) then
          mode, index = 2, pr.index
          picking = false
        end
      end
      if ImGui.Selectable("Pick a region...##ss63m3", mode == 3 or picking) then picking = not picking end
      if picking then pickList() end
    end
    if ImGui.Separator then ImGui.Separator() end
    ImGui.Text("Start: " .. describe())
  end
  ImGui.End()
  openWin = false
end

-- --- engine callbacks (each chains whatever an earlier script defined) ------------------------------------------
local prevDraw = draw
function draw(...)
  if prevDraw then prevDraw(...) end
  frame = frame + 1
  if hidden() then return end
  local ok, err = pcall(panel)
  if not ok then
    -- close what panel() left open, innermost first, so the ImGui stack stays balanced
    if openChild then pcall(ImGui.EndChild) end
    if openWin then pcall(ImGui.End) end
    openWin, openChild = false, false
    if frame % 600 == 1 then say("draw failed: " .. tostring(err)) end
  end
end

local prevBattleTick = onBattleTick
function onBattleTick(...)
  if prevBattleTick then prevBattleTick(...) end
  lastBattleFrame = frame
end

local prevStart = onNewGameStart
function onNewGameStart(...)
  if prevStart then prevStart(...) end
  inCampaign = true
end

local prevLoaded = onNewGameLoaded
function onNewGameLoaded(...)
  if prevLoaded then prevLoaded(...) end
  inCampaign = true
  setCounter("ss63_start_mode", mode)
  setCounter("ss63_start_index", index)
  setCounter("ss63_start_seed", seed())
  say("handed over: " .. describe() .. " (mode " .. mode .. ", index " .. index .. ")")
end

local prevSave = onLoadSaveFile
function onLoadSaveFile(...)
  if prevSave then prevSave(...) end
  inCampaign = true
end

local prevMap = onCampaignMapLoaded
function onCampaignMapLoaded(...)
  if prevMap then prevMap(...) end
  inCampaign = true
end

-- back on the main menu: the panel returns, set to Poland (unloadCampaign also fires when a NEW campaign starts, so
-- the reset lives here and not there)
local prevExit = onExitToMenu
function onExitToMenu(...)
  if prevExit then prevExit(...) end
  inCampaign = false
  reset()
  picking = false
end
