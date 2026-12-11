"""battle_models.modeldb (boost text archive) parser that records each entry's raw span."""
import re


class Reader:
    def __init__(self, t):
        self.t, self.p = t, 0

    def ws(self):
        while self.p < len(self.t) and self.t[self.p] in ' \r\n\t':
            self.p += 1

    def tok(self):
        self.ws(); s = self.p
        while self.p < len(self.t) and self.t[self.p] not in ' \r\n\t':
            self.p += 1
        return self.t[s:self.p]

    def int(self):
        return int(self.tok())

    def str(self):
        n = self.int()
        if n == 0:
            return ''
        assert self.t[self.p] == ' ', repr(self.t[self.p - 10:self.p + 10])
        s = self.t[self.p + 1:self.p + 1 + n]; self.p += 1 + n
        return s


def parse(t):
    r = Reader(t)
    assert r.str() == 'serialization::archive'
    hdr = [r.int() for _ in range(5)]
    count = r.int(); count_span = (r.p - len(str(count)), r.p)
    r.int(); r.int()
    assert r.str() == 'blank'
    for _ in range(39):
        r.tok()
    entries = []
    while True:
        r.ws()
        if r.p >= len(t):
            break
        s = r.p
        e = {'name': r.str()}
        e['flag'] = r.tok(); n = r.int()
        e['lods'] = [(r.str(), r.int()) for _ in range(n)]
        n = r.int(); e['tex'] = [(r.str(), r.str(), r.str(), r.str()) for _ in range(n)]
        n = r.int(); e['att'] = [(r.str(), r.str(), r.str(), r.int()) for _ in range(n)]
        n = r.int(); e['mounts'] = []
        for _ in range(n):
            m = {'type': r.str(), 'pskel': r.str(), 'sskel': r.str()}
            m['pri'] = [r.str() for _ in range(r.int())]
            m['sec'] = [r.str() for _ in range(r.int())]
            e['mounts'].append(m)
        e['torch'] = [r.tok() for _ in range(7)]
        e['span'] = (s, r.p)
        entries.append(e)
    return count, count_span, entries


def S(s):
    return f"{len(s)} {s}" if s else "0"


def emit(e):
    """Serialise an entry dict in the file's own style (CRLF, trailing spaces)."""
    L = [f"{S(e['name'])} ", f"{e['flag']} {len(e['lods'])} "]
    L += [f"{S(p)} {d} " for p, d in e['lods']]
    L.append(f"{len(e['tex'])} ")
    for f, a, b, c in e['tex']:
        L += [f"{S(f)} ", f"{S(a)} ", f"{S(b)} ", f"{S(c)} "]
    L.append(f"{len(e['att'])} ")
    for f, a, b, z in e['att']:
        L += [f"{S(f)} ", f"{S(a)} ", f"{S(b)} {z} "]
    L.append(f"{len(e['mounts'])} ")
    for m in e['mounts']:
        L += [f"{S(m['type'])} ", f"{S(m['pskel'])} {S(m['sskel'])} ".replace("  ", " "),
              f"{len(m['pri'])} ", " ".join(S(x) for x in m['pri']) + " ",
              f"{len(m['sec'])} ", " ".join(S(x) for x in m['sec']) + " "]
    L.append(" ".join(e['torch']) + " ")
    return "\r\n".join(x for x in L if x.strip() != "") + "\r\n"
