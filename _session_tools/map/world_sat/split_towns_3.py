"""Third batch of split_regions.py / split_text.py (--data split_towns_3): Mesopotamia + Arabia, Lapland + north Russia,
Patagonia (user 2026-12-24: "split all three, new towns as appropriate hordes"). Data only, same layout as split_towns.py;
OWNER gives the new towns to the horde that holds the land around them."""
from split_towns import M, V, _A, _E
TAG = "split-3-2026-12-24"; ISLANDS = True
GROUPS = [["Baghdad", "Al-Mu'miniya", "Mecca"], ["Tornea", "Kola", "Kem"], ["Ust_Tsilma"], ["Neuquen"]]
REALMS = [
    ("Najd", "Nadżd", "Nadżdu", "Sheikh", "Nadżdyjski", _A, [
        ("Hail", "Ha'il", "Jabal Shammar", 41.7, 27.5, M, "camels", "Hail", "Hailu"),
        ("Dumat_al-Jandal", "Dumat al-Jandal", "Jawf", 39.9, 29.8, V, "camels", "Dumat al-Dżandal", "Dumat al-Dżandal"),
        ("Hajr", "Hajr", "Yamama", 46.7, 24.6, V, "wool", "Al-Jamama", "Al-Jamamy"),
        ("Dariya", "Dariya", "Upper Najd", None, (1815, 765), V, "gold", "Darija", "Dariji")],
     "Fajd, Unajza, Burajda, Dirijja, Manfuha, Sakaka, Szakra, Al-Aflaj"),
    ("Belomorie", "Białomorze", "Białomorza", "Prince", "Białomorski", _E, [
        ("Kandalaksha", "Kandalaksha", "Kandalaksha", 32.4, 67.1, V, "fish timber", "Kandałaksza", "Kandałakszy"),
        ("Povenets", "Povenets", "Lake Vyg", 34.8, 62.8, M, "timber furs", "Powieniec", "Powieńca")],
     "Sołowki, Suma, Kieriet, Szujeriecka, Niuchcza, Wygoriecja, Paanajarwi, Kalewała")]
VILLAGE_FIX = {"Lapland": {"Rovaniemi": "Enontekio", "Kandałaksza": "Lovozero", "Kowda": "Utsjoki"}, "Bjarmia": {"Izma": "Indiga"}, "Mesopotamia": {"Kufa": "Al-Hira"}, "Pampas": {"Choele": "Salinas"}}
JOIN = [
    ("Mesopotamia", ("Kufa", "Kufa", "Sawad", 44.4, 32.0, V, "grain", "Kufa", "Kufy")),
    ("Mesopotamia", ("Rutba", "Ar-Rutba", "Syrian Desert", 40.3, 33.0, M, "camels", "Rutba", "Rutby")),
    ("Al-Hasa", ("Yabrin", "Yabrin", "Empty Quarter", None, (1885, 768), V, "camels", "Jabrin", "Jabrinu")),
    ("Hejaz", ("Bisha", "Bisha", "Asir Foothills", 42.6, 20.0, V, "camels", "Bisza", "Biszy")),
    ("Lapland", ("Karasjok", "Karasjok", "Finnmark", 25.5, 69.4, V, "furs", "Karasjok", "Karasjoku")),
    ("Lapland", ("Rovaniemi", "Rovaniemi", "Kemi Valley", 25.7, 66.5, M, "timber furs", "Rovaniemi", "Rovaniemi")),
    ("Lapland", ("Ponoy", "Ponoy", "Ter Coast", 40.0, 67.2, V, "fish", "Ponoj", "Ponoju")),
    ("Bjarmia", ("Izhma", "Izhma", "Izhma", None, (1935, 133), V, "furs", "Iżma", "Iżmy")),
    ("Pampas", ("Choele_Choel", "Choele Choel", "Rio Negro Valley", -65.6, -39.3, V, "wool", "Choele Choel", "Choele Choel"))]
MOVED = {"Kem": "Belomorie"}
CAPITAL = {"Belomorie": "Kem"}
HEAD = {}
MUSIC = dict.fromkeys(["Kem", "Kola", "Ust_Tsilma"], "Tornea")     # donors that descr_sounds_music_types.txt never listed -> one it does
NATIVE = {**dict.fromkeys(["Najd", "Mesopotamia", "Al-Hasa", "Hejaz"], "southron"), **dict.fromkeys(["Belomorie", "Lapland", "Bjarmia", "Pampas"], "northmen")}
OWNER = {**dict.fromkeys(["Hail", "Dumat_al-Jandal", "Hajr", "Dariya", "Kufa", "Rutba", "Yabrin", "Bisha"], "undead"),        # Dead Kings of the Sands
         **dict.fromkeys(["Kandalaksha", "Povenets", "Karasjok", "Rovaniemi", "Ponoy", "Izhma"], "ratswarm"), "Choele_Choel": "forest"}   # Gnawing Swarm, Forest Herds
HOLDER = {"undead": "evil", "ratswarm": "beastmen", "forest": "beastmen"}        # their faith: 55, native 40, heretic 5 as in their other towns
GARRISON = {"undead": ["Tomb Skeleton Spearmen", "Tomb Skeleton Warriors", "Tomb Skeleton Archers"], "ratswarm": ["bt_skavenslaves", "bt_skavenslave_slingers", "bt_skavenslave_spears"], "forest": ["Ungor Raiders", "Ungor Herd", "Ungor Spearmen"]}
