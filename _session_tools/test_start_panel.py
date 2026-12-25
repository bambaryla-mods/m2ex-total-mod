"""Offline test of youneuoy_data/plugins/lua/start_panel.lua (2026-12-24): the real file runs in LuaJIT (lupa) against
a fake ImGui that records the draws. usage: python test_start_panel.py [preview.png]   (saves the last map drawn)"""
import os, re, sys
from lupa import luajit21 as lupa
from PIL import Image, ImageDraw

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.dirname(MOD)))
SCREEN = (3440, 1440)
FAKE = """
click, texts, ops, wins, counters, depth, fail = nil, {}, {}, {}, {}, 0, false
mx, my, held, wheel, press, clips, tips, buttons = 0, 0, false, 0, nil, 0, 0, {}
local V = function(x, y) return { x = x, y = y } end
ImGui = {
  GetIO = function() return { DisplaySize = V(%d, %d), MouseWheel = wheel } end,
  SetNextWindowPos = function(x, y) nextpos = V(x, y) end, SetNextWindowSize = function() end,
  SetWindowFontScale = function() end, Separator = function() end,
  Begin = function(n) depth = depth + 1; wins[#wins + 1] = n; if nextpos then pos = pos or {}; pos[n] = nextpos; nextpos = nil end return true end,
  End = function() depth = depth - 1 end,
  BeginChild = function() depth = depth + 1 return true end, EndChild = function() depth = depth - 1 end,
  Text = function(t) texts[#texts + 1] = t end,
  Selectable = function(l) texts[#texts + 1] = l; return click ~= nil and l:find(click, 1, true) == 1 end,
  GetCursorScreenPos = function() return 100, 200 end,
  Image = function(i, w, h, a, b, c, d) assert(i == "IMG"); imgw, imgh = w, h; uv = { a, b, c, d } end,
  CalcTextSize = function(t) return #t * 11, 20 end, SameLine = function() end, SetCursorScreenPos = function() end,
  SmallButton = function(l) buttons[#buttons + 1] = l; return press ~= nil and l:find(press, 1, true) == 1 end,
  InvisibleButton = function(_, w, h) areaw, areah = w, h end,
  IsItemHovered = function() return mx >= 100 and my >= 200 and mx < 100 + areaw and my < 200 + areah end,
  IsItemActive = function() return held end, GetMousePos = function() return mx, my end,
  BeginTooltip = function() tips = tips + 1 end, EndTooltip = function() tips = tips - 1 end,
  GetColorU32 = function(r, g, b, a) return { r, g, b, a } end,
  GetWindowDrawList = function()
    if fail then error("no draw list") end
    local rec = function(k) return function(self, ...) ops[#ops + 1] = { k, ... } end end
    return { AddRectFilled = rec("rect"), AddCircleFilled = rec("dot"), AddCircle = rec("ring"), AddText = rec("text"),
             PushClipRect = function() clips = clips + 1 end, PopClipRect = function() clips = clips - 1 end }
  end,
}
M2TWEOP = { loadTexture = function(p) local f = assert(io.open(p, "rb")); f:close(); return 1, 1, "IMG" end,
            setScriptCounter = function(n, v) counters[n] = v end }
function frame_(c) click, texts, ops, wins = c, {}, {}, {}; draw(); click = nil; texts, ops, wins = {}, {}, {}; draw()
  assert(depth == 0 and clips == 0 and tips == 0, "unbalanced ImGui stack") end
function mouse(x, y, down, w) mx, my, held, wheel, texts, ops, wins, buttons = x, y, down, w or 0, {}, {}, {}, {}; draw(); wheel = 0
  assert(depth == 0 and clips == 0 and tips == 0, "unbalanced ImGui stack") end
function push(b) press = b; mouse(0, 0, false); press = nil; mouse(0, 0, false) end
""" % SCREEN


def new():
    L = lupa.LuaRuntime(unpack_returned_tuples=True)
    L.execute(FAKE)
    L.execute("print = function() end")
    L.execute('dofile("mods/SS6.3/youneuoy_data/plugins/lua/start_panel.lua")')
    return L, L.globals()


