"""Config for the three D&C faction pulls (B8.1). Rosters are D&C display names (resolved to D&C unit types by the generator)."""
CFG = {
    'thorns': dict(
        label='Tsardom of Thorns', slot='russia', dc_slot='byzantium', dc_group='byzantium', family=['milan', 'scotland', 'venice'], religion='northmen',
        stat_mult=1.15, cost_mult=1.15,
        roster=['Vineyard Levies', 'Vineyard Bowmen', 'Thorn Guard', 'Thorn Bladesmen', 'Thorn Crossbowmen', 'Athala Rangers', 'Dorwinion Infantry', 'Dorwinion Swordmasters',
                'Regent Spearguard', 'Regent Axeguard', 'Regent Bowguard', 'Avari Warriors', 'Avari Spearmen', 'Avari Shadows', 'Moriquendi Sentinels', 'Moriquendi Protectors',
                'Vintner Court Knights', 'High Paladins', 'Thorn Riders', 'Thorn Patrolers', 'Privateer Cavalry', 'Avari Naharim', 'Vintner Court Paladins']),
    'adunaim': dict(
        label='Empire of Adunaim', slot='timurids', dc_slot='russia', dc_group='russia', family=['sicily', 'byzantium', 'turks'], religion='eneidain',
        stat_mult=1.20, cost_mult=1.20,
        roster=['Corsair Raiders', 'Corsair Archers', 'Rôzadan Footmen', 'Rôzadan Halberdiers', 'Rôzadan Bowmen', 'Azrazâir Warriors', 'Azrazâir Crossbowmen', 'Azrazâir Marines',
                'Abrazanim Nardubawîb', 'Abrazanim Nardutârik', 'Abrazanim Narduzagar', 'Adûnâim Armsmen', 'Berúthiel\'s Watch', 'Naru n\'Aru Household Guard',
                'Naru n\'Aru Royal Guard', 'Ar-Pharazôn\'s Faithful', 'Naru n\'Aru Royal Knights', 'Hasharii Blades', 'Merchant Cavalry', 'Arulad Dragonriders']),
    'dominion': dict(
        label='Angmar', slot='teutonic_order', dc_slot='portugal', dc_group='portugal', family=['milan', 'scotland', 'venice'], religion='northmen',
        stat_mult=1.10, cost_mult=1.05,
        roster=['Thralls', 'Hillmen', 'Angmarim Infantry', 'Angmarim Archers', 'Rhudaur Landsmenn', 'Rhudaur Huskarls', 'Iron Crown Warriors', 'Iron Crown Halberdiers',
                'Iron Crown Longbowmen', 'Northguard', 'Guardians of Carn Dûm', 'Darkblades', 'Witch-Knights', 'Mount Gram Marauders', 'Mount Gram Raiders', 'Snow Trolls',
                'Warg Raiders', 'Warg Skirmishers']),
    'euro': dict(
        label='Europa Individa', slot='lithuania', family=['sicily', 'byzantium', 'turks'], religion='european', stat_mult=1.0, cost_mult=1.0, religion_rule='european', allow_merc=True, cost_cap=3200, roster=[]),
    'forest': dict(
        label='Forest Hordes', slot='kievan_rus', family=['milan', 'scotland', 'venice'], religion='beastmen', stat_mult=1.0, cost_mult=1.0, allow_merc=True, cost_cap=3200, roster=[]),
    'imp': dict(
        label='Imperium of Man', slot='jerusalem', family=['sicily', 'byzantium', 'turks'], religion='imperial', stat_stat=1.0, stat_mult=1.0, cost_mult=1.0, religion_rule='imperial', no_siege=True, allow_merc=False, cost_cap=3200, roster=[]),
    'svarta': dict(
        label='Svartalfar', slot='svarta', family=['hungary', 'moors', 'norway'], religion='dwarves', stat_mult=1.0, cost_mult=1.2, religion_rule='dwarves', no_siege=True, allow_merc=False, cost_cap=4000, roster=[]),
    'daemon': dict(
        label='Hell Host', slot='daemon', family=['england', 'france', 'cumans'], religion='evil', stat_mult=1.0, cost_mult=1.0, no_siege=True, allow_merc=False, cost_cap=3200, roster=[]),
    'undead': dict(
        label='Undead Scourge', slot='cumans', family=['cumans', 'hre', 'england', 'france', 'portugal'], religion='evil', stat_mult=1.0, cost_mult=1.0, no_siege=True, allow_merc=False, cost_cap=3200, roster=[]),
}
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
