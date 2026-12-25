"""Knightly orders, battles area (2026-11-29): look battles ORD_Look_NN (historical battles), one order a side,
every order unit: Commonwealth vs rebels (both own the order units). Map files from the regional batch's backup of
AlpineRedux, descr_battle from me_build/look_battles.descr_battle. Text keys appended to battle_descriptions.txt."""
import os, re, sys, shutil
from orders_build.common import SS, SD, rd, wr, load_manifest, save_manifest
from orders_build import roster as RS
sys.path.insert(0, os.path.join(SS, "_session_tools", "me_build"))

CUSTOM = os.path.join(SD, "world", "maps", "battle", "custom")
TXT = os.path.join(SD, "text", "battle_descriptions.txt")
MAP = os.path.join(SD, "..", "_session_tools", "fixtures", "AlpineRedux")
# user 2026-12-14: "clear all historical battles and setup new ones in a way that each is 2 knightly orders so i can check
# them out": every unit of both orders, once per armour look that differs. (order, only these looks or None = all)
BATTLES = [("templar", "hospitaller"), ("teutonic", "tau"), ("santiago", "montesa"), ("lazarus", "eaglewatch"),
           ("dawnguard", "hunters"), ("teutonic+", "tau+"), ("montesa+", "lazarus+"),          # "+" = the looks that did
           ("oathkeepers", "eaglewatch+")]                                                     # not fit in one army
SLOTS = ["knights", "tyr", "lcav", "dism", "twoh", "halb", "silverhand", "paladins", "vanguard", "royalguard", "sword", "spear",
         "marines", "xbow", "sxbow", "bow", "gun"]        # the general first
AREAS = {0: ((-380, -430), (-191, -190), 90), 1: ((-60, -430), (130, -190), -90)}
STEP, WIDTH, FULL = 48, 36, 20


def looks(order):
    """[(unit, armour step)]: each unit of the order, once per model that differs; at most 20, the middle looks go first"""
    import look_battles as lb
    blocks, o, first, middle = lb._blocks(), RS.BY_ID[order.rstrip("+")], [], []
    for s in sorted(RS.pool_slots(o), key=SLOTS.index):
        u = RS.unit_type(o["id"], s)
        models = [m.strip() for m in re.search(r"(?m)^armour_ug_models[ \t]+([^;\r\n]*)", blocks[u]).group(1).split(",")]
        steps = sorted({m: i for i, m in reversed(list(enumerate(models)))}.values())
        first += [(u, i) for i in steps]
        middle += [(u, i) for i in steps[1:-1]]
    spare = middle if len(first) > FULL else []
    return spare if order.endswith("+") else [x for x in first if x not in spare]


def title(order):
    return RS.BY_ID[order.rstrip("+")]["name"] + (" (middle armour)" if order.endswith("+") else "")


def plan():
    return [{"name": f"ORD_Look_{n:02d}", "title": f"Orders {n}: {title(a)} vs {title(b)}",
             "sides": [("commonwealth", looks(a)), ("slave", looks(b))]} for n, (a, b) in enumerate(BATTLES, 1)]


def _strip_txt(t):
    return "".join(l for l in t.splitlines(True) if not re.match(r"\{ORD_LOOK_\d+_(TITLE|DESCR)\}", l))


def apply(dry):
    B = plan()
    if dry:
        return f"{len(B)} battles (dry)"
    import look_battles as lb
    dirs = []
    for bt in B:
        d = os.path.join(CUSTOM, bt["name"])
        os.makedirs(d, exist_ok=True)
        for f in ("map.wfc", "snapshot_battle.tga"):
            shutil.copy2(os.path.join(MAP, f), os.path.join(d, f))
        open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="").write(lb.descr_battle(bt, AREAS, STEP, WIDTH))
        dirs.append(os.path.relpath(d, SD).replace("\\", "/"))
    M = load_manifest()
    t = _strip_txt(rd(TXT, "utf-16"))
    tail = M.get("battles", {}).get("txt_tail", t[len(t.rstrip("\r\n")):])
    nl = "\r\n" if "\r\n" in t else "\n"
    add = []
    for bt in B:
        k = bt["name"].upper()
        add += [f"{{{k}_TITLE}}{bt['title']}", f"{{{k}_DESCR}}Every unit of both, once per armour look. The Commonwealth side attacks."]
    wr(TXT, t.rstrip("\r\n") + nl + nl.join(add) + nl, "utf-16")
    sb = TXT + ".strings.bin"
    if os.path.exists(sb):
        os.remove(sb)
    M["battles"] = {"dirs": dirs, "txt_tail": tail}
    save_manifest(M)
    return f"{len(B)} battles written"


def remove():
    M = load_manifest()
    mb = M.get("battles")
    if not mb:
        return "nothing to remove"
    for rel in mb["dirs"]:
        p = os.path.join(SD, rel)
        if os.path.isdir(p):
            shutil.rmtree(p)
    t = _strip_txt(rd(TXT, "utf-16"))
    wr(TXT, t.rstrip("\r\n") + mb.get("txt_tail", ""), "utf-16")
    sb = TXT + ".strings.bin"
    if os.path.exists(sb):
        os.remove(sb)
    M.pop("battles")
    save_manifest(M)
    return f"removed {len(mb['dirs'])} battles"