def start(L, g):
    L.execute("counters = {}; onNewGameLoaded()")
    return {k[11:]: int(v) for k, v in g.counters.items()}


POOL = re.findall(r'(?m)^    \{ id = "([^"]+)", name = "([^"]+)", part = "([^"]+)"',
                  open(os.path.join(MOD, "script", "ss63", "start_pool_data.nut"), encoding="utf-8").read())
MAPWIN = "The world##ss63map"
wins = lambda g: list(g.wins.values())
texts = lambda g: list(g.texts.values())


def test_starts_hidden_and_poland_unchanged():
    L, g = new(); g.frame_(None)
    assert MAPWIN not in wins(g)
    c = start(L, g)
    assert (c["mode"], c["index"], c["region"]) == (0, 0, 0)


def test_random_is_drawn_shown_and_handed_over():
    L, g = new(); seen = set()
    for _ in range(40):
        g.frame_("Random: Europe##"); assert MAPWIN in wins(g) and len(g.ops) > 5
        shown = [t for t in texts(g) if "click again" in t][0].strip().split(" (click")[0]
        c = start(L, g)
        r = POOL[c["region"] - 1]
        assert (c["mode"], r[1], r[2]) == (2, shown, "Europe")
        assert any(t.startswith(shown + " - ") for t in texts(g))
        L, g = new() if len(seen) % 7 == 6 else (L, g); L.execute("onExitToMenu()")
        seen.add(shown)
    assert len(seen) > 5, seen


def test_reroll_never_repeats():
    L, g = new(); last = None
    for _ in range(60):
        g.frame_("Random: World##")
        now = [t for t in texts(g) if "click again" in t][0]
        assert now != last; last = now


def test_every_region_has_a_shape_on_the_map():
    L, g = new()
    d = L.execute('return dofile("mods/SS6.3/youneuoy_data/plugins/lua/start_map_data.lua")')
    assert len(list(d.regions)) == len(POOL)
    for e in [d.poland] + [d.regions[i] for i, _, _ in POOL]:
        t, q = list(e.towns.values()), list(e.runs.values())
        assert len(t) == 4 and len(q) >= 9 and len(q) % 3 == 0
        for x, y in (t[:2], t[2:]):      # each town lies on its own land
            assert any(abs(q[i] - y) <= d.step and q[i + 1] - 1 <= x <= q[i + 2] for i in range(0, len(q), 3)), (x, y)


def test_pick_and_back_to_poland():
    L, g = new(); g.frame_("Random: World##"); g.frame_("Pick a region"); 
    i = next(k for k, r in enumerate(POOL) if r[0] == "Dublin")
    g.frame_("   Ireland - "); c = start(L, g)
    assert (c["mode"], c["index"], c["region"]) == (3, i + 1, 0)
    L.execute("onExitToMenu()"); g.frame_(None); assert MAPWIN not in wins(g)
    g.frame_("Random: World##"); g.frame_("Poland##"); c = start(L, g)
    assert (c["mode"], c["region"]) == (0, 0)


def test_window_fits_the_free_part_of_the_screen():
    L, g = new(); g.frame_("Random: World##")
    p = g.pos[MAPWIN]
    assert (p.x, p.y) == (0, 0) and g.imgw + 16 <= 443 * SCREEN[0] / 1024
    assert p.y + g.imgh + 70 <= 606 * SCREEN[1] / 768, (p.y, g.imgh)
    print("   map", g.imgw, "x", g.imgh, "at", p.x, p.y)


D = lupa.LuaRuntime().execute('return dofile("mods/SS6.3/youneuoy_data/plugins/lua/start_map_data.lua")')


def at(g, x, y):
    """screen position of a map tile in the present view"""
    u = list(g.uv.values())
    return 100 + (x / D.w - u[0]) / (u[2] - u[0]) * g.imgw, 200 + (y / D.h - u[1]) / (u[3] - u[1]) * g.imgh


def click(g, x, y):
    p = at(g, x, y); g.mouse(*p, False); g.mouse(*p, True); g.mouse(*p, False); g.mouse(*p, False)


