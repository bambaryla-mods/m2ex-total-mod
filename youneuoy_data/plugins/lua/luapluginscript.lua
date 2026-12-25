-- SS6.3 Lua entry point: M2EX runs this file on every launch (EOP-compatible plugin loader). Each feature lives in
-- its own file here and is loaded in a pcall, so one broken feature cannot stop the others.
--   start_shuffle.lua randomized AI starts: shuffles the homes of the AI groups on Start Campaign (2026-12-18);
--                     loaded first, the panel shows its on/off row
--   start_panel.lua   the front-end "Where the Commonwealth begins" panel (start randomizer, 2026-12-04)
-- This file's own folder (paths are relative to the game root, the working directory: probe 2026-12-04).
local function here()
  local ok, info = pcall(debug.getinfo, 1, "S")
  local src = ok and info and info.source or ""
  return src:gsub("\\", "/"):match("^@(.*/)[^/]*$") or "mods/SS6.3/youneuoy_data/plugins/lua/"
end
local DIR = here()
for _, name in ipairs({ "start_shuffle.lua", "start_panel.lua" }) do
  local ok, err = pcall(dofile, DIR .. name)
  if not ok then print("ss63: " .. name .. " failed to load: " .. tostring(err)) end
end
