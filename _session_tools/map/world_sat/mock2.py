import os,sys,json
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S)
sys.argv=['x','11','0.9','50','665','165','m3_base.png','60']; os.environ['SEAM']='21.5'
exec(open(S+'/mock1.py').read())
from scipy.interpolate import RBFInterpolator
MORE={'On_a_Slant':(-100.9,46.8),'Badajoz':(-6.97,38.88),'Rostock':(12.1,54.09),'Cosenza':(16.25,39.3),'San_Juan':(-66.1,18.4),'Iasi':(27.6,47.16),
'Cubanacan':(-79.97,22.4),'Santiago_de_Cuba':(-75.82,20.02),'Camaguey':(-77.92,21.38),'Havana':(-82.37,23.1),'Nassau':(-77.35,25.05),'Tabriz':(46.29,38.08),
'Kermanshah':(47.07,34.31),'Ardabil':(48.29,38.25),'Ahvaz':(48.68,31.32),'Alamut':(50.59,36.44),'Ray':(51.43,35.6),'Aral':(61.67,46.8),'Isfahan':(51.67,32.65),
'Shiraz':(52.53,29.6),'Dehistan':(54.6,38.3),'Sygnak':(66.9,44.1),'Gorgan':(54.43,36.84),'Damghan':(54.34,36.17),'Yazd':(54.37,31.9),'Hormuz':(56.46,27.1),
'Kerman':(57.08,30.28),'Konjikala':(58.38,37.95),'Urgench':(59.15,42.3),'Mashhad':(59.6,36.3),'Khiva':(60.36,41.38)}
for k,v in MORE.items(): geo[k]=(*v,'man')
# redo without the second Iceland, and cut ME over real Africa
kill=np.zeros((H,W),bool)
rng=np.random.default_rng(4)
def nz(s,shape=(H,W)):
    a=ndimage.gaussian_filter(rng.standard_normal(shape).astype(np.float32),s); return a/a.std()
src=np.array(Image.open(S+'/m3_base.png').convert('RGB')) if False else img
src[kill]=(14,30,70)
me_m=np.zeros((H,W),bool); me_m[ny[ok],nx[ok]]=True
# ragged fade of the leftover Sahara south of ME's north-east corner
land[me_m]=3
# land bridges: thick noisy polylines
def bridge(pts,wid):
    im_=Image.new('L',(W,H)); ImageDraw.Draw(im_).line([tuple(p) for p in pts],fill=255,width=1)
    d_=ndimage.distance_transform_edt(np.array(im_)==0); return (d_<wid+1.6*N1)&(land==0)
N1=nz(2.5)
X=lambda lo,la:(float(xe(lo)),float(ye(la))); XA=lambda lo,la:(float(xa(lo)+SHF(la)),float(ya(la)))
br=np.zeros((H,W),bool)
a=XA(-53.2,47.7); b=X(-9.8,52.4); mid=((a[0]+b[0])/2,(a[1]+b[1])/2+9)
br|=bridge([a,mid,b],7)
br|=bridge([X(1.2,51.3),X(2.6,51.0)],2.5); br|=bridge([X(-5.9,54.7),X(-5.2,55.4)],2.5)
for p in ((XA(-35.3,-6.2),None),): pass
# Natal - Belfalas side: second neck
t=XA(-35.4,-6.5); yy3,xx3=np.where(me_m); j=np.argmin((yy3-t[1])**2+(xx3-t[0])**2+1e9*(xx3<t[0]+5)); print('Natal gap',t,(xx3[j],yy3[j]))
br_col=np.array([78,92,48]); land[br]=4
# brighten the satellite art
f=src.astype(float)/255; real=(land==1)|(land==2)
f[real]=np.clip(f[real]**0.62*1.02,0,1); src2=(f*255).astype(np.uint8); src2[br]=(br_col+10*N1[br][:,None]).clip(0,255)
water=land==0; dc=ndimage.distance_transform_edt(water); w=np.exp(-dc/9.)[...,None]
src2[water]=(np.array([36,70,128])*(1-w)+np.array([84,128,176])*w)[water]
# ---- provinces
prov=np.full((H,W),-1,int); names=[]
rk0=key(r); col=lambda n:int(key(np.array(name2col[n])))
amer=[n for n in pos if n in geo and geo[n][0]<-30 and n not in me]; eur=[n for n in pos if n in geo and geo[n][0]>=-30 and n not in me]
SAx=set()
def carry(group,fwd,maskv,shiftLA=False):
    P=np.array([pos[n] for n in group],float); Q=np.array([fwd(*geo[n][:2]) for n in group],float)
    inv=RBFInterpolator(Q,P,neighbors=30,smoothing=2.0,kernel='linear')
    st=4; gy,gx=np.mgrid[0:H+st:st,0:W+st:st]; v=inv(np.c_[gx.ravel(),gy.ravel()].astype(float)).reshape(gy.shape+(2,))
    yy_,xx_=np.where(maskv); c=[yy_/st,xx_/st]
    ox=ndimage.map_coordinates(v[...,0],c,order=1); oy=ndimage.map_coordinates(v[...,1],c,order=1)
    cols=np.array([col(n) for n in group]); m_=np.isin(rk0,cols); _,(iy,ix)=ndimage.distance_transform_edt(~m_,return_indices=True)
    near=rk0[iy,ix]; prov[yy_,xx_]=near[np.clip(np.round(oy).astype(int),0,986),np.clip(np.round(ox).astype(int),0,1727)]
    return Q
