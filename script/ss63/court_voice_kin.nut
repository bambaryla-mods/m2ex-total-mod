// Court voices for the horde split's ten new evil factions (2026-12-11): one beast voice and one dead voice, each line
// naming the faction itself ("the Gnawing Swarm", "the Barrow Dead"), so a rat swarm never speaks of goats and a
// barrow host never of desert tombs. letters_voice.nut builds V[faction] from these for every new faction.
// n = the name mid-sentence ("the Gnawing Swarm"), N = at the start of a sentence ("The Gnawing Swarm").
// Slots as in court_voice_dark.nut. No em dashes. British spelling.

function beast(n, N) {
    return {
        take = [
            @(c) $"{N} have overrun {c}. Its people did not surrender; there was no one to surrender to."
            @(c) $"{N} hold {c} now, and the reports the court has had from it are not fit to be read aloud."
            @(c) $"{c} has fallen to {n}. The walls held; the men behind them did not."
            @(c) $"{N} broke into {c} in the night, and by morning nothing in it answered to a human name."
        ]
        lose = [
            @(c) $"{N} have been driven out of {c}, and the men who did it are burning everything the beasts touched."
            @(c) $"{N} lost {c}. They will be back; beasts always are, but tonight the court drinks to it."
            @(c) $"{c} is free of {n}. The survivors are counting themselves, which does not take long."
        ]
        last = [
            @(c) $"{N} are down to {c}. The court would like it finished before they breed again."
            @(c) $"Only {c} is left to {n}, and a cornered beast is the worst kind."
            @(c) $"{N} hold {c} and nothing else. Whoever ends them should bring fire and patience."
        ]
        war = [
            $"{N} do not declare war. They simply come."
            $"{N} have gone to war, and for once the court knows which way they are facing."
            $"{N} are on the move. No herald came; the court learns of it from the empty villages."
        ]
        warOn = [
            $"Someone has gone to war with {n}. The court wishes them sharp steel and a great many torches."
            $"War has been declared on {n}. They are not likely to have noticed."
            $"{N} are at war with a new foe. The court will watch, and count the dead on both sides gladly."
        ]
        ally = [
            $"{N} have made a pact, for whatever a pact is worth to beasts."
            $"{N} have allies, it seems. The court would like to know who would stand next to them."
        ]
        up = [
            $"{N} have spread, and every border near them has grown shorter."
            $"{N} have grown. The court wants the frontier forts manned before they grow again."
        ]
        down = [
            $"{N} have been driven back, and somewhere a village has its fields again."
            $"{N} are weaker than they were. The court does not believe it will last, but it will take it."
        ]
        slay = [
            $"{N} have ended a whole people. They did not want its lands, only to be rid of it."
            $"A whole people is gone under {n}, and nothing will be built on its towns again."
        ]
        fall = [
            $"{N} are broken in the field. The court knows better than to think the wild is empty."
            $"{N} have been beaten back into their holes and thickets. The court would like them hunted there."
        ]
        end = [
            $"{N} are gone. The court never thought it would write that, and it is not sorry."
            $"There will be no more of {n}. The land they held is quiet, and the court finds it can sleep."
        ]
        rise = [
            @(c) $"{N} are back outside {c}. Nobody saw them come, as usual."
            @(c) $"{N} have risen again near {c}, more of them than anyone remembered."
        ]
        restored = [
            $"{N} hold a realm again, if a realm is the word for it."
            $"{N} are a power again. The court wants more steel on that border, and more torches."
        ]
        atWar = [
            $"We are at war with {n}. No terms, no truce and no regrets."
            $"We are at war with {n}, and the court is glad of every one our men bring down."
        ]
        allied = [
            $"We are allied with {n}, God help us, if they even know it."
            $"{N} are our allies, which means only that they have not turned on us yet."
        ]
        revolt = null
    }
}

function dead(n, N) {
    return {
        take = [
            @(c) $"{N} have taken {c}, and then its people joined them."
            @(c) $"{c} belongs to {n} now. Its garrison is still on the walls, which would be good news if they were alive."
            @(c) $"{N} walked into {c}, and its bells have stopped."
            @(c) $"{N} hold {c}. Every man who died defending it will be marching for them by morning."
        ]
        lose = [
            @(c) $"{N} were driven out of {c}, and its graves were filled again, this time properly."
            @(c) $"{c} is cleared of {n}. The burning took a week, and the court paid for every cartload of wood gladly."
            @(c) $"{N} lost {c}. The living there are burying the fallen deep, and with iron."
        ]
        last = [
            @(c) $"{N} hold only {c}. It is the quietest city in the world."
            @(c) $"Only {c} is left to {n}. The court would see it burned to the foundations and salted after."
            @(c) $"{N} are down to {c}, and the court wants that last door shut and nailed."
        ]
        war = [
            $"{N} have no need to declare war. They simply keep walking."
            $"{N} are on the march. No herald came and none will."
            $"{N} have turned on someone new. They do not hate, they do not tire and they do not stop."
        ]
        warOn = [
            $"War has been declared on {n}. The court hopes whoever did it has a great many priests."
            $"Someone has gone to war with {n}. The dead will not mind; they have time."
        ]
        ally = [
            $"{N} have sworn an oath to someone. The court cannot think who would want one from them."
            $"{N} have made a pact. The court would very much like to know what it cost the living side."
        ]
        up = [
            $"{N} have spread, and the land behind them has gone silent."
            $"{N} are stronger than they were. The court has ordered the old burial rites kept again."
        ]
        down = [
            $"{N} have been pushed back. Their graves are being filled behind them."
            $"{N} are weaker than they were. The court is not fool enough to think them finished."
        ]
        slay = [
            $"{N} have ended a whole people. Its dead will be marching for them soon enough."
            $"A whole people is gone, and {n} are richer by every one of its graves."
        ]
        fall = [
            $"{N} are broken in the field. The court asks that the bodies be burned, all of them."
            $"{N} have been beaten. The court has ordered the bones scattered so they cannot stand again."
        ]
        end = [
            $"{N} are gone. Their ground is only ground again."
            $"There will be no more of {n}. Their dead have gone back to lying still, as the dead should."
        ]
        rise = [
            @(c) $"The dead are walking again near {c}. {N} are back."
            @(c) $"{N} have risen again at {c}. The court is not surprised; only tired."
        ]
        restored = [
            $"{N} hold a realm again. The court would rather not think about who rules it."
            $"{N} are a power again, and the graveyards near them are restless."
        ]
        atWar = [
            $"We are at war with {n}. There is nothing to negotiate with the dead."
            $"We are at war with {n}, and every man we lose to them becomes one of them."
        ]
        allied = [
            $"We are allied with {n}. The court does not discuss it at table."
            $"{N} are our allies, which is a sentence no court should ever have to write."
        ]
        revolt = null
    }
}

return { beast, dead }
