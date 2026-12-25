"""The outposts in export_descr_buildings.txt: pure transforms. The file mixes \\r\\n and \\n, so lines keep their own ending.

build(text) -> (new text, manifest) and remove(new text, manifest) -> text. What build does:
- every building level is shut out of open outposts; our artillery workshops, and our city smiths after the first, are closed
- the Commonwealth's artillery lines move to the foundry, the protectorates' cannon from the Keep with them; a captured city smith
  gives us no more armour than the first one does
- the Keep's levels 2-5 can be built by the Commonwealth (a fortress's walls), and every level costs us a third of its upkeep
- the hidden resource ORE is declared
- the new chains stand between START and END at the end of the file"""
import functools, hashlib, json, os, re
from . import rules as R

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(os.path.dirname(HERE))
EDB = os.path.join(SS, "data", "export_descr_buildings.txt")
MANIFEST = os.path.join(HERE, "manifest.json")
START = ";######################## OUTPOSTS (_session_tools/outposts) ########################"
END = ";######################## END OUTPOSTS ########################"
GATE = "not building_present_min_level outpost_open open_outpost"
NO = "not factions { commonwealth, }"
OURS = "factions { commonwealth, }"
IN_KEEP = "building_present_min_level castle_keep keep_motte"
FIRST_SMITH = [f"        armour {n} requires {OURS}" for n in (1, 2)]
ORE = "village_ore"      # hidden resource of the regions with something to mine, set by outpost_turn.nut
GUNS = ("siege", "castle_siege", "cannon", "castle_cannon")


def read():
    return open(EDB, encoding="latin-1", newline="").read()


@functools.lru_cache
def siege_units():
    """every unit type of category siege in the unit file"""
    units = re.split(r"(?m)^type\s+", open(os.path.join(SS, "data", "export_descr_unit.txt"), encoding="latin-1").read())[1:]
    return {u.split("\n")[0].split(";")[0].strip() for u in units if re.search(r"(?m)^category\s+siege\b", u)}


def scan(lines):
    """{(chain, level): (header line, last line)}; the last line is the level's closing brace"""
    out, chain, names, depth, cur = {}, None, [], 0, None
    for i, l in enumerate(lines):
        s = l.split(";")[0].strip()
        m = re.match(r"building\s+(\S+)", l)
        if m:
            chain, names, depth, cur = m[1], [], 0, None
        m = re.match(r"\s+levels\s+(.*)", l)
        if m and depth == 1:
            names = re.split(r"[,\s]+", m[1].strip())
        if names and depth == 2 and s and s.split()[0] in names:
            cur, first = (chain, s.split()[0]), i
        elif s == "{":
            depth += 1
        elif s == "}":
            depth -= 1
            if cur and depth == 2:
                out[cur] = (first, i)
                cur = None
    return out


def put(line, cond):
    """`cond` added at the end of the line's requirement, before any comment"""
    body = line.rstrip("\r")
    cr = line[len(body):]
    k = body.find(";")
    code, rest = (body, "") if k < 0 else (body[:k], body[k:])
    kept = code.rstrip()
    word = " and " if re.search(r"\brequires\b", kept) else " requires "
    return kept + word + cond + code[len(kept):] + rest + cr


