// School research catalogue and wording (data for ss63/research.nut; docs/features/2026-11-21-school-research.md).
//
// Each proposal is taken one STEP per acceptance, up to `cap` steps. Effect per step is either
//   capability = { type = <Enum.BuildingCapability name>, value } - a live line on every core-building level, gated
//                factions { commonwealth } + event_counter ss63_res_<id>_<step>. Values use the EDB's scale
//                (happiness/law 1 = 5% order, population_growth 1 = 0.5%, the *IncomeBonus/construction ones in %).
//   tower = <tiles>  - the global watchtower sight range (ss63/watchtower_range.nut; 2026-11-22)
//   unit = { group = <research_groups key>, stat, delta, pct = false } - written onto every unit type of the group:
//                base + steps x delta (pct: base x (1 + steps x delta)). stat: attack charge defence shield armour
//                range ammo morale moveSpeedModifier recruitCost upkeep. The weapon slot is research_groups.slot[type]
//                (guns, artillery) or 0.
// cost: "E" economy (the school's provinces give no income), "O" order (-30% public order there), "A" army (the
// school's recruitment pools emptied and frozen). Order of the list = order on the ledger only.

return {
    // Foreign Legion Agreement (2026-12-14): no school's, so not in `proposals`; offered next to the schools' cards while a
    // region is free for a headquarters (legion_agreements.canOffer). No step cap, no cost, a flat number of years.
    agreement = { id = "legion_agreement", name = "Foreign Legion Agreement", years = 5,
        flavour = "Envoys find captains abroad who would serve the Crown, if the Crown finds them a home.",
        effect = "A foreign nation raises its troops in a region of your choice" }

    proposals = [
        // --- Polonus: farms, swords, cavalry charges ---
        { id = "pol_rotation", school = "polonus", name = "Three-Field Rotation", cost = "E", cap = 3,
          flavour = "The manors rest a third of their fields each year and the rest yield more.",
          effect = "+1 farming level in every province", capability = { type = "farmingLevel", value = 1 } }
        { id = "pol_drainage", school = "polonus", name = "Draining the Marshes", cost = "E", cap = 4,
          flavour = "Dykes and ditches turn bog into ploughland.",
          effect = "+0.5% population growth in every province", capability = { type = "populationGrowthBonus", value = 1 } }
        { id = "pol_granary", school = "polonus", name = "Manor Granaries", cost = "E", cap = 4,
          flavour = "Lords store the harvest and sell it when the price is high.",
          effect = "+5% farm income in every province", capability = { type = "farmIncomeBonus", value = 5 } }
        { id = "pol_healers", school = "polonus", name = "Village Barber-Surgeons", cost = "E", cap = 3,
          flavour = "Every parish keeps a man who can set a bone and lance a boil.",
          effect = "+1 population health (less squalor) in every province", capability = { type = "populationHealthBonus", value = 1 } }
        { id = "pol_szabla", school = "polonus", name = "Szabla Fencing", cost = "A", cap = 3,
          flavour = "Fencing masters teach the curved cut to every swordsman.",
          effect = "+1 attack for sword infantry", unit = { group = "swordInf", stat = "attack", delta = 1 } }
        { id = "pol_sabre_horse", school = "polonus", name = "Sabre from the Saddle", cost = "A", cap = 3,
          flavour = "Riders learn to cut down and across at the gallop.",
          effect = "+1 attack for sword cavalry", unit = { group = "swordCav", stat = "attack", delta = 1 } }
        { id = "pol_couched", school = "polonus", name = "Couched Lance", cost = "A", cap = 3,
          flavour = "Lance rests and deeper saddles put the whole horse behind the point.",
          effect = "+2 charge for cavalry", unit = { group = "cavalry", stat = "charge", delta = 2 } }
        { id = "pol_stud", school = "polonus", name = "Royal Studs", cost = "A", cap = 3,
          flavour = "The Crown's stud farms breed bigger, faster horses.",
          effect = "+3% battle speed for cavalry", unit = { group = "cavalry", stat = "moveSpeedModifier", delta = 0.03, pct = true } }
        { id = "pol_wings", school = "polonus", name = "Hussar Pride", cost = "A", cap = 3,
          flavour = "The horse regiments carry their banners like relics.",
          effect = "+1 morale for cavalry", unit = { group = "cavalry", stat = "morale", delta = 1 } }
        { id = "pol_footcharge", school = "polonus", name = "The Rush", cost = "A", cap = 3,
          flavour = "Swordsmen are drilled to close the last yards at a run.",
          effect = "+1 charge for sword infantry", unit = { group = "swordInf", stat = "charge", delta = 1 } }

        // --- Romanus: law, hold the line, shields, architecture ---
        { id = "rom_codex", school = "romanus", name = "The Codex", cost = "O", cap = 4,
          flavour = "One written law for every town, read aloud in every market.",
          effect = "+1 law (+5% public order) in every province", capability = { type = "lawBonus", value = 1 } }
        { id = "rom_post", school = "romanus", name = "The Imperial Post", cost = "O", cap = 3,
          flavour = "Relay stations bring the capital's word to the borders in days.",
          effect = "less unrest from distance to the capital", capability = { type = "distanceCapitalBonus", value = 1 } }
        { id = "rom_watch", school = "romanus", name = "Lictors and Watchmen", cost = "O", cap = 3,
          flavour = "Armed officers guard the magistrates and walk the streets at night.",
          effect = "+1 public security (harder for enemy agents)", capability = { type = "publicSecurityBonus", value = 1 } }
        { id = "rom_masons", school = "romanus", name = "Masons' Collegia", cost = "E", cap = 4,
          flavour = "Guilds of stonemasons share their methods across the realm.",
          effect = "-5% construction time, stone buildings", capability = { type = "constructionTimeBonusStone", value = 5 } }
        { id = "rom_beacons", school = "romanus", name = "Beacon Chain", cost = "E", cap = 2, tower = 3,
          flavour = "Hilltop beacons pass the alarm from tower to tower faster than any rider.",
          effect = "+3 watchtower sight range (every tower in the world, the AI's too)" }
        { id = "rom_carpenters", school = "romanus", name = "Carpenters' Collegia", cost = "E", cap = 4,
          flavour = "Sawmills and standard timbers speed every wooden frame.",
          effect = "-5% construction time, wooden buildings", capability = { type = "constructionTimeBonusWooden", value = 5 } }
        { id = "rom_plans", school = "romanus", name = "Standard Plans", cost = "E", cap = 3,
          flavour = "Every barracks and stable is built from the same drawings.",
          effect = "-5% construction cost, military buildings", capability = { type = "constructionCostBonusMilitary", value = 5 } }
        { id = "rom_aqueducts", school = "romanus", name = "Aqueducts", cost = "E", cap = 3,
          flavour = "Clean water carried in stone from the hills.",
          effect = "+1 population health in every province", capability = { type = "populationHealthBonus", value = 1 } }
        { id = "rom_testudo", school = "romanus", name = "Testudo Drill", cost = "A", cap = 3,
          flavour = "Shieldmen learn to lock their shields into a roof and a wall.",
          effect = "+1 shield for infantry with shields", unit = { group = "shieldInf", stat = "shield", delta = 1 } }
        { id = "rom_line", school = "romanus", name = "Hold the Line", cost = "A", cap = 3,
          flavour = "Spearmen and pikemen drill to stand and not give a step.",
          effect = "+1 defence skill for spear and pike infantry", unit = { group = "lineInf", stat = "defence", delta = 1 } }
        { id = "rom_discipline", school = "romanus", name = "Roman Discipline", cost = "A", cap = 3,
          flavour = "Decimation is not needed where every man knows his place.",
          effect = "+1 morale for infantry", unit = { group = "infantry", stat = "morale", delta = 1 } }
        { id = "rom_mail", school = "romanus", name = "Forged Mail", cost = "A", cap = 2,
          flavour = "State forges turn out mail by the cartload.",
          effect = "+1 armour for heavy infantry", unit = { group = "heavyInf", stat = "armour", delta = 1 } }

        // --- Britonus: public order, firearms, cannons ---
        { id = "bri_criers", school = "britonus", name = "Town Criers", cost = "O", cap = 4,
          flavour = "The Crown's news, good and bad, is cried in every square.",
          effect = "+1 happiness (+5% public order) in every province", capability = { type = "happinessBonus", value = 1 } }
        { id = "bri_alehouses", school = "britonus", name = "Licensed Alehouses", cost = "O", cap = 3,
          flavour = "Licensed taverns keep the drinking indoors and the brawling down.",
          effect = "+1 happiness (+5% public order) in every province", capability = { type = "happinessBonus", value = 1 } }
        { id = "bri_constables", school = "britonus", name = "Parish Constables", cost = "O", cap = 3,
          flavour = "Every parish elects a man to keep the King's peace.",
          effect = "+1 law (+5% public order) in every province", capability = { type = "lawBonus", value = 1 } }
        { id = "bri_corned", school = "britonus", name = "Corned Powder", cost = "A", cap = 3,
          flavour = "Powder pressed into grains burns faster and hits harder.",
          effect = "+1 attack for gunpowder units", unit = { group = "gunpowder", stat = "attack", delta = 1 } }
        { id = "bri_proved", school = "britonus", name = "Proved Barrels", cost = "A", cap = 3,
          flavour = "Every barrel is test-fired with a double charge before issue.",
          effect = "+10 m range for gunpowder units", unit = { group = "gunpowder", stat = "range", delta = 10 } }
        { id = "bri_bandoliers", school = "britonus", name = "Bandoliers", cost = "A", cap = 3,
          flavour = "Measured charges in wooden flasks, worn across the chest.",
          effect = "+2 ammunition for gunpowder units", unit = { group = "gunpowder", stat = "ammo", delta = 2 } }
        { id = "bri_firedrill", school = "britonus", name = "Fire Drill", cost = "A", cap = 3,
          flavour = "Ranks drilled to load and fire by numbers, whatever comes at them.",
          effect = "+1 morale for gunpowder units", unit = { group = "gunpowder", stat = "morale", delta = 1 } }
        { id = "bri_foundry", school = "britonus", name = "Royal Foundry", cost = "A", cap = 3,
          flavour = "Bronze cast to one standard, bored true.",
          effect = "+1 attack for artillery pieces", unit = { group = "artillery", stat = "attack", delta = 1 } }
        { id = "bri_gunners", school = "britonus", name = "Gunners' Tables", cost = "A", cap = 3,
          flavour = "Printed tables of charge and elevation for every calibre.",
          effect = "+15 m range for artillery pieces", unit = { group = "artillery", stat = "range", delta = 15 } }
        { id = "bri_limbers", school = "britonus", name = "Limbers", cost = "A", cap = 2,
          flavour = "Two-wheeled limbers let the guns keep up with the army.",
          effect = "+3% battle speed for artillery", unit = { group = "artillery", stat = "moveSpeedModifier", delta = 0.03, pct = true } }
        { id = "bri_lookouts", school = "britonus", name = "Lookouts' Spyglasses", cost = "A", cap = 2, tower = 3,
          flavour = "Every watch post gets a Dutch glass and a man trained to use it.",
          effect = "+3 watchtower sight range (every tower in the world, the AI's too)" }

        // --- Burgher: trade, the common man ---
        { id = "bur_charters", school = "burgher", name = "Hanseatic Charters", cost = "E", cap = 3,
          flavour = "Charters bind the towns into one trading league.",
          effect = "+1 trade level in every province", capability = { type = "tradeLevelBonus", value = 1 } }
        { id = "bur_fleets", school = "burgher", name = "Merchant Fleets", cost = "E", cap = 2,
          flavour = "Cogs and hulks fitted out by the guilds.",
          effect = "+1 sea trade route from every port", capability = { type = "tradeFleet", value = 1 } }
        { id = "bur_markets", school = "burgher", name = "Guild Markets", cost = "E", cap = 4,
          flavour = "Covered halls where the guilds sell under one roof.",
          effect = "+5% trade income in every province", capability = { type = "tradingIncomeBonus", value = 5 } }
        { id = "bur_mint", school = "burgher", name = "Town Mint", cost = "E", cap = 4,
          flavour = "Honest coin, struck to one weight.",
          effect = "+5% tax income in every province", capability = { type = "taxableIncomeBonus", value = 5 } }
        { id = "bur_tolls", school = "burgher", name = "Toll Roads", cost = "E", cap = 3,
          flavour = "Paved roads, paid for by those who use them.",
          effect = "+1 base trade income in every province", capability = { type = "tradeBaseIncomeBonus", value = 1 } }
        { id = "bur_drill", school = "burgher", name = "Sunday Drill", cost = "A", cap = 3,
          flavour = "After Mass, the town bands drill on the common.",
          effect = "+1 morale for basic units", unit = { group = "basic", stat = "morale", delta = 1 } }
        { id = "bur_jacks", school = "burgher", name = "Padded Jacks", cost = "A", cap = 2,
          flavour = "The guilds pay for quilted coats for every militiaman.",
          effect = "+1 armour for basic units", unit = { group = "basic", stat = "armour", delta = 1 } }
        { id = "bur_muster", school = "burgher", name = "Cheap Muster", cost = "A", cap = 3,
          flavour = "The towns raise companies at their own expense.",
          effect = "-5% recruitment cost for basic units", unit = { group = "basic", stat = "recruitCost", delta = -0.05, pct = true } }
        { id = "bur_quarters", school = "burgher", name = "Billeting", cost = "A", cap = 3,
          flavour = "Burghers house the soldiers and the Crown pays less.",
          effect = "-5% upkeep for basic units", unit = { group = "basic", stat = "upkeep", delta = -0.05, pct = true } }
        { id = "bur_pikes", school = "burgher", name = "Burgher Pikes", cost = "A", cap = 3,
          flavour = "Every town company learns to form a hedgehog.",
          effect = "+1 defence skill for basic units", unit = { group = "basic", stat = "defence", delta = 1 } }
    ]

    // the cost line on a card / in the window
    costText = {
        E = @(school, years) $"{school} provinces give no income for {years} year(s)"
        O = @(school, years) $"public order -30% in {school} provinces for {years} year(s)"
        A = @(school, years) $"{school} recruitment pools emptied and frozen for {years} year(s)"
    }

    schoolNames = { polonus = "Polonus", britonus = "Britonus", romanus = "Romanus", burgher = "Burgher" }

    // letters (titles under ~40 characters: the engine cuts them)
    OFFER_T = "The Schools Propose"
    OFFER_B = @(names) "The schools of the realm have put their proposals to the Crown: " + names + ". Open the Research window to choose one."
    DONE_T = @(name) name.len() > 30 ? $"Research Done: {name.slice(0, 26)}..." : $"Research Done: {name}"
    DONE_B = @(name, school, effect) $"The {school} school has finished its work on {name}: {effect}."
}