Qe=carry(eur,X,(land==1)|((land==4)&(np.arange(W)[None,:]>(a[0]+b[0])/2)))
dar=ya(8.2); rows=np.arange(H)[:,None]
NAm=((land==2)&((rows<dar)|(rows<0)))|((land==4)&(np.arange(W)[None,:]<=(a[0]+b[0])/2))
Qa=carry(amer,XA,NAm)
# South America: the earlier 2026-11 provinces' sites + southern ones, partitioned by distance
import ast
def lst(f,name):
    t=open('_session_tools/map/'+f,encoding='utf-8').read(); m=re.search(r'(?ms)^%s = (\[.*?^\])'%name,t); return eval(m.group(1))
sites=[(e[2],e[3]) for e in lst('americas_spec.py','SA')]+[(e[3],e[4]) for e in lst('americas_dense_spec.py','SA')]
sites=[s for s in sites if s[0]<0 and -56<s[1]<13]; n_old=len(sites)
sites+=[(-58.4,-34.6),(-56.2,-34.9),(-64.2,-31.4),(-60.7,-32.9),(-68.8,-32.9),(-70.7,-33.5),(-71.6,-33.0),(-73.0,-36.8),(-72.6,-38.7),(-73.2,-39.8),(-72.9,-41.5),(-62.3,-38.7),(-68.1,-38.9),(-65.1,-43.2),(-67.5,-45.9),(-69.2,-51.6),(-70.9,-53.2),(-68.3,-54.8),(-58.5,-38.0),(-65.4,-24.8),(-65.2,-26.8),(-64.3,-27.8),(-68.5,-31.5),(-70.4,-23.6),(-71.3,-29.9),(-57.6,-25.3),(-58.9,-27.4),(-55.9,-27.4),(-49.3,-25.4),(-51.2,-30.0),(-48.5,-27.6),(-53.8,-29.7),(-46.6,-23.5),(-43.2,-22.9),(-43.9,-19.9),(-54.6,-20.4),(-56.1,-15.6),(-49.3,-16.7),(-47.9,-15.8),(-38.5,-12.9),(-40.8,-14.9),(-40.3,-20.3),(-68.1,-16.5),(-65.3,-19.0),(-63.2,-17.8),(-72.0,-13.5),(-77.0,-12.0),(-71.5,-16.4),(-70.3,-18.5),(-61.0,-35.0),(-72.3,-50.3),(-70.6,-46.6)]
keep=[]
for s_ in sites:
    q=XA(*s_)
    if all((q[0]-k[0])**2+(q[1]-k[1])**2>11**2 for k in keep): keep.append(q)
Qs=np.array(keep); SAm=(land==2)&~NAm; yy_,xx_=np.where(SAm)
from scipy.spatial import cKDTree
n1,n2=nz(7)*5,nz(7)*5
prov[yy_,xx_]=-100-cKDTree(Qs).query(np.c_[xx_+n1[yy_,xx_],yy_+n2[yy_,xx_]])[1]
# ME: pixel copy
prov[ny[ok],nx[ok]]=np.where(np.isin(rk0[yy[ok],xx[ok]],[col(n) for n in name2col]),rk0[yy[ok],xx[ok]],-2)
p=prov; edge=np.zeros((H,W),bool); edge[:,1:]|=(p[:,1:]!=p[:,:-1])&(land[:,1:]>0)&(land[:,:-1]>0); edge[1:]|=(p[1:]!=p[:-1])&(land[1:]>0)&(land[:-1]>0)
# ice frame
D=np.minimum.reduce([np.arange(W)[None,:]*1.+0*rows,(W-1-np.arange(W))[None,:]*1.+0*rows,rows*1.+np.zeros((1,W)),(H-1-rows)*1.+np.zeros((1,W))])
ice=D<9+2.2*nz(5)+1.2*N1
big=lambda a,o=0:np.array(Image.fromarray(a).resize((W*2,H*2),Image.BICUBIC if o else Image.NEAREST))
def shot(name,borders):
    o=src2.copy(); 
    if borders: o[edge]=(o[edge]*0.25+np.array([255,226,150])*0.75*0.9).clip(0,255)
    o[ice]=(np.array([225,232,240])+6*N1[ice][:,None]).clip(0,255)
    im=Image.fromarray(o); d=ImageDraw.Draw(im)
    if borders:
        mp=[(x+MDX,y+MDY) for n,(x,y) in pos.items() if n in me and x<1100]
        for q in list(Qe)+list(Qa)+list(Qs)+mp: d.rectangle([q[0]-1,q[1]-1,q[0]+1,q[1]+1],fill=(230,40,30))
    im.save(S+'/'+name); return im
A=shot('world_satellite.png',False); Bm=shot('world_provinces.png',True)
print('eur',len(eur),'amer',len(amer),'SA sites',len(Qs),'(from old specs',n_old,')','me',sum(1 for n in pos if n in me))
x0,y0=int(a[0])-170,220; Bm.crop((x0,y0,x0+900,y0+620)).resize((1800,1240),Image.LANCZOS).save(S+'/crop_atl.png')
Bm.crop((1000,600,1760,1200)).resize((1520,1200),Image.LANCZOS).save(S+'/crop_me.png')
