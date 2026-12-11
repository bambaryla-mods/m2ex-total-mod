"""Lore names for the Hell Host's southern tip (user-approved 2026-11-24), replacing the stage's placeholders.
Province / settlement display names (names file), the realm name (realm_data.nut; gen_realms.NAMES carries it for
rebuilds) and the religion zone keyed on it (region_religions.ZONES).
usage: python hell_tip_names.py [--dry]      backup: data/_backup_me_map_2026-11-24/placement/"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
NAMES_TXT = os.path.join(MOD, "data", "text", "imperial_campaign_regions_and_settlement_names.txt")
REALM_DATA = os.path.join(MOD, "script", "ss63", "realm_data.nut")
BACKUP = os.path.join(MOD, "data", "_backup_me_map_2026-11-24", "placement")
NAMES = {"Deep_Far_Harad_Province": "The Burning Waste", "Deep_Far_Harad": "The Maw",
         "Deep_Haradwaith_Province": "The Ashlands", "Deep_Haradwaith": "Cinderhold",
         "Deep_Far_Desert_Province": "The Scorched Deep", "Deep_Far_Desert": "Hollowfire"}
REALM = ("Deep Harad", "The Abyss")


def apply(dry):
    t = open(NAMES_TXT, encoding="utf-16", newline="").read()
    for k, v in NAMES.items():
        t = re.sub(r"(?m)^(\{" + re.escape(k) + r"\})[^\r\n]*", lambda m: m.group(1) + v, t, count=1)
    r = open(REALM_DATA, encoding="utf-8").read()
    r2 = r.replace(f'name = "{REALM[0]}"', f'name = "{REALM[1]}"')
    print(f"names: {len(NAMES)}, realm renamed: {r2 != r}", "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in (NAMES_TXT, REALM_DATA):
        bk = os.path.join(BACKUP, os.path.basename(p) + ".before_hell_names")
        if not os.path.exists(bk):
            shutil.copy2(p, bk)
    open(NAMES_TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(NAMES_TXT + ".strings.bin"):
        os.remove(NAMES_TXT + ".strings.bin")
    open(REALM_DATA, "w", encoding="utf-8").write(r2)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
