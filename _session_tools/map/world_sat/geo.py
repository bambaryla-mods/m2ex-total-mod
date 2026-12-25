"""Old tile <-> real lon/lat for every settlement of the live map."""
import sys,os,re,json
import numpy as np
S=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[S,os.path.join(S,'..')]
import setts
MORE = {'Ajaccio':(8.9,41.85),'Skye':(-6.6,58.1),'Zhongba':(83.9,29.9),'Nyalam':(86.3,28.9),'Gorkha':(83.9,28.1),'Kathmandu':(85.3,27.6),'Ilam':(87.7,26.9),'Cooch_Behar':(89.4,26.4),'Vaishali':(85.2,26.1),'Mymensingh':(90.4,24.9),'Rajgir':(84.8,24.9),'Rajshahi':(88.5,24.8),'Hazaribagh':(86.2,24.3),'Ranchi':(85.0,23.2),'Khulna':(89.6,23.0),'Midnapore':(86.6,22.6),'Balasore':(86.5,21.3),'Tamralipta':(88.1,22.2),'Bishnupur':(87.4,23.5),
'On_a_Slant':(-100.9,46.8),'Badajoz':(-6.97,38.88),'Rostock':(12.1,54.09),'Cosenza':(16.25,39.3),'San_Juan':(-66.1,18.4),'Iasi':(27.6,47.16),
'Cubanacan':(-79.97,22.4),'Santiago_de_Cuba':(-75.82,20.02),'Camaguey':(-77.92,21.38),'Havana':(-82.37,23.1),'Nassau':(-77.35,25.05),'Tabriz':(46.29,38.08),
'Kermanshah':(47.07,34.31),'Ardabil':(48.29,38.25),'Ahvaz':(48.68,31.32),'Alamut':(50.59,36.44),'Ray':(51.43,35.6),'Aral':(61.67,46.8),'Isfahan':(51.67,32.65),
'Shiraz':(52.53,29.6),'Dehistan':(54.6,38.3),'Sygnak':(66.9,44.1),'Gorgan':(54.43,36.84),'Damghan':(54.34,36.17),'Yazd':(54.37,31.9),'Hormuz':(56.46,27.1),
'Kerman':(57.08,30.28),'Konjikala':(58.38,37.95),'Urgench':(59.15,42.3),'Mashhad':(59.6,36.3),'Khiva':(60.36,41.38)}
def table():
    r,regs,pos=setts.load()
    from placement_gazetteer import S as G
    geo={k:(v[0],v[1],'gaz') for k,v in G.items()}
    src=open('_session_tools/map/americas_spec.py',encoding='utf-8').read()
    ns={'__file__':os.path.abspath('_session_tools/map/americas_spec.py')}
    lists=re.findall(r'(?ms)^([A-Z]+) = \[\n.*?^\]',src)
    for m in re.finditer(r'(?ms)^([A-Z_]+) = \[\n(.*?)^\]',src):
        try: L=eval('['+m.group(2)+']')
        except Exception as e: print('skip',m.group(1),e); continue
        for e in L:
            if len(e)>4 and isinstance(e[2],(int,float)) and isinstance(e[3],(int,float)):
                lon=-e[2] if m.group(1) in('NA','SA','CAR','TAINO') and e[2]>0 else e[2]
                geo.setdefault(e[0].replace(' ','_'),(lon,e[3],'am_'+m.group(1)))
    src=open('_session_tools/map/americas_dense_spec.py',encoding='utf-8').read()
    for m in re.finditer(r'(?ms)^([A-Z_]+) = \[\n(.*?)^\]',src):
        try: L=eval('['+m.group(2)+']')
        except Exception as e: print('skip2',m.group(1),e); continue
        for e in L:
            if len(e)>4 and isinstance(e[3],(int,float)): geo.setdefault(e[0],(e[3],e[4],'dense_'+m.group(1)))
    for f in('regions_east.json','regions_east2.json'):
        for e in json.load(open('_session_tools/map/'+f,encoding='utf8'))['new']: geo.setdefault(e['sett'],(e['lon'],e['lat'],'east'))
    for f in('regions_siberia.json','regions_siberia_folly.json'):
        for e in json.load(open('_session_tools/map/'+f,encoding='utf8'))['new']:
            x,y=pos.get(e['sett'],e['centre']); geo.setdefault(e['sett'],(0.1006*x-81.57,63.51-0.065*y,'sib'))
    me={e['sett'] for e in json.load(open('_session_tools/map/me_stage/me_provinces.json',encoding='utf8'))}
    for k,v in MORE.items(): geo[k]=(*v,'man')
    import towns
    for k,v in towns.MOVED.items(): geo[k]=(*v,'town')          # 2026-12-18: where the city of the display name lies
    return r,regs,pos,geo,me
if __name__=='__main__':
    r,regs,pos,geo,me=table()
    lack=sorted((x,y,n) for n,(x,y) in pos.items() if n not in geo and n not in me)
    from collections import Counter
    print(len(pos),'setts; me',len([n for n in pos if n in me]),'geo',Counter(geo[n][2] for n in pos if n in geo and n not in me),'lack',len(lack))
    for l in lack: print(l)
