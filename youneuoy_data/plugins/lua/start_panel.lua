-- Start randomizer: the front-end panel (2026-12-04, plan docs/superpowers/plans/2026-12-03-start-randomizer.md,
-- Task 4). Loaded by luapluginscript.lua. A small ImGui window, shown while no campaign or battle runs (the engine
-- cannot tell the front-end screens apart, so it shows on the main menu too), where the player chooses where the
-- Commonwealth begins: Poland (default), Random: World, Random: <part>, or Pick a region.
--
-- The choice crosses to Quirrel (script/ss63/start_move.nut) as three event counters, set in onNewGameLoaded, which
-- runs before Quirrel's newGameLoaded. Never set a counter in the front end: setScriptCounter there crashes the engine.
--   ss63_start_mode   0 Poland, 1 Random: World, 2 Random: <part>, 3 Pick, 4 Four schools
--   ss63_start_index  1-based part (mode 2) or region (mode 3), in start_pool_data.nut order
--   ss63_start_seed   the seed of the further draws, when the shown region refuses
--   ss63_start_region 1-based region a Random choice drew here and showed on the map (modes 1 and 2, else 0)
--   ss63_start_p1..p4 mode 4: the land of each school's general, in SCHOOLS order (1-based region, POLAND_POINT = Poland)
-- Four schools (2026-12-24): each school's general gets a land of his own. A click on the row places all four at random;
-- then every click on the map places the general whose turn it is, and a click on a general's row makes it his turn.
-- A Random choice is drawn when it is clicked (clicking it again draws another), so the world map can show the place
-- before Start (2026-12-24). The map is a second window over the game's own small picture: start_map_data.lua and
-- data/ui/ss63/start_map.png, from _session_tools/gen_start_map.py. It can be clicked: land nobody can start in is grey, a
-- click on any other land picks it. Zoom: the buttons, the mouse wheel, and dragging moves the view.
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
local SCHOOLS = {         -- the order of start_move.nut SCHOOLS: name, who leads it, map colour (Burgher orange: the grey of the Schools map is lost on grey land)
  { "Polonus", "the king", { 0.95, 0.95, 0.92 } }, { "Britonus", "the heir", { 0.38, 0.72, 0.36 } },
  { "Romanus", "general", { 0.85, 0.25, 0.22 } }, { "Burgher", "general", { 0.95, 0.6, 0.15 } },
}
local POLAND_POINT = 1000
local points = { 0, 0, 0, 0 }   -- mode 4: the region of each school (0 = Poland)
local turn = 1                  -- mode 4: whose land the next click on the map sets
local drawn = 0          -- the region (1-based) a Random choice drew, 0 = none
local showMap = false    -- opens with the first click on a choice: the panel is on the main menu too
local inCampaign = false
-- A world was built, but its map has not opened yet (seconds since the epoch, nil = none waiting). After a map change the
-- game rebuilds map.rwm at launch by building a world behind the main menu: both new-game callbacks fire and no map ever
-- opens, so without this the panel stayed hidden for the whole session (2026-12-24). A real Start opens its map in ~2 s.
local builtAt = nil
local MAP_WAIT = 6
local lastBattleFrame = -1000
local frame = 0

local function reset()
  mode, index, drawn = 0, 0, 0
end

math.randomseed(os.time() + math.floor((os.clock() or 0) * 1000))

