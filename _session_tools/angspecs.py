# Angmar mixed orc-human regiments (portugal). Constituents are EDU type names.
# base: EDU type whose stats/attributes are copied; skel: EDU type whose model drives the animations.
SPECS = [
 dict(key='A1', name='Angmar Sword Host', dic='Angmar_Sword_Host', disp='Angmar Sword Host', own='portugal',
      base='Rhudaur Swords', skel='Rhudaur Swords', parts=['Rhudaur Swords', 'Heavy Orcs']),
 dict(key='A2', name='Angmar Warlords', dic='Angmar_Warlords', disp='Angmar Warlords', own='portugal',
      base='Rhudaur Nobles', skel='Rhudaur Nobles', parts=['Rhudaur Nobles', 'Heavy Orcs']),
 dict(key='A3', name='Angmar Axe Host', dic='Angmar_Axe_Host', disp='Angmar Axe Host', own='portugal',
      base='Axemen of Rhudaur', skel='Axemen of Rhudaur', parts=['Axemen of Rhudaur', 'Orc Fellers']),
 dict(key='A4', name='Angmar Bow Host', dic='Angmar_Bow_Host', disp='Angmar Bow Host', own='portugal',
      base='Rhudaur Archers', skel='Rhudaur Archers', parts=['Rhudaur Archers', 'Goblin Trackers']),
 dict(key='A5', name='Angmar Spear Host', dic='Angmar_Spear_Host', disp='Angmar Spear Host', own='portugal',
      base='Rhudaur Pikemen', skel='Rhudaur Pikemen', parts=['Rhudaur Pikemen', 'Goblin Spears']),
]
# Rhudaur units dropped from Angmar (portugal removed from ownership; they stay as units for the mercenary pools)
DROP = ['Rhudaur Archers', 'Rhudaur Nobles', 'Rhudaur Pikemen', 'Rhudaur Swords', 'Axemen of Rhudaur', 'Rhudaur Axemen']
# EDB recruit lines that still name a dropped unit -> replacement
RECRUIT_SWAP = {'Axemen of Rhudaur': 'Angmar Axe Host'}
