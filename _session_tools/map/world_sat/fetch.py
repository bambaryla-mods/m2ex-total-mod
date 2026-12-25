"""Satellite layers for the world map: Blue Marble + MODIS IGBP land cover (NASA GIBS WMS), ETOPO1 (NOAA ERDDAP)."""
import os,sys,time,urllib.request,io
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data')
G="https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&SRS=EPSG:4326&STYLES="
W,E,S,N,PX=-170,100,-60,75,40     # 40 px/deg
T=15
def get(url,n=5):
    for i in range(n):
        try:
            return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'map-tool/1.0'}),timeout=120).read()
        except Exception as e:
            err=e; time.sleep(2*(i+1))
    raise err
def layer(name,fmt,extra,out,mode):
    im=Image.new(mode,((E-W)*PX,(N-S)*PX))
    jobs=[(x,y) for x in range(W,E,T) for y in range(S,N,T)]
    def one(j):
        x,y=j
        b=get(f"{G}&LAYERS={name}&BBOX={x},{y},{x+T},{y+T}&WIDTH={T*PX}&HEIGHT={T*PX}&FORMAT={fmt}{extra}")
        return j,Image.open(io.BytesIO(b)).convert(mode)
    with ThreadPoolExecutor(8) as ex:
        for (x,y),t in ex.map(one,jobs):
            im.paste(t,((x-W)*PX,(N-y-T)*PX))
    im.save(os.path.join(D,out)); print(out,im.size)
if __name__=='__main__':
    layer('BlueMarble_NextGeneration','image/jpeg','&TIME=2004-08-01','bluemarble.png','RGB')
    layer('MODIS_Combined_L3_IGBP_Land_Cover_Type_Annual','image/png','&TIME=2020-01-01','landcover.png','RGB')
    u="https://coastwatch.pfeg.noaa.gov/erddap/griddap/etopo180.nc?altitude%5B(-60.0):3:(75.0)%5D%5B(-170.0):3:(100.0)%5D"
    open(os.path.join(D,'etopo.nc'),'wb').write(get(u)); print('etopo ok')
