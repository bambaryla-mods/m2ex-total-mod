"""One-off repair (ME plan 1, Task 1.5): the first remap run merged the next line into Ranger Volunteers' ownership
('ownership        slave, eriador, recruit_priority_offset   15'). Splits it back. Idempotent."""
import os, re
EDU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "export_descr_unit.txt")
t = open(EDU, encoding="latin-1", newline="").read()
pat = re.compile(r"(?m)^(ownership[ \t]+[^\r\n]*?),[ \t]*(recruit_priority_offset[^\r\n]*)(\r?\n)")
t2, n = pat.subn(lambda m: m.group(1) + m.group(3) + m.group(2) + m.group(3), t)
if n:
    open(EDU, "w", encoding="latin-1", newline="").write(t2)
print("repaired", n, "ownership line(s)")
