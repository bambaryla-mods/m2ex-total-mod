import re, io, sys, json
BASE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'

def read_bytes_text(p):
    b = open(p, 'rb').read()
    for e in ('utf-8', 'cp1252'):
        try:
            return b.decode(e)
        except Exception:
            pass

def rd16(p):
    b = open(p, 'rb').read()
    return b.decode('utf-16')

def load_units(mod):
    """returns list of (type, start, end, text) over the raw EDU text (CRLF kept)."""
    t = open(BASE + '\\' + mod + r'\data\export_descr_unit.txt', 'rb').read().decode('cp1252')
    idx = [m.start() for m in re.finditer(r'(?m)^type\s', t)]
    out = []
    for i, s in enumerate(idx):
        e = idx[i + 1] if i + 1 < len(idx) else len(t)
        block = t[s:e]
        name = re.match(r'type\s+(.+?)\s*$', block.split('\n')[0]).group(1)
        out.append((name, s, e, block))
    return t, out

def display_names(mod):
    t = rd16(BASE + '\\' + mod + r'\data\text\export_units.txt')
    d = {}
    for m in re.finditer(r'(?m)^\{(\S+)\}(.*)$', t):
        d[m.group(1)] = m.group(2).strip()
    return d

def field(block, key):
    m = re.search(r'(?m)^' + key + r'\s+(.*?)\s*$', block)
    return m.group(1) if m else None
