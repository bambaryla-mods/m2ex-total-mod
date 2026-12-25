import re,numpy as np,json,sys
from PIL import Image
B='data/world/maps/base/'
def load(base=B):
    r=np.array(Image.open(base+'map_regions.tga').convert('RGB'))
    regs={};cur=None
    for l in open(base+'descr_regions.txt',encoding='latin-1').read().splitlines():
        if not l.strip() or l.lstrip().startswith(';'):continue
        if not l[0].isspace(): cur=[l.strip()];continue
        if cur is None: continue
        s=l.strip()
        if s.startswith('legion'):continue
        cur.append(s)
        if len(cur)==5 and re.fullmatch(r'\d+\s+\d+\s+\d+',s):
            regs[tuple(map(int,s.split()))]=(cur[0],cur[1])
    H,W=r.shape[:2]; pos={}
    for y,x in zip(*np.where((r==0).all(-1))):
        if not(0<y<H-1 and 0<x<W-1):continue
        nb=[tuple(int(v) for v in r[y+a,x+b]) for a in(-1,0,1) for b in(-1,0,1) if a or b]
        nb=[c for c in nb if c in regs]
        if len(nb)>=1: pos[regs[max(set(nb),key=nb.count)][1]]=(int(x),int(y))
    return r,regs,pos
def owners():
    o={};f=None
    for l in open('data/world/maps/campaign/imperial_campaign/descr_strat.txt',encoding='latin-1'):
        m=re.match(r'faction\s+(\w+)',l)
        if m:f=m.group(1)
        m=re.match(r'\s*region\s+(\S+)',l)
        if m:o.setdefault(m.group(1),f)
    return o
if __name__=='__main__':
    r,regs,pos=load(); print(r.shape,len(regs),len(pos))
