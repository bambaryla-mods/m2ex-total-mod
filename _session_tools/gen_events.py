"""Escalation / arrival popup messages (PLAN_NOVEMBER 'Event names for escalations / arrivals', message only: the building gates of DESIGN_escalation_tiers are NOT part of this).
Adds `event historic <NAME>` + `date <turn>` to descr_events.txt and {NAME_TITLE}/{NAME_BODY} to text\\historic_events.txt (the .strings.bin cache is deleted so the game rebuilds it).
Arrival-linked events fire 5 turns after the arrival turn in gen_arrivals.py (Svartalfar: same turn, as in the plan). Idempotent: names already present are skipped.
usage: python gen_events.py [--apply]"""
import re, sys, os
SS = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
EV = SS + r'\world\maps\campaign\imperial_campaign\descr_events.txt'; TX = SS + r'\text\historic_events.txt'
E = [  # name, turn, title, body
 ('ESC_RUMOURS', 25, 'Rumours on the Wind', "Travellers speak of strange lights over the eastern passes and of strangers who do not know the roads. The lords laugh, but they quietly have their granaries counted."),
 ('ESC_WATCHFIRES', 40, 'Watchfires on the Border', "Beacons are lit on the frontier hills again. Every realm doubles its watch, and the smiths are told to keep the forges warm."),
 ('ESC_ANGMAR', 55, 'Shadows in the East', "The Northmen's old tormentors are here. Riders bring word of a host from beyond the eastern mountains, Ondonti war-bands marching beside Rhudaur turncoats. They are crueller than any orc the old songs remember, and they are organised."),
 ('ESC_SCOUTS', 70, 'Scouts Return With Grim News', "Scouts return with the same story from every border: new banners, new war-cries, and no one willing to say where they come from. The barracks are told to raise their drill."),
 ('ESC_MORDOR', 85, 'Fires in the North-West', "Black ships and blacker armour have landed in Scotland. The Uruks have come to dispute the Sindar dominion over the isles, and they make the Ondonti look like a rabble. The fires of the north-west can be seen from the sea."),
 ('ESC_GARRISONS', 100, 'Garrisons Doubled', "A century of peace is a rumour now. The lords double their garrisons and the marshals ask what the treasury can afford. All of it, by the sound of things."),
 ('ESC_SVARTA', 115, 'Old Grudges, New Wars', "Dwarves of a harder stock have come out of the east. The Svartalfar are not the Dawi the realms know: they hold every grudge, forgive nothing, and they have come to take the Rhun's ground by force."),
 ('ESC_LEVIES', 130, 'Levies Called Up', "Heralds ride from town to town reading the call to arms. Every able man is counted, every spear is bought, and no one asks who they are to fight."),
 ('ESC_ISENGARD', 145, 'Slaughter of Iberia', "The Yrch have come ashore in Iberia and are cutting through the Noldor garrisons. These orc-kin march in good iron and good order, and the old kingdoms of the south are suddenly afraid."),
 ('ESC_STOCKPILES', 160, 'Stockpiles of War', "Armouries are emptied and refilled in the same month. Every realm is stockpiling bows, bolts and powder, as though they all knew the same date."),
 ('ESC_GOBLINS', 175, 'Goblin March Westward', "A tide of goblins from beyond the known lands is marching west, and the Harad and their neighbours are in its path. They are not as strong as Yrchs or Uruks, but there are so many of them that the roads are never empty."),
 ('ESC_MACHINES', 190, 'Machines of Destruction', "The engineers' guilds are running day and night. New catapults, new cannon and new foundries: the realms are building machines that can outlast a siege."),
 ('ESC_TANARUKK', 205, 'Monsters From Icy Waters', "Something has come out of the northern sea. The Tanarukk are half-ork, half-nightmare, and they have fallen on the coastal settlements with a hunger no sea-raider ever had. They will not stop at the coast; they want to challenge the Commonwealth."),
 ('ESC_FORGES', 215, 'Every Forge Burns', "The smiths cannot keep up. Armour for the infantry, plate for the knights, and every master is paid to teach two apprentices instead of one."),
 ('ESC_DOMINION', 240, 'Black Armors in the Night', "A new power has arisen over the Black Sea. Angmar's soldiers are well-armed, well-drilled and in no mood to make friends, and they have set their eyes on Dol Amroth and Eriador."),
 ('ESC_MOBILISE', 255, 'The Realms Mobilise', "Every realm calls its standing army to the field at once. The old men say they have never seen the like, and the young ones are not sure whether to be proud or afraid."),
 ('ESC_ADUNAIM', 280, 'Black Tide', "The Empire of Adunaim has fallen on North Africa like a storm. Its armies are drilled and disciplined, and they have come to take the dominion the Eneidain peoples once held. Gondor and Arnor will feel it first."),
 ('ESC_STANDING', 315, 'Standing Armies', "The treasuries are open and the muster rolls are never closed. Each realm keeps its soldiers under arms in peace, as if war had become the normal state of things."),
 ('ESC_EUROPA', 350, 'Union of the Past', "Along the length of the Rhine, feudal and colourful armies have appeared from yet another plane, with banners no one has seen in a thousand years. Europa Individa claims the continent as its rightful inheritance."),
 ('ESC_MUSTER', 400, 'The Last Muster', "The last reserves are called. Retired captains are dug out of their halls, and veterans are told that this is the muster no one will be allowed to miss."),
 ('ESC_IMPERIUM', 450, 'Banners in the West', "Another human power has risen in the Bordeaux region. The Imperium of Man's soldiers march in order beneath their holy banners, and they mean to challenge both the Eldar and the Yrchs."),
 ('ESC_UNDEAD', 500, 'The Unliving Plague', "Across the land, the dead rise. Their cities fall in a night, and the armies of the unliving gather beside every walled town they take. Fear and silence follow them wherever they go, and no wall seems high enough."),
 ('ESC_HELLHOST', 555, 'The End Times', "The sky over the southern deserts has cracked open. Hell itself has emerged through the old holy cities, and its host marches out of Jerusalem, Kerak and Gaza with no promise but destruction. The realms must stand together, or fall one by one."),
]
def rd(p, enc): return open(p, 'rb').read().decode(enc)
ev = rd(EV, 'latin-1'); tx = rd(TX, 'utf-16'); NLE = '\r\n' if '\r\n' in ev else '\n'
add_e = ''; add_t = ''; n = 0
for name, turn, title, body in E:
    if re.search(r'(?m)^event\s+historic\s+' + name + r'\s*$', ev): continue
    add_e += NLE.join(['event\thistoric\t' + name, 'date\t%d' % turn, '', '']); n += 1
    add_t += '{%s_BODY}%s\r\n{%s_TITLE}%s\r\n' % (name, body, name, title)
print('events to add:', n, '| turns', [t for _, t, _, _ in E])
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
first = re.search(r'(?m)^event\s', ev).start(); head = ev[:first]
blocks = [b.strip(chr(13) + chr(10)) for b in re.split(r'(?:\r?\n){2,}', (ev[first:] + NLE + NLE + add_e).strip())]
blocks = [b for b in blocks if b]
blocks.sort(key=lambda b: int(re.search(r'(?m)^date\s+(\d+)', b).group(1)))      # the file must stay in date order (stable: old events keep their order)
out = (head + (NLE + NLE).join(blocks) + NLE).replace(chr(13) + chr(10), chr(10)).replace(chr(10), NLE)
open(EV, 'wb').write(out.encode('latin-1'))
open(TX, 'wb').write(b'\xff\xfe' + (tx.rstrip('\r\n') + '\r\n' + add_t).encode('utf-16-le'))
b = TX + '.strings.bin'
if os.path.exists(b): os.remove(b)
print('APPLIED')