-- Random: World (part nil) or one part: draws a region, never the one just shown if there is another
local function drawRandom(part)
  local cand = {}
  for i, r in ipairs(pool.regions) do
    if (not part or r.part == part) and i ~= drawn then cand[#cand + 1] = i end
  end
  if #cand > 0 then drawn = cand[math.random(1, #cand)] end
end

-- the pool index the choice points at, 0 = Poland
local function chosenRegion()
  if mode == 3 then return index end
  return drawn
end

-- Four schools: four different lands, none of them where that general stands now
local function drawFour()
  local used, old = {}, points
  points = {}
  for i = 1, #SCHOOLS do
    local cand = {}
    for r = 1, #pool.regions do
      if not used[r] and r ~= old[i] then cand[#cand + 1] = r end
    end
    points[i] = cand[math.random(1, #cand)]
    used[points[i]] = true
  end
  turn = 1
end

-- a land clicked for the general whose turn it is; if another one stands there they change places
local function place4(region)
  for i = 1, #SCHOOLS do
    if i ~= turn and points[i] == region then points[i] = points[turn] end
  end
  points[turn] = region
  turn = turn % #SCHOOLS + 1
end

local function describe()
  if mode == 4 then return "Four schools" end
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
  if builtAt and os.time() - builtAt > MAP_WAIT then
    builtAt, inCampaign = nil, false
    say("a world was built without opening its map (map.rwm rebuild): panel back")
  end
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
          mode, index, drawn = 3, i, 0
          showMap = true
        end
      end
    end
  end
  if ImGui.BeginChild then ImGui.EndChild() end
  openChild = false
  return child
end

local picking = false

-- the screen's size in pixels, or nil when this ImGui binding cannot tell
local function displaySize()
  for _, get in ipairs({ function() return ImGui.GetIO().DisplaySize end, function() return ImGui.GetMainViewport().Size end }) do
    local ok, w, h = pcall(function() local s = get(); return s.x, s.y end)
    if ok and type(w) == "number" and type(h) == "number" and w > 0 and h > 0 then return w, h end
  end
  return nil
end

local WIDTH = 520           -- about the panel's width at SCALE, Pick list open
local FIRST_USE_EVER = 4    -- ImGuiCond_FirstUseEver: place it once, then the player may drag it anywhere
local placed = false

local function place()
  if placed or not ImGui.SetNextWindowPos then return end
  local w = displaySize()
  local x = w and math.max(20, w - WIDTH - 40) or 20   -- top right when the width is known, else top left
  if not pcall(ImGui.SetNextWindowPos, x, 40, FIRST_USE_EVER) then
    ImGui.SetNextWindowPos(x, 40)   -- an older binding without the condition: set once, here
  end
  placed = true
end

-- --- the world map ----------------------------------------------------------------------------------------------
local MAP_PNG = modRoot() .. "data/ui/ss63/start_map.png"
local MAP_DATA = modRoot() .. "youneuoy_data/plugins/lua/start_map_data.lua"
local shapes, picture            -- loaded when the map is first shown
local mapBroken = false          -- a failure switches the map off for the session; the panel itself goes on
local openMap = false
local openClip = nil             -- the draw list whose clip rectangle an error would leave pushed
-- the free part of the faction-select screen in its own 1024x768 units (data/menu/mtw2.lnt, ImpCam_choose_faction):
-- from the top-left corner to the description panel and down to the difficulty boxes. The window is pinned there.
local BOX = { w = 440, h = 603 }

local function loadMap()
  if picture then return end
  shapes = dofile(MAP_DATA)
  local _, _, img = M2TWEOP.loadTexture(MAP_PNG)
  if not img then error("cannot load " .. MAP_PNG) end
  picture = img
end

-- two numbers from a binding that returns them as such or as an ImVec2
local function xy(a, b)
  if type(a) == "number" then return a, b end
  return a.x, a.y
end

-- the view: zoom (1 = the whole world) and the middle of the picture on screen, in fractions of the whole picture
local MAX_ZOOM = 8
local zoom, midX, midY = 1, 0.5, 0.5
local dragX, dragY, dragged = nil, nil, 0     -- the mouse while its button is held on the map
local shownRegion = nil                       -- the choice the view was last made to show
local rowsAt = nil                            -- map row (in steps) -> { first, end, region, ... }: what lies under the mouse

local function clamp(v, a, b) return math.max(a, math.min(b, v)) end

local function setView(z, x, y)
  zoom = clamp(z, 1, MAX_ZOOM)
  local h = 0.5 / zoom
  midX, midY = clamp(x, h, 1 - h), clamp(y, h, 1 - h)
end

-- zoom by f; the point (fx, fy) of the window, in fractions of it, stays where it is
local function zoomAt(f, fx, fy)
  local z = clamp(zoom * f, 1, MAX_ZOOM)
  setView(z, midX + (fx - 0.5) * (1 / zoom - 1 / z), midY + (fy - 0.5) * (1 / zoom - 1 / z))
end

local function indexRows()
  rowsAt = {}
  local function add(e, region)
    local q = e.runs
    for i = 1, #q, 3 do
      local row = rowsAt[q[i]]
      if not row then row = {}; rowsAt[q[i]] = row end
      row[#row + 1], row[#row + 2], row[#row + 3] = q[i + 1], q[i + 2], region
    end
  end
  add(shapes.poland, 0)
  for i, r in ipairs(pool and pool.regions or {}) do
    if shapes.regions[r.id] then add(shapes.regions[r.id], i) end
  end
end

-- the region under a map tile, or the nearest one within reach tiles (small lands are hard to hit): 1-based, 0 = Poland
local function regionAt(x, y, reach)
  local best, bestD = nil, reach * reach
  local top = math.floor(math.max(0, y - reach) / shapes.step) * shapes.step
  for r = top, y + reach, shapes.step do
    local row = rowsAt[r]
    if row then
      local dy = (y >= r and y < r + shapes.step) and 0 or math.min(math.abs(y - r), math.abs(y - r - shapes.step))
      for i = 1, #row, 3 do
        local dx = x < row[i] and row[i] - x or (x >= row[i + 1] and x - row[i + 1] or 0)
        local d = dx * dx + dy * dy
        if d == 0 then return row[i + 2] end
        if d < bestD then best, bestD = row[i + 2], d end
      end
    end
  end
  return best
end

local function shapeOf(region)
  if region == 0 then return shapes.poland end
  return pool and pool.regions[region] and shapes.regions[pool.regions[region].id]
end

local function nameOf(region)
  local r = pool and pool.regions[region]
  return r and (r.name .. " - " .. r.land .. " land, " .. r.part) or "Poland - the usual start"
end

local function choose(region)
  if mode == 4 then
    place4(region)
    return
  end
  if region == 0 then reset() else mode, index, drawn = 3, region, 0 end
  shownRegion = region
end

-- the row of zoom buttons, broken into lines that fit w; returns how many lines it takes (draw = false only counts)
local function zoomButtons(w, drawThem)
  local lines, x = 1, 0
  local function button(label, act)
    local tw = ImGui.CalcTextSize and xy(ImGui.CalcTextSize(label)) or #label * 7 * SCALE
    tw = tw + 16
    if x > 0 and x + tw > w then lines, x = lines + 1, 0 elseif x > 0 and drawThem then ImGui.SameLine() end
    x = x + tw + 8
    if drawThem and ImGui.SmallButton(label .. "##ss63z") then act() end
  end
  button(" + ", function() zoomAt(1.5, 0.5, 0.5) end)
  button(" - ", function() zoomAt(1 / 1.5, 0.5, 0.5) end)
  button("Whole world", function() setView(1, 0.5, 0.5) end)
  for _, v in ipairs(shapes.views) do
    button(v[1], function()
      setView(math.min(shapes.w / (v[4] - v[2]), shapes.h / (v[5] - v[3])), (v[2] + v[4]) / 2 / shapes.w, (v[3] + v[5]) / 2 / shapes.h)
    end)
  end
  return lines
end

local function mapWindow()
  loadMap()
  if not rowsAt then indexRows() end
  local sw, sh = displaySize()
  sw, sh = sw or 1920, sh or 1080
  local ux, uy = sw / 1024, sh / 768
  ImGui.SetNextWindowPos(0, 0)
  ImGui.SetNextWindowSize(0, 0)
  local show = ImGui.Begin("The world##ss63map")
  openMap = true
  if ImGui.SetWindowFontScale then ImGui.SetWindowFontScale(SCALE) end
  if show ~= false then
    local free = BOX.w * ux - 20
    local w = math.min(free, (BOX.h * uy - 75 - 28 * zoomButtons(free, false)) * shapes.w / shapes.h)
    local h = math.floor(w * shapes.h / shapes.w)
    w = math.floor(w)
    local chosen = chosenRegion()
    if mode == 4 then
      ImGui.Text("Click a land for the " .. SCHOOLS[turn][1] .. (SCHOOLS[turn][2] == "general" and " general" or " (" .. SCHOOLS[turn][2] .. ")"))
    else
      ImGui.Text(nameOf(chosen) .. "      (click a coloured land to start there)")
    end
    zoomButtons(free, true)
    local x0, y0 = xy(ImGui.GetCursorScreenPos())
    local s = w * zoom / shapes.w                            -- screen pixels per map tile
    if mode ~= 4 and chosen ~= shownRegion then                            -- chosen on the list or drawn: bring it into view
      shownRegion = chosen
      local e = shapeOf(chosen)
      if e then
        local tx, ty = e.towns[1] / shapes.w, e.towns[2] / shapes.h
        if math.abs(tx - midX) > 0.45 / zoom or math.abs(ty - midY) > 0.45 / zoom then setView(zoom, tx, ty) end
      end
    end
    -- the mouse first, so the picture already shows what it did
    ImGui.InvisibleButton("ss63mapmouse", w, h)
    local over, held = ImGui.IsItemHovered(), ImGui.IsItemActive()
    local mx, my = xy(ImGui.GetMousePos())
    local clicked = false
    if held then
      if dragX then
        local dx, dy = mx - dragX, my - dragY
        dragged = dragged + math.abs(dx) + math.abs(dy)
        if dragged > 6 and zoom > 1 then setView(zoom, midX - dx / (w * zoom), midY - dy / (h * zoom)) end
      else
        dragged = 0
      end
      dragX, dragY = mx, my
    elseif dragX then
      clicked = over and dragged <= 6
      dragX, dragY = nil, nil
    end
    if over then
      local wheel = ImGui.GetIO().MouseWheel or 0
      if wheel ~= 0 then zoomAt(1.25 ^ wheel, (mx - x0) / w, (my - y0) / h) end
    end
    s = w * zoom / shapes.w
    local u0, v0 = midX - 0.5 / zoom, midY - 0.5 / zoom
    local ox, oy = x0 - u0 * shapes.w * s, y0 - v0 * shapes.h * s      -- where the map's corner lies on the screen
    local hover = nil
    if over and not (held and dragged > 6) then hover = regionAt((mx - ox) / s, (my - oy) / s, 9 / s) end
    if clicked and hover then
      choose(hover)
      chosen = hover
    end
    ImGui.SetCursorScreenPos(x0, y0)
    ImGui.Image(picture, w, h, u0, v0, u0 + 1 / zoom, v0 + 1 / zoom)
    local dl = ImGui.GetWindowDrawList()
    dl:PushClipRect(x0, y0, x0 + w, y0 + h, true)
    openClip = dl
    local function fill(e, colour)
      local q = e.runs
      for i = 1, #q, 3 do
        -- whole pixel rows, so neighbouring runs neither overlap nor leave a gap
        local a, b = math.floor(oy + q[i] * s), math.floor(oy + (q[i] + shapes.step) * s)
        if b > a and b > y0 and a < y0 + h then dl:AddRectFilled(ox + q[i + 1] * s, a, ox + q[i + 2] * s, b, colour) end
      end
    end
    if hover and (mode == 4 or hover ~= chosen) then fill(shapeOf(hover), ImGui.GetColorU32(1, 0.85, 0.35, 0.55)) end
    local dark = ImGui.GetColorU32(0, 0, 0, 1)
    -- one landing: its land, its towns (n of them) and a ring round them
    local function landing(e, land, ring, n)
      fill(e, land)
      local t = e.towns
      for i = 1, n * 2, 2 do
        local x, y = ox + (t[i] + 0.5) * s, oy + (t[i + 1] + 0.5) * s
        dl:AddCircleFilled(x, y, i == 1 and 5 or 4, dark)
        dl:AddCircleFilled(x, y, i == 1 and 3.5 or 2.5, ring)
      end
      -- a ring round the towns, so a small land is found at once on the whole world
      local l = n * 2
      local cx, cy = (t[1] + t[l - 1]) / 2, (t[2] + t[l]) / 2
      local rad = math.max(24, math.sqrt((t[1] - t[l - 1]) ^ 2 + (t[2] - t[l]) ^ 2) / 2 * s + 16)
      dl:AddCircle(ox + cx * s, oy + cy * s, rad + 1.5, dark, 48, 2)
      dl:AddCircle(ox + cx * s, oy + cy * s, rad, ring, 48, 3)
      return ox + cx * s, oy + cy * s, rad
    end
    if mode == 4 then
      for i, school in ipairs(SCHOOLS) do
        local c = school[3]
        local x, y, rad = landing(shapeOf(points[i]), ImGui.GetColorU32(c[1], c[2], c[3], 0.75), ImGui.GetColorU32(c[1], c[2], c[3], 1), 1)
        -- the school's name under its ring, on a dark plate: readable on any land
        local tw, th = xy(ImGui.CalcTextSize(school[1]))
        dl:AddRectFilled(x - tw / 2 - 4, y + rad + 3, x + tw / 2 + 4, y + rad + 5 + th, ImGui.GetColorU32(0, 0, 0, 0.75))
        dl:AddText(x - tw / 2, y + rad + 4, ImGui.GetColorU32(1, 1, 1, 1), school[1])
      end
    elseif shapeOf(chosen) then
      landing(shapeOf(chosen), ImGui.GetColorU32(1, 1, 1, 0.75), ImGui.GetColorU32(0.95, 0.15, 0.1, 1), 2)
    end
    dl:PopClipRect()
    openClip = nil
    if hover then
      ImGui.BeginTooltip()
      if ImGui.SetWindowFontScale then ImGui.SetWindowFontScale(SCALE) end
      ImGui.Text(mode == 4 and hover == 0 and "Poland" or nameOf(hover))
      ImGui.EndTooltip()
    end
  end
  ImGui.End()
  openMap = false
end

local function safeMap()
  if not showMap or mapBroken then return end
  local ok, err = pcall(mapWindow)
  if ok then return end
  if openClip then pcall(function() openClip:PopClipRect() end); openClip = nil end
  if openMap then pcall(ImGui.End) end
  openMap, mapBroken = false, true
  say("world map off: " .. tostring(err))
end

local function panel()
  place()
  -- size 0 = auto-fit, every frame, so opening and closing the Pick list resizes the window
  if ImGui.SetNextWindowSize then ImGui.SetNextWindowSize(0, 0) end
  local show = ImGui.Begin("Where the Commonwealth begins")
  openWin = true
  if ImGui.SetWindowFontScale then ImGui.SetWindowFontScale(SCALE) end
  if show ~= false then
    if ImGui.Selectable("Poland##ss63m0", mode == 0) then reset(); picking = false; showMap = true end
    if pool then
      if ImGui.Selectable("Random: World##ss63m1", mode == 1) then
        mode, index = 1, 0
        drawRandom(nil)
        picking, showMap = false, true
      end
      for _, pr in ipairs(partRows) do
        if ImGui.Selectable("Random: " .. pr.name .. "##ss63p" .. pr.index, mode == 2 and index == pr.index) then
          mode, index = 2, pr.index
          drawRandom(pr.name)
          picking, showMap = false, true
        end
      end
      if ImGui.Selectable("Four schools, four lands##ss63m4", mode == 4) then
        mode, index, drawn = 4, 0, 0
        drawFour()
        picking, showMap = false, true
        setView(1, 0.5, 0.5)
        shownRegion = nil
      end
      if mode == 4 then
        for i, school in ipairs(SCHOOLS) do
          local land = points[i] == 0 and "Poland" or pool.regions[points[i]].name
          if ImGui.Selectable((turn == i and " > " or "   ") .. school[1] .. " (" .. school[2] .. "): " .. land .. "##ss63s" .. i, turn == i) then
            turn = i
            showMap = true
          end
        end
      end
      if ImGui.Selectable("Pick a region...##ss63m3", mode == 3 or picking) then
        if mode == 4 then reset() end
        picking = not picking
        if picking then showMap = true end
      end
      if picking then pickList() end
    end
    if ImGui.Separator then ImGui.Separator() end
    ImGui.Text("Start: " .. describe())
    if drawn > 0 then
      ImGui.Text("   " .. pool.regions[drawn].name .. " (click again for another)")
    end
    if mode == 4 then ImGui.Text("   (click again for four others)") end
    if not mapBroken and ImGui.Selectable((showMap and "World map: shown" or "World map: hidden") .. "##ss63map", showMap) then
      showMap = not showMap
    end
    local sh = _G.ss63Shuffle
    if sh then   -- randomized AI starts (start_shuffle.lua, 2026-12-18)
      if ImGui.Selectable((sh.enabled and "AI homes: shuffled" or "AI homes: fixed") .. "##ss63shuffle", sh.enabled) then
        sh.enabled = not sh.enabled
      end
    end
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
  safeMap()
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
  builtAt = nil          -- the wait starts when the world is built
end

local prevLoaded = onNewGameLoaded
function onNewGameLoaded(...)
  if prevLoaded then prevLoaded(...) end
  inCampaign = true
  builtAt = os.time()
  setCounter("ss63_start_mode", mode)
  setCounter("ss63_start_index", index)
  setCounter("ss63_start_seed", seed())
  setCounter("ss63_start_region", drawn)
  for i = 1, #SCHOOLS do
    setCounter("ss63_start_p" .. i, mode ~= 4 and 0 or points[i] == 0 and POLAND_POINT or points[i])
  end
  say("handed over: " .. describe() .. " (mode " .. mode .. ", index " .. index .. ", drawn " .. drawn .. ")")
end

local prevSave = onLoadSaveFile
function onLoadSaveFile(...)
  if prevSave then prevSave(...) end
  inCampaign, builtAt = true, nil
end

local prevMap = onCampaignMapLoaded
function onCampaignMapLoaded(...)
  if prevMap then prevMap(...) end
  inCampaign, builtAt = true, nil
end

-- back on the main menu: the panel returns, set to Poland (unloadCampaign also fires when a NEW campaign starts, so
-- the reset lives here and not there)
local prevExit = onExitToMenu
function onExitToMenu(...)
  if prevExit then prevExit(...) end
  inCampaign, builtAt = false, nil
  reset()
  picking, showMap = false, false
  setView(1, 0.5, 0.5)
  shownRegion = nil
end
