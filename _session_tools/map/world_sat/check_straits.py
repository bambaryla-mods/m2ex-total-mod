import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.join(HERE,'..')]
import numpy as np, worldlib as wl, proj as P
from scipy import ndimage
def seas(b):
    h=wl.tga_read(os.path.join(HERE,'ws_stage',b,'map_heights.tga'))[0]; s=(h[...,0]==0)&(h[...,1]==0); return s[1::2,1::2]
s=seas('base'); l4,_=ndimage.label(s)
pts={'Atlantic':(-20,40),'North Sea':(3,56),'Baltic':(19,56),'Bothnia':(19.5,62.5),'Med':(18,35),'Adriatic':(15.5,43),'Aegean':(25,38.5),'Marmara':(28.2,40.75),'Black':(34,43),'Azov':(36.8,46.1),'Red':(38,21),'Gulf':(51,27),'Indian':(65,12),'Bengal':(88,15),'White':(38,65.5),'Barents':(38,70.2),'Caspian':(51,40),'Hudson':(-85,59),'GulfMex':(-90,25),'Carib':(-78,15),'Pacific':(-125,30),'SAtl':(-45,-40),'SPac':(-80,-30),'LSuperior':(-88,47.6),'StLawrence':(-62,48),'Beaufort':(-135,70.6),'ME gulf(Belfalas)':None}
g={}
for n,q in pts.items():
    if q is None: continue
    x,y=map(int,P.fwd(*q)); r=4; w=l4[y-r:y+r+1,x-r:x+r+1]; w=w[w>0]; k=int(np.bincount(w).argmax()) if len(w) else 0; g.setdefault(k,[]).append(n)
print('sea bodies:',[v for v in g.values()])
def local(a,b,name,pad=10):
    p,q=P.fwd(*a),P.fwd(*b); x0,x1=sorted((int(p[0]),int(q[0]))); y0,y1=sorted((int(p[1]),int(q[1]))); x0-=pad;y0-=pad;x1+=pad;y1+=pad
    w=~s[y0:y1,x0:x1]; lb,_=ndimage.label(w,structure=np.ones((3,3)))
    def at(c): 
        X,Y=int(c[0])-x0,int(c[1])-y0; z=lb[max(0,Y-3):Y+4,max(0,X-3):X+4]; z=z[z>0]; return np.bincount(z).argmax() if len(z) else -1
    print(name,'joined' if at(p)==at(q) else 'separate')
for a,b,n in [((28.9,41.2),(29.5,40.7),'Constantinople-Nicaea'),((27.3,41),(26.9,39.9),'Rodosto-Canakkale'),((-5.6,36.5),(-5.4,35.3),'Gibraltar'),((16.1,38.4),(15.1,37.8),'Messina'),((11.9,55.5),(13.4,55.7),'Roskilde-Lund'),((10,56.1),(11.8,55.5),'Arhus-Roskilde'),((1,51.3),(2.9,50.9),'London-Bruges'),((-6,54.6),(-5.2,55.6),'Ulster-Argyll'),((22.3,60.6),(17.7,60),'Turku-Uppsala'),((28,35.9),(28.8,37),'Rhodes-Anatolia'),((35.5,45.2),(37.5,45.2),'Kerch'),((56.4,27.3),(56,25.5),'Hormuz'),((80.2,7.5),(79,10.2),'Ceylon'),((43,12.7),(43.1,11.5),'Bab el Mandeb'),((-55.8,51),(-56.5,52.2),'Belle Isle'),((-53.5,47.6),(-9.8,52.2),'Newfoundland-Ireland'),((9,41.9),(9.2,40.8),'Bonifacio'),((12.5,41.5),(9.3,42.2),'Corsica-Italy'),((15,36.9),(11,36.6),'Sicily-Tunis')]: local(a,b,n)
