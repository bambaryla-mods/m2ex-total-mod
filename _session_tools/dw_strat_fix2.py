import re, shutil, os
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
if not os.path.exists(F + r'\strat_before_fix2.txt'):
    shutil.copy(P, F + r'\strat_before_fix2.txt')
t = open(P, 'rb').read().decode('latin-1')
# 1. Grain onto Staufen's settlement tile
a = 'character\tGrain, named character, male, heir, age 26, x 133, y 182 '
assert t.count(a) == 1
t = t.replace(a, 'character\tGrain, named character, male, heir, age 26, x 133, y 191 ')
# 2. wife records in the original's exact spacing
for wife, leader, heir, age in (('Drumba', 'Gor', 'Grain', 40), ('Amma', 'Balin', 'Ori', 50)):
    old = re.search(r'character_record %s, female, age \d+, alive, never_a_leader\r\nrelative %s, %s, %s, end\r\n' % (wife, leader, wife, heir), t)
    assert old, wife
    new = 'character_record\t\t%s, \tfemale, age %d, alive, never_a_leader\r\n\r\nrelative \t%s,\t%s,\t%s,\tend\r\n' % (wife, age, leader, wife, heir)
    t = t[:old.start()] + new + t[old.end():]
# 3. rebel generals (sub_faction) in the slave block: never loaded before this session; their names are not in any list
i = t.index('\r\nfaction\tslave')
body = t[i:]
pat = re.compile(r'character\tsub_faction [^\r\n]*\r\n(?:(?!character|faction\t|settlement|relative)[^\r\n]*\r\n)*')
found = pat.findall(body)
body = pat.sub('', body)
t = t[:i] + body
open(P, 'wb').write(t.encode('latin-1'))
print('rebel generals removed:', len(found))
print('sample:', [re.match(r'character\tsub_faction (\w+), ([^,]+)', f).groups() for f in found[:6]])
print('left sub_faction chars:', len(re.findall(r'character\tsub_faction', t)))
