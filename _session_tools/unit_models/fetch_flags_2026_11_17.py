"""Fetch sources for the next flags (2026-11-17, user: "Just find svgs for now" / "just get them - dont make flags yet").
British flags: Commons SVG originals + a 1080 px PNG render, licences in sources.tsv  -> flag_sources/british_src/
Romanus: the user's three reddit images, as given                                  -> flag_sources/romanus_src/
usage: python fetch_flags_2026_11_17.py"""
import os, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commons, time, urllib.error


def get(url):
    """GET honouring 429 Retry-After (upload.wikimedia.org throttles bursts)"""
    for attempt in range(8):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers=commons.UA), timeout=60).read()
            time.sleep(20)                                   # slow and polite: the upload server throttled bursts
            return data
        except urllib.error.HTTPError as e:
            wait = int(e.headers.get("retry-after") or 30) if e.code == 429 else 10
            print(f"    HTTP {e.code}, waiting {wait}s"); time.sleep(wait + 2)
    raise RuntimeError("GET failed: " + url)

HERE = os.path.dirname(os.path.abspath(__file__))
BRIT = os.path.join(HERE, "flag_sources", "british_src")
ROM = os.path.join(HERE, "flag_sources", "romanus_src")
# key -> candidate Commons file titles (first that exists wins), then a search fallback
WANT = {
    "royal_standard_uk": ["Royal Standard of the United Kingdom.svg"],
    "royal_standard_uk_scotland": ["Royal Standard of the United Kingdom in Scotland.svg"],
    "royal_banner_england": ["Royal Banner of England.svg", "Banner of the Royal Arms of England.svg",
                             "Banner of the Royal Arms of England (1198-1340).svg"],
    "royal_banner_scotland": ["Royal Banner of Scotland.svg", "Royal Standard of Scotland.svg"],
    "lancashire": ["Flag of Lancashire.svg"],
    "yorkshire": ["Flag of Yorkshire.svg"],
    "wessex": ["Flag of Wessex.svg"],
}
SEARCH = {"royal_banner_england": "Royal Banner of England svg", "royal_banner_scotland": "Royal Banner of Scotland svg"}
REDDIT = {"romanus_1": "https://i.redd.it/4x9zjoomo2l11.jpg", "romanus_2": "https://i.redd.it/0kq2d1cf6syc1.png",
          "romanus_3": "https://i.redd.it/axi1hkf20z8b1.png"}

os.makedirs(BRIT, exist_ok=True); os.makedirs(ROM, exist_ok=True)
rows = []
tsv = os.path.join(BRIT, "sources.tsv")
if os.path.exists(tsv):
    rows = [tuple(l.rstrip("\n").split("\t")) for l in open(tsv, encoding="utf-8") if l.strip()]
done = {r[0] for r in rows}
have = lambda key: all(os.path.exists(os.path.join(BRIT, key + x)) and os.path.getsize(os.path.join(BRIT, key + x)) > 0
                       for x in (".svg", ".png"))
for key, cands in WANT.items():
    if key in done and have(key):
        continue
    titles = ["File:" + c for c in cands]
    info = commons.render(titles, width=1080)
    hit = next((t for t in titles if t in info), None)
    if not hit and key in SEARCH:
        d = commons.api(action="query", list="search", srsearch=SEARCH[key], srnamespace="6", srlimit="5")
        found = [s["title"] for s in d["query"]["search"] if s["title"].lower().endswith(".svg")]
        print(key, "search ->", found)
        if found:
            info = commons.render(found[:1], width=1080); hit = found[0] if found[0] in info else None
    if not hit:
        print("NOT FOUND:", key, cands); continue
    thumb, lic, desc = info[hit]
    d = commons.api(action="query", titles=hit, prop="imageinfo", iiprop="url")
    orig = next(iter(d["query"]["pages"].values()))["imageinfo"][0]["url"]
    open(os.path.join(BRIT, key + ".svg"), "wb").write(get(orig))
    open(os.path.join(BRIT, key + ".png"), "wb").write(get(thumb))
    rows = [r for r in rows if r[0] != key] + [(key, hit[5:], lic, desc)]
    print(f"{key:28} {hit[5:]:55} {lic}")
    with open(tsv, "w", encoding="utf-8") as f:        # written per flag: the script resumes after a throttle
        for r in rows:
            f.write("\t".join(r) + "\n")
for key, url in REDDIT.items():
    data = urllib.request.urlopen(urllib.request.Request(url, headers=commons.UA), timeout=60).read()
    ext = os.path.splitext(url)[1]
    open(os.path.join(ROM, key + ext), "wb").write(data)
    print(key, url, len(data), "bytes")
with open(os.path.join(ROM, "sources.tsv"), "w", encoding="utf-8") as f:
    for key, url in REDDIT.items():
        f.write(f"{key}\t{url}\tuser-supplied link (licence unknown)\n")
