import sys,os,re,json
import numpy as np
from PIL import Image,ImageDraw
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S)
from geo import table
Image.MAX_IMAGE_PIXELS=None
KX=float(sys.argv[1]); SC=float(sys.argv[2]); G1=float(sys.argv[3]); MDX=int(sys.argv[4]); MDY=int(sys.argv[5]); out=sys.argv[6]; SSH=float(sys.argv[7])
TOP=71.3; FR=8; CAP=52.0
def Y(lat,k):      # rows below the equator line (negative = north)
    lat=np.asarray(lat,float); a=np.abs(lat)
    m=np.where(a<=CAP,np.degrees(np.arcsinh(np.tan(np.radians(np.minimum(a,CAP))))),
               np.degrees(np.arcsinh(np.tan(np.radians(CAP))))+(a-CAP)/np.cos(np.radians(CAP)))
    return -np.sign(lat)*m*k
G=np.arange(-60,75.01,0.01)
def invY(r,k): return np.interp(-np.asarray(r,float),-Y(G,k),G)
KA=KX*SC
PAC=22
SHF=lambda lat:-SSH*(lambda t:t*t*(3-2*t))(np.clip((24-np.asarray(lat,float))/17,0,1))
xa=lambda lon:FR+PAC+(np.asarray(lon,float)+168)*KA
XI=float(xa(-52.7))+G1            # west tip of Ireland (-10.4)
xe=lambda lon:XI+(np.asarray(lon,float)+10.4)*KX
E0=FR-float(Y(TOP,KX)); A0=FR-float(Y(TOP,KA))
ye=lambda lat:E0+Y(lat,KX); ya=lambda lat:A0+Y(lat,KA)
W=int(xe(92))+FR; H=int(ya(-56))+10+FR
print('map',W,'x',H,'=',round(W*H/1e6,2),'M tiles; eq rows',round(E0),round(A0))
bm=np.array(Image.open(S+'/data/bluemarble.png')); lc=np.array(Image.open(S+'/data/landcover.png'))
sea_lc=(lc==(134,202,227)).all(-1)
def samp(lon,lat):
    i=np.clip(((75-lat)*40).astype(int),0,5399); j=np.clip(((lon+170)*40).astype(int),0,10799)
    return bm[i,j],sea_lc[i,j]
xs=np.arange(W)+.5; ys=np.arange(H)+.5
img=np.zeros((H,W,3),np.uint8); img[:]=(14,30,70)
land=np.zeros((H,W),np.uint8)
# Eurasia + north Africa
lon=(xs-XI)/KX-10.4; lat=invY(ys-E0,KX)
LO,LA=np.meshgrid(lon,lat)
c,s=samp(LO,LA)
m=~s&(LO>-26)&(LA>-1)&(LA<TOP)
afr=(LA<37.6)&(LO<52)&~((LA>12.4)&(LO>np.interp(LA,[12.4,14,16,18,20,22,24,26,28,29.9,30.6,37],[43.35,42.3,40,38.2,37.6,37.2,36,34.8,33.9,32.6,32.4,34])))
_q=np.random.default_rng(9); _n=np.interp(np.arange(W),np.arange(0,W+12,12),_q.normal(0,.55,len(np.arange(0,W+12,12))))+np.interp(np.arange(W),np.arange(0,W+3,3),_q.normal(0,.18,len(np.arange(0,W+3,3))))
m&=~(afr&(LA<float(os.environ.get('SEAM','24'))+_n[None,:]))
m&=~((LO<-10.9)&(LA>40))
img[m]=c[m]; land[m]=1
m&=~((LA>70.3)&(LO>50)&(LO<60.5))
ICE=float(os.environ.get('ICE','11'))
lo2=LO-ICE; ci,si=samp(lo2,LA); mi=~si&(lo2>-25)&(lo2<-13)&(LA>63)&(LA<67)
img[mi]=ci[mi]; land[mi]=1
# Americas
lat=invY(ys-A0,KA); LA=np.repeat(lat[:,None],W,1); LO=(xs[None,:]-FR-PAC-SHF(LA))/KA-168
c,s=samp(LO,LA)
gr=(LA>59)&(LO>np.interp(LA,[59,66,70,72,75],[-56,-58,-62,-68,-74]))
m2=~s&(LO<-34)&(LO>-168.5)&~gr&~((LO>-31.9)|((LO>-33.5)&(LA<-40)))&~((LA<40)&(LA>-15)&(LO<-125))&~((LA<23)&(LA>15)&(LO<-109))&~((LA<-30)&(LA>-52.6)&(LO<-77.5))&~((LA<3)&(LA>-3)&(LO<-83))&(LA<TOP+.1)
m2&=~((LA>68.5)&(LO>-67.5))&~((LA<6)&(LO<-95))&~((LA<-50)&(LO>-45))&~((LA<34)&(LA>30)&(LO>-70)&(LO<-60))
both=m2&(land>0); img[m2]=c[m2]; land[m2]=2
# Middle-earth block
r,regs,pos,geo,me=table()
name2col={v[1]:k for k,v in regs.items()}
key=lambda a:(a[...,0].astype(int)<<16)|(a[...,1].astype(int)<<8)|a[...,2]
rk=key(r); mk=np.isin(rk,[key(np.array(name2col[n])) for n in me if n in name2col])
from scipy import ndimage
mk[:,1100:]=0; mk=ndimage.binary_closing(mk,iterations=4); L,_n=ndimage.label(mk); mk=L==(np.argmax(np.bincount(L.ravel())[1:])+1); sea=(r==(41,140,233)).all(-1); fh=ndimage.binary_fill_holes(mk); mk=fh
rad=np.array(Image.open('data/world/maps/campaign/imperial_campaign/radar_map2.tga').convert('RGB').resize((1728,987),Image.BILINEAR))
yy,xx=np.where(mk); ny,nx=yy+MDY,xx+MDX; ok=(ny<H)&(nx<W)&(ny>=0)&(nx>=0)
hit=(land[ny[ok],nx[ok]]>0); print('ME tiles',ok.sum(),'bbox',xx.min(),xx.max(),yy.min(),yy.max(),'overlap with',{v:int((land[ny[ok],nx[ok]]==v).sum()) for v in(1,2)},'am/eur overlap',int(both.sum()))
img[ny[ok],nx[ok]]=rad[yy[ok],xx[ok]]; 
im=Image.fromarray(img); d=ImageDraw.Draw(im)
for n,(lo,la,_) in geo.items():
    if n not in pos: continue
    x,y=(float(xa(lo)+SHF(la)),ya(la)) if lo<-30 else (xe(lo),ye(la))
    if 0<=x<W and 0<=y<H: d.rectangle([x-1,y-1,x+1,y+1],fill=(255,60,40))
im.save(S+'/'+out); print(im.size)
