"""Tiny Wikimedia Commons API helper with throttling/retry. Generic UA, no personal data."""
import json, time, urllib.request, urllib.parse, sys

UA = {"User-Agent": "flag-texture-script/1.0"}
API = "https://commons.wikimedia.org/w/api.php"


def api(**params):
    params.setdefault("format", "json")
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(6):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
            time.sleep(0.6)
            return json.loads(raw)
        except Exception as e:
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("API failed: " + url)


def get(url):
    for attempt in range(6):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
            time.sleep(0.6)
            return data
        except Exception:
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("GET failed: " + url)


def categories(title):
    d = api(action="query", prop="categories", titles=title, cllimit="50")
    return [c["title"] for p in d["query"]["pages"].values() for c in p.get("categories", [])]


def members(cat):
    out, cont = [], {}
    while True:
        d = api(action="query", list="categorymembers", cmtitle=cat, cmlimit="500", cmtype="file", **cont)
        out += [m["title"] for m in d["query"]["categorymembers"]]
        if "continue" not in d:
            return out
        cont = {"cmcontinue": d["continue"]["cmcontinue"]}


def render(titles, width=1024):
    """title -> (thumb url, license short name, description url)"""
    res = {}
    for i in range(0, len(titles), 40):
        d = api(action="query", titles="|".join(titles[i:i + 40]), prop="imageinfo", iiprop="url|extmetadata",
                iiurlwidth=str(width))
        norm = {n["to"]: n["from"] for n in d["query"].get("normalized", [])}
        for p in d["query"]["pages"].values():
            if "imageinfo" not in p:
                continue
            ii = p["imageinfo"][0]
            lic = ii.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "?")
            res[norm.get(p["title"], p["title"])] = (ii.get("thumburl") or ii["url"], lic, ii["descriptionurl"])
    return res


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1]
    if cmd == "cats":
        print("\n".join(categories(sys.argv[2])))
    elif cmd == "members":
        print("\n".join(members(sys.argv[2])))
