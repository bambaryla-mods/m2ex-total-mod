"""M2EX's 8 campaign difficulties in the SavageAI database (2026-12-04).

M2EX numbers the levels easy 0, medium 1, hard 2, very_hard 3, very_easy 4, extreme 5, hell 6, fair 7 (probed in game:
Campaign.campaignDifficultyOf). The AI database compares a decision's min/max difficulty to the player's level as
numbers, so vanilla ranges break on the appended levels: "hard and up" (hard..max) also takes very_easy and fair, and
"very_hard only" misses extreme and hell.

Each decision_entry with a difficulty bound is rewritten to cover the vanilla levels it covered plus their new
counterparts, and split into one copy per contiguous run of levels (decisions are first-match, `continue="false"`, and
the copies have disjoint ranges, so the old four levels behave exactly as before):
    easy -> + very_easy        very_hard -> + extreme, hell        medium -> + fair

Usage:  python _session_tools/difficulty_levels.py            (dry run: counts)
        python _session_tools/difficulty_levels.py --apply    (writes data/descr_campaign_ai_db_ex.xml)
Not re-runnable: refuses a file that already carries the marker.
"""
import re
import sys
from pathlib import Path

MOD = Path(__file__).resolve().parent.parent
XML = MOD / "data" / "descr_campaign_ai_db_ex.xml"
MARKER = "<!-- ss63 difficulty_levels.py applied: 8 M2EX levels -->"

ORDER = ["easy", "medium", "hard", "very_hard", "very_easy", "extreme", "hell", "fair"]
IDX = {n: i for i, n in enumerate(ORDER)}
NL = "\r\n"  # the file is CRLF
VANILLA_MIN, VANILLA_MAX = 0, 3
EXTEND = {0: [4], 1: [7], 3: [5, 6]}

TAG_RE = re.compile(r"<(min_entry|max_entry)\b([^>]*?)/>", re.S)
DIFF_RE = re.compile(r'\sdifficulty="(\w+)"')
ENTRY_RE = re.compile(r"<decision_entry\b.*?</decision_entry>", re.S)


def bounds(entry):
    lo, hi = VANILLA_MIN, VANILLA_MAX
    found = False
    for m in TAG_RE.finditer(entry):
        d = DIFF_RE.search(m.group(2))
        if not d:
            continue
        found = True
        if d.group(1) not in IDX or IDX[d.group(1)] > VANILLA_MAX:
            raise SystemExit(f"unexpected difficulty {d.group(1)!r} - already converted?")
        if m.group(1) == "min_entry":
            lo = IDX[d.group(1)]
        else:
            hi = IDX[d.group(1)]
    return (lo, hi) if found else None


def runs(levels):
    out = []
    for v in sorted(levels):
        if out and out[-1][1] == v - 1:
            out[-1][1] = v
        else:
            out.append([v, v])
    return out


def set_bound(entry, tag, name):
    def fix(m):
        if m.group(1) != tag:
            return m.group(0)
        attrs = m.group(2)
        if DIFF_RE.search(attrs):
            attrs = DIFF_RE.sub(f' difficulty="{name}"', attrs, count=1)
        else:
            attrs = attrs.rstrip() + f' difficulty="{name}"'
        return f"<{m.group(1)}{attrs}/>"
    return TAG_RE.sub(fix, entry)


def convert(entry, stats):
    b = bounds(entry)
    if b is None:
        return entry
    lo, hi = b
    levels = set(range(lo, hi + 1))
    for v in list(levels):
        levels.update(EXTEND.get(v, []))
    copies = []
    for a, z in runs(levels):
        e = set_bound(entry, "min_entry", ORDER[a])
        e = set_bound(e, "max_entry", ORDER[z])
        copies.append(e)
    stats["entries"] += 1
    stats["added"] += len(copies) - 1
    key = f"{ORDER[lo]}..{ORDER[hi]} -> " + ", ".join(f"{ORDER[a]}..{ORDER[z]}" for a, z in runs(levels))
    stats["shapes"][key] = stats["shapes"].get(key, 0) + 1
    return (NL + "\t\t\t").join(copies)


def main():
    apply = "--apply" in sys.argv
    raw = XML.read_bytes()
    text = raw.decode("utf-8")
    if MARKER in text:
        raise SystemExit("already applied")
    stats = {"entries": 0, "added": 0, "shapes": {}}
    # leave commented-out entries alone (the header documents the attributes with a sample entry); live entries
    # carry their own inline comments, so match whole entries and skip only those that START inside a comment
    spans = [(m.start(), m.end()) for m in re.finditer(r"<!--.*?-->", text, flags=re.S)]
    starts = [a for a, _ in spans]

    def in_comment(pos):
        import bisect
        k = bisect.bisect_right(starts, pos) - 1
        return k >= 0 and spans[k][0] <= pos < spans[k][1]

    def sub(m):
        if in_comment(m.start()):
            return m.group(0)
        return convert(m.group(0), stats)
    out = ENTRY_RE.sub(sub, text)
    out = out.replace("<root>", "<root>" + NL + MARKER, 1)
    for k, v in sorted(stats["shapes"].items(), key=lambda x: -x[1]):
        print(f"{v:5d}  {k}")
    print(f"entries with a difficulty bound: {stats['entries']}, copies added: {stats['added']}")
    if apply:
        XML.write_bytes(out.encode("utf-8"))
        print(f"written {XML}")
    else:
        print("dry run (--apply to write)")


if __name__ == "__main__":
    main()
