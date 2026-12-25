// Faction voices, appalling peoples: the Orcs (yrch uruks goblins ondonti tanarukk scros), undead, hell, forest (Beastmen).
// Written as the Commonwealth court sees each people (spec docs/superpowers/specs/2026-11-25-court-voice-letters-design.md).
// letters_voice.nut merges this file into V. TEXT ONLY. Slots (every slot an array = a pool; voice(name, seed) draws one):
//   take(c) lose(c) last(c) rise(c): functions of a city/region name
//   war warOn ally up down slay fall end restored atWar allied: strings
//   atWar = how the court feels being at war with them, allied = being allied with them
//   revolt = [display name while revolting, ruler title with %S]: NOT a pool, keep as it is
// No em dashes. British spelling.

return {
    // the Elf-eaters of Numerica: as strong as Elves, far more numerous, they baited the dead into the Elven lines
    yrch = {
        take = [
            @(c) $"The Yrch have poured into {c} in numbers no scout could count, and they are already asking where the next one is."
            @(c) $"The Yrch hold {c} now. They did not storm it so much as flood it, and the chancery would rather not know what they ate."
            @(c) $"The Yrch have taken {c}. Those of its people who were merely killed are counted among the lucky."
            @(c) $"The Yrch have swallowed {c}, and the reports read like a butcher's ledger. The court has ordered them sealed."
            @(c) $"Yrch banners fly over {c}. They came as strong as Elves and ten times as many, which is the whole of their art of war."
        ]
        lose = [
            @(c) $"The Yrch have been driven out of {c}. There are always more of them, but tonight the court drinks anyway."
            @(c) $"The Yrch lost {c} and shrugged. They have never once run short of themselves."
            @(c) $"The Yrch have been cut out of {c} like rot from an apple. The court hopes the knife was sharp."
            @(c) $"The Yrch lost {c}, and the men who took it back burned the larders without looking inside. The court approves."
        ]
        last = [
            @(c) $"The Yrch are down to {c}, and a cornered Yrch is still a hungry one. Whoever finishes them should bring fire."
            @(c) $"One city is left to the Yrch, {c}, and the court has never wished a siege more success."
            @(c) $"The Yrch hold only {c} now. For a people that came in uncountable thousands, the arithmetic is very pleasing."
            @(c) $"Only {c} still answers to the Yrch. The Elves, wherever they are, will sleep a little better, and so, frankly, will we."
        ]
        war = [
            "The Yrch have declared war, which in their tongue is very nearly the word for supper."
            "The Yrch have gone to war. Their legions do not march so much as spill."
            "The Yrch have declared war, and the dead of the borderlands are stirring with them. The Yrch do not command the dead; they only know where to lead them."
            "The Yrch are at war again. Somewhere, a people is being told it smells delicious."
        ]
        warOn = [
            "War has been declared on the Yrch, and they have come pouring out of their mound-cities in their thousands to answer it."
            "War has come to the Yrch, and the court wishes their enemies every success and a great deal of fire."
            "The Yrch have been called to war, and they answered the way they answer everything: with more of themselves."
            "The Yrch are under attack. The court notes that the last people to fight them properly had to leave the continent."
        ]
        ally = [
            "The Yrch swore an oath and laughed all the way through it."
            "The Yrch have sworn an alliance. The court would like to know who signed it, and whether he still has both hands."
            "The Yrch have taken allies, which to the Yrch means a people they have agreed to eat last."
            "An alliance with the Yrch has been sealed at a feast. The chancery asks no questions about the menu."
        ]
        up = [
            "The Yrch have risen in rank, and their numbers have risen with it, as they always do."
            "The Yrch are a greater power than they were. The court did not think that possible, and is not pleased to be wrong."
            "The Yrch have grown again. Every map of Numerica in the chancery is a little darker this morning."
            "The Yrch climb in rank, and the roads out of their lands have never looked so short."
        ]
        down = [
            "The Yrch have lost rank. There are, unhappily, just as many of them."
            "The Yrch have been knocked down a rank. The court would prefer they were knocked down a great deal further."
            "The Yrch are weaker than they were. The court takes the news like medicine: gratefully, and wanting more."
            "The Yrch have fallen in rank, and they are hungrier for it."
        ]
        slay = [
            "The Yrch have eaten their way through a whole people."
            "The Yrch have destroyed a whole people, and the court does not want to know what became of the bodies."
            "A whole people is gone, and the Yrch are the fatter for it."
            "The Yrch have wiped out an entire people. The court is told there were no prisoners, only provisions."
        ]
        fall = [
            "The last Yrch scattered into the river country, still hungry."
            "The Yrch have been broken, and their remnants have melted into the wilds of Numerica. The court would have liked fewer remnants."
            "The Yrch are beaten. Not ended, for nothing that numerous ends in one season, but beaten."
            "The Yrch legions are broken and their mound-cities burned. The court drinks to the burning."
        ]
        end = [
            "The Yrch are gone at last. The Elves will sleep better, and the court, to its own surprise, is glad for them."
            "The Yrch are finished for good. Not one mound-city stands, and the dead of Numerica will have to find their own way."
            "There are no more Yrch. The court never thought it would write that sentence, and it has written it twice to be sure."
            "The Yrch will not rise again. For once, the numbers ran out."
        ]
        rise = [
            @(c) $"A warband of Yrch has crawled out of the wilds to take {c} back, and it has brought its appetite."
            @(c) $"The Yrch are back at {c}. The court had hoped they had been killed more thoroughly."
            @(c) $"Yrch have risen again before {c}. Kill one and two more come to the funeral, hungry."
            @(c) $"The Yrch have come back for {c}, as many as ever. Somebody did not finish the job."
        ]
        restored = [
            "The rebel warband has eaten its way back to a realm. The Yrch are a power again, God help the Elves."
            "The Yrch hold a realm again. The court had written them off, and has had to write them back in."
            "The Yrch have their lands back, and their legions are already counting heads, the edible ones first."
            "The Yrch have won their realm back. The chancery is reopening its file on them, which was never thin."
        ]
        atWar = [
            "We are at war with the Yrch, and the court could not be happier about it."
            "We are at war with the Yrch. It is the kind of war a Commonwealth soldier tells his grandchildren about."
            "We are at war with the Yrch, and every officer in the Crown's service has asked to be sent."
            "We are at war with the Yrch, and the court finds it has no regrets at all."
        ]
        allied = [
            "We are allied with the Yrch, God help us."
            "We are allied with the Yrch. The chancery keeps the treaty in a locked drawer and does not speak of it."
            "The Yrch are our allies, and our envoys to them travel in pairs and never eat the meat."
            "The Yrch are our allies, a thing the court will be explaining to its confessors for years."
        ]
        revolt = ["Rebel Warband of Yrch", "Rebel Boss %S"]
    }
    // war for its own sake, drilled and proud of it; beaten by the Elves of Numerica, penned in by the dead, eyeing their neighbours
    uruks = {
        take = [
            @(c) $"The Uruks took {c} by frontal assault, because they find every other kind dishonest."
            @(c) $"The Uruks have stormed {c}. Its garrison fought well, which only made them enjoy it more."
            @(c) $"The Uruks hold {c} now, and have turned its square into a drill yard and its people into targets."
            @(c) $"Uruk war-horns sound over {c}. They broke the walls for the pleasure of it, then walked in through the gate."
        ]
        lose = [
            @(c) $"The Uruks lost {c}, and every one of them who survived turned round to attack it again."
            @(c) $"The Uruks have been beaten out of {c}. The court is told they were furious, which is how you know they lost."
            @(c) $"The Uruks lost {c}. Their chiefs are settling the blame with axes."
            @(c) $"The Uruks were driven from {c} by soldiers who did not flinch. The court would like their names."
        ]
        last = [
            @(c) $"The Uruks hold only {c}. They are using it as a base to attack everyone."
            @(c) $"The Uruks are down to {c}, and still they will not sue for peace. They do not know the word, and nobody wants to teach it to them."
            @(c) $"Only {c} is left to the Uruks. The court is not worried for them; the court is worried for whoever has to take it."
            @(c) $"The Uruks hold one city, {c}, and they have packed it with every warrior they have left. It will be a hard siege and a good one."
        ]
        war = [
            "The Uruks have declared war, and look happier than they have in years."
            "The Uruks have gone to war. They did not need a reason, only a season."
            "The Uruks have declared war, and their clans have stopped fighting one another to fight somebody else for a change."
            "The Uruks are marching. War is not a policy with them, it is the weather."
        ]
        warOn = [
            "The Uruks are delighted. Someone has finally declared war on them."
            "War has been declared on the Uruks, and they have sent their thanks."
            "The Uruks have been attacked, and are taking it as a compliment."
            "Someone has gone to war with the Uruks. The court hopes they brought pikes, and a great many of them."
        ]
        ally = [
            "The Uruks swore the oath with their fists, and broke a table doing it."
            "The Uruks have taken allies, which means they have agreed whom not to hit first."
            "The Uruks have sworn an alliance. Their new friends will be expected to keep up."
            "An alliance with the Uruks has been sealed by arm-wrestling, the court is told. Nobody has said who won."
        ]
        up = [
            "The Uruks have risen in rank, by the only method they know."
            "The Uruks are a greater power now, and every one of their neighbours has heard the drums."
            "The Uruks have climbed in rank. The dead of Numerica are all that pens them in, and the court hopes the dead are up to it."
            "The Uruks have grown, and so has their interest in their neighbours."
        ]
        down = [
            "The Uruks have lost rank, and are looking for someone to fight about it."
            "The Uruks have been brought down a step. They are not ashamed. Uruks are never ashamed, only angry."
            "The Uruks have fallen in rank. The court is pleased, and tells its border garrisons to be pleased with their swords drawn."
            "The Uruks are weaker than they were, and louder about it."
        ]
        slay = [
            "The Uruks have fought a whole people to the last man, and enjoyed every hour of it."
            "The Uruks have destroyed a whole people. They are already boasting of it, with numbers."
            "A whole people is gone under Uruk axes. The court has read the report once and will not read it again."
            "The Uruks have ended a people. They call it a good war. Nobody else would."
        ]
        fall = [
            "The last Uruks charged the enemy, as they always do, and this time there were no more after them."
            "The Uruk clans are broken. The survivors have gone to ground in the wilds of Numerica, sharpening things."
            "The Uruks are beaten, and they hate it more than they ever hated their enemies. That is a great deal of hate to leave lying about."
            "The Uruks have been destroyed in the field. They died facing forward; the court will grant them that much and nothing more."
        ]
        end = [
            "The Uruks are gone. It took a war to end them, which they would have wanted."
            "The Uruks are finished for good. Numerica is quieter, and the Sindar can stop watching the bridge."
            "There will be no more Uruks. The drums have stopped, and the court finds the silence very agreeable."
            "The Uruks will not come back. They lost their last war, and for once there is no next one."
        ]
        rise = [
            @(c) $"The Uruk clans have come back to {c} for a blood-feud, and they are delighted about it."
            @(c) $"Uruks have risen again at {c}, in step and in arms. Somebody let them heal."
            @(c) $"The Uruks are back before {c}. Losing a war has never once taught them anything."
            @(c) $"Uruk war-horns are sounding again outside {c}. The court had hoped it had heard the last of them."
        ]
        restored = [
            "The Blood-Feud Clans have settled their feud the Uruk way. The Uruks are a realm again."
            "The Uruks have fought their way back to a realm. They will want to celebrate, which means another war."
            "The Uruks hold their lands again, and their neighbours are digging ditches."
            "The Uruks are a realm once more. The court files it under bad news, between plague and flood."
        ]
        atWar = [
            "We are at war with the Uruks, and the court has seldom seen the army so cheerful."
            "We are at war with the Uruks. They wanted a fight, and the Crown is glad to oblige."
            "We are at war with the Uruks, and the court thinks it the most honest war it has ever had."
            "We are at war with the Uruks. Every Uruk thinks he is a match for an Eneidain soldier. We are not Eneidain."
        ]
        allied = [
            "We are allied with the Uruks, God help us."
            "The Uruks are our allies. Their envoy keeps asking when we will let him fight someone."
            "We are allied with the Uruks, and the court has stopped inviting their envoy to dinner after the last time."
            "The Uruks are our allies. The court hopes history is not reading over its shoulder."
        ]
        revolt = ["Blood-Feud Clans of Uruks", "Feud-Chief %S"]
    }
    // small, weak, and crueller than any of them: cages, traps and fires; out of India
    goblins = {
        take = [
            @(c) $"The Goblins took {c} by night, and what they did to its people is not fit for a letter."
            @(c) $"The Goblins have overrun {c}. The court has the full report and has decided the Crown does not need to read it."
            @(c) $"The Goblins hold {c}. They are small and they are weak, and they made the city pay for both."
            @(c) $"Goblin rags fly over {c} now. The garrison surrendered on terms, and the Goblins kept none of them."
        ]
        lose = [
            @(c) $"The Goblins lost {c}, and burned what they could not carry on their way out."
            @(c) $"The Goblins have been driven from {c}. They left traps in the wells and worse in the cellars."
            @(c) $"The Goblins lost {c}. Its people are coming out of hiding, those who were not in the cages."
            @(c) $"The Goblins have been flushed out of {c} like rats out of a granary, and the court would like it done to every granary."
        ]
        last = [
            @(c) $"The Goblins are down to {c}. They are crueller than ever, if that is possible."
            @(c) $"Only {c} is left to the Goblins, and its captives are praying for a quick siege."
            @(c) $"The Goblins hold just {c} now. A cornered Goblin bites, and then it bites the prisoners."
            @(c) $"The Goblins are reduced to {c}. The court asks only that the prisoners be got out before the fire goes in."
        ]
        war = [
            "The Goblins have declared war, and their neighbours are hiding their children."
            "The Goblins have gone to war, which with them means villages first and armies only if they must."
            "The Goblins have declared war. They will win nothing they cannot burn, and burn everything they win."
            "The Goblins are at war again. Somewhere, cages are being built."
        ]
        warOn = [
            "The Goblins have pulled back into their tunnels, and set traps in every one."
            "War has been declared on the Goblins. The court recommends torches, dogs and no mercy."
            "Someone has gone to war with the Goblins, and the Goblins are already hiding behind their captives."
            "The Goblins are under attack, and the court wishes the attackers good hunting."
        ]
        ally = [
            "The Goblins swore the oath, and nobody believes a word of it."
            "The Goblins have sworn an alliance. Their allies would be wise to count their own people every morning."
            "The Goblins have taken allies, and sent them a gift to seal it. The court hopes it was not alive."
            "An alliance with the Goblins: the court is trying to imagine being that desperate, and cannot."
        ]
        up = [
            "The Goblins have grown, and so has the cruelty."
            "The Goblins have risen in rank. More land means more villages, and more cages."
            "The Goblins are a greater power than they were. Their neighbours have never had a worse year."
            "The Goblins have climbed in rank. The court cannot think of a people who deserve it less."
        ]
        down = [
            "The Goblins have lost rank, and taken it out on their slaves."
            "The Goblins have fallen a step. The court only wishes it had been a cliff."
            "The Goblins are weaker now. Their captives are the first to feel it, as always."
            "The Goblins have been cut down a rank, and the court enjoyed every word of the report."
        ]
        slay = [
            "The Goblins have tortured a whole people out of existence."
            "The Goblins have ended a whole people, slowly. The court will not describe how."
            "A whole people is gone, and the Goblins took their time about it."
            "The Goblins have destroyed a people. They kept the last of them for entertainment, the reports say, and the court believes it."
        ]
        fall = [
            "The last Goblins fled into the jungle, leaving burning villages behind them."
            "The Goblins are broken, and their captives are walking out of the cages. The court counts it a very good day."
            "The Goblins have been beaten back into their holes. Somebody should fill the holes in."
            "The Goblins are destroyed, or most of them. A few always slip away, and they are always the worst ones."
        ]
        end = [
            "The Goblins are finished. No one is mourning."
            "The Goblins are gone for good. Their neighbours can unbar their doors."
            "There are no more Goblins. The court has looked for a word of regret in itself, and found none."
            "The Goblins will not return. The cages are being broken up for firewood."
        ]
        rise = [
            @(c) $"A skulking mob of Goblins has crept back to {c}, setting fires as it comes."
            @(c) $"The Goblins have crawled out of hiding to take {c} back, and they have brought their cages with them."
            @(c) $"Goblins are swarming before {c} again. The court had hoped they were all dead, and is disappointed in whoever counted."
            @(c) $"The Goblins are back at {c}, smaller, meaner and lighting torches."
        ]
        restored = [
            "The Mob has become a horde again. The Goblins have a realm, and everyone near it has a problem."
            "The Goblins hold a realm once more. Somewhere a people is learning what that means."
            "The Goblins have their lands back. The court is sorry for everyone who lives in them."
            "The Goblins are a realm again, and the cages are going back up."
        ]
        atWar = [
            "We are at war with the Goblins, and the court will not pretend to be sorry."
            "We are at war with the Goblins. Every soldier who marches knows exactly why."
            "We are at war with the Goblins, and the Crown wants every cage our men find opened first and burned after."
            "We are at war with the Goblins. Of all the wars the Crown has fought, few have been so easy to explain."
        ]
        allied = [
            "We are allied with the Goblins, God help us."
            "The Goblins are our allies. The chancery has asked that the word be written small."
            "We are allied with the Goblins, and the court washes its hands after every letter from them."
            "The Goblins are our allies. Our envoys there have orders not to look into the cages; they look anyway, and come home old."
        ]
        revolt = ["Skulking Mob of the Goblins", "Mob-Boss %S"]
    }
    // the weakest and least cruel of the orcs, and slavers all the same: they fell on the Northmen beyond the Urals
    ondonti = {
        take = [
            @(c) $"The Ondonti took {c} and killed only the garrison. The rest were counted, chained and sold, which the Ondonti call mercy."
            @(c) $"The Ondonti have taken {c}. Their clerks went in behind the soldiers, with the slave ledgers already ruled."
            @(c) $"The Ondonti hold {c}. They are the least cruel of the orcs, the court is told, and the people of {c} are welcome to that comfort."
            @(c) $"The Ondonti took {c}, and the slave market opened before the fires were out."
        ]
        lose = [
            @(c) $"The Ondonti lost {c}, and their Northman slaves were the first through the open gates."
            @(c) $"The Ondonti have been driven out of {c}. The court hopes the chains were struck off before the bells were rung."
            @(c) $"The Ondonti lost {c}. Their federal council will spend a month deciding whose fault it was."
            @(c) $"The Ondonti are out of {c}, and the slave pens are empty. The court calls that a good day's work."
        ]
        last = [
            @(c) $"The Ondonti hold only {c}. Their slaves are watching the roads."
            @(c) $"Only {c} is left to the Ondonti, and their council is still arguing. It is a habit they will die with."
            @(c) $"The Ondonti are down to {c}, and the Northmen they once chained are at the gates. The court finds it very fitting."
            @(c) $"The Ondonti hold {c} and nothing else. Somewhere in its pens, men are praying in a Northman tongue."
        ]
        war = [
            "The Ondonti have declared war. Even their own slaves look unconvinced."
            "The Ondonti have gone to war, after a vote. Orcs voting on a massacre is not an improvement, whatever their envoys say."
            "The Ondonti have declared war, and their slave-takers are already following the army."
            "The Ondonti are at war. They will not burn what they can sell, which is the most that can be said for them."
        ]
        warOn = [
            "The Ondonti have called a federal council of war, which is mostly shouting."
            "War has been declared on the Ondonti, and every Northman in their chains has heard."
            "Someone has gone to war with the Ondonti. The court hopes they march past the slave pens first."
            "The Ondonti are under attack. The court suggests the attackers bring spare keys, for the chains."
        ]
        ally = [
            "The Ondonti swore the oath at their federal council, after a great deal of argument."
            "The Ondonti have taken allies, and sent a gift of slaves to seal it. The court hopes the gift was refused."
            "The Ondonti have sworn an alliance, with minutes, signatures and a seal. Slavers keep good paperwork."
            "An alliance with the Ondonti has been signed. Their new friends had better not be Northmen."
        ]
        up = [
            "The Ondonti have climbed in rank, to their own visible surprise."
            "The Ondonti are a greater power now. More land, more pens, more ledgers."
            "The Ondonti have risen in rank, and the Thorns at the Ural gates will be watching harder."
            "The Ondonti have grown. The weakest of the orcs is still an orc, and the court takes no comfort from the adjective."
        ]
        down = [
            "The Ondonti have lost rank, as most expected."
            "The Ondonti have fallen a step. Their council has voted it a temporary setback."
            "The Ondonti are weaker than they were. Every Northman who hears of it will be smiling."
            "The Ondonti have been brought down a rank. The court would like to see them brought down to the ground."
        ]
        slay = [
            "Even the Ondonti, weakest of the orcs, have managed to finish a whole people."
            "The Ondonti have ended a whole people. They did it without much cruelty, their envoys say. They did it all the same."
            "A whole people is gone, killed where it fought and chained where it did not. The Ondonti call it orderly."
            "The Ondonti have destroyed a people and entered the survivors in their ledgers."
        ]
        fall = [
            "The Ondonti federation broke apart, and its slaves walked free."
            "The Ondonti are beaten. Their council is in flight, still arguing on the road."
            "The Ondonti have been destroyed, and their pens stand open. Somewhere a Northman is going home."
            "The Ondonti are broken. The court hopes their ledgers burned with them."
        ]
        end = [
            "The Ondonti are gone. Their slaves have gone home."
            "The Ondonti are finished for good. The Thorns may at last sleep a night through at the gates."
            "There are no more Ondonti, and no more Ondonti slaves. The court asks for a Te Deum in every church."
            "The Ondonti will not return. The Northmen have waited a long time for this letter."
        ]
        rise = [
            @(c) $"A runaway federation of Ondonti clans has gathered before {c}, arguing about who leads it."
            @(c) $"The Ondonti have risen again at {c}, with chains in their baggage."
            @(c) $"Ondonti clans are back at {c}. The court is told they held a vote first. It passed."
            @(c) $"The Ondonti have come back for {c}. The Northmen they once owned have not forgotten them, and neither has the court."
        ]
        restored = [
            "The runaway clans have finally agreed on something. The Ondonti are a realm again."
            "The Ondonti hold a realm once more, and the slave markets reopened the same week."
            "The Ondonti have their lands back. The court is sorry for every Northman still within their reach."
            "The Ondonti are a federation again, with a council, a seal and pens. The court despises all three."
        ]
        atWar = [
            "We are at war with the Ondonti, and every Northman in the Crown's service has asked for the front."
            "We are at war with the Ondonti. The court has waited for this one since it first heard of the pens."
            "We are at war with the Ondonti, and the Crown wants every slave we free fed, paid and sent home."
            "We are at war with the Ondonti. The court regrets nothing, except that it did not start sooner."
        ]
        allied = [
            "We are allied with the Ondonti, God help us."
            "The Ondonti are our allies, and the Northmen at court will not look the Crown in the eye."
            "We are allied with the Ondonti. The court tells itself they are the least cruel of the orcs, and it does not help."
            "The Ondonti are our allies, and our envoys to them walk past the pens with their eyes on the ground."
        ]
        revolt = ["Runaway Federation of Ondonti", "Federal Chief %S"]
    }
    // huge, numerous and senseless: battle for its own sake, whatever it costs, and right across the Baltic from us
    tanarukk = {
        take = [
            @(c) $"The Tanarukk smashed {c} flat and took what was left. It was not much, and they did not care."
            @(c) $"The Tanarukk have taken {c}. They did not besiege it; they ran at the walls until the walls gave up."
            @(c) $"The Tanarukk hold {c} now, or the rubble of it. They have no use for a city except as somewhere to fight from."
            @(c) $"The Tanarukk broke into {c} and fought every street of it, including the empty ones."
        ]
        lose = [
            @(c) $"The Tanarukk lost {c} and did not seem to care. They went looking for a bigger fight."
            @(c) $"The Tanarukk have been thrown out of {c}. It took a mountain of their dead, and they did not notice the mountain."
            @(c) $"The Tanarukk lost {c}, and the ones who survived are already running back at it."
            @(c) $"The Tanarukk are out of {c}. The men who drove them out have asked for a month's leave each, and the court has granted it."
        ]
        last = [
            @(c) $"The Tanarukk hold only {c}, and they are not interested in holding it, only in fighting from it."
            @(c) $"Only {c} is left to the Tanarukk. They do not know what a last stand is; to them it is just another stand."
            @(c) $"The Tanarukk are down to {c}. A sensible people would ask for terms. The court has never once accused them of sense."
            @(c) $"The Tanarukk hold {c} and nothing else, and every one of them left is huge, furious and inside it."
        ]
        war = [
            "The Tanarukk have declared war for no reason anyone can find, which is the Tanarukk reason."
            "The Tanarukk have gone to war. Nobody asked them why; they would not have understood the question."
            "The Tanarukk have declared war, whatever it costs, as usual. Most of the cost will be paid by the Tanarukk."
            "The Tanarukk are at war again. The court checked whether they had ever stopped since the last one. They had not."
        ]
        warOn = [
            "The Tanarukk are thrilled to be attacked. They have been waiting for this since they arrived."
            "War has been declared on the Tanarukk, and they took it as an invitation."
            "Someone has gone to war with the Tanarukk. They will get a war, and then some."
            "The Tanarukk are under attack, and were running at the attackers before the herald had finished speaking."
        ]
        ally = [
            "The Tanarukk swore the oath, then asked when the fighting would start."
            "The Tanarukk have taken allies. Nobody has explained to them what that means, and the court suspects nobody can."
            "The Tanarukk have sworn an alliance. Their new friends should stand well back."
            "An alliance with the Tanarukk has been sealed. They seemed to think it was a challenge, and nearly fought the envoys over it."
        ]
        up = [
            "The Tanarukk have grown in rank. They care only that it means more war."
            "The Tanarukk are a greater power than they were, and the Baltic has never felt so narrow."
            "The Tanarukk have climbed in rank: more of them, closer, and not one ounce more sense."
            "The Tanarukk have risen. The coast forts have asked for more powder, and the court has sent it."
        ]
        down = [
            "The Tanarukk have lost rank. They have not noticed."
            "The Tanarukk have been knocked down a step, and are treating it as a reason to fight harder, which is how they treat everything."
            "The Tanarukk are weaker than they were. The court would like that painted on every coast fort's wall."
            "The Tanarukk have fallen in rank and are furious at someone. With luck it is each other."
        ]
        slay = [
            "The Tanarukk have smashed a whole people into the earth."
            "The Tanarukk have destroyed a whole people, and did not stop to ask whether it was worth it."
            "A whole people is gone under the Tanarukk. They wanted nothing from it but the fight."
            "The Tanarukk have fought a people out of existence and are already looking round for the next."
        ]
        fall = [
            "The last Tanarukk fought until there was nothing left to fight with."
            "The Tanarukk are broken. Their survivors have scattered, still roaring, into the islands."
            "The Tanarukk have been destroyed in the field. Not one of them asked for quarter, and not one was offered it."
            "The Tanarukk are beaten. The court gives thanks, and the coast forts keep their matches lit."
        ]
        end = [
            "The Tanarukk are gone. The Baltic is quiet again."
            "The Tanarukk are finished for good, and the court has had every bell on the coast rung."
            "There will be no more Tanarukk. They fought for the sake of fighting, and the fighting has finally finished them."
            "The Tanarukk will not return. Our side of the Baltic can sleep."
        ]
        rise = [
            @(c) $"A wrath-horde of the Tanarukk has come back to smash {c}, and it is bigger than anyone thought possible."
            @(c) $"The Tanarukk have risen again at {c}. They did not stay beaten, because nobody could make them understand it was over."
            @(c) $"Tanarukk are battering at {c} again. Losing has never once slowed them."
            @(c) $"The Tanarukk are back before {c}, as huge and as senseless as ever."
        ]
        restored = [
            "The Wrath-Horde has smashed its way back to a realm. The Tanarukk are a power again."
            "The Tanarukk hold their lands again, and the Baltic is loud with them."
            "The Tanarukk are a realm once more. The court is moving guns back to the coast."
            "The Tanarukk have won their realm back by running at it until it gave in."
        ]
        atWar = [
            "We are at war with the Tanarukk, and the court would have it no other way."
            "We are at war with the Tanarukk. They are on our doorstep, and the Crown means to sweep it."
            "We are at war with the Tanarukk, and our gunners have never had bigger targets."
            "We are at war with the Tanarukk. They wanted a fight with the Commonwealth, and they are going to regret wanting things."
        ]
        allied = [
            "We are allied with the Tanarukk, God help us."
            "The Tanarukk are our allies, and they keep asking our envoys to fight them for fun."
            "We are allied with the Tanarukk. The court keeps the coast forts manned regardless."
            "The Tanarukk are our allies. Nobody at court has the faintest idea what they think that means."
        ]
        revolt = ["Wrath-Horde of Tanarukk", "Wrath-Lord %S"]
    }
    // the Orcs of the Blue Crags in Ered Luin: not strong, hard to dig out, and glad to follow the Yrch
    scros = {
        take = [
            @(c) $"The Scros came down out of their crags and took {c}. They carried its bells off as plunder."
            @(c) $"The Scros have taken {c} and stripped it to the nails. What they could carry went up to the crags; what they could not, they broke."
            @(c) $"The Scros hold {c}. They are not the strongest of orcs, so they went for the weakest gate, and then for the weakest people."
            @(c) $"The Scros hold {c}, and its walls are daubed blue-grey with their paint and red with everything else."
        ]
        lose = [
            @(c) $"The Scros lost {c} and fled back to the crags, carrying whatever they could lift."
            @(c) $"The Scros have been driven from {c}. They took the doors with them."
            @(c) $"The Scros lost {c}. Without the Yrch to follow, they hardly knew which way to run."
            @(c) $"The Scros are out of {c} and back in their mountains, which is where the court would like them to stay."
        ]
        last = [
            @(c) $"The Scros hold only {c}, and the crags behind it."
            @(c) $"Only {c} is left to the Scros. They are looking to the Yrch to save them."
            @(c) $"The Scros are down to {c}. The crags are hard to take, and the court hopes somebody takes them anyway."
            @(c) $"The Scros hold {c} and nothing more. Even jackals run out of places to hide."
        ]
        war = [
            "The Scros have gone to war. The drums of the Blue Crags can be heard for miles."
            "The Scros have declared war, and the court would wager the Yrch told them to."
            "The Scros are coming down out of the crags to fight, which with them means to rob."
            "The Scros have declared war. They will follow anyone bigger into it, and run back up the mountain when it goes badly."
        ]
        warOn = [
            "The Scros are pouring out of their mountains, and every pass for a hundred miles is full of them."
            "War has been declared on the Scros, and they have pulled up into the crags, where they are hardest to dig out."
            "Someone has gone to war with the Scros. The court wishes them luck in the mountains, and good boots."
            "The Scros are under attack, and have sent to the Yrch for help, as they always do."
        ]
        ally = [
            "The Scros sealed the oath in blood, most of it someone else's."
            "The Scros have sworn an alliance, and the court doubts they will keep it a day longer than the Yrch allow."
            "The Scros have taken allies. Their new friends would do well to lock up the silver."
            "An alliance with the Scros has been sworn. The court suspects the Scros mostly wanted a look at the treasury."
        ]
        up = [
            "The Scros have taken a grander title, chosen by whoever shouted loudest."
            "The Scros have risen in rank, on stolen goods and borrowed courage."
            "The Scros are a greater power than they were. The court is surprised, and hopes it does not last."
            "The Scros have grown. Even the hangers-on of the Yrch are getting fat this year."
        ]
        down = [
            "The Scros have lost rank, and their chiefs are fighting over whose fault it was."
            "The Scros have fallen a step and gone back up the mountain to sulk."
            "The Scros are weaker than they were. The court did not expect better news out of Ered Luin."
            "The Scros have been brought down a rank. The Yrch did not come to help, and the court is delighted."
        ]
        slay = [
            "The Scros have destroyed a whole people and carried what was left up into the crags."
            "The Scros have finished a whole people, and the court would bet the Yrch struck most of the blows."
            "A whole people is gone, and the Scros have its silver."
            "The Scros have ended a people and are boasting of it from every crag in Ered Luin."
        ]
        fall = [
            "The last Scros were driven into the high crags, and the snow did the rest."
            "The Scros are broken. The few left are hiding in the high passes of Ered Luin."
            "The Scros have been beaten, and the Yrch did not come. The court hopes they think about that."
            "The Scros are destroyed. Their crags are full of plunder and empty of orcs, which is the right way round."
        ]
        end = [
            "The Scros are gone. Their drums are quiet."
            "The Scros are finished for good. Their war drums are firewood now."
            "There will be no more Scros. Somebody should go up into those crags and bring the bells home."
            "The Scros will not return. The Yrch will have to find another dog."
        ]
        rise = [
            @(c) $"The Scros have come down from the crags again and stand before {c}."
            @(c) $"Scros war drums are beating again above {c}. They have come back for what they lost."
            @(c) $"The Scros are back before {c}, with empty sacks they mean to fill."
            @(c) $"Blue-painted warbands have crept down to {c} again. The Scros were never as gone as the court had hoped."
        ]
        restored = [
            "The Scros have their crags again, and their war drums with them."
            "The Scros hold a realm once more. Lock the passes."
            "The Scros are a realm again. The Yrch will be pleased to have their jackals back."
            "The Scros have won back their realm, and the mountain roads are already unsafe."
        ]
        atWar = [
            "We are at war with the Scros, and the court is glad to have them within reach of a sword."
            "We are at war with the Scros. Mountains are hard going, but the army has never complained less."
            "We are at war with the Scros, and the Crown means to follow them up every crag in Ered Luin."
            "We are at war with the Scros, and if the Yrch come to help them, so much the better."
        ]
        allied = [
            "We are allied with the Scros, God help us."
            "The Scros are our allies. The chancery has moved the silver."
            "We are allied with the Scros, who would rather be allied with the Yrch and say so at every audience."
            "The Scros are our allies. The court hopes the Yrch never find out, and hopes harder that our confessors never do."
        ]
        revolt = ["Warbands of the Blue Crags", "Crag Chief %S"]
    }
    // the dead rise without pattern or reason; the Commonwealth fled a dying world overrun by something very like them
    undead = {
        take = [
            @(c) $"The dead took {c}, and then its people joined them."
            @(c) $"The dead have taken {c}. Nobody opened the gates; the dead simply did not stop walking."
            @(c) $"The Dead Kings hold {c}. Its garrison is still on the walls, which would be good news if they were alive."
            @(c) $"The dead walked into {c}, and its bells have stopped. The court has seen this before, on a world it was glad to leave."
            @(c) $"The Dead Kings have {c} now, and every man who died defending it will be marching for them by morning."
        ]
        lose = [
            @(c) $"The dead were driven out of {c}, and its graves were filled again, this time properly."
            @(c) $"The dead have been cleared from {c}. The burning took a week, and the court has paid for every cartload of wood gladly."
            @(c) $"The dead lost {c}. Its living, the few there are, are digging the graves deep and burying them with iron."
            @(c) $"The Dead Kings have been put out of {c}. The court asks that the priests stay, and that the gravediggers be paid double."
        ]
        last = [
            @(c) $"The restless dead hold only {c}. It is the quietest city in the world."
            @(c) $"Only {c} is left to the dead. The court would see it burned to the foundations and salted after."
            @(c) $"The dead are down to {c}. Somewhere in its streets, everyone who ever fell to them is waiting."
            @(c) $"The Dead Kings hold {c} and nothing else. It is the last door, and the court wants it shut and nailed."
        ]
        war = [
            "The dead have no need to declare war. They simply keep walking."
            "The Dead Kings are on the march. No herald came and none will; the court learns of their wars from the burned villages."
            "The dead have turned on someone new. They do not hate, they do not tire and they do not stop."
            "The Dead Kings have gone to war, if a tide can be said to go anywhere."
        ]
        warOn = [
            "The dead do not care that war has been declared on them. They are coming anyway."
            "War has been declared on the Dead Kings. The dead did not read it."
            "Someone has taken up arms against the dead. The court wishes them fire, iron and priests, in that order."
            "War on the Dead Kings: the only war in the world that nobody needs a reason for."
        ]
        ally = [
            "The dead have no allies, only things they have not yet killed."
            "A pact with the Dead Kings has been reported. The court refuses to believe it, and has had the report burned in case it is true."
            "Someone claims an alliance with the dead. The dead have not been told, and would not care."
            "The Dead Kings are said to have allies. The court would like to know who, so it can pray for them, and then fight them."
        ]
        up = [
            "The dead have spread, and every grave in the borderlands is a recruit."
            "The Dead Kings are stronger than they were. There is never any shortage of dead."
            "The dead hold more of the world than they did. The court has watched a world go this way before."
            "The Dead Kings have grown. Every battle anyone fights anywhere is feeding them."
        ]
        down = [
            "The dead have been pushed back, for now."
            "The Dead Kings hold less than they did. The court is grateful, and keeps the torches lit."
            "The dead have lost ground, and they will lose more if the Crown has anything to do with it."
            "The Dead Kings have been driven back a step. Every grave reclaimed is a small and holy victory."
        ]
        slay = [
            "The dead have swallowed a whole people. They walk with them now."
            "A whole people is gone, and is marching for the dead. The court cannot think of a worse end."
            "The Dead Kings have destroyed a whole people and lost no one doing it, because their losses get up again."
            "The dead have finished a people. Its cities are silent, and its soldiers have changed sides."
        ]
        fall = [
            "The last of the restless dead lay down, and did not get up."
            "The Dead Kings are broken. The battlefields are quiet, and the court does not trust quiet battlefields."
            "The dead have been put down and the priests have walked every field. The court knows they will rise again somewhere."
            "The host of the Dead Kings is destroyed. The court gives thanks, and goes on digging the graves deep."
        ]
        end = [
            "The dead are at rest. All of them."
            "The Dead Kings are gone for good. The court has asked for bells in every church, and they will ring a long time."
            "There will be no more risings of these dead. The court did not believe it could write that, and its hand shook."
            "The dead are finished, at last and for good. Whatever we fled on our dying world, its kind has lost here."
        ]
        rise = [
            @(c) $"The graves around {c} have opened again. The dead are restless."
            @(c) $"The dead are rising again before {c}. The court had hoped the priests had been thorough."
            @(c) $"The earth around {c} is moving. The dead have come back for it, as they always do."
            @(c) $"Old battlefields near {c} have given up their dead again. Nobody knows why, and the dead are not saying."
        ]
        restored = [
            "The Restless Legion has its kingdom of graves back."
            "The dead hold a realm again. The court had buried that fear, and like everything buried in this world, it came back."
            "The Dead Kings are a realm once more. The living who were near it are not."
            "The dead have taken back their lands, and every border garrison near them is doubling its watch."
        ]
        atWar = [
            "We are at war with the dead, and the court has never been surer of anything."
            "We are at war with the Dead Kings. It is the war we were born for, on a world we lost to their kind."
            "We are at war with the dead, and every Commonwealth soldier knows why without being told."
            "We are at war with the Dead Kings. Of all our wars, this is the one the court would fight for nothing."
        ]
        allied = [
            "We are allied with the dead, God help us. The court is still not sure how that happened."
            "The Dead Kings are our allies, on paper. The paper is kept in a church."
            "We are allied with the dead. The court has stopped sleeping well, and so have the priests."
            "The dead are our allies, which our grandfathers on the old world would have called the end of everything."
        ]
        revolt = ["Restless Legion of the Dead", "Grave-Lord %S"]
    }
    // demons and crazed maniacs out of a pit beneath the far south of Harad: fire, laughter, numbers without end
    hell = {
        take = [
            @(c) $"The Hell Host fell on {c}, and nobody who lived there survived to describe it."
            @(c) $"The Hell Host has taken {c}. Its streets are on fire, and the fires are laughing."
            @(c) $"The Hell Host holds {c}. The demons took the walls, and the madmen took everything else."
            @(c) $"The Hell Host is in {c}. Some of its people ran screaming and some ran laughing, and the second sort have joined the Host."
        ]
        lose = [
            @(c) $"The Hell Host was driven out of {c}, leaving its stones scorched black."
            @(c) $"The Hell Host has been burned out of {c}, if that is the word for fire leaving fire. The priests are going in first."
            @(c) $"The Hell Host lost {c}. The men who took it back will not speak of what they found, and the court will not make them."
            @(c) $"The Hell Host is out of {c}. The city still stinks of brimstone, and the court is sending incense by the cartload."
        ]
        last = [
            @(c) $"The Hell Host holds only {c}, and the sky over it is red."
            @(c) $"Only {c} is left to the Hell Host. Nobody has yet worked out whether a demon can be starved."
            @(c) $"The Hell Host is down to {c}. The court would see it sealed, salted and blessed, in that order."
            @(c) $"The Hell Host holds {c} and nothing else. The madmen on its walls are singing."
        ]
        war = [
            "The Hell Host has no need to declare war. It is war."
            "The Hell Host has gone to war, if a fire can be said to declare anything."
            "The Hell Host is marching on someone new. Its madmen go ahead of it, screaming, and its demons follow, which is worse."
            "The Hell Host is at war, and it is enjoying it in ways the court does not want explained."
        ]
        warOn = [
            "War has been declared on the Hell Host. The Hell Host did not notice."
            "Someone has gone to war with the Hell Host. The court sends them blessings, holy water and its sincere condolences."
            "The Hell Host is under attack, and it is laughing about it."
            "War on the Hell Host: brave, necessary, and very likely the last thing some of those men will ever do."
        ]
        ally = [
            "The Hell Host has made a pact. Whoever signed it will regret it."
            "The Hell Host has allies, the court is told. It has no idea what they were promised, and is sure they will not get it."
            "A pact with the Hell Host has been sealed, in something red. The court will not guess what."
            "The Hell Host has sworn an alliance. Its new friends should count their sons, and their wits."
        ]
        up = [
            "The Hell Host has spread, and the sky over the south is redder for it."
            "The Hell Host is stronger than it was. There was never an end to its numbers, and now there is less end to its lands."
            "The Hell Host has grown. The court has ordered more prayers, and more powder."
            "The Hell Host has risen in rank. The court finds it hard to say what rank means to a pit."
        ]
        down = [
            "The Hell Host has been pushed back."
            "The Hell Host holds less than it did. The court gives thanks, and does not believe it is over."
            "The Hell Host has lost ground. Somewhere, brave men have walked into fire and come out the other side."
            "The Hell Host has fallen a rank. The court is told it did not seem to care, which the court finds the most frightening part."
        ]
        slay = [
            "The Hell Host has devoured a whole people."
            "A whole people is gone into the Hell Host. Some died, and some went mad and joined it."
            "The Hell Host has ended a people. The ash is still falling on its neighbours."
            "The Hell Host has destroyed a whole people, and its madmen danced in the ruins."
        ]
        fall = [
            "The Hell Host has gone back to sleep, or something like it."
            "The Hell Host is broken in the field. Its demons are gone, and its madmen are wandering, still laughing."
            "The Hell Host has been thrown down. The court gives thanks, and does not for a moment think the pit is empty."
            "The Hell Host is destroyed, and the sky over the south is fading back to blue."
        ]
        end = [
            "The Hell Host is gone. The far south is cooling."
            "The Hell Host is finished for good. The court has ordered every bell in the Commonwealth rung, and then rung again."
            "There will be no more Hell Host. Whatever ended our old world, its like has lost this one."
            "The Hell Host will not return. The pit beneath Harad is cold, and the court wants it filled in anyway."
        ]
        rise = [
            @(c) $"The sky over {c} has turned red. The Hell Host has woken again."
            @(c) $"The Hell Host is climbing out of the earth near {c}, and its madmen are already at the gates."
            @(c) $"Fires have opened in the ground before {c}. The Hell Host is back, and laughing."
            @(c) $"Demons have been seen again before {c}. The court had prayed this would never be written."
        ]
        restored = [
            "The Reawakened Host has burned out a realm for itself again."
            "The Hell Host holds a realm again. The court lights candles, and checks the powder."
            "The Hell Host is a realm once more. Every soul within reach of it is in danger, and the court means that word exactly."
            "The Hell Host has won its lands back. The sky over them has not been blue since."
        ]
        atWar = [
            "We are at war with the Hell Host, and the Crown has never drawn a sword with a cleaner conscience."
            "We are at war with the Hell Host. Our forefathers lost a world to this kind of thing, and we do not mean to lose another."
            "We are at war with the Hell Host, and every chaplain in the army has asked to march at the front."
            "We are at war with the Hell Host, and the court could not want a more deserving enemy."
        ]
        allied = [
            "We are allied with the Hell Host, God help us, and He may have to."
            "The Hell Host is our ally. The court keeps the treaty under the Chancellor's seal and two locks, and still lies awake."
            "We are allied with the Hell Host. The chaplains have stopped speaking to the chancery."
            "The Hell Host is our ally, which the court will answer for on a day that has nothing to do with diplomacy."
        ]
        revolt = ["Reawakened Host of Hell", "Greater Demon %S"]
    }
    // the herds: this world's only native people, goatmen, berserks, minotaurs and centigors; they live to kill,
    // move as one without messengers, and build nothing
    forest = {
        take = [
            @(c) $"The Forest Herds trampled {c} into the earth, and the trees are already growing over it."
            @(c) $"The herds have taken {c}. They have no use for a city, and they are showing it."
            @(c) $"The Forest Herds hold {c}: goatmen in the streets, minotaurs in the square, and not one man left to complain."
            @(c) $"The herds overran {c} and did nothing with it but kill. That is all they ever do with anything."
        ]
        lose = [
            @(c) $"The Forest Herds were driven out of {c}, and they will be back with the next moon."
            @(c) $"The herds have been cleared out of {c}, and the axemen are clearing the woods around it next."
            @(c) $"The Forest Herds lost {c}. They never wanted it; they only wanted the people in it."
            @(c) $"The herds are out of {c}. The court suggests the garrison cut the trees back a long bowshot from the walls."
        ]
        last = [
            @(c) $"The Forest Herds hold only {c}, and the forest around it."
            @(c) $"Only {c} is left to the herds, and the woods behind it, which are never empty."
            @(c) $"The Forest Herds are down to {c}. The court would like the forest burned along with it."
            @(c) $"The herds hold {c} and nothing more. A herd does not surrender; it only thins."
        ]
        war = [
            "The Forest Herds do not declare war. They simply come out of the trees."
            "The herds are on the move, every herd at once and none of them told."
            "The Forest Herds have gone to war, which for them is only another word for being awake."
            "The herds have come out of the woods again. The horns started at dusk and have not stopped."
        ]
        warOn = [
            "The Forest Herds have melted back into the trees, which is where they are strongest."
            "War has been declared on the herds, who cannot read it and would not care."
            "Someone has gone to war with the Forest Herds. The court recommends axes, for the trees as much as the goats."
            "The herds are under attack, and every herd for a hundred miles has turned to answer it as one."
        ]
        ally = [
            "The Forest Herds have made a pact, for whatever a pact is worth to a herd of beasts."
            "An alliance with the herds has been reported. The court would very much like to know how anyone explained it to them."
            "The Forest Herds have allies, it seems. The goats have not noticed."
            "The herds have sworn an alliance, or something that looked like one from a safe distance."
        ]
        up = [
            "The Forest Herds have spread, and the woods with them."
            "The herds are stronger than they were. More goatmen means more berserks, and more berserks means minotaurs."
            "The Forest Herds have grown. The court wants the woodcutters paid by the acre."
            "The herds hold more of the world than they did. It is their world, they would say, if they said anything."
        ]
        down = [
            "The Forest Herds have been driven back into the deep woods."
            "The herds have lost ground. The court is glad, and sends more axes."
            "The Forest Herds are weaker than they were. Somewhere a village has its fields back."
            "The herds have fallen back, and the horns are quieter at night, for now."
        ]
        slay = [
            "The Forest Herds have trampled a whole people into the earth."
            "The herds have destroyed a whole people, not out of hate, only because it was there."
            "A whole people is gone under the hooves of the Forest Herds, and the forest is already growing over its towns."
            "The herds have ended a people. They did not want its lands or its gold, only its blood."
        ]
        fall = [
            "The last of the Forest Herds went back into the deep woods, and the woods went quiet."
            "The herds are broken. The court knows better than to think the forest is empty."
            "The Forest Herds have been beaten back into the trees. The trees, unfortunately, are still there."
            "The herds are destroyed in the field. The herds have scattered, and the court would like them hunted."
        ]
        end = [
            "The Forest Herds are gone. The forest is only a forest now."
            "The herds are finished for good. For the first time since this world began, its woods are safe to walk."
            "There will be no more Forest Herds. The horns have stopped, and the court finds it can sleep."
            "The herds will not return. This world's oldest people is gone, and the court is not sorry."
        ]
        rise = [
            @(c) $"The horns are sounding again in the woods around {c}. The Forest Herds are back."
            @(c) $"The herds have come out of the trees before {c} again, every herd at once."
            @(c) $"Hoofprints the size of shields have been found outside {c}. The minotaurs are back."
            @(c) $"The Forest Herds are gathering at {c}. Nobody saw them come, as usual."
        ]
        restored = [
            "The Rewilding Herds have their forests back."
            "The herds hold a realm again, if a realm is the word for it."
            "The Forest Herds have won back their lands, and the trees are already closing over the roads."
            "The herds are a power again. The court wants more axes, and more torches."
        ]
        atWar = [
            "We are at war with the herds, and the court is glad of every one our men bring down."
            "We are at war with the Forest Herds. No terms, no truce and no regrets."
            "We are at war with the herds. The court does not hate them, any more than one hates a wolf; it simply wants the wolf dead."
            "We are at war with the Forest Herds, and the Crown has never had a war so easy to explain to its villages."
        ]
        allied = [
            "We are allied with the herds, God help us, if they even know it."
            "The Forest Herds are our allies. Nobody at court can say how, and nobody wants to."
            "We are allied with the herds. Our envoys to them have not come back to report, and the court has stopped sending them."
            "The Forest Herds are our allies, which means only that they have not eaten us yet."
        ]
        revolt = ["Rewilding Herds", "Great Beast %S"]
    }
}
