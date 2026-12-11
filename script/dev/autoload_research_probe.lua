-- DEV: load the test save from the main menu, so a restart lands on the campaign map without clicking.
-- Used as:  M2EX.exe @mods\SS6.3\default.cfg --script.run mods/SS6.3/script/dev/autoload_test.lua
-- mods/SS6.3/saves/claude_research_probe.sav is a copy of an autosave, kept apart so the game's own autosaves never overwrite it.
-- --script.run executes during DataBuild, before the menu exists, so the load waits for the per-frame draw() hook.
local frames = 0
local done = false
local prevDraw = draw
function draw(...)
  if prevDraw then prevDraw(...) end
  if done then return end
  frames = frames + 1
  if frames == 120 then
    done = true
    print("autoload_research_probe: loading claude_research_probe.sav")
    M2TWEOP.loadGame("mods/SS6.3/saves/claude_research_probe.sav")
  end
end
print("autoload_research_probe: armed")
