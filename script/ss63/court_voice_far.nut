// Faction voices, dismissive, annoyed, unfriendly and indifferent peoples: europa harad variags; adunaim svart duergar rhudaur; the Elves (galadhrim, eldar, silvan = Sindar, lindon, noldor); dunland, slave (rebels).
// Written as the Commonwealth court sees each people (spec docs/superpowers/specs/2026-11-25-court-voice-letters-design.md).
// letters_voice.nut merges this file into V. TEXT ONLY. Slots (every slot an array = a pool; voice(name, seed) draws one):
//   take(c) lose(c) last(c) rise(c): functions of a city/region name
//   war warOn ally up down slay fall end restored atWar allied: strings
//   atWar = how the court feels being at war with them, allied = being allied with them
//   revolt = [display name while revolting, ruler title with %S]: NOT a pool, keep as it is
// No em dashes. British spelling.

return {
    europa = {
        take = [
            @(c) $"Europa took {c} and declared it liberated, whatever its people thought about that."
            @(c) $"Europa has seized {c} and renamed its main square, which the chancery understands is how they govern."
            @(c) $"Europa has taken {c} and nailed a constitution to its gates. The court gives the constitution a year and the gates rather longer."
            @(c) $"Europa marched into {c} singing. The court has seen them march out of places singing, too."
        ]
        lose = [
            @(c) $"Europa lost {c} and called it another crime of the Eneidain, whoever had actually taken it."
            @(c) $"Europa has lost {c}. Holding things was never their strength; they prefer to proclaim them."
            @(c) $"Europa gave up {c} while its committee was still voting on whether to defend it."
            @(c) $"Europa has been thrown out of {c}, and its leaflets are already explaining why this was a victory."
        ]
        last = [
            @(c) $"Europa holds only {c}. Its pamphleteers are working through the night."
            @(c) $"Europa is down to {c}, which is about as much of a state as they have ever managed to keep."
            @(c) $"Only {c} is left to Europa, and its committees are still arguing over whose fault that is."
            @(c) $"All that remains of Europa is {c} and a great many speeches. The court has heard the speeches before."
        ]
        war = [
            "Europa has declared war and printed the reasons on ten thousand leaflets."
            "Europa has gone to war in the name of freedom. The court notes that they have never yet kept the freedom for long."
            "Europa has declared war from a balcony. The court would be more alarmed if their proclamations ever outlived the people making them."
            "Europa has declared war. The fighting is the easy part, by their record; it is the governing afterwards that always defeats them."
        ]
        warOn = [
            "Europa has called its people to the barricades, which they had kept ready."
            "Europa has been attacked and is building barricades, the one public work it always finishes."
            "War has come to Europa, and its committees have formed a committee to meet it."
            "Europa is under attack and has printed a call to arms. The court expects more leaflets than soldiers."
        ]
        ally = [
            "Europa signed in a public square, with a speech about freedom that ran past sunset."
            "Europa has sworn an alliance and published the treaty, with footnotes explaining why it is not a betrayal of the revolution."
            "Europa has signed a pact, after a vote, a recount and a walk-out."
            "Europa has found an ally. The ally will learn soon enough that gratitude is not among the revolution's principles."
        ]
        up = [
            "Europa has a grander title now, and is debating whether that is a betrayal of its principles."
            "Europa has risen in rank. The court gives the new title about as long as Europa's last state."
            "Europa has been raised in rank, and has already called a congress to rename it something less royal."
        ]
        down = [
            "Europa has lost rank and blames the Eneidain for it."
            "Europa has come down in the world, which is the direction the court always expected."
            "Europa has lost its grander title. Keeping things was never what the revolution was for."
        ]
        slay = [
            "Europa has liberated a whole people out of existence."
            "Europa has destroyed a whole people and called it the people's victory, without asking the people."
            "A whole people has been wiped out by Europa, which will no doubt publish a pamphlet explaining why they deserved it."
        ]
        fall = [
            "The last leaders of Europa went underground with their printing presses."
            "Europa has lost its state, as it does. Its leaders slipped away with the presses and the grievance, the parts they always keep."
            "Europa has fallen, again. The court expects the leaflets to keep coming regardless."
        ]
        end = [
            "Europa is finished. The presses have stopped."
            "Europa will not rise again. For a people who could never keep a state, they were remarkably persistent about losing one."
            "Europa is done for good. The barricades have been taken down for firewood."
        ]
        rise = [
            @(c) $"A provisional government of Europa has declared itself at {c}, and the barricades are going up."
            @(c) $"Europa has proclaimed itself again at {c}, with flags, speeches and the usual barricades. The court has seen this play before."
            @(c) $"The revolution is back at {c}. Europa has risen once more, which is the one thing it does reliably."
            @(c) $"Leaflets have flooded {c} overnight: Europa has risen there and means to be a state again, for a while."
        ]
        restored = [
            "The Provisional Government has become simply the government. Europa is a realm again."
            "Europa has a state again. The court is opening a book on how long it keeps it."
            "Europa has won itself a country back. Now comes the part it has never been good at."
        ]
        atWar = [
            "We are at war with Europa, and the court thinks it overdue: a lesson in statehood from people who have kept one."
            "We are at war with Europa. The chancery has stopped reading their pamphlets, which is a relief in itself."
            "We are at war with the self-appointed liberators of Europa, and nobody at court is losing sleep over it."
            "War with Europa at last. The court has wanted to answer their leaflets in a language they understand for some time."
        ]
        allied = [
            "Europa is our ally, for reasons of state. That they have so little state of their own is not our problem."
            "We are allied with Europa out of need, not affection. The chancery reads their treaty drafts with a sigh."
            "Europa stands with us, which the court accepts the way one accepts a wet summer."
            "Our allies of Europa remain loud, earnest and occasionally useful. The court is holding on to the useful part."
        ]
        revolt = ["Provisional Government of Europa", "Chairman %S"]
    }
    harad = {
        take = [
            @(c) $"The lords of Harad took {c} and had its markets open for trade before the blood was dry."
            @(c) $"Harad has taken {c}. The court assumes the price was agreed in advance."
            @(c) $"The desert fiefs have come out of the sand and taken {c}, and are already charging rent."
            @(c) $"Harad took {c} and brought the desert with it: sand in the streets and haggling at every gate."
        ]
        lose = [
            @(c) $"Harad gave up {c} after naming a price for it, which nobody paid."
            @(c) $"Harad has lost {c} and gone back to its sand, which nobody else wants."
            @(c) $"The fief-lords of Harad lost {c} and are arguing over whose fault it was, and what it cost."
            @(c) $"Harad has been put out of {c}. The court expects them to send a bill."
        ]
        last = [
            @(c) $"Harad has only {c} and its caravans. Its lords are reconsidering being left alone."
            @(c) $"Harad is down to {c} and a great deal of sand. The sand, at least, nobody will take from them."
            @(c) $"All that is left to Harad is {c}, and its merchants are pricing it very high."
            @(c) $"Harad holds only {c} now, and a desert behind it that the court would not take as a gift."
        ]
        war = [
            "Harad, which only wanted to be left alone, has declared war on someone who would not leave it so."
            "Harad has declared war. The court suspects a trade dispute that got out of hand."
            "The desert fiefs have gone to war, which for Harad means raising prices first and riders second."
            "Harad has declared war, after first checking what it would cost. The court gives them until the spice money runs low."
        ]
        warOn = [
            "The fiefs of Harad have closed their caravan roads and called out their riders."
            "War has come to Harad, and its lords are falling back into the desert, where nobody sensible follows."
            "Harad is under attack. Its fief-lords are counting their camels and their losses in the same ledger."
            "Harad has been dragged into a war it did not want. It will fight, and then it will send a bill."
        ]
        ally = [
            "Harad sealed the pact with a trade treaty three times the length of the alliance itself."
            "Harad has sworn an alliance, priced by the clause."
            "Harad has signed a pact, which its merchants will honour for exactly as long as it pays."
            "The desert fiefs have found an ally. The ally has found a trading partner, whether it wanted one or not."
        ]
        up = [
            "Harad's fiefs have risen in rank, and its merchants have raised their prices to match."
            "Harad has a grander title now. It is still a great deal of sand with a coastline."
            "Harad has risen in rank. The court supposes even the desert needs a title now and then."
        ]
        down = [
            "Harad has lost rank. Its merchants have lowered nothing."
            "Harad has come down in the world, which in a desert does not take long."
            "Harad has lost its grander title and is, the court gathers, trying to sell it back."
        ]
        slay = [
            "The riders of Harad have swept a whole people from the sands."
            "Harad has destroyed a whole people. The court did not know the desert had it in them."
            "A whole people is gone at the hands of Harad, whose merchants are already selling off what was left."
        ]
        fall = [
            "The last lords of Harad scattered their caravans across the desert and were not seen again."
            "Harad has fallen. The desert has taken its fief-lords back, and the court doubts the desert noticed."
            "Harad is broken, its lords fled into the dunes with whatever they could carry, which was mostly spice."
        ]
        end = [
            "Harad is no more. The spice roads have no masters now."
            "Harad is gone for good. The sand will cover the rest."
            "Harad will not rise again. The court will have to buy its pepper from someone else."
        ]
        rise = [
            @(c) $"The fief-lords of Harad have gathered their riders before {c} and sworn to take it back from the interlopers."
            @(c) $"Harad has come back out of the desert at {c}, with riders, banners and, the court expects, an invoice."
            @(c) $"The desert lords have risen again at {c}. Nobody at court knew they cared that much about anything but trade."
            @(c) $"Caravans have turned into war bands around {c}: Harad has risen to win its fiefs back."
        ]
        restored = [
            "The Free Fiefs have their markets back. Harad is a realm again, and open for business."
            "Harad has its coast and its sand again, and the court supposes someone has to own them."
            "Harad is a realm once more. Its first act was to raise the price of pepper."
        ]
        atWar = [
            "We are at war with Harad, and the court is not much troubled: desert lords fight hardest over prices."
            "We are at war with the desert fiefs of Harad. It is overdue, and it should be short."
            "War with Harad. The court has ordered fewer spices and more cavalry."
            "We are at war with Harad, which the court regards as a matter of keeping the sand in its place."
        ]
        allied = [
            "Harad is our ally, for whatever the desert is worth. The chancery checks every clause twice."
            "We are allied with Harad out of need. Their friendship is sincere right up to the invoice."
            "Our allies of Harad remain what they are: merchants with riders. The court needs the riders."
            "Harad stands with us, at a price. The treasury pays it without enthusiasm."
        ]
        revolt = ["Free Fiefs of Harad", "Fief-Captain %S"]
    }
    variags = {
        take = [
            @(c) $"The Variags rode into {c} at a gallop and had sold half of it before the dust settled."
            @(c) $"Some horsemen from Khand have taken {c}. The court expects they will grow bored of walls soon enough."
            @(c) $"The Variags have taken {c} and pitched their tents in its square, having no clear idea what houses are for."
            @(c) $"The Variags took {c}, and the court is told they mostly took its horses."
        ]
        lose = [
            @(c) $"The Variags lost {c} and rode back to the steppe, which they never liked leaving anyway."
            @(c) $"The Variags have lost {c}. Nomads are not known for holding things, and they did not start now."
            @(c) $"The Variags were driven out of {c} and did not look back. There is always more steppe."
            @(c) $"The Variags have given up {c}. The court doubts they ever learned what it was called."
        ]
        last = [
            @(c) $"The Variags hold only {c}. The steppe behind it is still theirs to ride."
            @(c) $"The Variags are down to {c} and their horses. The court is not sure which they value more."
            @(c) $"The Variags have one town left, {c}, which is one more than a nomad needs."
            @(c) $"Only {c} is left to the Variags, and they will likely trade it for a good horse."
        ]
        war = [
            "The Variags have gone to war, and the steppe is shaking under their horses."
            "The Variags have declared war. The court assumes someone had better grazing."
            "Some nomads from Khand have declared war. It will be fast, loud and over by winter."
            "The Variags have ridden off to war, which for a nomad is much the same as riding anywhere else."
        ]
        warOn = [
            "The Variags have gathered their horse clans. The open steppe is no place to meet them."
            "The Variags have been attacked and have struck their tents. They will be somewhere else by morning."
            "War has come to the Variags, who have answered it the only way they know: by riding in circles around it."
            "The horse clans of Khand are mustering. The court advises whoever attacked them to bring walls."
        ]
        ally = [
            "The Variags swore an oath on a horse's bridle, which they say is worth more than any king's word."
            "The Variags have sworn an alliance, and will treat their new friend as a market, as they treat everyone."
            "The Variags have made a pact. The court gives it until the grass runs out."
            "Some nomads have sworn an oath at the edge of the steppe. The court will believe it if they are still there in spring."
        ]
        up = [
            "The Variags have taken a grander title, and their riders have carried the news across the steppe."
            "The Variags have risen in rank. It is still a title for a great many tents."
            "The Variags have a higher title now. The court wonders where they will keep it."
        ]
        down = [
            "The Variags have lost rank. Their horse lords blame the town-dwellers."
            "The Variags have come down in the world, though on the steppe it is hard to tell."
            "The Variags have lost their grander title. Their horses did not notice, and neither did the court."
        ]
        slay = [
            "The Variags have destroyed a whole people and scattered what was left across the steppe."
            "A whole people has been ridden down by the Variags. The court did not think nomads had the patience."
            "The Variags have wiped out a whole people and, the court is told, sold off its herds by evening."
        ]
        fall = [
            "The last Variag riders scattered into the steppe and were not seen again."
            "The Variags are broken, their clans gone into the grass. Nomads are hard to kill and easy to forget."
            "The Variags have fallen. The steppe has swallowed what was left of them, as it does."
        ]
        end = [
            "The Variags are gone. The steppe of Khand belongs to the wind."
            "The Variags will not ride again. The court marks it, briefly."
            "The horse clans are finished for good. Khand has its grass and no one left to argue over it."
        ]
        rise = [
            @(c) $"The Variags have ridden out of the steppe again and stand before {c}."
            @(c) $"The horse clans of Khand have gathered once more and are circling {c}."
            @(c) $"The Variags are back at {c}, as nomads always come back to good grazing."
            @(c) $"Dust on the steppe around {c}: the Variags have risen to win back their lands."
        ]
        restored = [
            "The Variags have their steppe again, and the horse clans are riding."
            "The Variags are a realm once more, for whatever that means to people who live in tents."
            "The horse clans have won Khand back. The chancery has updated its maps, in pencil."
        ]
        atWar = [
            "We are at war with the Variags. Some nomads needed reminding where the steppe ends, and it is overdue."
            "We are at war with the Variags of Khand, and the court sleeps soundly."
            "War with the Variags. The court has asked our cavalry to teach them something about horses."
            "We are at war with the Variags, which the court considers less a war than a correction."
        ]
        allied = [
            "The Variags are our allies, for now. Nomads keep oaths the way they keep camps."
            "We are allied with the Variags out of need. The court counts their horses and trusts nothing else."
            "Our allies of Khand ride well and promise freely. The court needs the first and ignores the second."
            "The Variags stand with us. The court has not yet worked out what they want for it, but it will be something."
        ]
        revolt = ["Horse Clans of Khand", "Horse Lord %S"]
    }
    adunaim = {
        take = [
            @(c) $"The Adunaim took {c} and put its people in chains before they had stopped running."
            @(c) $"The Adunaim have taken {c}. Every man there who would not kneel is dead or in irons, as is their custom."
            @(c) $"The Adunaim have hung their banners over {c}: the same banners that drove the Eneidain into the sea. The court has not forgotten."
            @(c) $"The Adunaim seized {c}, and the court is sick of writing sentences that begin like that."
        ]
        lose = [
            @(c) $"The Adunaim lost {c}, and their lords are already deciding which of their slaves to punish for it."
            @(c) $"The Adunaim have lost {c}. The court raised a glass, and then another."
            @(c) $"The Adunaim were thrown out of {c}. Good riddance, and may it happen everywhere they stand."
            @(c) $"The Adunaim have been driven from {c}, and its people have taken off their chains. The court could not be happier."
        ]
        last = [
            @(c) $"The Adunaim hold only {c}. Their slaves are watching their masters very closely."
            @(c) $"The Adunaim are down to {c}. The court finds it hard to feel anything but impatience for the rest."
            @(c) $"Only {c} is left to the Adunaim. Let them learn what the Eneidain learned: what it is to have nowhere to go."
            @(c) $"The Adunaim have one city left, {c}, and the court hopes they enjoy it while it lasts."
        ]
        war = [
            "The Adunaim have declared war and sent their slavers ahead of their armies."
            "The Adunaim have declared war. Of course they have: conquest is the only trade they ever learned."
            "The bloody Adunaim have declared war again. The court has run out of polite words for them."
            "The Adunaim have gone to war, looking for more people to put on their knees."
        ]
        warOn = [
            "The Adunaim have armed their overseers and chained their slaves to the oars."
            "The Adunaim are under attack, and the court wishes the attackers every success."
            "War has come to the Adunaim at last. Let them find out what it is to be driven out."
            "The Adunaim have been attacked and are whipping their levies into line. The court hopes the whips break first."
        ]
        ally = [
            "The Adunaim sealed the pact with a gift of slaves, which says everything about the pact."
            "The Adunaim have sworn an alliance. Their new friends will learn what an Adunaic oath is worth: whatever suits the Adunaim."
            "The Adunaim have found an ally. The court pities it."
            "The Adunaim have signed a pact and sent chains as a token of friendship. Someone should tell them how that looks."
        ]
        up = [
            "The Adunaim have risen in rank, and more chains have been ordered."
            "The Adunaim have a grander title now. The court can think of a few titles for them, none fit to print."
            "The Adunaim have been raised in rank. Every step up for them is a step on someone's neck."
        ]
        down = [
            "The Adunaim have lost rank, and their slaves have noticed."
            "The Adunaim have come down in the world. The court hopes it is a long way down."
            "The Adunaim have lost their grander title. Good."
        ]
        slay = [
            "The Adunaim have broken a whole people and sold what was left."
            "The Adunaim have destroyed a whole people, as they once meant to destroy the Eneidain. The court will remember this."
            "A whole people has been wiped out by the Adunaim, who will call it order. It was murder."
        ]
        fall = [
            "The last lords of the Adunaim fled to their ships, and their slaves did not row them far."
            "The Adunaim have fallen. The court is happy to report it, and would happily report it again."
            "The Adunaim are broken, their chains cut and their lords fled. May they find out what exile tastes like."
        ]
        end = [
            "The Adunaim are gone, and their chains are rusting."
            "The Adunaim are finished for good. The court has asked the chaplains for a Te Deum, and meant it."
            "The Adunaim will not come back. The Eneidain have waited a very long time to hear that."
        ]
        rise = [
            @(c) $"A usurper of the old Adunaic line has come before {c} with an army of the faithful and a great many chains."
            @(c) $"The Adunaim have risen again at {c}, damn them, with whips in one hand and banners in the other."
            @(c) $"The Adunaim are back before {c}, looking to put the whole country on its knees again."
            @(c) $"Overseers and slavers are massing at {c}: the Adunaim have risen to take back what they stole the first time."
        ]
        restored = [
            "The Usurper has made himself legitimate the usual way. The Adunaim are a realm again."
            "The Adunaim have their empire back. The court is anything but delighted."
            "The Adunaim rule again, and somewhere the chain-makers are working double shifts."
        ]
        atWar = [
            "We are at war with the Adunaim, and the court is glad of it: this one is owed, on behalf of every Eneidain they drove into the sea."
            "We are at war with the Adunaim. Overdue, and long overdue."
            "War with the Adunaim at last. The court has wanted a word with these slavers since the day it first heard of them."
            "We are at war with the Adunaim, and nobody at court has asked for peace terms, or will."
        ]
        allied = [
            "The Adunaim are our allies. The court holds its nose and signs, and the Eneidain will not thank us for it."
            "We are allied with the Adunaim out of hard necessity. The chancery would like it noted that nobody enjoyed the signing."
            "Our allies of Adunaim remain slavers with good manners. The court needs them, for now, and says so through its teeth."
            "The Adunaim stand with us, and the court cannot look Gondor in the eye about it."
        ]
        revolt = ["Usurper Dominion of Adunaim", "Usurper %S"]
    }
    svart = {
        take = [
            @(c) $"The Svartalfar came up out of the ground beneath {c} and took it from below."
            @(c) $"The Svartalfar have taken {c}. They were rude about it, as they are about everything."
            @(c) $"The Svartalfar took {c} and turned its people out without a word. The court did not expect a word."
            @(c) $"The Svartalfar have seized {c} and are already digging under it, which nobody asked them to do."
        ]
        lose = [
            @(c) $"The Svartalfar sank back into the earth under {c} and left the surface to whoever wanted it."
            @(c) $"The Svartalfar have lost {c}. The court is not sorry, and nor, it seems, are they."
            @(c) $"The Svartalfar were driven out of {c} and left behind a great many holes."
            @(c) $"The Svartalfar gave up {c} with a scowl, which is how they do everything."
        ]
        last = [
            @(c) $"The Svartalfar have only {c} above ground. Nobody knows how much they hold below."
            @(c) $"The Svartalfar are down to {c}, and are taking it as badly as they take everything."
            @(c) $"Only {c} is left to the Svartalfar. The court expects them to dig in, literally."
            @(c) $"The Svartalfar hold one city, {c}, and scowl at the rest of the world from it."
        ]
        war = [
            "The Svartalfar have declared war by collapsing a mine under their enemy's border."
            "The Svartalfar have declared war. The court is unsurprised: they were never going to make friends."
            "The Svartalfar have gone to war, grimly, with the same bad temper they bring to peace."
            "The Svartalfar have declared war, with no reason given and none expected."
        ]
        warOn = [
            "The Svartalfar have gone underground, which means they could be anywhere."
            "War has come to the Svartalfar. They have shut their gates and are sulking behind them with axes."
            "The Svartalfar have been attacked. The court will not pretend to be upset."
            "The Svartalfar are under attack and have started tunnelling toward whoever did it."
        ]
        ally = [
            "The Svartalfar swore in the dark, and the oath was sealed with something nobody would describe."
            "The Svartalfar have sworn an alliance. Their allies will find them as warm as a cellar."
            "The Svartalfar have made a pact, and complained about the terms after signing them."
            "The Svartalfar have found an ally. The court wishes it patience."
        ]
        up = [
            "The Svartalfar have taken a grander title, and grander tunnels to go with it."
            "The Svartalfar have risen in rank and are, if anything, more unbearable for it."
            "The Svartalfar have a higher title. The chancery will use it when it must."
        ]
        down = [
            "The Svartalfar have lost rank. The tunnels go on regardless."
            "The Svartalfar have come down in the world, though underground it is hard to tell."
            "The Svartalfar have lost their grander title. The court has not sent condolences."
        ]
        slay = [
            "The Svartalfar have dragged a whole people down into the dark."
            "The Svartalfar have destroyed a whole people, without a word of explanation to anyone."
            "A whole people has been wiped out by the Svartalfar. Our friends of Norgebor are ashamed to share a word for them."
        ]
        fall = [
            "The last Svartalfar went down into the deep places and collapsed the way behind them."
            "The Svartalfar have been broken. The court suspects they are still down there somewhere, scowling."
            "The Svartalfar have fallen. The surface is a little friendlier for it."
        ]
        end = [
            "The Svartalfar are gone. The deep places are silent."
            "The Svartalfar will not come back up. The court has no plans to go down after them."
            "The Svartalfar are finished for good, and the miners of Numerica can breathe again."
        ]
        rise = [
            @(c) $"The ground around {c} is shaking. The Svartalfar are coming up out of the deep again."
            @(c) $"The Svartalfar have dug their way back to {c}, as bad-tempered as ever."
            @(c) $"Shafts have opened around {c}, and the Svartalfar are climbing out of them in arms."
            @(c) $"The Svartalfar have risen at {c} to take back their holds. The court had hoped they would stay down."
        ]
        restored = [
            "The Deep Uprising has taken the surface back. The Svartalfar are a realm again."
            "The Svartalfar have their holds again, and the court has its old headache back."
            "The Svartalfar are a realm once more, and no more pleasant for it."
        ]
        atWar = [
            "We are at war with the Svartalfar. They were never going to be friends, and the court is glad to stop pretending."
            "We are at war with the Svartalfar, and it is overdue: their manners alone were a provocation."
            "War with the Svartalfar. Our sappers have been told to dig deeper than theirs."
            "We are at war with the Svartalfar, and our friends among the Dwarves have not asked us to stop."
        ]
        allied = [
            "The Svartalfar are our allies, which the court tolerates because it must."
            "We are allied with the Svartalfar out of need. Their envoys still have not learned to say good morning."
            "Our allies of the deep are as surly as ever. The court needs their axes, not their company."
            "The Svartalfar stand with us, grudgingly, and the court stands with them the same way."
        ]
        revolt = ["Deep Uprising of the Svartalfar", "Deep-Tyrant %S"]
    }
    duergar = {
        take = [
            @(c) $"The Dourhands took {c} and counted every coin in it twice before they let anyone leave."
            @(c) $"The Dourhands have taken {c}, and the court assumes someone paid them to."
            @(c) $"The Dourhands seized {c} and sent its people the bill for the siege."
            @(c) $"The Dourhands have taken {c} and begun an inventory. The dead are listed under losses."
        ]
        lose = [
            @(c) $"The Dourhands lost {c}, and they have written down the name of every man who took it."
            @(c) $"The Dourhands have lost {c} and are working out what it cost them, to the last copper."
            @(c) $"The Dourhands were driven out of {c}. The court expects a claim for damages."
            @(c) $"The Dourhands gave up {c} once holding it stopped paying."
        ]
        last = [
            @(c) $"The Dourhands hold only {c}. They have sealed its gates and are waiting."
            @(c) $"The Dourhands are down to {c}, and have no doubt raised their rates."
            @(c) $"Only {c} is left to the Dourhands. They will sell it dearly, one way or another."
            @(c) $"The Dourhands have one city left, {c}, and a ledger full of grudges."
        ]
        war = [
            "The Dourhands have declared war, after working out exactly what it will cost and what it will pay."
            "The Dourhands have gone to war. Somebody, somewhere, is paying for it."
            "The Dourhands have declared war and handed their enemy an itemised list of reasons."
            "The Dourhands have declared war. The court assumes the money was good."
        ]
        warOn = [
            "The Dourhands have closed their mountain gates and taken down their axes."
            "War has come to the Dourhands, who have opened a ledger for it."
            "The Dourhands are under attack and have begun reckoning what they will charge for it afterwards."
            "The Dourhands have been attacked. The court is in no hurry to help, and they would bill us for it anyway."
        ]
        ally = [
            "The Dourhands swore an oath of iron, with every clause written down and every price agreed."
            "The Dourhands have sworn an alliance, payable in advance."
            "The Dourhands have signed a pact. Their loyalty runs exactly as far as the payments."
            "The Dourhands have found an ally, and sent it an invoice the same day."
        ]
        up = [
            "The Dourhands have taken a higher title. They paid for it, and they want everyone to know."
            "The Dourhands have risen in rank, and have already worked out what it is worth."
            "The Dourhands have a grander title now. They will charge more for it."
        ]
        down = [
            "The Dourhands have lost rank and are already working out how to buy it back."
            "The Dourhands have come down in the world, and want to know who will pay for it."
            "The Dourhands have lost their grander title. The treasury did not offer to cover the loss."
        ]
        slay = [
            "The Dourhands have destroyed a whole people and are tallying what it left behind."
            "The Dourhands have wiped out a whole people, at a price, the court is sure."
            "A whole people is gone at the hands of the Dourhands. Somewhere there is a receipt."
        ]
        fall = [
            "The last of the Dourhands sealed their halls from the inside."
            "The Dourhands have fallen, and the court notes that their ledgers went into hiding with them."
            "The Dourhands are broken. Nobody they ever worked for is coming to help."
        ]
        end = [
            "The Dourhands are gone. Their halls are dark."
            "The Dourhands will not come back. Their debts, the court supposes, are forgiven."
            "The Dourhands are finished for good, and their last account is closed."
        ]
        rise = [
            @(c) $"The Dourhands have come out of their mountains again and stand before {c}."
            @(c) $"The Dourhands are back at {c}, with axes and a list of what they are owed."
            @(c) $"The Dourhand clans have marched on {c} to take back their halls, and to collect."
            @(c) $"The Dourhands have risen at {c}. The court suspects someone is paying them, even now."
        ]
        restored = [
            "The Dourhands hold their halls again, and their ledgers are open."
            "The Dourhands are a realm once more, and open for hire."
            "The Dourhands have their mountains back. The treasury is braced for the bill."
        ]
        atWar = [
            "We are at war with the Dourhands, and the court finds it overdue: they have sold their axes to our enemies for long enough."
            "We are at war with the Dourhands. The chancery has stopped answering their invoices."
            "War with the Dourhands. Let them count this."
            "We are at war with the Dourhands, and nobody at court will pay a copper to end it."
        ]
        allied = [
            "The Dourhands are our allies, at a rate the treasury disputes. The court pays because it must."
            "We are allied with the Dourhands out of need. They count our coin, and the court counts their axes."
            "Our allies of the mountains want paying, as ever. The court pays and grumbles."
            "The Dourhands stand with us, for exactly as long as the money lasts."
        ]
        revolt = ["Dourhand Clans", "Clan Lord %S"]
    }
    sudmerigo = {
        take = [
            @(c) $"Sudmerigo took {c} with elves, orcs and dwarves in one battle line. The court is trying to picture it."
            @(c) $"The Crown of Sudmerigo has taken {c} and offered land there to whoever needs it."
            @(c) $"{c} has gone to Sudmerigo. Nobody who lived there has been asked to leave."
        ]
        lose = [
            @(c) $"Sudmerigo lost {c}. Its people packed quickly, having done it before."
            @(c) $"The Crown of Sudmerigo has lost {c}, and its refugees are refugees again."
            @(c) $"{c} is lost to Sudmerigo. The orcs held the rear, by all accounts, and held it well."
        ]
        last = [
            @(c) $"The Crown of Sudmerigo holds only {c}. There is nowhere further along the coast to go."
            @(c) $"Only {c} is left to Sudmerigo, and four peoples are standing on one wall."
            @(c) $"Sudmerigo is down to {c}. The court wonders which of its peoples will be the last to leave."
        ]
        war = [
            "Sudmerigo has gone to war, and its king gave the order in four languages."
            "The Crown of Sudmerigo has declared war. It does not do so often."
            "Sudmerigo is at war. Its orcs have asked for their wages in advance."
        ]
        warOn = [
            "Sudmerigo is under attack, and its people have nowhere else to run to."
            "War has come to the coast of Sudmerigo. The dwarves there have started on the walls."
            "Somebody has made war on Sudmerigo. Its peoples quarrel among themselves, but not this week."
        ]
        ally = [
            "Sudmerigo has sworn an alliance. The envoys were an elf and an orc, and they arrived in the same boat."
            "The Crown of Sudmerigo has found an ally, and gave a feast with four kinds of cooking."
            "Sudmerigo has put its seal to an alliance, and it has a name for keeping its word to strangers."
        ]
        up = [
            "Sudmerigo has risen in rank. More boats are already on their way to it."
            "The Crown of Sudmerigo stands higher this year than anyone expected of it."
            "Sudmerigo has grown in standing, with its orcs paying taxes and its elves complaining about them."
        ]
        down = [
            "Sudmerigo has lost rank. Its king has sold the silver, and kept the bread going out."
            "The Crown of Sudmerigo has come down a step. The court takes no view on it."
            "Sudmerigo has slipped in standing, though its gates are still open."
        ]
        slay = [
            "Sudmerigo has ended a whole people. The court wonders if any of them were offered land first."
            "The Crown of Sudmerigo has destroyed a realm, and taken in what was left of it."
            "Sudmerigo has wiped a people from the map. Those who know what that is like did not celebrate."
        ]
        fall = [
            "Sudmerigo has fallen, and its peoples are on the roads again."
            "The Crown of Sudmerigo has lost its last town. The household troops did not leave it."
            "Sudmerigo is gone from its coast. Elves, orcs and dwarves went down to the boats together."
        ]
        end = [
            "The Crown of Sudmerigo is ended. There is one door fewer to knock on."
            "Sudmerigo is no more. The court had only just got used to it."
            "Sudmerigo is finished for good, and four peoples have lost the same home."
        ]
        rise = [
            @(c) $"The scattered peoples of Sudmerigo have gathered at {c} and raised the old banner."
            @(c) $"Sudmerigo is rising at {c}. An elf, an orc and a dwarf are said to be leading it, and arguing."
            @(c) $"Men of Sudmerigo have come ashore at {c} with everyone they could find."
        ]
        restored = [
            "The Crown of Sudmerigo is restored, and its gates are open again."
            "Sudmerigo has its coast back, and its peoples have come back to it."
            "Sudmerigo stands again. The court admits that it had not expected to write that."
        ]
        atWar = [
            "We are at war with Sudmerigo, which is a long way to go for a quarrel."
            "The war with Sudmerigo goes on. Our soldiers report being shot at by elves and charged by orcs in one afternoon."
            "We are fighting the Crown of Sudmerigo. The court would settle for a sensible peace."
        ]
        allied = [
            "Sudmerigo is our ally, and the court is learning to seat orcs at dinner."
            "We are sworn to the Crown of Sudmerigo. It has asked us for little, and sent what it promised."
            "Our alliance with Sudmerigo holds. Its envoys disagree about everything except that."
        ]
        revolt = ["Loose Companies of Sudmerigo", "Captain %S"]
    }
    rhudaur = {
        take = [
            @(c) $"Rhudaur took {c} and left nothing standing that could be used against them."
            @(c) $"The Hillmen of Rhudaur have taken {c}, as if Europe were theirs to walk into. It is not."
            @(c) $"Rhudaur has seized {c}. Generations in a mountain valley, and the first thing they do on coming down is help themselves to Europe."
            @(c) $"The hillmen have come down and taken {c}. The court did not invite them, and nobody else did either."
        ]
        lose = [
            @(c) $"The Rhudaur lost {c} and went back up the valleys, burning everything behind them."
            @(c) $"Rhudaur has been thrown out of {c}. The court calls that good manners, at last."
            @(c) $"The hillmen of Rhudaur have lost {c}. Europe is taking itself back, one town at a time."
            @(c) $"Rhudaur gave up {c}, and the court would like the rest back as well."
        ]
        last = [
            @(c) $"Rhudaur holds only {c}. Its hillmen are fighting for every stone."
            @(c) $"Rhudaur is down to {c}. They should have stayed in their valleys."
            @(c) $"Only {c} is left to Rhudaur, and the court hopes they are starting to see that Europe was never theirs to take."
            @(c) $"The Hillmen of Rhudaur have one town left, {c}. The mountains are still open, if they want them."
        ]
        war = [
            "Rhudaur has declared war, though nobody remembers it ever being at peace."
            "Rhudaur has declared war. Of course it has: it came down from the hills to fight every people in Europe, and it is working through the list."
            "The hillmen of Rhudaur have gone to war again, over lands that were never theirs."
            "Rhudaur has declared war on yet another people of Europe. The cheek of it is almost impressive."
        ]
        warOn = [
            "Rhudaur's hillmen are coming down the valleys, and every town at their mouths is barring its gates."
            "Rhudaur is under attack, and the court thinks they had it coming."
            "War has come to Rhudaur. Europe is answering back."
            "The hillmen of Rhudaur have been attacked and are falling back up their valleys, burning as they go."
        ]
        ally = [
            "Rhudaur swore an oath, which surprised everyone, Rhudaur most of all."
            "Rhudaur has sworn an alliance. The court wonders how long before they raid their new friends."
            "The hillmen of Rhudaur have made a pact, and kept their axes in their hands while signing it."
            "Rhudaur has found an ally, which the court had not believed possible."
        ]
        up = [
            "Rhudaur has taken a grander title, and its hillmen have found new things to burn in its honour."
            "Rhudaur has risen in rank, on lands it took from Europe. The court is not impressed."
            "Rhudaur has a higher title now. A crown on a raider is still a raider."
        ]
        down = [
            "Rhudaur has lost rank. Its hillmen did not notice."
            "Rhudaur has come down in the world, and the court hopes it keeps going, all the way back up its valleys."
            "Rhudaur has lost its grander title. Europe is not done with them yet."
        ]
        slay = [
            "Rhudaur has wiped out a whole people, as it always said it would."
            "Rhudaur has destroyed a whole people of Europe. Uninvited guests rarely leave the house standing."
            "A whole people has been wiped out by Rhudaur. The court will not forget whose land it was."
        ]
        fall = [
            "The last hillmen of Rhudaur were driven back into the valleys, and the snow closed over them."
            "Rhudaur has been broken and chased back into its mountains, which is where it belonged."
            "Rhudaur has fallen. Europe has shown its visitors the door."
        ]
        end = [
            "Rhudaur is finished. The mountain valleys are quiet."
            "Rhudaur will not come down again. The valleys can keep them."
            "Rhudaur is gone for good. Europe has had the last word."
        ]
        rise = [
            @(c) $"The hillmen of Rhudaur have come down the valleys again and stand before {c}."
            @(c) $"Rhudaur is back at {c}, axes out, as if they had any right to it."
            @(c) $"The hillmen have risen again at {c}. The court is running out of patience with uninvited guests."
            @(c) $"Smoke over {c}: Rhudaur has come down once more to take what is not theirs."
        ]
        restored = [
            "Rhudaur holds the valley towns again, and the mountains behind them."
            "Rhudaur has its stolen towns back. The court calls them stolen, and will go on doing so."
            "Rhudaur is a realm again, on European soil nobody gave it."
        ]
        atWar = [
            "We are at war with Rhudaur. They walked into Europe as if it were theirs, and the court is glad to explain otherwise."
            "We are at war with the hillmen of Rhudaur, and it is overdue."
            "War with Rhudaur. The court takes this one personally: this is our Europe."
            "We are at war with Rhudaur, and the Crown means to send them back up their valleys."
        ]
        allied = [
            "Rhudaur is our ally, for now. The court has not forgiven them for marching into Europe, and does not intend to."
            "We are allied with Rhudaur out of need. The court would rather it were otherwise."
            "Our allies of Rhudaur still behave as though Europe belongs to them. The court bites its tongue, for now."
            "Rhudaur stands with us, axes and all. The court counts the towns they took and says nothing."
        ]
        revolt = ["Hillmen of Rhudaur", "Chieftain %S"]
    }
    galadhrim = {
        take = [
            @(c) $"The Galadhrim took {c} without raising their voices, and by evening there were lamps in its trees."
            @(c) $"The Galadhrim have taken {c}. Its people say their new masters look through them rather than at them."
            @(c) $"The Galadhrim have seized {c} and are planting trees in its streets. The court does not pretend to understand them."
            @(c) $"The Galadhrim took {c} in their unhurried way, as if the town had always been theirs and Men had only borrowed it."
        ]
        lose = [
            @(c) $"The Galadhrim withdrew from {c} under the trees and were gone before the gates were forced."
            @(c) $"The Galadhrim have lost {c}. They will call it a withdrawal, and look at us like children for calling it a defeat."
            @(c) $"The Galadhrim have been driven from {c}, and the court has managed not to grieve."
            @(c) $"The Galadhrim gave up {c} and left only lamps in the trees, which the townsfolk are taking down."
        ]
        last = [
            @(c) $"The Galadhrim hold only {c}. They have survived worse, they say, and remember most of it."
            @(c) $"The Galadhrim are down to {c}, and still talk as if they had all the time in the world."
            @(c) $"Only {c} is left to the Galadhrim. They do not seem worried. Elves never do, which is part of the problem."
            @(c) $"The Galadhrim have one city left, {c}, and no less condescension than before."
        ]
        war = [
            "The Galadhrim have declared war, and their archers have vanished into the woods to wait."
            "The Galadhrim have gone to war, for reasons no Man could follow."
            "The Galadhrim have declared war. They decided on it, the court gathers, some years ago."
            "The Galadhrim have declared war in a tongue nobody at court speaks, and in a tone nobody liked."
        ]
        warOn = [
            "The Galadhrim have gone silent in their forests, which their enemies have learned to fear."
            "The Galadhrim are under attack and have drawn back under their trees to wait."
            "War has come to the Galadhrim. The court finds it hard to be sorry."
            "The Galadhrim have been attacked and answer it as Elves do, slowly and without a word."
        ]
        ally = [
            "The Galadhrim swore under their great trees, and gave a gift of cloaks no eye can follow in a wood."
            "The Galadhrim have sworn an alliance, and treated their new ally to a long silence."
            "The Galadhrim have made a pact, written in their own tongue, which nobody else can read."
            "The Galadhrim have found an ally, and will spend a century explaining to it how to behave."
        ]
        up = [
            "The Galadhrim have taken a higher title. They consider it overdue by several centuries."
            "The Galadhrim have risen in rank, and will be insufferable about it."
            "The Galadhrim have a grander title now. They behave as if they always had one."
        ]
        down = [
            "The Galadhrim have lost rank. They will outlive whoever took it from them."
            "The Galadhrim have come down in the world, and claim not to have noticed."
            "The Galadhrim have lost their grander title. The court has not lost sleep."
        ]
        slay = [
            "The Galadhrim have unmade a whole people, quietly and without hurry."
            "The Galadhrim have destroyed a whole people and did not, the court is told, even raise their voices."
            "A whole people has been wiped out by the Galadhrim. Elves do not grieve for the peoples of this world."
        ]
        fall = [
            "The last Galadhrim walked away into the west, and the lamps in their trees went out."
            "The Galadhrim have fallen and melted into the woods. The court does not expect to have seen the last of them."
            "The Galadhrim are broken. Their trees are still standing, and so, the court suspects, are a good many of them."
        ]
        end = [
            "The Galadhrim are gone, and with them the light under their trees."
            "The Galadhrim will not return. The court finds it strange to feel nothing at all."
            "The Galadhrim are finished for good. Their trees belong to Men now."
        ]
        rise = [
            @(c) $"The Galadhrim have come back from exile and stand before {c}, as quietly as they left."
            @(c) $"The Galadhrim have stepped out of the woods around {c}, as if they had never been away."
            @(c) $"Lamps have been seen in the trees around {c}: the Galadhrim have risen to take their realm back."
            @(c) $"The Galadhrim are at {c} again, cold, unhurried and in arms."
        ]
        restored = [
            "The Exiled Court has its woods and its halls again. The Galadhrim are a realm once more."
            "The Galadhrim have their trees back, and their airs with them."
            "The Galadhrim are a realm again. They seem to think it was inevitable."
        ]
        atWar = [
            "We are at war with the Galadhrim, and the court thinks it overdue: they have looked down on us for long enough."
            "We are at war with the Galadhrim, strangers to this world and to us. The court will not miss their condescension."
            "War with the Galadhrim. Our foresters have been told to bring axes."
            "We are at war with the Galadhrim, and nobody at court understands them well enough to regret it."
        ]
        allied = [
            "The Galadhrim are our allies, for reasons of state. The court still cannot tell what they are thinking."
            "We are allied with the Galadhrim out of need. Their envoys treat ours like clever children."
            "Our allies under the trees remain cold, strange and useful. The court will settle for useful."
            "The Galadhrim stand with us, and the court does its best not to mind the way they look at us."
        ]
        revolt = ["Exiled Court of the Galadhrim", "Exile-Lord %S"]
    }
    eldar = {
        take = [
            @(c) $"The Eldar took {c} as if reclaiming a garden that had been let go wild."
            @(c) $"The Eldar have taken {c}, and its people say the Elves walk the streets as though Men were furniture."
            @(c) $"The Eldar have seized {c}. They will sing about it for a century, in a language nobody else cares to learn."
            @(c) $"The Eldar took {c} and posted tall, silent strangers on every gate. The townsfolk are not reassured."
        ]
        lose = [
            @(c) $"The Eldar withdrew from {c} in silence, still haunted by the war they fled in Numerica."
            @(c) $"The Eldar have lost {c}. They will mourn it at length, as they mourn everything."
            @(c) $"The Eldar were driven from {c}. The court notes it without tears."
            @(c) $"The Eldar gave up {c} and drew back into their own woods, singing something sad."
        ]
        last = [
            @(c) $"The Eldar have only {c}. They have been the last of something before."
            @(c) $"The Eldar are down to {c}, and are already composing the lament."
            @(c) $"Only {c} is left to the Eldar. The court expects a great deal of mourning and very little explanation."
            @(c) $"The Eldar hold one city now, {c}, and look out from it at a world they never cared to understand."
        ]
        war = [
            "The Eldar have gone to war, and the old songs of the Elven War are being sung again."
            "The Eldar have declared war. Europe remembers the last time they did that."
            "The Eldar have declared war, gravely, with a song that explains it to nobody."
            "The Eldar have gone to war again. The court hopes someone has learned their language this time."
        ]
        warOn = [
            "The Eldar have withdrawn into their woods, which is never a good sign for whoever follows them in."
            "The Eldar are under attack, and mourning it in advance."
            "War has come to the Eldar. The court is not rushing to their side."
            "The Eldar have been attacked and have closed ranks, as they once did against the Yrch."
        ]
        ally = [
            "The Eldar swore under the stars, with a song longer than most of our histories."
            "The Eldar have sworn an alliance, and expect their ally to be grateful."
            "The Eldar have made a pact. They were polite, distant and faintly sorrowful about it."
            "The Eldar have found an ally. The court hopes it enjoys long silences."
        ]
        up = [
            "The Eldar have taken a grander title. Their poets are already lengthening it."
            "The Eldar have risen in rank, and treat it as the world finally catching up with them."
            "The Eldar have a higher title now. They wear it like a mourning cloak."
        ]
        down = [
            "The Eldar have lost rank, and say that titles are a thing of Men."
            "The Eldar have come down in the world, and have written a lament about it."
            "The Eldar have lost their grander title. The court has not written a lament."
        ]
        slay = [
            "The Eldar have ended a whole people with the grief of those who know what it means."
            "The Eldar have destroyed a whole people, and will mourn it beautifully. The dead will not hear it."
            "A whole people has been wiped out by the Eldar, with great sorrow, the court is told, and great thoroughness."
        ]
        fall = [
            "The last of the Eldar boarded their white ships and left these shores."
            "The Eldar have fallen, and their noble houses have scattered into the woods of their homeland. The court expects them back, mourning."
            "The Eldar are broken. The court notes it, and finds it has nothing to add."
        ]
        end = [
            "The Eldar are gone. Their songs will be sung by no one."
            "The Eldar will not return. They came from another world, and this one is done with them."
            "The Eldar are finished for good. Their woods are quiet, and the court is not sure it minds."
        ]
        rise = [
            @(c) $"A host of the Eldar has come out of the woods around {c}, singing the war-songs of their exile."
            @(c) $"The Eldar have risen again at {c}, in fine armour and with a long grievance."
            @(c) $"The Eldar are back before {c}: tall, grim and singing, as ever."
            @(c) $"Elven banners have been raised around {c}. The Eldar mean to have their realm back."
        ]
        restored = [
            "The Remnant Host is a remnant no longer. The Eldar have a realm again, and a great deal to sing about."
            "The Eldar are a realm once more, and already mourning the years they lost."
            "The Eldar have won their homeland back. The court suspects there will be songs."
        ]
        atWar = [
            "We are at war with the Eldar, and the court thinks it overdue: they have never once tried to understand this world, or us."
            "We are at war with the Eldar. Europe fought them before, and the court sees no reason to be gentler."
            "War with the Eldar. The court will not lose sleep over strangers who never wished to be neighbours."
            "We are at war with the Eldar, and nobody at court can say they did not see it coming."
        ]
        allied = [
            "The Eldar are our allies, for need and not for love. They are as strange to us as we are to them."
            "We are allied with the Eldar. The chancery signs their treaties and does not pretend to read their songs."
            "Our allies among the Eldar remain distant, sorrowful and useful. The court will take useful."
            "The Eldar stand with us. The court keeps the alliance, and keeps its distance."
        ]
        revolt = ["Remnant Host of the Eldar", "Host-Captain %S"]
    }
    silvan = {
        take = [
            @(c) $"The Sindar took {c} out of the mist, and its watchmen never saw who opened the gates."
            @(c) $"The Sindar have taken {c}, which surprises the court: it had not known they ever left the mist."
            @(c) $"The Sindar have seized {c} by stealth, as they do everything. Fighting in the open is not their way."
            @(c) $"The Sindar took {c} without a battle anyone could see. The court supposes that counts."
        ]
        lose = [
            @(c) $"The Sindar gave up {c} and vanished into the mist they came from."
            @(c) $"The Sindar have lost {c}. They did not stay to argue; they never do."
            @(c) $"The Sindar were driven out of {c} without much of a fight, which is how the court expected it."
            @(c) $"The Sindar have abandoned {c} and gone back to hiding."
        ]
        last = [
            @(c) $"The Sindar keep only {c}, hidden behind mist and good bowmen."
            @(c) $"The Sindar are down to {c}. They will hide in it until someone comes to find them."
            @(c) $"Only {c} is left to the Sindar, and they are, the court gathers, hoping nobody notices."
            @(c) $"The Sindar hold one city, {c}, and a great deal of fog."
        ]
        war = [
            "The Sindar have gone to war out of the mist, which is the only warning anyone ever gets."
            "The Sindar have declared war. The court will believe it when it sees them out of the fog."
            "The Sindar have declared war, bravely, from behind their woods."
            "The Sindar have gone to war, which for them means waiting very quietly for someone else to come to them."
        ]
        warOn = [
            "The mist has thickened over the lands of the Sindar, and their archers are in it."
            "The Sindar are under attack and have done what they do best: hidden."
            "War has come to the Sindar, who have pulled the fog in over their heads."
            "The Sindar have been attacked and are waiting in the mist for it to go away."
        ]
        ally = [
            "The Sindar swore in a grove no outsider was allowed to see, and sent word of it afterwards."
            "The Sindar have sworn an alliance. Their allies should not expect to see much of them."
            "The Sindar have made a pact, and promised help, at a distance."
            "The Sindar have found an ally from behind their mist. The ally will have to take them on trust."
        ]
        up = [
            "The Sindar have taken a new title and told almost no one."
            "The Sindar have risen in rank. The court is not sure how; nobody saw them do anything."
            "The Sindar have a grander title now, and will hide it with everything else."
        ]
        down = [
            "The Sindar have lost rank. They have hidden that, too."
            "The Sindar have come down in the world, quietly, as they do everything."
            "The Sindar have lost their grander title without a fight, which surprised nobody."
        ]
        slay = [
            "The Sindar have erased a whole people, and the mist has covered the place where they were."
            "The Sindar have destroyed a whole people. The court did not know they had it in them."
            "A whole people has been wiped out by the Sindar, of all people. The court is revising its opinion, a little."
        ]
        fall = [
            "The last of the Sindar went into the mist, and it did not give them back."
            "The Sindar have fallen, and hidden what was left of themselves in the fog."
            "The Sindar are broken. The court expects they are still out there somewhere, hiding."
        ]
        end = [
            "The Sindar are gone. Their woods are only woods now."
            "The Sindar will not come back out of the mist. The court did not expect them to."
            "The Sindar are finished for good. The fog over their lands is only fog."
        ]
        rise = [
            @(c) $"The mist around {c} is full of Sindar archers again, and their hidden kings have shown themselves."
            @(c) $"The Sindar have crept out of the fog at {c}, which the court had not thought them brave enough to do."
            @(c) $"The Sindar have risen at {c}, out of the mist and, for once, into the open."
            @(c) $"Bowmen in grey have been seen around {c}: the Sindar mean to win back their realm, from cover."
        ]
        restored = [
            "The Hidden Realm has stepped out of the mist for good. The Sindar are a realm again."
            "The Sindar have their lands back, and their fog with them."
            "The Sindar are a realm once more. The court expects them to hide it."
        ]
        atWar = [
            "We are at war with the Sindar, and the court thinks it overdue, if our armies can find them."
            "We are at war with the Sindar, weaklings in the fog, and the court is not worried."
            "War with the Sindar. The court has told our captains to bring lanterns."
            "We are at war with the Sindar, who talk boldly of finishing Men and fight from behind trees. The court is not impressed."
        ]
        allied = [
            "The Sindar are our allies, in name. The court has yet to see them out of the mist."
            "We are allied with the Sindar out of need. The court does not expect them to turn up."
            "Our Sindar allies remain hidden, cautious and of little use. The court keeps the treaty anyway."
            "The Sindar stand with us, at a safe distance."
        ]
        revolt = ["Hidden Realm of the Sindar", "Warden %S"]
    }
    lindon = {
        take = [
            @(c) $"The Elves of Lindon took {c} and set a watch on its walls before the dead were buried. Lindon guards what it holds."
            @(c) $"Lindon has taken {c}, which is unlike them: they rarely leave their towers for anything."
            @(c) $"Lindon has seized {c} and garrisoned it as if the Black Land itself were at the gates."
            @(c) $"The Elves of Lindon took {c} without a word to anyone, and now watch it as coldly as they watch everything."
        ]
        lose = [
            @(c) $"Lindon gave up {c} slowly, one wall at a time, and wrote down the name of every Elf it cost."
            @(c) $"Lindon has lost {c}. The court is not grieving, and the Elves would not want it to."
            @(c) $"The Elves of Lindon were driven out of {c} and drew back to their towers."
            @(c) $"Lindon has lost {c} and withdrawn behind the walls of the Black Land to brood."
        ]
        last = [
            @(c) $"Lindon holds only {c} now. Its sentinels have not changed their watch."
            @(c) $"Lindon is down to {c}, and still standing watch as if nothing had changed."
            @(c) $"Only {c} is left to Lindon. The Elves keep it the way they keep everything: coldly."
            @(c) $"Lindon has one city left, {c}, and a grim silence to go with it."
        ]
        war = [
            "Lindon has declared war. Its sentinels march out of their watch for the first time in an age."
            "Lindon has declared war, which it almost never does. Someone has annoyed the Elves badly."
            "Lindon has gone to war, coldly and without explanation."
            "The Elves of Lindon have declared war and left their towers. The court wonders who is keeping their watch."
        ]
        warOn = [
            "Lindon has manned every tower of the Black Land and is waiting for whoever comes."
            "Lindon is under attack and has pulled back behind walls nobody has ever taken."
            "War has come to Lindon. The Elves have closed their gates and gone quiet."
            "The Elves of Lindon have been attacked and are, the court gathers, not much troubled."
        ]
        ally = [
            "Lindon swore its oath on the walls of its watch, where its people have kept watch for longer than our histories."
            "Lindon has sworn an alliance, in very few words."
            "Lindon has made a pact. Its allies should not expect the Elves to leave their towers for them."
            "The Elves of Lindon have found an ally, and will keep it at a cold distance."
        ]
        up = [
            "Lindon has taken a higher title, and says nothing about it."
            "Lindon has risen in rank. It has not changed its watch."
            "Lindon has a grander title now, which the Elves consider beneath their notice."
        ]
        down = [
            "Lindon has lost rank. Its sentinels have not noticed."
            "Lindon has come down in the world, from the top of its towers."
            "Lindon has lost its grander title. The court did not hear the Elves complain, or say anything at all."
        ]
        slay = [
            "Lindon has destroyed a whole people, and closed its gates behind it."
            "The Elves of Lindon have wiped out a whole people, coldly and thoroughly."
            "A whole people has been destroyed by Lindon, which rarely marches out. When it does, it seems, it finishes the job."
        ]
        fall = [
            "The last Elves of Lindon walked out of their watch and did not look back."
            "Lindon has fallen and its towers stand empty. The court will not miss its sentinels, though it may miss what they kept out."
            "Lindon has been broken. Its Elves are scattered across the ash, and not finished, the court suspects."
        ]
        end = [
            "Lindon is gone, and the towers of the Black Land stand empty again."
            "Lindon will not return. Whatever keeps that watch now, it will not be Elves."
            "Lindon is finished for good. The court finds it has very little to say."
        ]
        rise = [
            @(c) $"The Elves of Lindon have returned to {c}, as if they had only stepped away from their watch."
            @(c) $"Lindon has risen again at {c}, silent and in good order."
            @(c) $"Grey cloaks have come out of the ash before {c}: Lindon means to take its towers back."
            @(c) $"The sentinels of Lindon are at {c} again, and they do not look like they mean to leave."
        ]
        restored = [
            "Lindon holds its towers again. The watch over the Black Land resumes."
            "Lindon is a realm once more, and as unfriendly as ever."
            "The Elves of Lindon have their fortresses back, and have shut the gates."
        ]
        atWar = [
            "We are at war with Lindon. The Elves never cared for us, and the court is done pretending otherwise."
            "We are at war with the Elves of Lindon, and it is overdue."
            "War with Lindon. The court will see how their towers hold."
            "We are at war with Lindon, cold strangers from another world, and the court is not sorry."
        ]
        allied = [
            "Lindon is our ally, coldly. The court is grateful only that they watch the Adunaim."
            "We are allied with Lindon out of need. Their envoys have not once smiled."
            "Our allies of the Black Land keep their distance and their watch. The court asks no more of them."
            "Lindon stands with us, after its fashion, which is to say from behind its walls."
        ]
        revolt = ["Wardens of Lindon", "Warden %S"]
    }
    noldor = {
        take = [
            @(c) $"The Noldor took {c} and drove out everyone who was not an Elf. The Elves they merely despise."
            @(c) $"The Noldor have taken {c}, and behave as though the world had owed it to them."
            @(c) $"The Noldor seized {c}, loudly, and announced it to everyone in earshot as their right."
            @(c) $"The Noldor have taken {c}. These upstarts grow bolder every year, and the court has noticed."
        ]
        lose = [
            @(c) $"The Noldor lost {c} and left nothing behind that anyone else could use."
            @(c) $"The Noldor have lost {c}. The court enjoyed reading that."
            @(c) $"The Noldor were thrown out of {c}, which may teach them some manners. The court doubts it."
            @(c) $"The Noldor have been driven from {c}, cursing everyone who was there and several who were not."
        ]
        last = [
            @(c) $"The Noldor hold only {c}. They hate the world no less for it."
            @(c) $"The Noldor are down to {c}, and still talking as if they ruled the world."
            @(c) $"Only {c} is left to the Noldor. The court hopes it humbles them. It will not."
            @(c) $"The Noldor have one city left, {c}, and a grudge against everyone else alive."
        ]
        war = [
            "The Noldor have declared war. They did not bother to give a reason; they never do."
            "The Noldor have declared war again. Upstarts always need someone to prove themselves against."
            "The Noldor have gone to war, as aggressive and as sure of themselves as ever."
            "The Noldor have declared war, with a speech about their own greatness that the chancery did not finish reading."
        ]
        warOn = [
            "The Noldor have sharpened their swords. They have hated their enemies for a long time and are glad of the excuse."
            "The Noldor are under attack. The court does not much mind who is doing it."
            "War has come to the Noldor, who are delighted: at last they have a reason for their temper."
            "The Noldor have been attacked and have answered with threats against every people they know."
        ]
        ally = [
            "The Noldor swore an oath, coldly, and made it very clear they would rather not have."
            "The Noldor have sworn an alliance, and treated their ally like a servant at the signing."
            "The Noldor have made a pact. Their ally will be reminded every day how lucky it is."
            "The Noldor have found an ally. The court gives it a year before the Noldor despise it too."
        ]
        up = [
            "The Noldor have taken a higher title, which they consider long overdue from a world that never deserved them."
            "The Noldor have risen in rank, and their arrogance has risen with it."
            "The Noldor have a grander title now. Upstarts do love a title."
        ]
        down = [
            "The Noldor have lost rank. They blame everyone else, which is their custom."
            "The Noldor have come down in the world. The court is not sorry, and suspects nobody is."
            "The Noldor have lost their grander title, and the court enjoyed every word of the report."
        ]
        slay = [
            "The Noldor have wiped out a whole people and call it a cleansing."
            "The Noldor have destroyed a whole people, as they would destroy every people if they could."
            "A whole people has been wiped out by the Noldor. The court has added it to their account."
        ]
        fall = [
            "The Noldor have fallen, cursing every people under the sky as they went."
            "The Noldor have been broken. The court expects their survivors to be just as rude in hiding."
            "The Noldor are beaten, and Arthedain is free of them, for now."
        ]
        end = [
            "The Noldor are finished. Few will mourn them, and they would despise those who do."
            "The Noldor will not come back. The world they hated so much has outlasted them."
            "The Noldor are gone for good. The court cannot name one people that will miss them."
        ]
        rise = [
            @(c) $"The Noldor have risen again at {c}, as proud and as hateful as ever."
            @(c) $"The Noldor are back before {c}, swords out and grudges sharpened."
            @(c) $"The Noldor have taken up arms again at {c}, as sure as ever that the world belongs to them."
            @(c) $"Black mail and cold eyes at {c}: the Noldor have risen to take back what they think is theirs."
        ]
        restored = [
            "The Noldor have a realm again, and a fresh list of grievances."
            "The Noldor are a realm once more, and louder than ever."
            "The Noldor have won their lands back, and the court has its old irritation back with them."
        ]
        atWar = [
            "We are at war with the Noldor, and the court thinks it overdue: these upstarts have needed a lesson for a long time."
            "We are at war with the Noldor. They hate everyone anyway; the court is happy to give them a reason."
            "War with the Noldor. The court has asked the chaplains to pray for patience and the gunners to load."
            "We are at war with the Noldor, and nobody at court is pretending to mind."
        ]
        allied = [
            "The Noldor are our allies, God knows why. The court needs them and they despise us, and both sides know it."
            "We are allied with the Noldor out of hard need. Their envoys sneer at ours across every table."
            "Our allies of the Noldor are arrogant, aggressive and, for now, necessary. The court will not say it twice."
            "The Noldor stand with us, and make sure we know how much it pains them. The feeling is mutual."
        ]
        revolt = ["Noldor in Arms", "Avenger %S"]
    }
    dunland = {
        take = [
            @(c) $"Dunland's clans took {c} and lit their fires in its square, as their grandfathers did before there were cities."
            @(c) $"The Dunlendings have taken {c}. The court has made a note of it."
            @(c) $"The hill clans of Dunland have taken {c}, which is their business."
            @(c) $"The Dunlendings have taken {c}. Somewhere, presumably, that matters to someone."
        ]
        lose = [
            @(c) $"The Dunlendings lost {c} and went back to the hills, where no army has ever followed them far."
            @(c) $"The Dunlendings have lost {c}. The chancery has filed it."
            @(c) $"Dunland has lost {c}. The clans will get over it, and so will the court."
            @(c) $"The hill clans have been driven out of {c}. They have hills to go back to."
        ]
        last = [
            @(c) $"Dunland holds only {c}. The hill clans have not given up; they never have."
            @(c) $"The Dunlendings are down to {c}. The court wishes them well, more or less."
            @(c) $"Only {c} is left to Dunland, and a good many hills."
            @(c) $"Dunland has one town left, {c}. The court has other letters to read."
        ]
        war = [
            "Dunland has gone to war, and every clan in the hills has answered the call."
            "Dunland has declared war. The court assumes it is the Noldor or the Adunaim again, and wishes the clans luck."
            "The hill clans have gone to war, as hill clans do."
            "Dunland has declared war. The chancery noted it between two more pressing letters."
        ]
        warOn = [
            "Dunland's clans have taken to the hills, which is where they fight best."
            "War has come to Dunland, again. The clans are used to it."
            "Dunland is under attack. The court will hear how it went, eventually."
            "The Dunlendings have been attacked and have gone up into the hills to wait it out."
        ]
        ally = [
            "Dunland swore its oath over a clan fire, and the clans will keep it for as long as the fire is remembered."
            "Dunland has sworn an alliance, and the clans held a feast about it."
            "The Dunlendings have made a pact. Good for them."
            "Dunland has found an ally. The court did not ask who."
        ]
        up = [
            "Dunland has taken a higher title. The clans are arguing about who it belongs to."
            "Dunland has risen in rank. The court supposes congratulations are in order."
            "The Dunlendings have a grander title now, and the chancery has written it down somewhere."
        ]
        down = [
            "Dunland has lost rank, and the clans have gone back to arguing among themselves."
            "Dunland has come down in the world. The hills, at least, are where they were."
            "The Dunlendings have lost their grander title. The chancery will try to remember the new one."
        ]
        slay = [
            "Dunland has wiped out a whole people, and the hill clans are already singing about it."
            "The Dunlendings have destroyed a whole people. The court had not thought them capable of it."
            "A whole people has been wiped out by the clans of Dunland, which the court notes with mild surprise."
        ]
        fall = [
            "The last clans of Dunland melted into the hills and were not seen again."
            "Dunland has fallen. The clans have scattered, and the court has turned the page."
            "The Dunlendings are beaten and gone into their hills. They have come back from worse."
        ]
        end = [
            "Dunland is finished. The hills are empty of its fires."
            "Dunland will not return. The court spares it a moment's thought."
            "The hill clans are done for good. A pity, the court supposes."
        ]
        rise = [
            @(c) $"The clans of Dunland have come down from the hills again and stand before {c}."
            @(c) $"Dunland has risen again at {c}, and the clan fires are lit."
            @(c) $"The Dunlendings are back at {c}, as hillmen usually are, sooner or later."
            @(c) $"The hill clans have gathered around {c} to win back their country."
        ]
        restored = [
            "Dunland has its hills and its towns again. The clan fires are burning."
            "Dunland is a realm once more. The chancery has updated the maps."
            "The Dunlendings have their country back, and the court wishes them joy of it."
        ]
        atWar = [
            "We are at war with Dunland. The court is not quite sure how it happened, and not very troubled either."
            "We are at war with the Dunlendings, for what it is worth."
            "War with Dunland. The court will see it through and think about it as little as it can."
            "We are at war with the hill clans of Dunland. Nobody at court feels strongly about it."
        ]
        allied = [
            "Dunland is our ally. The court has nothing against them, and nothing much for them either."
            "We are allied with the Dunlendings, which costs us little and brings us about as much."
            "Our allies of the hills are far away and mostly busy with their own feuds. That suits the court."
            "The clans of Dunland stand with us. The court has sent a polite letter."
        ]
        revolt = ["Hill Clans of Dunland", "Clan Chief %S"]
    }
    slave = {
        take = [
            @(c) $"Rebels took {c}, and its new masters are arguing over who is in charge."
            @(c) $"Rebels have taken {c}. The court expects it to change hands again soon."
            @(c) $"A rabble of rebels has seized {c}, which happens."
            @(c) $"Rebels hold {c} now, for as long as that lasts."
        ]
        lose = [
            @(c) $"The rebels lost {c}, and most of them simply went home."
            @(c) $"The rebels have been put out of {c}. Nobody at court is surprised."
            @(c) $"The rebels gave up {c}. The court never expected them to keep it."
            @(c) $"The rebels are out of {c}, and back to whatever they were before."
        ]
        last = [
            @(c) $"The rebels are down to {c}. The court will not be sending condolences."
            @(c) $"Only {c} is left to the rebels, which is still more than the court would give them."
            @(c) $"The rebels hold {c} and little else. It will not last."
        ]
        war = [
            "The rebels are fighting everyone."
            "The rebels are making trouble, as rebels do."
            "The rebels have turned on their neighbours. The court is not surprised."
        ]
        warOn = [
            "The rebels have taken to the hills."
            "The rebels are being hunted down, and the court wishes the hunters a quick job of it."
            "Someone has finally gone after the rebels. About time."
        ]
        ally = [
            "The rebels have no allies."
            "Somebody has made common cause with the rebels. The court cannot think why."
            "The rebels have friends, apparently. It will not last."
        ]
        up = [
            "The rebels count for more now, for the moment."
            "Even the rebels have come up in the world. The court is not impressed."
            "The rebels have somehow risen in the world."
        ]
        down = [
            "The rebels count for less now."
            "The rebels have come down in the world, which was not far to fall."
            "The rebels are diminished. Nobody mourns it."
        ]
        slay = [
            "A rebellion, of all things, has finished them, and the rebels are as surprised as anyone."
            "Rebels have destroyed a whole people. The court finds that almost embarrassing, for the people."
            "A whole people has been brought down by rebels and brigands. There is a lesson in that."
        ]
        fall = [
            "The rebels have scattered."
            "The rebels are broken. More will turn up; they always do."
            "The rebels have been put down, for now."
        ]
        end = [
            "The rebels are gone."
            "The rebels are finished. The court spares them no thought."
            "That is the end of these rebels. Others will take their place, as others always do."
        ]
        rise = [
            @(c) $"Rebels have risen at {c}."
            @(c) $"Rebels have risen at {c}. The court has seen this many times before."
            @(c) $"There is trouble at {c}: rebels are up in arms again."
            @(c) $"A rising at {c}, rebels again. The court sighs and sends for the garrison reports."
        ]
        restored = [
            "The rebels hold their ground again."
            "The rebels have won back what they lost, for now."
            "The rebels have carved out something of their own again. It will not last."
        ]
        atWar = [
            "We are at war with the rebels, as every crown is."
            "We are at war with the rebels, for what it is worth."
            "We are fighting rebels. The court does not count it as a war."
        ]
        allied = [
            "The rebels are, somehow, our allies. The court does not ask."
            "We are allied with rebels, on paper. The court does not expect to rely on it."
            "The rebels stand with us, apparently. Nobody at court remembers agreeing to it."
        ]
        revolt = ["Rebels", "Rebel Leader %S"]
    }
}
