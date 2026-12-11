p = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
t = open(p, 'rb').read().decode('latin-1')
anchor = 'unit\t\tAxeguard of Erebor      \t\t\texp 3 armour 0 weapon_lvl 0\r\n'
assert t.count(anchor) == 1
add = '\r\ncharacter_record\t\tAmbraka, \tfemale, age 58, alive, never_a_leader\r\n\r\nrelative \tDain,\tAmbraka,\tThorin,\tend\r\n'
t = t.replace(anchor, anchor + add)
open(p, 'wb').write(t.encode('latin-1'))
print('restored Ambraka record')
