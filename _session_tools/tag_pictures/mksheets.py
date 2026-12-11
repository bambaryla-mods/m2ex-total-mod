import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsheet import sheet, rid
cells = json.load(open("cells.json"))["cells"]
PER = 36
full = []
for s in range(0, len(cells), PER):
    part = cells[s:s + PER]; k = s // PER + 1
    if os.path.isfile("cls/s%03d.txt" % k): continue
    if all(os.path.isfile("renders/%s.png" % rid(c["entry"])) for c in part):
        sheet([(c["entry"], "%d L%s %s" % (c["n"], c["level"], (c["nation"] or "")[:12]), c["unit"]) for c in part],
              "sheets/s%03d.png" % k, cols=9, w=170, h=227)
        full.append(k)
print("ready to read:", full)
