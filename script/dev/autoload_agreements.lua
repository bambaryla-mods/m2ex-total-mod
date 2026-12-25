-- DEV: load the Foreign Legion Agreements test save (2026-12-14) from the main menu.
-- Used as:  M2EX.exe @mods/SS6.3/default.cfg --script.run mods/SS6.3/script/dev/autoload_agreements.lua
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
    print("autoload_agreements: loading claude_agreements_test.sav")
    M2TWEOP.loadGame("mods/SS6.3/saves/claude_agreements_test.sav")
  end
end
print("autoload_agreements: armed")
