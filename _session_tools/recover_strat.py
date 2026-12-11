import re
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
st = open(P, 'rb').read().decode('latin-1')
NL = '\r\n' if '\r\n' in st else '\n'
for slot in ('svarta', 'daemon'):
    assert ('faction\t%s,' % slot) not in st
    fb = NL.join(['faction\t%s, balanced smith' % slot, 'ai_label\t\tislam', 'dead_until_resurrected', 'denari\t10000', 'denari_kings_purse\t5000', '', ''])
    nm = re.search(r'(?ms)^nonplayable' + NL + r'(.*?)^end', st); st = st[:nm.end(1)] + '\t%s' % slot + NL + st[nm.end(1):]
    i = st.index('faction\tslave'); st = st[:i] + fb + st[i:]
open(P, 'wb').write(st.encode('latin-1')); print('ok', repr(NL))
