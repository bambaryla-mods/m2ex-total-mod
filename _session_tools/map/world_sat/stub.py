"""Size stub: pad the live map north+east with sea to W x H (no coordinate moves). usage: stub.py W H | --restore"""
import sys,os,shutil,hashlib
import numpy as np
B='data/world/maps/base/'; BK=os.path.join(os.path.dirname(os.path.abspath(__file__)),'stub_bk')
F=['map_regions.tga','map_heights.tga','map_ground_types.tga','map_climates.tga','map_features.tga','map_fog.tga','map_roughness.tga','map_trade_routes.tga','descr_terrain.txt','map.rwm']
md=lambda p:hashlib.md5(open(p,'rb').read()).hexdigest()
def rd(p):
    raw=open(p,'rb').read(); w,h=raw[12]|raw[13]<<8,raw[14]|raw[15]<<8; off=18+raw[0]; bpp=raw[16]//8
    a=np.frombuffer(raw[off:off+w*h*bpp],np.uint8).reshape(h,w,bpp)[:,:,::-1]
    top=bool(raw[17]&0x20)
    return (a if top else a[::-1]).copy(),raw[:off],raw[off+w*h*bpp:],top
def wr(p,a,hdr,tail,top):
    h,w=a.shape[:2]; hd=bytearray(hdr); hd[12],hd[13],hd[14],hd[15]=w&255,w>>8,h&255,h>>8
    b=a if top else a[::-1]
    open(p,'wb').write(bytes(hd)+np.ascontiguousarray(b[:,:,::-1]).tobytes()+tail)
if sys.argv[1]=='--restore':
    for f in F:
        shutil.copy2(os.path.join(BK,f),B+f); assert md(B+f)==md(os.path.join(BK,f)),f
    print('restored, all',len(F),'files identical to the copies')
else:
    W,H=int(sys.argv[1]),int(sys.argv[2]); os.makedirs(BK,exist_ok=False)
    for f in F: shutil.copy2(B+f,os.path.join(BK,f)); assert md(B+f)==md(os.path.join(BK,f))
    fill={'map_regions.tga':(41,140,233),'map_heights.tga':(0,0,200),'map_ground_types.tga':(64,0,0),'map_climates.tga':(0,0,249),'map_features.tga':(0,0,0),'map_fog.tga':(255,255,255),'map_roughness.tga':(0,0,0),'map_trade_routes.tga':(0,0,0)}
    oh,ow=rd(B+'map_regions.tga')[0].shape[:2]
    for f,c in fill.items():
        a,hd,t,top=rd(B+f); h,w=a.shape[:2]
        k=2 if w>ow*1.5 else 1; e=w-k*ow; nw,nh=k*W+e,k*H+(h-k*oh)
        o=np.zeros((nh,nw,a.shape[2]),np.uint8); o[:]=c; o[nh-h:,:w]=a; wr(B+f,o,hd,t,top); print(f,a.shape,'->',o.shape)
    t=open(B+'descr_terrain.txt',newline='').read(); t2=t.replace('width  %d'%ow,'width  %d'%W).replace('height  %d'%oh,'height  %d'%H); assert t!=t2
    open(B+'descr_terrain.txt','w',newline='').write(t2); os.remove(B+'map.rwm')
