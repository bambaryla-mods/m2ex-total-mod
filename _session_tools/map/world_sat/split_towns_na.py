"""Second batch of split_regions.py / split_text.py (--data split_towns_na): Alaska, northern Canada and northern Quebec
(user 2026-12-24). Same layout as split_towns.py, data only. The realms Great Slave and Alaska are put in order on the way:
Great Slave was held together by nothing (capital Yukon in Alaska), now it lies around the lake with Fort Nelson as capital."""
from split_towns import M, V
TAG = "split-na-2026-12-24"; ISLANDS = True     # land no path reaches goes to the nearest town of the group
GROUPS = [["Unalakleet", "Yukon", "Whitehorse", "Fort_Nelson", "Tinde", "Athabasca", "The_Pas", "Kitchi", "Thompson", "Pickle_Lake"],
          ["Schefferville", "Radisson", "Chibougamau"]]
_N = "Numerica"
REALMS = [
    ("Inupiat Land", "Ziemia Inupiatów", "Ziemi Inupiatów", "Chief", "Inupiacki", _N, [
        ("Utqiagvik", "Utqiagvik", "Point Barrow", -156.5, 70.6, M, "fish furs", "Utkiagwik", "Utkiagwiku"),
        ("Kotzebue", "Kotzebue", "Kobuk", -160.6, 66.9, V, "fish", "Kotzebue", "Kotzebue"),
        ("Umiat", "Umiat", "Colville River", -152.1, 69.2, V, "furs", "Umiat", "Umiatu"),
        ("Nome", "Nome", "Seward Peninsula", -164.4, 65.0, V, "gold", "Nome", "Nome")],
     "Wainwright, Selawik, Noatak, Kivalina, Diomede, Teller, Shishmaref, Anaktuvuk"),
    ("Yupik Land", "Ziemia Jupików", "Ziemi Jupików", "Chief", "Jupicki", _N, [
        ("Bethel", "Bethel", "Kuskokwim", -161.4, 60.9, M, "fish", "Bethel", "Bethel"),
        ("Dillingham", "Dillingham", "Nushagak", None, (133, 163), V, "fish", "Dillingham", "Dillinghamu"),
        ("McGrath", "McGrath", "Upper Kuskokwim", -155.6, 62.9, V, "furs gold", "McGrath", "McGrath")],
     "Togiak, Quinhagak, Hooper Bay, Napakiak, Aniak, Kwethluk, Tuluksak, Manokotak"),
    ("Tanana", "Tanana", "Tanany", "Chief", "Tanański", _N, [
        ("Nuklukayet", "Nuklukayet", "Lower Tanana", -152.1, 65.2, V, "furs", "Nuklukajet", "Nuklukajetu"),
        ("Chena", "Chena", "Upper Tanana", None, (268, 108), M, "gold", "Czena", "Czeny"),
        ("Bettles", "Bettles", "Koyukuk", -151.7, 67.0, V, "furs", "Bettles", "Bettles"),
        ("Arctic_Village", "Arctic Village", "Brooks Range", -145.5, 68.5, V, "furs", "Wioska Arktyczna", "Wioski Arktycznej")],
     "Nenana, Minto, Tok, Rampart, Beaver, Venetie, Circle, Manley"),
    ("Klondike", "Klondike", "Klondike", "Commissioner", "Klondycki", _N, [
        ("Dawson", "Dawson", "Klondike", -139.4, 64.1, M, "gold", "Dawson", "Dawson"),
        ("Old_Crow", "Old Crow", "Porcupine River", -139.8, 67.6, V, "furs", "Old Crow", "Old Crow")],
     "Bonanza, Fortymile, Keno, Selwyn, Pelly, Faro, Minto Landing, Elsa"),
    ("Mackenzie", "Mackenzie", "Mackenzie", "Factor", "Mackenzki", _N, [
        ("Good_Hope", "Fort Good Hope", "Sahtu", -128.6, 66.3, M, "furs", "Fort Dobrej Nadziei", "Fortu Dobrej Nadziei"),
        ("Aklavik", "Aklavik", "Mackenzie Delta", -134.6, 68.2, V, "furs fish", "Aklawik", "Aklawiku"),
        ("Paulatuk", "Paulatuk", "Anderson River", -125.0, 69.0, V, "fish", "Paulatuk", "Paulatuku"),
        ("Tulita", "Tulita", "Bear River", -125.6, 64.9, V, "coal", "Tulita", "Tulity")],
     "Tsiigehtchic, Tuktoyaktuk, Inuvik, Norman Wells, Deline, McPherson, Arctic Red, Kittigazuit"),
    ("Kitikmeot", "Kitikmeot", "Kitikmeotu", "Chief", "Kitikmeocki", _N, [
        ("Kugluktuk", "Kugluktuk", "Coppermine", -115.6, 67.4, M, "iron fish", "Kugluktuk", "Kugluktuku"),
        ("Bathurst_Inlet", "Bathurst Inlet", "Bathurst Inlet", -108.0, 66.6, V, "furs", "Kingaok", "Kingaoku"),
        ("Contwoyto", "Contwoyto", "Contwoyto", -111.5, 64.9, V, "furs", "Contwoyto", "Contwoyto"),
        ("Perry_River", "Perry River", "Queen Maud Coast", -102.0, 67.3, V, "furs", "Perry River", "Perry River")],
     "Umingmaktok, Bloody Falls, Bernard Harbour, Omingmak, Takijuk, Lupin, Bay Chimo, Kiluhiktuk"),
    ("Netsilik", "Netsilik", "Netsiliku", "Chief", "Netsilicki", _N, [
        ("Naujaat", "Naujaat", "Repulse Bay", -87.4, 66.6, M, "fish", "Naujaat", "Naujaat"),
        ("Back_River", "Back River", "Back River", -96.5, 66.6, V, "furs", "Back River", "Back River"),
        ("Taloyoak", "Taloyoak", "Boothia", -93.5, 69.2, V, "fish", "Talojoak", "Talojoaku"),
        ("Iglulik", "Iglulik", "Melville Peninsula", -83.0, 68.4, V, "fish ivory", "Iglulik", "Igluliku")],
     "Kugaaruk, Pelly Bay, Hall Beach, Lyon Inlet, Thom Bay, Committee Bay, Wager, Chantrey"),
    ("Keewatin", "Keewatin", "Keewatinu", "Factor", "Keewatyński", _N, [
        ("Baker_Lake", "Baker Lake", "Thelon", -96.0, 64.2, V, "furs", "Qamanittuaq", "Qamanittuaq"),
        ("Arviat", "Arviat", "Caribou Coast", -95.2, 61.2, V, "furs fish", "Arwiat", "Arwiatu"),
        ("Rankin_Inlet", "Rankin Inlet", "Chesterfield", -92.9, 63.2, M, "fish", "Kangiqliniq", "Kangiqliniq"),
        ("Dubawnt", "Dubawnt", "Dubawnt", -101.8, 62.9, V, "furs", "Dubawnt", "Dubawntu")],
     "Whale Cove, Chesterfield, Angikuni, Yathkyed, Ennadai, Marble Island, Padlei, Tavani"),
    ("Missinipi", "Missinipi", "Missinipi", "Factor", "Missinipski", _N, [
        ("Brochet", "Brochet", "Reindeer Lake", -101.7, 57.9, M, "furs", "Brochet", "Brochet"),
        ("Nueltin", "Nueltin", "Nueltin", -99.8, 60.0, V, "furs", "Nueltin", "Nueltinu"),
        ("La_Ronge", "La Ronge", "Churchill Valley", -104.9, 55.5, V, "furs timber", "La Ronge", "La Ronge")],
     "Stanley Mission, Pelican Narrows, Southend, Lac Brochet, Wollaston, Pukatawagan, Sandy Bay, Tadoule"),
    ("Nunavik", "Nunavik", "Nunaviku", "Chief", "Nunawicki", _N, [
        ("Kuujjuaq", "Kuujjuaq", "Ungava", -68.6, 57.7, M, "furs fish", "Kuujjuaq", "Kuujjuaq"),
        ("Salluit", "Salluit", "Hudson Strait", -75.4, 61.8, V, "fish", "Salluit", "Salluitu"),
        ("Inukjuak", "Inukjuak", "Hopewell Coast", -77.2, 58.6, V, "fish", "Inukjuak", "Inukjuaku"),
        ("Kangirsuk", "Kangirsuk", "Payne River", -71.2, 59.8, V, "furs", "Kangirsuk", "Kangirsuku")],
     "Puvirnituq, Akulivik, Ivujivik, Quaqtaq, Aupaluk, Tasiujaq, Kangiqsujuaq, Umiujaq")]