def build(text):
    assert START not in text, "outposts are in the file already"
    lines = text.split("\n")
    src = list(lines)
    where = scan(lines)
    swaps, taken, added = [], [], {}

    def swap(key, i, new):
        swaps.append([*key, new, lines[i]])
        lines[i] = new

    city = {c: {re.search(r'"([^"]+)"', l)[1] for k, (a, b) in where.items() if k[0] == c for l in src[a:b] if ours(l)} for c in GUNS}
    assert city["castle_siege"] <= city["siege"] and city["castle_cannon"] <= city["cannon"], "a castle line has no city twin"
    drop = set()
    for key, (a, b) in where.items():
        chain, level = key
        smith = chain == "smith" and level != "leather_tanner"
        head = lines[a]
        if chain == "castle_keep" and level in R.KEEP:
            assert "ss63_keep_never" in head, head
            head = head.replace("event_counter ss63_keep_never 1", f"{OURS} and {IN_KEEP}")
            for i in range(a, b):
                for word, n in zip(("cost", "construction"), R.KEEP[level]):
                    if lines[i].split()[:1] == [word]:
                        swap(key, i, re.sub(r"\d+", str(n), lines[i], count=1))
        if chain == "castle_keep":
            for i in range(a, b):
                m = re.match(rf"\s*income_bonus bonus -(\d+) requires {re.escape(OURS)}\s*$", lines[i])
                if m:
                    swap(key, i, lines[i].replace(f"-{m[1]} ", f"-{R.KEEP_UPKEEP[int(m[1])]} "))
        head = put(head, GATE)
        swap(key, a, put(head, NO) if smith or chain in GUNS else head)
        if smith:
            i = next(i for i in range(a, b) if lines[i].split()[:1] == ["armour"])
            added[i] = [[chain, level, l + lines[i][len(lines[i].rstrip()):]] for l in FIRST_SMITH]
        for i in range(a + 1, b):
            if (chain in GUNS and ours(lines[i])) or (chain == "castle_keep" and gun(lines[i])):
                taken.append([chain, level, i - a, lines[i]])
                drop.add(i)
            elif smith and lines[i].split()[:1] == ["armour"]:
                swap(key, i, put(lines[i].replace(" commonwealth,", ""), NO))
    out = [x for i, l in enumerate(lines) if i not in drop for x in [*(n for _, _, n in added.get(i, [])), l]]
    text = "\n".join(out)
    text, n = re.subn(r"(?m)^(hidden_resources [^\r\n]*)", rf"\1 {ORE}", text)
    assert n == 1, "hidden_resources line"
    base = text.rstrip("\r\n")
    new = base + "\r\n\r\n" + "\r\n".join(chains(src, where)) + "\r\n"
    return new, {"swaps": swaps, "taken": taken, "added": [x for xs in added.values() for x in xs], "tail": text[len(base):], "block": block(new), "ore": True}


def block(text):
    """fingerprint of our own chains"""
    return hashlib.sha1(text[text.index(START):].encode("latin-1")).hexdigest()


def check_untouched(text, man):
    """another tool's edits to our chains would be lost by the next build, and artillery lines it put back would come twice"""
    back = [l.strip() for (c, _), (a, b) in scan(text.split("\n")).items() for l in text.split("\n")[a:b]
            if (c in GUNS and ours(l)) or (c == "castle_keep" and gun(l))]
    assert block(text) == man["block"] and not back, (
        "a tool changed the outposts' lines while they were installed. Undo its edit, then: python -m outposts --remove, "
        f"run the tool, python -m outposts --apply {back[:3]}")


def ours(l):
    return l.strip().startswith("recruit_pool") and R.CW in l


def gun(l):
    return ours(l) and re.search(r'"([^"]+)"', l)[1] in siege_units()


def remove(text, man):
    a, b = text.index(START), text.index(END)
    assert a < b and not text[b + len(END):].strip(), "something was added after the outposts"
    head = text[:a].rstrip("\r\n")
    if man.get("ore"):
        head, n = re.subn(rf"(?m)^(hidden_resources [^\r\n]*?) {ORE}\b", r"\1", head)
        assert n == 1, "hidden_resources line"
    lines = (head + man["tail"]).split("\n")
    for chain, level, l in man["added"]:
        x, y = scan(lines)[(chain, level)]
        del lines[lines.index(l, x, y)]
    where = scan(lines)
    for chain, level, new, old in man["swaps"]:
        x, y = where[(chain, level)]
        lines[lines.index(new, x, y)] = old
    back = {}
    for chain, level, off, l in man["taken"]:
        back.setdefault((chain, level), []).append((off, l))
    for key in sorted(back, key=lambda k: -where[k][0]):          # from the end of the file, so the starts stay right
        for off, l in back[key]:
            lines.insert(where[key][0] + off, l)
    return "\n".join(lines)


def remove_if_present(text):
    if START not in text:
        return text
    man = json.load(open(MANIFEST, encoding="utf-8"))
    check_untouched(text, man)
    return remove(text, man)


