import re,sys,json
sys.path.insert(0,r'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools')
from mdb import MDB
B=r'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/'
edu=open(B+'BOTETv3/data/export_descr_unit.txt','rb').read().decode('latin-1').replace('\r\n','\n')
blocks={m.group(1).strip():m.group(2) for m in re.finditer(r'(?ms)^type\s+(.+?)\s*\n(.*?)(?=^type\s|\Z)',edu)}
def f(b,k):
    m=re.search(r'(?m)^'+k+r'\s+([^\n;]*)',b); return m.group(1).strip() if m else ''
bm=MDB('BOTETv3')
C=['greatswords bg','knights bull','knights encarmine','knights morr','knights raven','knights panther','knights blazing sun','knights wolf','knights manann','knights reiksguard','knights gold lion','demiknights','demiknights halberd','pistoliers','outriders','empire handgunners','crossbowmen','empire archers','marienburg archers','hochland jaegerkorps','nuln ironsides','nordland crossbowmen','stir river patrol','nordland marines','empire swordsmen','sigmars sons','drakwald patrol','horned hunters','swords of ulric','helhuntens redeemers','marienburg guards','empire halberdiers','von kragsburg guard','deaths heads','company of honour','teutogen guard','greatswords','carroburg greatswords','ostland black guard','empire spearmen','ostland spearmen','flagellants','free company militia','huntsmen','pikemen','empire cannon','empire mortar','nuln cannon','helblaster volley gun','helstorm rocket battery','steam tank','war wagons']
for n in C:
    b=blocks[n]; sd=f(b,'soldier'); mdl=sd.split(',')[0].strip() if sd else '(soldiers)'
    sk=bm.info(mdl)['skeleton'] if sd and bm.has(mdl) else None
    print('%-24s %-9s %-8s men %-3s cost %-5s %-16s mount %-22s sk %s'%(n,f(b,'category'),f(b,'class'),sd.split(',')[1].strip() if sd else '?',(f(b,'stat_cost').split(',')[1].strip() if f(b,'stat_cost') else '?'),mdl[:16],f(b,'mount')[:22],sk[0] if sk else sk))
