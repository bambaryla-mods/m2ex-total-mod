"""Download the source art for the flag-bearer officer set (2026-11-17) from Wikimedia Commons.
usage: python officer_flags_fetch.py <out dir>      -> <key>.png per flag + sources.tsv (title, licence, url)
Kinds: flag = already a flag; arms = a coat of arms, composed onto a field later (build_officer_flags.py)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.environ.get("COMMONS_HELPER", ""))
from commons import render, get

OUT = sys.argv[1]
FLAGS = {
    # user's list
    "rzeczpospolita": ("flag", "Flaga Rzeczypospolitej Obojga Narodow ogolna.svg"),
    "january_uprising": ("flag", "Flag of the Polish-Lithuanian-Ruthenian Commonwealth (January Uprising).svg"),
    "hungary_angels": ("flag", "Flag of Hungary (1915-1918; angels).svg"),
    "kingdom_poland": ("flag", "Flag of the Kingdom of Poland.svg"),
    "pogon_arms": ("arms", "Pogon.png"),
    "lubeck": ("flag", "Flagge der Hansestadt Lübeck.svg"),
    "ukraine_tryzub": ("flag", "Flag of Ukraine with the Trident of Ukraine.svg"),
    "poland": ("flag", "Flag of Poland.svg"),
    # Crown voivodeships: historical (I RP) arms
    "woj_poznanskie": ("arms", "POL województwo poznańskie IRP COA.svg"),
    "woj_kaliskie": ("arms", "POL województwo kaliskie IRP COA.svg"),
    "woj_gnieznienskie": ("arms", "POL województwo gnieźnieńskie IRP COA.svg"),
    "woj_sieradzkie": ("arms", "POL województwo sieradzkie IRP COA.svg"),
    "woj_leczyckie": ("arms", "POL województwo łęczyckie IRP COA.svg"),
    "woj_brzeskokujawskie": ("arms", "POL województwo brzeskokujawskie IRP COA.svg"),
    "woj_rawskie": ("arms", "POL województwo rawskie IRP COA.svg"),
    "woj_mazowieckie": ("arms", "POL województwo mazowieckie IRP COA.svg"),
    "woj_plockie": ("arms", "POL województwo płockie COA.svg"),
    "woj_krakowskie": ("arms", "POL województwo krakowskie IRP COA.svg"),
    "woj_sandomierskie": ("arms", "POL województwo sandomierskie IRP COA.svg"),
    "woj_lubelskie": ("arms", "POL województwo lubelskie IRP COA.svg"),
    "woj_ruskie": ("arms", "POL województwo ruskie IRP COA.svg"),
    "woj_belskie": ("arms", "POL województwo bełskie IRP COA.svg"),
    "woj_podolskie": ("arms", "POL województwo podolskie IRP COA.svg"),
    "woj_wolynskie": ("arms", "POL województwo wołyńskie IRP COA.svg"),
    "woj_braclawskie": ("arms", "POL województwo bracławskie IRP COA.svg"),
    "woj_czernihowskie": ("arms", "POL województwo czernihowskie COA IRP.svg"),
    "woj_pomorskie": ("arms", "POL województwo pomorskie IRP COA.svg"),
    "woj_malborskie": ("arms", "POL województwo malborskie IRP COA.svg"),
    "woj_smolenskie": ("arms", "POL województwo smoleńskie IRP COA.svg"),
    # Lithuanian voivodeships + Kiev, Podlasie: arms (the 1609-1618 banners carry lettering; user 2026-11-17: no flags with words)
    "woj_kijowskie": ("arms", "POL województwo kijowskie IRP COA.svg"),
    "woj_podlaskie": ("arms", "POL województwo podlaskie IRP COA.svg"),
    "woj_wilenskie": ("arms", "POL województwo wileńskie II RP COA.svg"),
    "woj_trockie": ("arms", "POL województwo trockie IRP COA.svg"),
    "woj_zmudzkie": ("arms", "POL województwo żmudzkie IRP COA.svg"),
    "woj_nowogrodzkie": ("arms", "POL województwo nowogródzkie IRP COA.svg"),
    "woj_brzeskolitewskie": ("arms", "Coat of Arms of Bieraście Voivodeship.svg"),
    "woj_minskie": ("arms", "POL województwo mińskie IRP COA.svg"),
    "woj_polockie": ("arms", "POL województwo połockie IRP COA.svg"),
    "woj_witebskie": ("arms", "POL województwo witebskie IRP COA.svg"),
    "woj_mscislawskie": ("arms", "Coat of Arms of Amścisłaŭ Voivodeship.svg"),
    "woj_inflanckie": ("flag", "POL Inflanty IRP Flag.svg"),
    # no historical arms on Commons -> the modern voivodeship flag (user: "fall back to modern if missing")
    "woj_inowroclawskie": ("flag", "POL województwo kujawsko-pomorskie flag.svg"),
    "woj_chelminskie": ("flag", "POL województwo kujawsko-pomorskie flag.svg"),
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    titles = sorted({"File:" + t for _, t in FLAGS.values()})
    info = render(titles, 1280)
    rows = []
    for key, (kind, t) in FLAGS.items():
        ft = "File:" + t
        if ft not in info:
            print("MISSING", key, t); continue
        url, lic, page = info[ft]
        dst = os.path.join(OUT, key + ".png")
        if not os.path.exists(dst):
            open(dst, "wb").write(get(url))
        rows.append(f"{key}\t{kind}\t{t}\t{lic}\t{page}")
        print("ok", key, lic)
    open(os.path.join(OUT, "sources.tsv"), "w", encoding="utf-8").write("\n".join(rows) + "\n")
