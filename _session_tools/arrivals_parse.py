"""Parse campaign_script arrival blocks (;---- <title> (<faction>), turn N) into armies: name, age, traits, units, label/family flags."""
import re, os
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CS = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "campaign_script.txt")


def parse(path=CS):
    L = open(path, "rb").read().decode("latin-1").replace("\r\n", "\n").split("\n")
    out, cur, army = {}, None, None
    for i, l in enumerate(L):
        m = re.match(r";---- (.+) \((\w+)\), turn (\d+)$", l)
        if m:
            cur = {"title": m.group(1), "faction": m.group(2), "turn": int(m.group(3)), "start": i, "armies": [], "extra": []}
            out[m.group(2)] = cur; continue
        if l.startswith(";---- ") or l.startswith(";;;;;;;;;;"):
            cur = None; continue
        if cur is None:
            continue
        s = l.strip()
        m = re.match(r"character\s+(\w[\w' ]*?), named character,(.*?)age (\d+), x (\d+), y (\d+)(.*)", s)
        if m:
            army = {"name": m.group(1), "age": int(m.group(3)), "x": int(m.group(4)), "y": int(m.group(5)), "traits": "", "units": [],
                    "leader": "leader" in m.group(6), "heir": "1leader" in m.group(6)}
            cur["armies"].append(army); continue
        if s.startswith("traits") and army is not None:
            army["traits"] = s[len("traits"):].strip(); continue
        m = re.match(r"unit\s+(.+?)\s+exp\b", s)
        if m and army is not None:
            army["units"].append(m.group(1).strip()); continue
        if s == "end":
            army = None
        elif s and not s.startswith(";") and army is None and not s.startswith(("spawn_army", "faction", "if ", "end_if", "monitor_event", "end_monitor")):
            cur["extra"].append(s)
    return out


if __name__ == "__main__":
    for f, d in parse().items():
        print(f, d["turn"], d["title"], len(d["armies"]), [(a["name"], a["age"], len(a["units"]), a["traits"][:40]) for a in d["armies"][:4]], d["extra"][:4])
