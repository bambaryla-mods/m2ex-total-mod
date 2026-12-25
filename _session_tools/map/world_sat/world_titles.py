"""region_<id> title ancillaries for realms that have none yet, appended at the end of the generated block (no index
shifts); titles of realms that no longer exist are dropped. usage: python world_titles.py   (idempotent)
gen_realm_ancillaries.py cannot be re-run: it read the old king_* art from a backup folder deleted on 2026-12-05."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(HERE, "..", "..", ".."))
E_, T_, IMG = "data/export_descr_ancillaries.txt", "data/text/export_ancillaries.txt", "data/ui/ancillaries"
t = open("script/ss63/realm_data.nut", encoding="utf-8").read()
reg = re.findall(r'\{ id = "([^"]+)", name = "([^"]+)", capital = "([^"]+)", provinces = \[([^\]]*)\] \}', t)
names = dict(re.findall(r"(?m)^\{([^}\r\n]+)\}([^\r\n]*)", open("data/text/imperial_campaign_regions_and_settlement_names.txt", "rb").read().decode("utf-16")))
ident = lambda s: re.sub(r"\W", "_", s); have = {"region_" + ident(r[0]): r for r in reg}
raw = open(E_, "rb").read().decode("utf-8", errors="surrogateescape"); txt = open(T_, "rb").read().decode("utf-16"); bom = txt[:1] == "\ufeff"
SEP = ";------------------------------------------"; gone = [a for a in re.findall(r"(?m)^Ancillary (region_\w+)", raw) if a not in have]
for a in gone:
    raw = re.sub(rf"(?ms)^Ancillary {a}\r\n.*?^{SEP}\r\n", "", raw, count=1); txt = re.sub(rf"(?m)^\{{{a}(?:_desc|_effects_desc)?\}}[^\r\n]*\r\n", "", txt)
now = set(re.findall(r"(?m)^Ancillary (region_\w+)", raw)); used = set(re.findall(r"(?m)^ Image (\S+)", raw))
spare = sorted(f for f in os.listdir(IMG) if f.startswith(("king_", "tokus_", "dearmad_")) and f not in used) or ["king_polotsk.tga"]
eff = re.search(r"\{region_Biysk_effects_desc\}\t([^\r\n]*)", txt).group(1); b1, b2, n = "", "", 0
for a, (rid, name, cap, ps) in have.items():
    if a in now: continue
    ps = re.findall(r'"([^"]+)"', ps); s = lambda p: names.get(p[:-9], p[:-9].replace("_", " "))
    b1 += "\r\n".join([f"Ancillary {a}", " Type region_title", " Transferable 0", f" Image {spare[n % len(spare)]}", f" Description {a}_desc", f" EffectsDescription {a}_effects_desc", " Effect TaxCollection 5", " Effect Loyalty 1", SEP]) + "\r\n"
    b2 += f"{{{a}}}\tLordship of {name}\r\n{{{a}_desc}}\tHolder of the lands of {name} ({', '.join(map(s, ps))}). The title is granted to the general who keeps court in {s(cap)} while his faction holds the whole region.\r\n{{{a}_effects_desc}}\t{eff}\r\n"; n += 1
desc = lambda name, cap, ps: f"Holder of the lands of {name} ({', '.join(map(S_, ps))}). The title is granted to the general who keeps court in {S_(cap)} while his faction holds the whole region."
S_ = lambda p: names.get(p[:-9], p[:-9].replace("_", " ")); fresh = 0
for a, (rid, name, cap, ps) in have.items():                  # provinces and town names may have changed since the title was written
    if a not in now: continue
    new = desc(name, cap, re.findall(r'"([^"]+)"', ps)); t2, c = re.subn(rf"(?m)^(\{{{a}_desc\}}\t)Holder of the lands of [^\r\n]*", lambda m: m.group(1) + new, txt); fresh += t2 != txt; txt = t2
e = ";--- SS63 REALMS END"; i = raw.index(e); raw = raw[:i] + b1 + raw[i:]; e = "\u00ac--- SS63 REALMS END"; i = txt.index(e); txt = txt[:i] + b2 + txt[i:]
open(E_, "wb").write(raw.encode("utf-8", errors="surrogateescape")); open(T_, "wb").write(b"\xff\xfe" + txt.lstrip("\ufeff").encode("utf-16-le"))
print("added", n, "rewritten", fresh, "removed", gone, "total", len(re.findall(r"(?m)^Ancillary ", raw)), "spare pictures", len(spare))
