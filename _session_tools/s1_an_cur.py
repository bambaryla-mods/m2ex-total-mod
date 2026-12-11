exec(open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\s1_an_strat.py').read().split('for mod in')[0])
S = parse('SS6.3'); T = parse('Third_Age_3')
for f in ('venice','sicily','milan','papal_states','denmark','egypt','scotland','cumans','mongols','turks','france','hre','england','portugal','byzantium','moors','russia','spain','hungary','norway','timurids','aragon','lithuania','kievan_rus','teutonic_order','jerusalem','kwarezm'):
    print(f, '| named:', S.get(('named character', f)), '| general:', S.get(('general', f)))