VILLAGE_FIX = {
    "Alaska": {"Nome": "Ninilchik", "Bethel": "Chitina"}, "Yukon": {"Dawson": "Haines"}, "Great Slave": {"Simpson": "Nahanni", "Hay River": "Wrigley"},
    "Athabasca": {"Fond du Lac": "Conklin"}, "Hudson Bay": {"York Factory": "Oxford House", "Severn": "Big Trout"}}
JOIN = [
    ("Yukon", ("Ross_River", "Ross River", "Pelly", -132.4, 62.0, V, "furs silver", "Ross River", "Ross River")),
    ("Great Slave", ("Fort_Simpson", "Fort Simpson", "Liard", -121.4, 61.9, M, "furs", "Fort Simpson", "Fortu Simpson")),
    ("Great Slave", ("Hay_River", "Hay River", "Hay River", -116.4, 60.4, V, "fish timber", "Hay River", "Hay River")),
    ("Great Slave", ("Lutselke", "Lutselk'e", "East Arm", -109.6, 62.7, V, "furs", "Lutselke", "Lutselke")),
    ("Athabasca", ("Fond_du_Lac", "Fond du Lac", "Black Lake", -106.4, 59.6, V, "furs", "Fond du Lac", "Fond du Lac")),
    ("Hudson Bay", ("York_Factory", "York Factory", "Hayes River", -93.0, 56.7, M, "furs", "York Factory", "York Factory")),
    ("Hudson Bay", ("Severn", "Fort Severn", "Severn", -89.4, 55.4, V, "furs", "Severn", "Severn")),
    ("James Bay", ("Whapmagoostui", "Whapmagoostui", "Whale River", -76.8, 55.4, V, "fish furs", "Whapmagoostui", "Whapmagoostui")),
    ("Labrador", ("Caniapiscau", "Caniapiscau", "Caniapiscau", -69.6, 54.6, V, "iron", "Caniapiscau", "Caniapiscau")),
    ("Labrador", ("Michikamau", "Michikamau", "Michikamau", -63.8, 53.9, V, "furs", "Michikamau", "Michikamau")),
    ("Laurentia", ("Nichicun", "Nichicun", "Otish Hills", -71.6, 52.4, V, "furs", "Nichicun", "Nichicunu"))]
HEAD = {"Great Slave": "Fort_Nelson"}      # realms that exist and get another capital
MOVED = {"Unalakleet": "Yupik Land", "Yukon": "Tanana", "Tinde": "Great Slave"}
CAPITAL = {"Tanana": "Yukon"}
NATIVE = {**dict.fromkeys(["Inupiat Land", "Yupik Land", "Tanana", "Klondike", "Yukon", "Nunavik", "James Bay", "Labrador", "Laurentia"], "orcish"),
          **dict.fromkeys(["Mackenzie", "Kitikmeot", "Netsilik", "Keewatin", "Great Slave", "Athabasca", "Hudson Bay"], "angmari"), "Missinipi": "northmen"}
