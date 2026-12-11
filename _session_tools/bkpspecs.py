SPECS_BKP = [
 dict(key='S1', name='European Survivor Foot Knights', dic='European_Survivor_Foot_Knights', disp='European Survivor Foot Knights',
      base='Dismounted Chivalric Knights', skel='Dismounted Chivalric Knights',
      parts=['Dismounted Chivalric Knights', 'Dismounted English Knights', 'Dismounted Noble Knights', 'Dismounted Imperial Knights',
             'Dismounted Gothic Knights', 'Dismounted Portuguese Knights'],
      desc='Heavy dismounted knights of the old kingdoms of the West (England, France, the Empire, Portugal, Hungary).'),
 dict(key='S2', name='European Survivor Knights', dic='European_Survivor_Knights', disp='European Survivor Knights',
      base='Chivalric Knights', skel='Chivalric Knights',
      parts=['Chivalric Knights', 'English Knights', 'Noble Knights', 'Imperial Knights', 'Gothic Knights', 'Portuguese Knights'],
      desc='Mounted knights of the old kingdoms of the West (England, France, the Empire, Portugal, Hungary).'),
 dict(key='S3', name='European Survivor Mailed Foot Knights', dic='European_Survivor_Mailed_Foot_Knights', disp='European Survivor Mailed Foot Knights',
      base='Dismounted Feudal Knights', skel='Dismounted Feudal Knights',
      parts=['Dismounted Feudal Knights', 'Dismounted Mailed Knights', 'Dismounted Norman Knights'],
      desc='Mail-clad dismounted knights from the lands of Scotland, Spain, Aragon, Denmark, Norway, Venice, Milan, Sicily and beyond.'),
 dict(key='S4', name='European Survivor Mailed Knights', dic='European_Survivor_Mailed_Knights', disp='European Survivor Mailed Knights',
      base='Feudal Knights', skel='Feudal Knights',
      parts=['Feudal Knights', 'Mailed Knights', 'Norman Knights'],
      desc='Mail-clad mounted knights from the lands of Scotland, Spain, Aragon, Denmark, Norway, Venice, Milan, Sicily and beyond.'),
 dict(key='S5', name='Holy Knights of Europe', dic='Holy_Knights_of_Europe', disp='Holy Knights of Europe',
      base='Knights Hospitaller', skel='Knights Hospitaller',
      parts=['Knights Templar', 'Knights Hospitaller', 'Knights of Santiago', 'Christ Knights', 'Knights of Jerusalem',
             'Templar Confrere Knights', 'Constable of Jerusalem', 'Knights of Antioch', 'Crusader Knights'],
      desc='Mounted brothers of the military orders and the crusader states.'),
 dict(key='S6', name='Holy Foot Knights of Europe', dic='Holy_Foot_Knights_of_Europe', disp='Holy Foot Knights of Europe',
      base='Dismounted Knights Hospitaller', skel='Dismounted Knights Hospitaller',
      parts=['Dismounted Knights Templar', 'Dismounted Knights Hospitaller', 'Dismounted Knights of Santiago',
             'Dismounted Knights Of Jerusalem', 'Dismounted Crusader Knights'],
      desc='Dismounted brothers of the military orders and the crusader states.'),
]
for s in SPECS_BKP:
    s['religion'] = 'heretic polish'
    s['own'] = 'slave, poland'
# mount pools (fs_horse skeleton family, backported with 'bkp_' prefix)
MOUNT_POOLS = {
    'S2': ['Mount_Barded_Horse', 'Mount_alt_Barded_Horse', 'Mount_order_Barded_Horse'],
    'S4': ['Mount_Barded_Horse', 'Mount_Heavy_Horse'],
    'S5': ['Mount_Barded_Horse', 'Mount_order_Barded_Horse', 'Mount_alt_Barded_Horse', 'Mount_Heavy_Horse'],
}