def choice(g):
    """what the panel says is chosen; start() would hide the panel, as a campaign does"""
    return next(t for t in texts(g) if t.startswith("Start: "))[7:]


def opened():
    L, g = new(); g.frame_("Poland##"); return L, g


def test_click_picks_every_region():
    L, g = opened()
    for k, (i, name, part) in enumerate(POOL):
        t = list(D.regions[i].towns.values()); click(g, t[0] + .5, t[1] + .5); c = start(L, g)
        assert (c["mode"], c["index"], c["region"]) == (3, k + 1, 0), (name, c)
        L.execute("onExitToMenu()"); g.frame_("Poland##")
    t = list(D.poland.towns.values()); g.frame_("Random: World##"); g.push("Whole world"); click(g, t[0] + .5, t[1] + .5)
    c = start(L, g); assert (c["mode"], c["index"], c["region"]) == (0, 0, 0)


def test_grey_land_and_sea_do_nothing():
    L, g = opened()
    for x, y in ((1395, 380), (500, 380), (200, 1200), (1350, 850)):          # France, the Rockies, the Pacific, Eriador
        click(g, x, y); assert choice(g) == "Poland", (x, y, choice(g))
    r = D.regions["Dublin"].towns; p = at(g, r[1], r[2]); g.mouse(*p, False)
    assert any(t.startswith("Ireland - ") for t in texts(g)) and choice(g) == "Poland"      # hovering only names it


def test_zoom_buttons_wheel_and_drag():
    L, g = opened(); whole = list(g.uv.values()); assert whole == [0, 0, 1, 1]
    for v in D.views.values():
        n, x0, y0, x1, y1 = v.values(); g.push(n); u = list(g.uv.values())
        assert u[0] * D.w <= x0 + 1 and u[1] * D.h <= y0 + 1 and u[2] * D.w >= x1 - 1 and u[3] * D.h >= y1 - 1, (n, u)
        assert u[2] - u[0] < .7
    g.push("Whole world"); assert list(g.uv.values()) == whole
    p = at(g, 1700, 400)
    for _ in range(4): g.mouse(*p, False, 1)
    q = at(g, 1700, 400); assert abs(p[0] - q[0]) < 1 and abs(p[1] - q[1]) < 1       # the point under the mouse stays
    before = list(g.uv.values()); g.mouse(*p, True); g.mouse(p[0] - 60, p[1], True); g.mouse(p[0] - 60, p[1], False); g.mouse(p[0] - 60, p[1], False)
    assert g.uv[1] > before[0] + .01 and choice(g) == "Poland"                        # moved, nothing picked
    for _ in range(40): g.push(" + ")
    assert abs(g.uv[3] - g.uv[1] - 1 / 8) < 1e-6
    for _ in range(40): g.push(" - ")
    assert list(g.uv.values()) == whole


def test_a_choice_outside_the_view_is_brought_in():
    L, g = opened(); g.push("India"); g.frame_("Pick a region"); g.frame_("   Ireland - ")
    t = D.regions["Dublin"].towns; x, y = at(g, t[1], t[2])
    assert 100 < x < 100 + g.imgw and 200 < y < 200 + g.imgh


def four(L, g):
    c = start(L, g); return c["mode"], [c[f"p{i}"] for i in (1, 2, 3, 4)]


def test_four_schools():
    seen = set()
    for _ in range(30):                                                       # placed at random at once, four different lands
        L, g = new(); g.frame_("Four schools"); assert MAPWIN in wins(g)
        m, p = four(L, g); assert m == 4 and len(set(p)) == 4 and all(1 <= x <= len(POOL) for x in p); seen |= set(p)
    assert len(seen) > 30
    idx = {r[0]: k + 1 for k, r in enumerate(POOL)}; ids = ["Dublin", "Cairo", "Zaragoza", "Argyll"]
    L, g = new(); g.frame_("Four schools")
    for i in ids: click(g, D.regions[i].towns[1] + .5, D.regions[i].towns[2] + .5)
    g.mouse(0, 0, False); assert [o[2] for o in g.ops.values() if o[1] == "text"] != [] and "Four schools" == choice(g)
    names = [o[5] for o in g.ops.values() if o[1] == "text"]; assert names == ["Polonus", "Britonus", "Romanus", "Burgher"], names
    assert four(L, g) == (4, [idx[i] for i in ids])                               # one click each, in turn


