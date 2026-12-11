"""Step 0 of the terminology migration: make rename_lib.py safe and record the owner's answers in the plan. Idempotent."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

p = os.path.join(TOOLS, 'rename_lib.py')
t, enc = load(p)
nl = '\r\n' if '\r\n' in t else '\n'
lines = t.split(nl)
idx = [i for i, l in enumerate(lines) if l.lstrip().startswith("'denmark':")]
assert len(idx) == 1, idx
if 'Galadhrim' not in lines[idx[0]]:
    lines[idx[0]:idx[0] + 1] = [
        "    # 2026-12-04 terminology migration: this slot is the GALADHRIM (faction id galadhrim, formerly noldor). The old target wrote",
        "    # \"Noldor\", which now names a different faction (id noldor, formerly eregion). Never map anything to \"Noldor\" here.",
        "    'denmark':  ('Lorien Elves',                          'Galadhrim',                               "
        "{r'\\bL.rien\\b': 'Galadhrim', r'\\bElves\\b': 'Galadhrim', r'\\bElf\\b': 'Galadhrim', r'\\bElven\\b': 'Galadhrim'}),",
    ]
    print('rename_lib.py', save(p, nl.join(lines), enc))

p = os.path.join(MOD, 'docs', 'TERMINOLOGY_MIGRATION_PLAN.md')
t, enc = load(p)
nl = '\r\n' if '\r\n' in t else '\n'
head = 'Date: 2026-12-04. Status: PLAN ONLY.'
if "Owner's answers" not in t:
    assert t.count(head) == 1
    ans = nl.join([
        "**Owner's answers, 2026-12-04 (execution started the same day; ledger: `_session_tools/terminology/LEDGER.md`):**",
        "",
        "1. The Mordor / papal faction goes away (option 2B).",
        "2. \"Sauron\" includes the Nazgûl, Witch-king, Khamûl and Saruman / Isengard in unit names: yes.",
        "3. The Papal protectorate and the ten knightly orders do not count as real religion names: agreed.",
        "4. Tolkien deities are NOT fine as the faiths (they are not used in ids, so only display text is affected).",
        "5. Religion ids are renamed too.",
        "6. The \"Eregion\" dominion becomes \"Noldor\".",
        "7. Unit-name cleanup: full (5a, 5b and 5c).",
        "", ""])
    print('plan', save(p, t.replace(head, ans + head), enc))
