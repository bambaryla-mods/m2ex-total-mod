"""Splice the 5 dominion crowns (gen_realm_ancillaries.DOMINION_CROWNS) into the LIVE ancillary files, just before the
SS63 REALMS END markers. Used instead of re-running gen_realm_ancillaries.py because the live realms block has drifted
from what the generator would write (2026-12-03). Idempotent: crowns already present are skipped.
  python add_dominion_crowns.py          dry run
  python add_dominion_crowns.py --apply  write both files
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_realm_ancillaries as G

APPLY = "--apply" in sys.argv


def main():
    eda = open(G.EDA, "rb").read().decode("utf-8", errors="surrogateescape")
    txt = open(G.TXT, "rb").read().decode("utf-16")
    eda_add, txt_add = [], []
    for name, disp, desc, typ, img, effs in G.dominion_ancs():
        if f"\r\nAncillary {name}\r\n" in eda:
            print("already there:", name)
            continue
        eda_add += [f"Ancillary {name}", f" Type {typ}", " Transferable 0", f" Image {img}",
                    f" Description {name}_desc", f" EffectsDescription {name}_effects_desc"]
        eda_add += [f" Effect {n} {v}" for n, v in effs] + [G.SEP]
        txt_add += [f"{{{name}}}\t{disp}", f"{{{name}_desc}}\t{desc}", f"{{{name}_effects_desc}}\t{G.effects_text(effs)}"]
    if not eda_add:
        print("nothing to add")
        return
    e = eda.index("\r\n" + G.END) + 2
    eda = eda[:e] + "\r\n".join(eda_add) + "\r\n" + eda[e:]
    t = txt.index("\r\n" + G.TEND) + 2
    txt = txt[:t] + "\r\n".join(txt_add) + "\r\n" + txt[t:]
    print(f"adding {len(txt_add) // 3} crowns")
    if APPLY:
        open(G.EDA, "wb").write(eda.encode("utf-8", errors="surrogateescape"))
        open(G.TXT, "wb").write(txt.encode("utf-16"))
        print("applied")


if __name__ == "__main__":
    main()