def test_four_schools_one_again_swap_poland_grey():
    idx = {r[0]: k + 1 for k, r in enumerate(POOL)}; at_ = lambda i: (D.regions[i].towns[1] + .5, D.regions[i].towns[2] + .5)
    L, g = new(); g.frame_("Four schools")
    for i in ("Dublin", "Cairo", "Zaragoza", "Argyll"): click(g, *at_(i))
    click(g, 1350, 850)                                                       # grey land: nothing, still the first one's turn
    assert any(t.startswith(" > Polonus (the king): Ireland") for t in texts(g)), texts(g)
    g.frame_("   Romanus"); assert any(t.startswith(" > Romanus") for t in texts(g))
    t = D.poland.towns; click(g, t[1] + .5, t[2] + .5)                             # Poland can be one of them
    click(g, *at_("Dublin"))                                                # Burgher's turn: takes the king's, they swap
    assert four(L, g) == (4, [idx["Argyll"], idx["Cairo"], 1000, idx["Dublin"]])
    for row, want in (("Poland##", 0), ("Random: World##", 1)):                    # leaving the mode leaves no points behind
        L, g = new(); g.frame_("Four schools"); g.frame_(row); assert four(L, g) == (want, [0] * 4)
    L, g = new(); g.frame_("Four schools"); g.frame_("Pick a region"); g.frame_("   Ireland - "); assert four(L, g) == (3, [0] * 4)
    L, g = new(); g.frame_("Four schools"); L.execute("onExitToMenu()"); g.frame_(None); assert four(L, g) == (0, [0] * 4)


def test_every_region_is_in_a_view():
    miss = [n for i, n, _ in POOL if not any(v[2] <= D.regions[i].towns[1] <= v[4] and v[3] <= D.regions[i].towns[2] <= v[5] for v in D.views.values())]
    assert not miss, miss


def test_map_failure_leaves_the_panel():
    L, g = new(); g.fail = True; g.frame_("Random: World##")
    assert MAPWIN not in wins(g) and "Where the Commonwealth begins" in wins(g)
    assert start(L, g)["region"] > 0


def test_panel_returns_after_a_map_rebuild_at_launch():
    PANEL = "Where the Commonwealth begins"
    L, g = new(); L.execute("now = 1000; os.time = function() return now end; onNewGameStart(); onNewGameLoaded()")
    g.frame_(None); assert PANEL not in wins(g)                       # it may still be a real start
    L.execute("now = 1010"); g.frame_(None); assert PANEL in wins(g)      # no map opened: the front end
    L.execute("onNewGameStart(); onNewGameLoaded(); now = 1012; onCampaignMapLoaded(); now = 1100")
    g.frame_(None); assert PANEL not in wins(g)                       # a real campaign keeps it hidden


def preview(path):
    L, g = new(); g.frame_("Pick a region"); g.frame_("   Ireland - ")
    im = Image.open(os.path.join(MOD, "data/ui/ss63/start_map.png")).resize((g.imgw, g.imgh)).convert("RGBA")
    for o in g.ops.values():
        o = list(o.values()); ov = Image.new("RGBA", im.size); d = ImageDraw.Draw(ov)
        col = lambda c: tuple(int(v * 255) for v in c.values())
        if o[0] == "rect" and o[3] - o[1] < 1: continue
        elif o[0] == "rect": d.rectangle([o[1] - 100, o[2] - 200, o[3] - 101, o[4] - 201], fill=col(o[5]))
        else:
            b = [o[1] - 100 - o[3], o[2] - 200 - o[3], o[1] - 100 + o[3], o[2] - 200 + o[3]]
            d.ellipse(b, fill=col(o[4])) if o[0] == "dot" else d.ellipse(b, outline=col(o[4]), width=o[6])
        im.alpha_composite(ov)
    im.convert("RGB").save(path)


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else None
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok", n)
    if out: preview(out)
