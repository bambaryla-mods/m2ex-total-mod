"""Analysis of map_regions_.tga (user edit 2026-10-16) against the live map_regions.tga / descr_regions.txt. Shared by the B3 scripts."""
import os, re
from collections import Counter
import numpy as np
from PIL import Image
from scipy import ndimage
MD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
M = MD + r'\world\maps\base'
WASTE = (1, 1, 1)

def key(arr): return arr[..., 0].astype(np.int64) * 65536 + arr[..., 1].astype(np.int64) * 256 + arr[..., 2].astype(np.int64)
def rgb(k): return (int(k) >> 16, (int(k) >> 8) & 255, int(k) & 255)

def regions():
    t = open(M + r'\descr_regions.txt', 'rb').read().decode('latin-1')
    regs = {}
    for m in re.finditer(r'(?m)^(\S+)\r?\n\t(\S+)\r?\n\t(\S+)\r?\n\t(\S+)\r?\n\t(\d+) (\d+) (\d+)\r?\n(\t[^\r\n]*\r?\n)(\t[^\r\n]*\r?\n)(\t[^\r\n]*\r?\n)(\t[^\r\n]*\r?\n)', t):
        regs[(int(m.group(5)), int(m.group(6)), int(m.group(7)))] = dict(name=m.group(1), settlement=m.group(2), creator=m.group(3), rebels=m.group(4),
                                                                    tail=m.group(8) + m.group(9) + m.group(10) + m.group(11))
    return regs

def display_names():
    p = MD + r'\text\imperial_campaign_regions_and_settlement_names.txt'
    b = open(p, 'rb').read()
    t = b[2:].decode('utf-16-le') if b[:2] == b'\xff\xfe' else b.decode('latin-1')
    return {m.group(1): m.group(2).strip() for m in re.finditer(r'(?m)^\{([^}]+)\}(.*)$', t)}

def analyse():
    SNAPMAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_regions\world\maps\base\map_regions.tga'
    a = np.array(Image.open(SNAPMAP if os.path.exists(SNAPMAP) else M + r'\map_regions.tga').convert('RGB')); b = np.array(Image.open(M + r'\map_regions_.tga').convert('RGB'))
    ka, kb = key(a), key(b); regs = regions(); dn = display_names()
    old = set(np.unique(ka).tolist()); out = []
    for c in np.unique(kb).tolist():
        if c in old or rgb(c) == WASTE: continue
        mask = kb == c
        ys, xs = np.nonzero(mask)
        under = Counter(ka[mask].tolist()).most_common(1)[0][0]
        parent = regs[rgb(under)]
        ring = ndimage.binary_dilation(mask, iterations=2) & ~mask
        nb = [(regs[rgb(k)]['name'] if rgb(k) in regs else rgb(k), n) for k, n in Counter(kb[ring].tolist()).most_common(6)]
        # settlement marker = black pixel inside (or touching) the region, port = white pixel touching it
        near = ndimage.binary_dilation(mask, iterations=1)
        by, bx = np.nonzero(near & (kb == 0)); wy, wx = np.nonzero(near & (kb == 16777215))
        out.append(dict(rgb=rgb(c), px=int(mask.sum()), cx=int(xs.mean()), cy=int(ys.mean()), box=(int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())),
                        parent=parent, black=list(zip(bx.tolist(), by.tolist())), white=list(zip(wx.tolist(), wy.tolist())), nb=nb))
    return out, regs, dn
