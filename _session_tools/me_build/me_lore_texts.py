"""ME plan 5 Task 3 (rev. 2): the live player texts that contradict spec Part G, fixed key by key.
TEXTS = {file: {key: new value | function(old value) -> new value}}. apply() records every old value in a manifest;
revert() puts them back (byte for byte). Files: data/text/*.txt, UTF-16 + BOM + CRLF.
usage: python me_lore_texts.py [--dry | --revert]       backup: data/_backup_me_lore_2026-11-25/"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dac_takeover import _set_text

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
TEXT_DIR = os.path.join(SS, "data", "text")
MANIFEST = os.path.join(HERE, "me_lore_texts.json")
BACKUP = os.path.join(SS, "data", "_backup_me_lore_2026-11-25")
GAL = lambda v: v.replace("Noldor", "Galadhrim")
MORI = lambda v: (v.replace("Many of them take in Elven exiles: Elves who would not go home after the Elven War, drifted east "
                            "across a continent of Men and found that the Tsardom pays well and asks few questions. Elf and Man",
                            "Many of them take in Moriquendi, a people of the east who are neither really Northmen nor Elves, "
                            "and who find that the Tsardom pays well and asks few questions. Moriquendi and Man")
                  .replace("and the Elves set a pace", "and the Moriquendi set a pace")
                  .replace("Men and Elven exiles", "Men and Moriquendi")
                  .replace("Their teachers were Elven exiles", "Their teachers were Moriquendi")
                  .replace("a few Elven exiles of proven loyalty", "a few Moriquendi of proven loyalty")
                  .replace("and some of the Elves for far longer", "and some of the Moriquendi for far longer")
                  .replace("Elven Exile Mercenaries", "Moriquendi Mercenaries"))

TEXTS = {
    "historic_events.txt": {
        "ARNOR_REGENT_EVENT_BODY": GAL,
        "GALADHRIM_KING_EVENT_BODY": GAL, "GALADHRIM_KING_EVENT_TITLE": GAL, "GALADHRIM_REGENT_EVENT_BODY": GAL,
        "ADUNAIM_KING_EVENT_BODY": "The ruler of the Adunaim is dead, and the heir has taken the throne. Among the Adunaim the "
                                   "tall Men rule and everyone else obeys, and the new ruler means to keep it that way from "
                                   "Belfalas to the borders of the old Gondor.",
        "ADUNAIM_REGENT_EVENT_BODY": "The ruler of the Adunaim is dead and a regent now rules. The subject peoples of Belfalas "
                                     "and Lamedon are watching for weakness, and the regent knows it.",
        "ESC_ADUNAIM_BODY": "The fleets of the Adunaim have sailed from the havens of Belfalas. Word of the Eneidain has finally "
                            "reached them: the tall Men who fled Middle-earth rather than bow, alive and building kingdoms in "
                            "the old world. The Adunaim mean to finish what they started. Their drilled legions are bound "
                            "across the sea, and Gondor, Arnor and Dol Amroth will feel the tide first.",
        "ESC_IMPERIUM_BODY": "An expeditionary force of the Imperium of Man has appeared in Judea, out of nowhere, and its "
                             "commanders are sure that home lies just over the sea. They march out of Jerusalem, Acre and Gaza "
                             "in perfect order, to cleanse the deserts of the dead and to make every people within reach "
                             "kneel to the Emperor.",
        "ESC_HELLHOST_BODY": "The pit beneath the far south of Harad has opened all the way. The Hell Host slept there for an "
                             "age, and the bloodshed of this world has woken it. It marches north with no promise but "
                             "destruction. It is a long road to the old world, and it means to walk all of it.",
        "ESC_TANARUKK_BODY": "A phase-shift has dropped the Tanarukk on the Baltic: Kalmar, Visby and Curland are suddenly full "
                             "of them, huge, strong, numerous and hungry for battle for its own sake. The quiet on the Baltic "
                             "shore is over.",
    },
    "export_units.txt": {"Dorwinion_Infantry_descr": MORI, "Dorwinion_Infantry_descr_short": MORI,
                         "Dorwinion_Armsmen_descr": MORI, "High_Paladins_descr": MORI,
                         # unit names follow their people (user 2026-11-25); 'Galadhrim Archers' and 'Eldar Archers' are taken
                         "Lorien_Archer": "Galadhrim Bowmen", "Lorien_Spear": "Galadhrim Spearmen",
                         "Lorien_Infantry": "Galadhrim Sentinels", "Galadhrim_Lancers": "Galadhrim Lancers",
                         "rivendell_spearmen": "Eldar Guardians", "me_noldorin_veterans": "Eldar Veterans",
                         "me_noldorin_archers": "Eldar Elite Archers"},
    "expanded.txt": {"THORNS_STRENGTH": MORI},
    "export_vnvs.txt": {k: GAL for k in [f"{p}Denmark{s}" for p in ("Despises_", "Fears_", "Hates_", "Loathes_", "Terrified_of_",
                                                                     "Vendetta", "Nervous_Near_") for s in ("", "_desc", "_effects_desc")]
                        + ["Blood_Galadhrim", "Blood_Galadhrim_desc"]},
    "export_ancillaries.txt": {k: GAL for k in ("crown_galadhrim", "crown_galadhrim_desc", "lorien_blade", "lorien_blade_desc",
                                                 "arrows_lorien", "shield_lorien_elves", "shield_lorien_elves_desc",
                                                 "lorien_armour", "lorien_armour_desc", "banner_lorien", "banner_lorien_desc")},
    "campaign_descriptions.txt": {
        "IMPERIAL_CAMPAIGN_GALADHRIM_TITLE": GAL, "IMPERIAL_CAMPAIGN_GALADHRIM_DESCR": GAL, "IMPERIAL_CAMPAIGN_ELDAR_DESCR": GAL,
        "IMPERIAL_CAMPAIGN_ARNOR_DESCR": GAL, "IMPERIAL_CAMPAIGN_SILVAN_DESCR": GAL,
        "IMPERIAL_CAMPAIGN_ONDONTI_DESCR": lambda v: v.replace(
            "They massacred and enslaved them, and one clan of the Northmen, the Rhudaur, broke and now serves them.",
            "They massacred and enslaved them, and the Northmen who could fled west."),
        "IMPERIAL_CAMPAIGN_ADUNAIM_DESCR":
            "The Adunaim are almost Eneidain: the same kind of people, and the reason the Eneidain left Middle-earth. Among "
            "the Adunaim the tall Men were conquerors and oppressors, not builders, and the Eneidain who would not bow to them "
            "took ship long ago. The Adunaim hold the old lands of Dol Amroth, Belfalas, Methrast, Tarnost, Lamedon and "
            "Ethring, and push into what was Gondor.\\n\\nTo the east the Elves of Lindon hold Mordor and watch them, and the "
            "Dunlendings fight them for every valley. The Adunaim do not yet know what became of the Eneidain who fled. When "
            "they find out, they will want to finish what they started.\\n\\nHold the lands of Dol Amroth and Lamedon and the "
            "Adunaim will be named a Kingdom. Conquer the heartland of any Eneidain realm and they become a High Kingdom; take "
            "all three and the Eneidain Empire is theirs. A realm of thirty provinces would make them the Dominion of Adunaim.",
        "IMPERIAL_CAMPAIGN_HELL_DESCR":
            "The Hell Host is a power no other people in this world can match or explain. Its troops seem endless, and every "
            "one of them is either a crazed maniac or a literal demon. Where it came from is not known. No one has asked it "
            "and lived to tell the tale.\\n\\nFor a long time the Host lay dormant at the far southern tip of Harad. The "
            "endless bloodshed of this world is waking its appetite, and one day it will climb out of its pit and march "
            "north.\\n\\nThe Hell Host has no ranks to climb.",
        "IMPERIAL_CAMPAIGN_IMPERIUM_DESCR":
            "What this world will see of the Imperium of Man is only an expeditionary force. One day a phase-shift will set it "
            "down in Mesopotamia, around Baghdad, Basra and Mosul. It will not notice. Its commanders will believe their home "
            "provinces lie just beyond the desert, and they will act accordingly.\\n\\nThe Imperium holds its Emperor to be the "
            "lord of all, and it expects every people it meets to accept that. Few will. The dead are strong in the deserts "
            "around them, and nobody is going to tell the Imperium where it really is.\\n\\nThe Imperium has no ranks to "
            "climb. It is the Imperium of Man from the first day, and it answers only to the Emperor.",
    },
}


def _rd(p):
    return open(p, encoding="utf-16", newline="").read()


def _wr(p, t):
    open(p, "w", encoding="utf-16", newline="").write(t)


def _value(t, key):
    m = re.search(r"(?m)^\{" + re.escape(key) + r"\}([^\r\n]*)", t, re.I)
    return m.group(1) if m else None


def apply(dry, text_dir=TEXT_DIR, manifest=MANIFEST):
    if os.path.exists(manifest):
        raise SystemExit("already applied; --revert first")
    man = {}
    for f, keys in TEXTS.items():
        p = os.path.join(text_dir, f)
        t = _rd(p)
        for k, new in keys.items():
            old = _value(t, k)
            if old is None:
                raise SystemExit(f"{f}: no key {k}")
            val = new(old) if callable(new) else new
            if val == old:
                continue
            t, _ = _set_text(t, k, val)
            man.setdefault(f, {})[k] = old
            print(f"{f} {k}", "(dry)" if dry else "")
        if not dry and f in man:
            if text_dir == TEXT_DIR:
                os.makedirs(BACKUP, exist_ok=True)
                bk = os.path.join(BACKUP, f)
                if not os.path.exists(bk):
                    shutil.copy2(p, bk)
            _wr(p, t)
            if os.path.exists(p + ".strings.bin"):
                os.remove(p + ".strings.bin")
    if not dry:
        json.dump(man, open(manifest, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return man


def revert(text_dir=TEXT_DIR, manifest=MANIFEST):
    man = json.load(open(manifest, encoding="utf-8"))
    for f, keys in man.items():
        p = os.path.join(text_dir, f)
        t = _rd(p)
        for k, old in keys.items():
            t, _ = _set_text(t, k, old)
        _wr(p, t)
        if os.path.exists(p + ".strings.bin"):
            os.remove(p + ".strings.bin")
    os.remove(manifest)


if __name__ == "__main__":
    revert() if "--revert" in sys.argv else apply("--dry" in sys.argv)