# ------------------------------------------------------------------------------------------------ the new chains
def chain(name, levels, religion=None):
    out = [f"building {name}", "{"] + ([f"  religion {religion}"] if religion else []) + ["  levels " + " ".join(l for l, _, _ in levels), "  {"]
    for lvl, head, body in levels:
        out += [f"    {lvl} {head}", "    {"] + body + ["    }"]
    return out + ["  }", "  plugins", "  {", "  }", "}", ""]


def body(caps, turns, cost, up=None, material="wooden"):
    return ["      capability", "      {"] + ["        " + c for c in caps] + ["      }", f"      material {material}", f"      construction  {turns}",
            f"      cost  {cost}", "      settlement_min village", "      upgrades", "      {"] + ([f"        {up}"] if up else []) + ["      }"]


def marker(kind):
    upkeep, slots = R.MARKERS[kind]
    caps = [f"law_bonus bonus {R.ORDER_BONUS}", "taxable_income_bonus bonus -100"]
    if upkeep:
        caps.append(f"income_bonus bonus -{upkeep} requires {OURS}")
    caps.append(f"recruitment_slots {slots} requires not event_counter freeze_recr_pool 1")
    for school, units in R.RECRUITS.get(kind, {}).items():
        caps += [f'recruit_pool "{u}"  0   0.334   1  0  requires {OURS} and hidden_resource school_{school}' for u in units]
    return chain(f"outpost_{kind}", [(f"outpost_{kind}_site", "city requires event_counter ss63_outpost_never 1", body(caps, 1, 100))])


def copy_chain(name, src, where):
    old, names, kind = R.COPIES[name]
    need = f"{OURS} and " + (IN_KEEP if kind == "fortress" else f"building_present_min_level outpost_{kind} outpost_{kind}_site")
    out = []
    for lvl, new in names.items():
        a, b = where[(old, lvl)]
        head = need
        if " or " in src[a]:                                        # the mines: any of these resources. "and" binds tighter than
            head = f"{OURS} and hidden_resource {ORE} and " + need[len(OURS) + 5:]  # "or", so a list of ores let every town past
        elif kind == "fortress":                                    # the smiths keep their dates
            dates = "".join(f" and {e}" for e in re.findall(r"event_counter ESC_\w+ 1", src[a].split(";")[0]))
            head = need.replace(OURS, OURS + dates)
        keep, ups = [], False
        for l in src[a + 2:b]:
            s = l.strip()
            w = s.split()[0] if s else ""
            if not s or w == "convert_to" or (w == "recruit_pool" and not ours(l)):
                continue
            if name == "village_logging" and w == "income_bonus":       # the source pays other factions only
                l = f"        income_bonus bonus {R.LOGGING_PAY} requires {OURS}"
            if w == "upgrades":
                ups = True
            elif ups and w not in "{}":
                if s not in names:
                    continue
                l = "        " + names[s]
            elif w == "settlement_min" and kind != "fortress":
                l = "      settlement_min village"
            keep.append(l.rstrip())
        if name == "foundry_siege":                                 # the protectorates' cannon, level for level
            x, y = where[("castle_keep", R.KEEP_GUNS[lvl])]
            keep[2:2] = [l.rstrip() for l in src[x:y] if gun(l)]
        out.append((new, f"{'castle' if kind == 'fortress' else 'city'} requires {head}", keep))
    return chain(name, out, "polish" if name == "monastery_temple" else None)


def chains(src, where):
    out = [START, ""] + chain("outpost_open", [("open_outpost", "city requires event_counter ss63_outpost_never 1", body([], 1, 100))])
    for kind in R.MARKERS:
        out += marker(kind)
    for name in R.COPIES:
        out += copy_chain(name, src, where)
    lv = list(R.MANOR)
    need = f"city requires {OURS} and building_present_min_level outpost_manor outpost_manor_site"
    out += chain("manor_house", [(l, need, body([f"happiness_bonus bonus {h}"], turns, cost, lv[i + 1] if i + 1 < len(lv) else None))
                                 for i, (l, (cost, turns, h)) in enumerate(R.MANOR.items())])
    return out + [END]
