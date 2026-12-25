// Faction voices, self, admired, friendly and respectful peoples: commonwealth (us), the Eneidain (gondor arnor amroth), Northmen (eriador rohan dale), thorns, the good Dwarves (norgebor laconum alpenluin), anduin; rhun, dominion (Angmar), imperium.
// Written as the Commonwealth court sees each people (spec docs/superpowers/specs/2026-11-25-court-voice-letters-design.md).
// letters_voice.nut merges this file into V. TEXT ONLY. Slots (every slot an array = a pool; voice(name, seed) draws one):
//   take(c) lose(c) last(c) rise(c): functions of a city/region name
//   war warOn ally up down slay fall end restored atWar allied: strings
//   atWar = how the court feels being at war with them, allied = being allied with them
//   revolt = [display name while revolting, ruler title with %S]: NOT a pool, keep as it is
// No em dashes. British spelling.

return {
    commonwealth = {
        take = [
            @(c) $"We took {c} and, as is our custom, offered its people a seat in the Sejm and a say in what comes next."
            @(c) $"Our banners fly over {c}. No house was burned and no grave was robbed, and the chancery has it in writing."
            @(c) $"We have taken {c}. Its people will find the Rzeczpospolita a hard enemy and a fair master."
            @(c) $"The hussars rode into {c} at noon, and by evening its burghers were asking about our tax rolls. We took it honestly, and we mean to keep it."
        ]
        lose = [
            @(c) $"We lost {c}. The chancery has the name of every man who fell there, and the Crown means to come back for it."
            @(c) $"We have lost {c}, and our envoys are already negotiating the ransom of our citizens."
            @(c) $"Our flag is down over {c}. We will raise it again, and the Sejm has already voted the money."
            @(c) $"We lost {c} after a hard defence. Nobody at court is calling it anything but a loss, and nobody is calling it the end."
        ]
        last = [
            @(c) $"We hold only {c}. Our banners have not been lowered, and they will not be."
            @(c) $"The Rzeczpospolita is down to {c}. The Sejm still sits there, and it still votes for war."
            @(c) $"Only {c} is left to us. Every hussar, legionary and burgher who can hold a weapon is on its walls."
            @(c) $"We have {c} and our honour left, and we do not mean to lose either."
        ]
        war = [
            "We have declared war, and the Sejm has voted the taxes for it without one dissenting voice."
            "The Crown has declared war. Our cause is written down, sealed and read aloud in every town square of the Rzeczpospolita."
            "We have gone to war, openly and by the rules, as an honourable people should."
            "War is declared. The hussars are saddling, the legions are mustering and the burghers are counting the cost."
        ]
        warOn = [
            "War has been declared on us. We have called up our hussars, our legions and our burghers."
            "Someone has declared war on the Rzeczpospolita. They will have time to regret it."
            "War has come to us. The Sejm met at once and voted every levy it is allowed to vote."
            "We are attacked. The Crown has answered with the muster, and the muster with cheers."
        ]
        ally = [
            "We sealed the pact before the whole Sejm, and our word, once given, is kept."
            "The Crown has sworn an alliance, and the chancery has copied the oath into the great book of the Rzeczpospolita."
            "We have given our word, and the Commonwealth does not give its word lightly or take it back at all."
            "Our envoys have sworn the alliance. The Sejm cheered, which it rarely does for anything."
        ]
        up = [
            "We have risen in rank. The Sejm insists the honour belongs to every citizen, and has voted itself a feast."
            "The Rzeczpospolita stands higher in the world this year, as the chancery always said it would."
            "We have climbed in rank, and honestly. The heralds are already repainting the arms."
            "The Commonwealth has risen in rank, and the court is trying very hard to look modest about it."
        ]
        down = [
            "We have lost rank. The court takes it as a debt, and the Commonwealth pays its debts."
            "The Rzeczpospolita has come down in the world. The Sejm is meeting to find out why, loudly."
            "We have fallen in rank. It will not stay that way."
            "Our standing has slipped. The chancery has recorded it without excuses, so that it can be corrected."
        ]
        slay = [
            "We have ended a whole people, with honour, as we do everything."
            "A whole people has been destroyed by our arms. The Crown ordered the survivors spared and fed, and they were."
            "The Rzeczpospolita has finished a war that will not need finishing again. Their land is ours, and so are its people, if they will have us."
            "We have wiped a realm from the map. There was no cruelty in it, only thoroughness."
        ]
        fall = [
            "The Commonwealth has fallen. What is left of the court has gone into exile with the seals, and it is counting the days."
            "We have been destroyed as a realm. Our people have not been destroyed, and they remember."
            "The last of our lands is lost. The Crown in exile has sworn that this is a pause, not an ending."
            "The Rzeczpospolita has fallen, with its banners up and its honour whole."
        ]
        end = [
            "The Commonwealth is no more. We kept our word to the last."
            "The Rzeczpospolita is ended for good. Let whoever reads this know that we were honourable to the end."
            "There will be no Commonwealth again. The Sejm has met for the last time, and it closed with a prayer."
        ]
        rise = [
            @(c) $"Our people have risen at {c}. The Commonwealth is not finished, and it never was."
            @(c) $"The old banners are out of hiding at {c}, and our citizens are marching under them."
            @(c) $"Hussars nobody thought were left have ridden out of the woods around {c}. The Rzeczpospolita is coming home."
            @(c) $"The Commonwealth has risen again at {c}, with a Marshal at its head and the Sejm's blessing in his pocket."
        ]
        restored = [
            "We are restored. The Sejm sits again, and its first act was to thank everyone who never gave up."
            "The Rzeczpospolita has its realm back. The exile is over, and the chancery has unpacked the seals."
            "The Commonwealth is restored, and the Crown has a throne again to argue about."
            "The Marshal has handed his baton back to the Crown. We are a realm again."
        ]
        atWar = [
            "We cannot be at war with ourselves, whatever the Sejm sounds like on a bad day."
            "The court is at war with itself only in debate, and the debates are always won."
            "We are not at war with the Commonwealth. The chancery checked."
        ]
        allied = [
            "We are our own oldest ally, and the most reliable."
            "The Commonwealth needs no oath to stand by the Commonwealth."
            "Our alliance with ourselves is in good order."
        ]
        revolt = ["Commonwealth in Exile", "Marshal %S"]
    }
    gondor = {
        take = [
            @(c) $"Gondor's banners went up over {c} with a herald reading out the old charters, as if the city had only been lent to its last owners."
            @(c) $"Gondor has taken {c}. If a city must change hands, the court can think of no kinder hands than these."
            @(c) $"The Eneidain of Gondor marched into {c} and had its aqueduct mended before the victory feast was over."
            @(c) $"Gondor took {c} and promptly began rebuilding it, which is what Gondor does with everything it touches."
        ]
        lose = [
            @(c) $"The Eneidain of Gondor left {c} in good order and with their archives, which they consider the part that matters."
            @(c) $"Gondor lost {c}, and its lords marched out in step with their heads up. The court admires how they lose almost as much as how they win."
            @(c) $"Gondor has given up {c}. Its people went with their charters, their saints and every book in the library."
            @(c) $"Gondor lost {c}. The Eneidain will be back for it; they have been patient for centuries and are very good at it."
        ]
        last = [
            @(c) $"Gondor, which once ruled half the world, now rules {c}. Its lords still dress for court, and the court loves them for it."
            @(c) $"The Eneidain of Gondor hold only {c}. The Crown has asked to be told the moment they need anything."
            @(c) $"Gondor is down to {c} and its pride. Both are holding."
            @(c) $"Only {c} is left to Gondor. The court reads that line with a heavy heart."
        ]
        war = [
            "Gondor's council debated for three days and then voted, unanimously, for the war it had already prepared."
            "Gondor has declared war, reluctantly and in beautiful prose. It has always preferred building to fighting."
            "Gondor, which has spent centuries trying to rebuild in peace, has declared war. Somebody must have pushed it very hard."
            "The Eneidain of Gondor have gone to war. They do it seldom, and they do it properly."
        ]
        warOn = [
            "In Gondor the old legions are being called to the standards, and the old grudges with them."
            "Gondor is at war, and the whole peninsula is ringing with bells. Whoever started this has woken an empire."
            "The Eneidain of Gondor are mustering. The court remembers who taught half the world how to hold a line."
            "Gondor has closed its archives and opened its armouries."
        ]
        ally = [
            "Gondor sealed it with a charter in its finest hand, as it once sealed the treaties of an empire."
            "Gondor has sworn the alliance with the old forms, read aloud in marble halls. The Eneidain keep oaths the way other peoples keep heirlooms."
            "The Eneidain of Gondor have given their word. In centuries the court cannot find a single time they broke it."
            "Gondor has sworn an alliance, and there was music and a great deal of embracing."
        ]
        up = [
            "In Gondor they say the empire is coming back, one title at a time. The court hopes they are right."
            "Gondor has risen in rank. The Eneidain are carving the new title into marble, and the court is raising a glass."
            "Gondor stands higher this year. It has earned it the slow way, by building."
            "The Eneidain of Gondor have climbed a rank, and nobody at court begrudges them a step of it."
        ]
        down = [
            "Gondor's nobles call the loss of rank a clerical error and expect it corrected."
            "Gondor has lost rank. The court is sorry to read it, and Gondor is sorrier still to have it written down."
            "The Eneidain of Gondor have slipped a rank. They have lost far more than that before and come back."
            "Gondor has come down in the world. Its lords are behaving as if nothing happened, which is very Gondor."
        ]
        slay = [
            "Gondor has added another conquered name to the long marble rolls of its empire."
            "Gondor has finished a whole people. The Eneidain do nothing by halves, not even the things they never wanted to do."
            "The Eneidain of Gondor have destroyed a realm and are already surveying its roads for repair."
            "Gondor has wiped a whole people from the map. Its scribes recorded it with the same care as everything else."
        ]
        fall = [
            "The last lords of Gondor were seen burning their charters so no conqueror could read them. The court is in mourning."
            "Gondor has fallen. The Crown has ordered the bells rung for it in every town of the Rzeczpospolita."
            "Gondor is destroyed. The heirs of the Eneidain Empire are refugees again, as their fathers were when the Adunaim drove them out."
            "Gondor has fallen. The court refuses to believe it is the end of them, and so, it seems, do they."
        ]
        end = [
            "Gondor is finished. The marble rolls of the Eneidain will not be continued."
            "Gondor is gone for good. The court has lost a people it loved, and the world a people it did not deserve."
            "There will be no more Gondor. The Crown has ordered a day of silence, and nobody had to be told twice."
        ]
        rise = [
            @(c) $"The citizens of Gondor have risen at {c}, declared the old lords deposed and proclaimed a republic in their own name."
            @(c) $"Gondor is not finished. Its people have risen at {c} under revolutionary banners, and they want their realm back."
            @(c) $"Assemblies of Gondor's citizens have taken up arms around {c}. The Eneidain have never been good at staying beaten."
            @(c) $"Revolutionary committees of Gondor have raised the old colours, and some new ones, outside {c}."
        ]
        restored = [
            "The revolutionary assemblies have done their work. Gondor has a realm again, and its citizens a government to complain about."
            "Gondor is restored. The court is delighted, and has said so in a letter far too long for the chancery's liking."
            "The Republic has won. Gondor stands again, and the Eneidain are already arguing about what to rebuild first."
            "Gondor has its realm back. Somewhere in its old capital a herald is reading the old charters aloud again."
        ]
        atWar = [
            "We are at war with Gondor, and there is not a soul at court who wanted it."
            "War with Gondor is a grief. We are fighting the people who like us best."
            "The court signs every order against Gondor with a heavy hand. Peace with the Eneidain cannot come too soon."
            "We are at war with Gondor. Our officers have orders to spare its wounded and send its prisoners home."
        ]
        allied = [
            "Gondor is our ally, and the court could not be prouder of it."
            "We stand with Gondor, as friends should. The Eneidain have never been better company."
            "Our alliance with Gondor is the easiest oath the Crown has ever kept."
            "Gondor stands with us. The court counts it among the best things the Rzeczpospolita has done."
        ]
        revolt = ["Revolutionary Republic of Gondor", "First Citizen %S"]
    }
    arnor = {
        take = [
            @(c) $"Arnor took {c} quietly, with Galadhrim scouts on the walls before the gates were ever forced."
            @(c) $"Arnor has taken {c}. Its rangers were inside for a week before anyone noticed, which is the Arnor way."
            @(c) $"The Eneidain of Arnor have taken {c}, one more step in their long plan to put the old Empire back together under their own crown."
            @(c) $"Arnor took {c} cleanly and without fuss. The court has always admired a neat piece of work."
        ]
        lose = [
            @(c) $"The garrison of Arnor gave up {c} only after its rangers had led the townsfolk out through the hills."
            @(c) $"Arnor lost {c}, but not its people: the rangers had most of them away before the walls fell."
            @(c) $"Arnor has given up {c}. Its stewards are already drawing up the plan to take it back, and Arnor's plans usually work."
            @(c) $"Arnor lost {c} and left nothing useful behind: not a horse, not a sack of grain, not a map."
        ]
        last = [
            @(c) $"Arnor holds {c} and little else. Its stewards are counting the arrows."
            @(c) $"The Eneidain of Arnor are down to {c}. Their rangers are still out in the hills, which should worry someone."
            @(c) $"Only {c} is left to Arnor. The court has seen Arnor come back from worse, and says so to anyone who will listen."
        ]
        war = [
            "Arnor consulted its Galadhrim friends, sharpened its swords and marched, in that order."
            "Arnor has declared war. It has been waiting for this chance for a long time, and it planned accordingly."
            "The stewards of Arnor have gone to war, with a plan already three moves ahead."
            "Arnor has declared war, coolly and on its own schedule. The court would expect nothing else."
        ]
        warOn = [
            "The rangers of Arnor have melted into the hills, which is what they always do just before they win."
            "Arnor is at war, and its hills have gone very quiet. Its enemies should not like that silence."
            "The Eneidain of Arnor are calling in their rangers and their Galadhrim friends."
            "Arnor has answered the war with nothing at all, at first. Then the supply wagons of its enemies began to disappear."
        ]
        ally = [
            "Arnor swore by the old stars of the West, an oath it has never been known to break."
            "Arnor has sworn the alliance. Its stewards take oaths seriously and enemies personally."
            "The Eneidain of Arnor gave their word under the open sky, as their rangers do."
            "Arnor has sealed a pact, with a plan attached for how it will be useful. Arnor always has a plan."
        ]
        up = [
            "Arnor's stewards have quietly become something more than stewards."
            "Arnor has risen in rank, exactly as it intended to. The court applauds the ambition."
            "The Eneidain of Arnor stand higher this year. Nobody saw them climb, which is how they like it."
            "Arnor has taken a higher title, and it already has an eye on the next one."
        ]
        down = [
            "Arnor has been reduced in rank, and its rangers have not noticed or do not care."
            "Arnor has lost rank. Its stewards have made a note and changed the plan."
            "The Eneidain of Arnor have slipped a rank. The court suspects it will not last long."
        ]
        slay = [
            "Arnor's rangers have hunted a whole people from the map, patiently, the way they hunt everything."
            "Arnor has ended a whole people. Its stewards planned it for years and finished it in a season."
            "The Eneidain of Arnor have destroyed a realm. There were no speeches, only results."
        ]
        fall = [
            "The last rangers of Arnor slipped away into the hills, and nobody could say where they went."
            "Arnor has fallen. The court is grieving, and hoping the rangers are only waiting."
            "Arnor is destroyed. Its stewards burned their plans before the end, so that nobody else could use them."
            "The Eneidain of Arnor have lost their realm. The Crown has asked that its rangers find shelter wherever ours can reach."
        ]
        end = [
            "Arnor is gone, and this time not even the rangers are coming back."
            "Arnor is ended for good. The court has lost cousins, and its hills have lost their wardens."
            "There will be no more Arnor. The stars of the West have one people fewer to swear by them."
        ]
        rise = [
            @(c) $"Rangers of Arnor have come down out of the hills around {c} with a steward of the old line at their head."
            @(c) $"Arnor is not done: its rangers have struck at {c}, and a Free Stewardship has been proclaimed."
            @(c) $"The hills around {c} are full of Arnor's rangers again. They want their realm back, and they have a plan."
        ]
        restored = [
            "The Stewardship has done what stewards are for: Arnor stands again, and the rangers can go back to the hills."
            "Arnor is restored. The court is overjoyed and not at all surprised."
            "The rangers have won. Arnor has a realm again, and its stewards have a new plan already."
        ]
        atWar = [
            "We are at war with Arnor, and the court hates every day of it."
            "War with Arnor is a sorry business. They are cousins, and the court would rather be drinking with them."
            "The Crown fights Arnor because it must, not because anyone at court wanted it."
        ]
        allied = [
            "Arnor is our ally, and the court is proud to stand beside the wardens of the West."
            "We are sworn to Arnor. Their rangers and our hussars make good company."
            "Our pact with Arnor is one the court would sign again tomorrow."
        ]
        revolt = ["Free Stewardship of Arnor", "Steward %S"]
    }
    amroth = {
        take = [
            @(c) $"Swan-knights of Dol Amroth rode into {c} with their ships riding at anchor in sight of the walls."
            @(c) $"Dol Amroth has taken {c}, gallantly and with excellent manners, as the swan-knights take everything."
            @(c) $"The swan-banner flies over {c}. The knights of Dol Amroth bowed to its townsfolk before they posted the guard."
            @(c) $"Dol Amroth took {c} by sea and by land at once. The court has always loved a well-dressed victory."
        ]
        lose = [
            @(c) $"Dol Amroth's fleet took off what it could from {c}; the knights who stayed behind did not ask to be saved."
            @(c) $"Dol Amroth lost {c}, and its knights rode out of it saluting. Even defeat looks elegant on them."
            @(c) $"The swan-ships have left {c}, carrying its people and its bells. Dol Amroth will want it back."
            @(c) $"Dol Amroth has given up {c}. Its people lost their first home to the Adunaim long ago, and they have never learned to like losing."
        ]
        last = [
            @(c) $"Dol Amroth has drawn every ship and knight it has left into {c}."
            @(c) $"The swan-banner flies over {c} and nowhere else. The court can hardly bear to read it."
            @(c) $"Dol Amroth holds only {c}. Its knights are still polishing their armour, as if for a feast day."
        ]
        war = [
            "Dol Amroth has sent its knights to the ships and its ships to sea."
            "Dol Amroth has declared war with a fanfare from every deck in the fleet."
            "The swan-knights of Dol Amroth have gone to war, courteously, and with every intention of winning it."
            "Dol Amroth has declared war. Its government voted for it in its own way, which nobody else has ever understood."
        ]
        warOn = [
            "The harbours of Dol Amroth have closed, and the swan-ships are leaving them in pairs."
            "Dol Amroth is at war. Its knights are arming on the quays, and singing while they do it."
            "War has come to Dol Amroth, and its fleet has put to sea to meet it."
        ]
        ally = [
            "Dol Amroth swore on the swan-banner, and its knights drank to the pact on the decks of their ships."
            "Dol Amroth has sworn the alliance. The swan-knights hold an oath as sacred as a lady's favour."
            "The knights of Dol Amroth gave their word and their swords together, as is their custom."
        ]
        up = [
            "The swan-banner of Dol Amroth flies a little higher this season."
            "Dol Amroth has risen in rank, and its knights have held a tournament to celebrate. The court sent a prize."
            "Dol Amroth stands higher this year. Centuries alone taught it to climb without help."
        ]
        down = [
            "Dol Amroth has lost rank and kept its manners, as is the custom of the swan-knights."
            "Dol Amroth has come down a rank. Its knights bowed to the news and went back to their drill."
            "The swan-banner flies a little lower this season. The court is sorry to see it."
        ]
        slay = [
            "The swan-knights of Dol Amroth have swept a whole people from the seas and the shore."
            "Dol Amroth has ended a whole people, gallantly, which the court admits is a strange word for it."
            "Dol Amroth has finished a realm. The swan-ships carried the news home with garlands on their prows."
        ]
        fall = [
            "The last swan-ships of Dol Amroth were seen sailing west with no harbour left to go to."
            "Dol Amroth has fallen. The court has lowered its flags for the swan-knights."
            "Dol Amroth is destroyed. Its knights went down fighting, every one of them still polite."
        ]
        end = [
            "Dol Amroth is no more. The swan-banner has been struck for good."
            "Dol Amroth is gone for good. The court has lost friends it hardly had time to know."
            "There will be no more swan-knights. The sea is emptier, and so is the court."
        ]
        rise = [
            @(c) $"Swan-ships have appeared off {c}, and knights of Dol Amroth are coming ashore to reclaim it."
            @(c) $"The swan-banner is up again at {c}. Dol Amroth's knights have come back for what was theirs."
            @(c) $"A league of Dol Amroth's captains has risen at {c}, sworn to restore the realm."
        ]
        restored = [
            "The League has won back its harbours. Dol Amroth is a realm again, and its knights can return to their ships."
            "Dol Amroth is restored. The swan-banner flies again, and the court has sent wine to every ship in the fleet."
            "The swan-knights have their realm back. The court is glad beyond what is dignified."
        ]
        atWar = [
            "We are at war with Dol Amroth, and the court finds no honour in it."
            "War with the swan-knights is a wretched thing. They are friends, and they fight like gentlemen even now."
            "The court never wanted war with Dol Amroth, and will take the first honest peace it is offered."
        ]
        allied = [
            "Dol Amroth is our ally, and the court is proud to sail with the swan-knights."
            "We are sworn to Dol Amroth. Their knights are the best company a war can offer."
            "Our pact with Dol Amroth is a matter of pride at court, and of envy everywhere else."
        ]
        revolt = ["Swan League of Dol Amroth", "Captain-Prince %S"]
    }
    eriador = {
        take = [
            @(c) $"Eriador's militia took {c} without looting a single house, then apologised for the inconvenience."
            @(c) $"Eriador has taken {c}, gently. The Northmen of the duchy seem almost sorry to have won."
            @(c) $"The Grand Duchy of Eriador took {c} and asked its townsfolk what they would like done with it. The court finds that endearing."
            @(c) $"Eriador marched into {c} with its spears and its ploughs. It mostly intends to use the ploughs."
        ]
        lose = [
            @(c) $"The people of Eriador gave up {c} the way they gave up their old homeland: without a fight they could not win."
            @(c) $"Eriador lost {c}, and its farmers carried their children and their seed-grain out of it. They have done this before."
            @(c) $"Eriador has given up {c}. The duchy never wanted a war and has not had much luck in one."
        ]
        last = [
            @(c) $"The Grand Duchy of Eriador has shrunk to {c}. Its people have fled before and know how it is done."
            @(c) $"Eriador holds only {c}. The court wishes the gentle folk of the duchy better luck than they are having."
            @(c) $"Only {c} is left to Eriador. Its farmers have taken their grandfathers' spears down and are standing firm."
        ]
        war = [
            "Eriador, which never wanted a war in its life, has declared one and looks embarrassed about it."
            "Eriador has declared war. Someone must have pushed the gentle duchy very hard indeed."
            "The Grand Duchy of Eriador has gone to war, slowly and after a great deal of discussion."
        ]
        warOn = [
            "Eriador's farmers have taken down their grandfathers' spears from the rafters."
            "Eriador is at war, and its villages are emptying into the hills, as they did when the orcs came."
            "War has come to the Grand Duchy. Its people are angry, which is rare enough to be worth noting."
        ]
        ally = [
            "Eriador swore its oath at a moot of every free man in the duchy, which took all day."
            "Eriador has sworn an alliance, earnestly and in full. The duchy does not make promises it cannot keep."
            "The Grand Duchy of Eriador gave its word over bread and wine. The court trusts it completely."
        ]
        up = [
            "The quiet folk of Eriador are suddenly a power, and they are not sure they like it."
            "Eriador has risen in rank. The court is pleased for them, and they are mostly bewildered."
            "The Grand Duchy of Eriador stands higher this year, without ever having tried to."
        ]
        down = [
            "Eriador has lost its lofty title. Its people say they never asked for it."
            "Eriador has come down a rank, and went back to its harvest without complaint."
            "The Grand Duchy has slipped a rank. Nobody in Eriador seems to have noticed."
        ]
        slay = [
            "Even peaceful Eriador can finish a war, it seems. A whole people has been driven from the map."
            "Eriador has ended a whole people and held a day of prayer afterwards, as decent folk do."
            "The gentle duchy of Eriador has wiped a realm from the map. The court did not know it had it in them."
        ]
        fall = [
            "The last free men of Eriador packed their carts and went looking for a new home, as their fathers did."
            "Eriador has fallen. The court is sad to lose such quiet, decent neighbours."
            "The Grand Duchy is destroyed. Its people are on the roads again, refugees for the second time in their history."
        ]
        end = [
            "Eriador is gone for good. The Northmen who fled west have finally run out of west."
            "Eriador is ended. The court will miss its wine and its good manners."
            "There will be no more Grand Duchy of Eriador. Its fields will be ploughed by strangers."
        ]
        rise = [
            @(c) $"The farmers of Eriador have called a moot outside {c}, voted to take it back, and picked up their spears."
            @(c) $"Eriador's people have risen at {c}. They have run far enough, they say, and they are done running."
            @(c) $"A Free Moot of Eriador has gathered near {c}, armed with spears, pitchforks and a great deal of resolve."
        ]
        restored = [
            "The Moot has voted itself out of a job. Eriador is a realm again, and the farmers have gone home to their fields."
            "Eriador is restored. The court is delighted, and the duchy is already back at its harvest."
            "The Grand Duchy has its realm again. Its people won it back politely, and they mean to keep it firmly."
        ]
        atWar = [
            "We are at war with Eriador, and the court is ashamed to be bullying such gentle folk."
            "War with Eriador gives nobody at court any pleasure. They only ever wanted to be left alone."
            "The court regrets the war with Eriador and would end it tomorrow."
        ]
        allied = [
            "Eriador is our ally, and the court is fond of them."
            "We are sworn to the Grand Duchy of Eriador. Decent people make the best allies."
            "Our pact with Eriador is a small one, and the court values it greatly."
        ]
        revolt = ["Free Moot of Eriador", "Moot-Speaker %S"]
    }
    rohan = {
        take = [
            @(c) $"The horse-lords of Rohan came over the hills at dawn, and {c} had fallen before its bells finished ringing."
            @(c) $"Rohan has taken {c} at a gallop. Its riders are already arguing about who got there first."
            @(c) $"The Rohirrim rode into {c} with their horns blowing. The court likes a people that announces itself."
            @(c) $"Rohan took {c} and stabled two thousand horses in its streets. Its townsfolk are learning to watch their step."
        ]
        lose = [
            @(c) $"The riders of Rohan abandoned {c} at a gallop, taking every horse and leaving the foe only stone."
            @(c) $"Rohan lost {c}, but not its horses. The riders will be back."
            @(c) $"The Rohirrim gave up {c} and rode off in good order, singing something defiant."
        ]
        last = [
            @(c) $"Rohan's riders have only {c} left to ride back to."
            @(c) $"Rohan holds only {c}. Its riders are still out on the plains, and still dangerous."
            @(c) $"The Rohirrim are down to {c}. The court hopes their horses are faster than their luck."
        ]
        war = [
            "Rohan has sounded the horns and every rider in the land is saddling up."
            "Rohan has declared war, loudly, from horseback."
            "The Rohirrim have gone to war. They have never been a people for long debates."
        ]
        warOn = [
            "The horns are blowing across Rohan, and the plains are emptying of horses and filling with riders."
            "Rohan is at war, and every farm on its plains is sending a rider."
            "War has come to Rohan. Its horse-lords seem pleased to have something to do."
        ]
        ally = [
            "Rohan swore on a spear driven into the turf, and the riders cheered the oath across the plain."
            "Rohan has sworn the alliance with a great deal of mead. The court sent hussars to help drink it."
            "The Rohirrim gave their word on horseback. They keep it the same way."
        ]
        up = [
            "Rohan's horse-lords have galloped up the ladder of titles."
            "Rohan has risen in rank. The court raises a cup to the riders of the plains."
            "The Rohirrim stand higher this year, and are riding about the plains to show everyone."
        ]
        down = [
            "Rohan has been unhorsed in rank, a thing its riders take more personally than a lost battle."
            "Rohan has lost rank. Its riders have taken it badly and mean to take it back."
            "The Rohirrim have slipped a rank. Their horses do not seem to mind."
        ]
        slay = [
            "The riders of Rohan have trampled a whole people from the map."
            "Rohan has ended a whole people. The plains are wide, and now they are emptier."
            "The Rohirrim have ridden a realm into the ground."
        ]
        fall = [
            "The last riders of Rohan scattered across the plains, and their horses ran wild after them."
            "Rohan has fallen. The court is sorry to lose such riders, and such drinking companions."
            "The Rohirrim are destroyed as a realm. Their horns have gone quiet over their plains."
        ]
        end = [
            "Rohan is ended. The horns of the horse-lords will not be heard again."
            "Rohan is gone for good. The plains will have to get used to the silence."
            "There will be no more Rohirrim. The court has lost good friends, and the world some of its best riders."
        ]
        rise = [
            @(c) $"The horns of Rohan are sounding again around {c}, and riders thought scattered are gathering under the old banner."
            @(c) $"Rohan's riders have come back across the plains to {c}. They want their realm, and they have brought their horses."
            @(c) $"A Riders' Uprising has broken out near {c}. The Rohirrim were never good at staying down."
        ]
        restored = [
            "The Uprising has won its plains back. Rohan is a realm again, and its Marshal has handed the banner to a king."
            "Rohan is restored. The horns are blowing across its plains, and the court is glad to hear them."
            "The Rohirrim have their realm back, won the only way they know: at a gallop."
        ]
        atWar = [
            "We are at war with Rohan, and the court would much rather be riding beside them."
            "War with the Rohirrim is a waste of two fine cavalries. Nobody at court wanted it."
            "The court regrets the war with Rohan. Our hussars and their riders should be hunting orcs together."
        ]
        allied = [
            "Rohan is our ally, and our hussars could not be happier about it."
            "We are sworn to the Rohirrim. The court is proud of the friendship and of the cavalry it brings."
            "Our pact with Rohan is a good one: friends who ride fast and fight hard."
        ]
        revolt = ["Riders' Uprising of Rohan", "Marshal %S"]
    }
    dale = {
        take = [
            @(c) $"Dale's bowmen took {c} from the walls before its guildsmen took it from the counting-houses."
            @(c) $"Dale has taken {c} and audited it. The court expects the place to turn a profit by spring."
            @(c) $"The Republic of Dale took {c} with good archery and better paperwork."
            @(c) $"Dale took {c}, and its merchants opened shops there before the gates were repaired."
        ]
        lose = [
            @(c) $"The burghers of Dale gave up {c} with its ledgers balanced, as a matter of professional pride."
            @(c) $"Dale lost {c}, and took every coin, ledger and toy it could carry."
            @(c) $"The Republic of Dale has written {c} off as a loss. It has also written down exactly who owes it."
        ]
        last = [
            @(c) $"Dale is down to {c}, its toyshops and its very good archers."
            @(c) $"The Republic of Dale holds only {c}. Its guilds are still meeting, and still keeping minutes."
            @(c) $"Only {c} is left to Dale. The court hopes its archers are as sharp as its bankers."
        ]
        war = [
            "Dale has voted war in its guildhall, and its bowyers have tripled their prices."
            "Dale has declared war after a full debate, a vote and a costed estimate."
            "The Republic of Dale has gone to war. Its archers are good, and its accountants are better."
        ]
        warOn = [
            "Dale's archers are on the walls and its merchants are on the roads, taking their money somewhere safer."
            "Dale is at war. Its guilds have suspended trading and started fletching."
            "War has come to Dale, and the Republic has sent the bill to its enemies in advance."
        ]
        ally = [
            "Dale signed in the guildhall, with witnesses, seals and an itemised list of obligations."
            "Dale has sworn the alliance in writing, in triplicate. Our burghers approved."
            "The Republic of Dale gave its word, and filed a copy. It keeps both."
        ]
        up = [
            "Dale has risen in rank, and its guilds have already printed the new letterheads."
            "Dale has climbed in rank. The court congratulates the Republic, and so do its creditors."
            "The Republic of Dale stands higher this year, which its merchants say is good for business."
        ]
        down = [
            "Dale has lost rank, and its guildsmen are drafting a complaint."
            "Dale has come down a rank. Its burghers call it a correction and are buying."
            "The Republic of Dale has slipped in rank and is going through its accounts for the cause."
        ]
        slay = [
            "Dale has closed the ledger on a whole people. The bowmen did the arithmetic."
            "The Republic of Dale has ended a whole people and entered it in the books."
            "Dale has wiped a realm from the map. Its guilds are already pricing the land."
        ]
        fall = [
            "The burghers of Dale paid off their debts, closed their shops and left. Nobody knows where."
            "Dale has fallen. The court will miss its merchants, its archers and its toys."
            "The Republic of Dale is destroyed. Its last guildsmen left with the books, which means it may yet come back."
        ]
        end = [
            "Dale is finished. Its books are closed and there will be no new ones."
            "Dale is gone for good. The world is colder without it."
            "There will be no more Republic of Dale. The court has lost honest friends and good trading partners."
        ]
        rise = [
            @(c) $"The old guilds of Dale have armed their journeymen and declared {c} a free burgh again."
            @(c) $"Dale's burghers have risen at {c} with bows in their hands and the books under their arms."
            @(c) $"The Free Burghs of Dale have rallied near {c}, and they want their Republic back."
        ]
        restored = [
            "The Free Burghs have their realm back and have duly voted to give it a proper government. Dale is restored."
            "Dale is restored. The guildhall is open again, and the court is glad of it."
            "The Republic of Dale stands again. Its first act was to reopen the markets."
        ]
        atWar = [
            "We are at war with Dale, and our own burghers are the loudest against it."
            "War with Dale is bad for trade and worse for friendship. The court regrets it."
            "The court never wanted a war with the Republic of Dale and would sign a peace today."
        ]
        allied = [
            "Dale is our ally, and our burghers are delighted."
            "We are sworn to the Republic of Dale: good friends, good archers and good credit."
            "Our pact with Dale is one of the few that pays for itself."
        ]
        revolt = ["Free Burghs of Dale", "Burgomaster %S"]
    }
    thorns = {
        take = [
            @(c) $"The Tsar's armies stormed {c} and the Vintner houses had their casks in its cellars before nightfall."
            @(c) $"The Tsardom of Thorns has taken {c}. It is hungry for land, and the court cannot blame a people that spends its blood holding the Ural gates."
            @(c) $"Thorns took {c} with Moriquendi swords in the vanguard and a Vintner lord behind every regiment."
            @(c) $"The Tsardom has taken {c}. Its men fought like soldiers who learned their trade against orcs, which they did."
        ]
        lose = [
            @(c) $"The Tsardom lost {c}, and the Vintner Court is already deciding which house to blame."
            @(c) $"Thorns has lost {c}. The court notes that every man the Tsar spends here is one fewer at the Ural gates."
            @(c) $"The Tsar's garrison gave up {c} after a hard fight. Men who hold the Ufa Gate do not give anything up easily."
        ]
        last = [
            @(c) $"The Tsardom of Thorns holds only {c}. The Vintners are drinking the good vintages while they can."
            @(c) $"Thorns is down to {c}. If the Tsardom goes, the court asks, who will hold the Ural gates?"
            @(c) $"Only {c} is left to the Tsar. The court is worried, and not only for the Tsar."
        ]
        war = [
            "The Tsar has declared war, and the Vintner houses are toasting it in the old dark wine."
            "The Tsardom of Thorns has gone to war. Its Vintners have ambitions, and its soldiers have the training to match."
            "Thorns has declared war. The court hopes the Tsar has left enough men at the gates."
        ]
        warOn = [
            "The Tsardom of Thorns has closed the passes, and its levies are marching out of them."
            "Thorns is at war. Whoever started it should remember who keeps the orcs on the far side of the Urals."
            "War has come to the Tsardom, and its veterans of the gates have turned west to meet it."
        ]
        ally = [
            "The Tsar sealed the pact with a cask of the Court's oldest wine, which no one outside the Tsardom has ever tasted."
            "The Tsardom of Thorns has sworn an alliance. Its word comes from men who have held a pass for generations, and it holds as well."
            "Thorns has given its oath. The Vintners drank to it, and the soldiers went back to the gates."
        ]
        up = [
            "The Tsardom of Thorns grows again, as it always means to."
            "Thorns has risen in rank, and has earned every step of it at the Ural gates."
            "The Tsar stands higher this year. The court considers it deserved."
        ]
        down = [
            "The Tsar has lost a title, and a Vintner house will lose its head for it."
            "Thorns has lost rank. The court hopes the gates have not been weakened to pay for it."
            "The Tsardom has slipped a rank, and the Vintner Court is in uproar."
        ]
        slay = [
            "The Tsar's armies have pressed a whole people out of the world like grapes."
            "Thorns has ended a whole people. The Tsardom learned its warcraft against orcs, and it shows."
            "The Tsardom of Thorns has wiped a realm from the map, and the Vintners have a new vintage to name after it."
        ]
        fall = [
            "The Vintner Court fled the Tsardom with its wine, and the Tsar's guard did not follow."
            "Thorns has fallen. The court fears for the Ural gates, and for everyone west of them."
            "The Tsardom is destroyed. Somewhere in the passes, the orcs are watching the empty forts."
        ]
        end = [
            "The Tsardom of Thorns is no more. The Vintner houses will drink to it no longer."
            "Thorns is gone for good, and the Ural gates have no wardens. God help the west."
            "There will be no more Tsardom. The court has lost a friend, and the world has lost its eastern wall."
        ]
        rise = [
            @(c) $"A pretender of the Tsar's blood has raised the old standard at {c}, and the Vintner houses have backed him with their cellars."
            @(c) $"The Tsardom is not finished: a Pretender has risen at {c} with veterans of the gates behind him."
            @(c) $"Old soldiers of the Ural gates have rallied near {c} under a Pretender of the Tsar's line."
        ]
        restored = [
            "The Pretender has won his crown. The Tsardom of Thorns stands again, and the Vintners are toasting their new Tsar."
            "Thorns is restored. The court is relieved, and so, it must be said, is everyone who lives west of the Urals."
            "The Tsardom has its realm back, and the gates have their wardens again."
        ]
        atWar = [
            "We are at war with Thorns, and every man we kill is one fewer at the Ural gates. The court hates it."
            "War with the Tsardom of Thorns is a foolish thing. The orcs are the only ones who gain by it."
            "The court regrets the war with Thorns. We respect them too much to enjoy it."
        ]
        allied = [
            "Thorns is our ally, and the court is proud to stand with the wardens of the Ural gates."
            "We are sworn to the Tsardom of Thorns: good soldiers, good wine and a wall against the orcs."
            "Our pact with Thorns is one the court counts as an honour."
        ]
        revolt = ["Pretender Tsardom of Thorns", "Pretender %S"]
    }
    norgebor = {
        take = [
            @(c) $"Norgebor's axemen took {c} gate by gate, and its masons had re-cut the lintels by spring."
            @(c) $"The Dwarves of Norgebor have taken {c}. The court expects it to be the best-built place for miles around within the year."
            @(c) $"Norgebor took {c} and immediately complained about the quality of its walls."
        ]
        lose = [
            @(c) $"The Dwarves of Norgebor lost {c}, and wrote the name of everyone who took it into the Book of Grudges."
            @(c) $"Norgebor has given up {c}, slowly and expensively for whoever wanted it."
            @(c) $"Norgebor lost {c}. The dwarves took their tools with them and left the doors locked."
        ]
        last = [
            @(c) $"Norgebor is down to {c}. Its dwarves have sealed the deep gates and sharpened everything else."
            @(c) $"The Dwarves of Norgebor hold only {c}. The court would not like to be the one who tries to take it."
            @(c) $"Only {c} is left to Norgebor, and every dwarf in it is armed."
        ]
        war = [
            "Norgebor has opened the Book of Grudges to a fresh page and declared war."
            "Norgebor has declared war. The declaration was one sentence; the rest was a list of grievances."
            "The Dwarves of Norgebor have gone to war, and they have brought a great many axes."
        ]
        warOn = [
            "Norgebor has shut its holds. Every dwarf inside is now a soldier, the children included."
            "Norgebor is at war. Its runesmiths are working through the night, and so is the Book of Grudges."
            "War has come to Norgebor. The mountains are sealed and the dwarves are waiting behind them."
        ]
        ally = [
            "Norgebor swore on the anvil of its oldest hold, and that oath is carved, not written."
            "Norgebor has sworn the alliance. A dwarf's oath outlasts the stone it is carved in."
            "The Dwarves of Norgebor have given their word, gruffly. The court has rarely had a better one."
        ]
        up = [
            "Norgebor's holds have earned a higher title, and its runesmiths are carving it into every gate."
            "Norgebor has risen in rank. The court sent congratulations, and the dwarves sent back a very fine axe."
            "The Dwarves of Norgebor stand higher this year, and are pretending not to be pleased."
        ]
        down = [
            "Norgebor has lost a title. It has been written in the Book of Grudges."
            "Norgebor has come down a rank, and someone, somewhere, will be made to pay for it."
            "The Dwarves of Norgebor have slipped a rank. Their mood has not improved."
        ]
        slay = [
            "Norgebor has crossed a whole people out of the Book of Grudges, the hard way."
            "The Dwarves of Norgebor have ended a whole people. A grudge has been settled in full."
            "Norgebor has wiped a realm from the map, methodically, one hold at a time."
        ]
        fall = [
            "The last dwarves of Norgebor sealed their deepest hold from the inside."
            "Norgebor has fallen. The court grieves for its gruff old friends."
            "The Dwarves of Norgebor are destroyed as a realm. Somewhere under the mountains they are still alive, and still angry."
        ]
        end = [
            "Norgebor is no more. Its last grudge will go unsettled."
            "Norgebor is gone for good. Their halls are quiet, and the court is poorer."
            "There will be no more Norgebor. The Book of Grudges has been closed for ever."
        ]
        rise = [
            @(c) $"The sealed holds of Norgebor have opened, and an oathbound host has marched out to take back {c}."
            @(c) $"The Dwarves of Norgebor have come out of the mountains at {c}, with axes and a long list of names."
            @(c) $"An Oathbound Host of Norgebor has risen near {c}. Dwarves never forget, and they never forgive a lost hold."
        ]
        restored = [
            "The Oathbound Host has kept its oath. Norgebor is a realm again, and one more grudge has been crossed out."
            "Norgebor is restored. The court is delighted, and the dwarves are very nearly smiling."
            "The Dwarves of Norgebor have their holds back. The runesmiths have a great deal of carving to do."
        ]
        atWar = [
            "We are at war with Norgebor, and the court regrets it. Nobody wants to be in the Book of Grudges."
            "War with the Dwarves of Norgebor is a sad and stupid business, and the court would end it gladly."
            "The court never wanted to fight Norgebor. Friends should not be taking axes to each other."
        ]
        allied = [
            "Norgebor is our ally, and the court is glad of every axe."
            "We are sworn to the Dwarves of Norgebor. Their oath is carved in stone, and ours is as good."
            "Our pact with Norgebor is a source of pride at court, and of very good steel."
        ]
        revolt = ["Oathbound Host of Norgebor", "Oathkeeper %S"]
    }
    laconum = {
        take = [
            @(c) $"Lacon-Um's shield-walls marched into {c} in perfect step, and its new garrison drilled in the square the same afternoon."
            @(c) $"The Dwarves of Lacon-Um have taken {c}. Its townsfolk are being taught to march, whether they like it or not."
            @(c) $"Lacon-Um took {c} in good order, which is the only order Lacon-Um knows."
        ]
        lose = [
            @(c) $"The dwarves of Lacon-Um held {c} to the last shield, then sold it dearly."
            @(c) $"Lacon-Um lost {c}, and its garrison marched out in step, which annoyed the victors enormously."
            @(c) $"Lacon-Um has given up {c}. Not one dwarf broke ranks on the way out."
        ]
        last = [
            @(c) $"Lacon-Um has only {c}. Its shield-wall is shorter and harder than ever."
            @(c) $"The Dwarves of Lacon-Um hold only {c}. Its walls are lined three shields deep."
            @(c) $"Only {c} is left to Lacon-Um, and the drill has not stopped for a single day."
        ]
        war = [
            "Lacon-Um has locked shields and declared war in a single short sentence."
            "Lacon-Um has declared war. The dwarves did not make a speech; they made a formation."
            "The Dwarves of Lacon-Um have gone to war, in step."
        ]
        warOn = [
            "Lacon-Um has formed its shield-wall across every pass into its holds."
            "Lacon-Um is at war. Its dwarves have taken their places in the line as if it were any other morning."
            "War has come to Lacon-Um, and the shield-wall is waiting for it."
        ]
        ally = [
            "Lacon-Um swore with a clash of shields, the only ceremony its dwarves need."
            "Lacon-Um has sworn the alliance. Its word is as steady as its line."
            "The Dwarves of Lacon-Um have given their oath, briefly. The court trusts it completely."
        ]
        up = [
            "Lacon-Um has earned a higher title the way it earns everything: in formation."
            "Lacon-Um has risen in rank. The dwarves celebrated with an extra drill."
            "The Dwarves of Lacon-Um stand higher this year, shoulder to shoulder."
        ]
        down = [
            "Lacon-Um has lost rank and drills twice as hard for it."
            "Lacon-Um has slipped a rank. Its dwarves blame themselves and are doing something about it."
            "The Dwarves of Lacon-Um have come down a rank without breaking step."
        ]
        slay = [
            "Lacon-Um's shield-wall has advanced over a whole people and not broken step."
            "Lacon-Um has ended a whole people, steadily, a pace at a time."
            "The Dwarves of Lacon-Um have pushed a realm off the map with their shields."
        ]
        fall = [
            "The last shield-wall of Lacon-Um did not retreat. That is the end of the story."
            "Lacon-Um has fallen. The court has lowered its flags for the dwarves of Lacon-Um."
            "The Dwarves of Lacon-Um are destroyed as a realm. Their last line died where it stood."
        ]
        end = [
            "Lacon-Um is gone. Its last shield-wall will not be formed again."
            "Lacon-Um is ended for good. The court has lost steady friends."
            "There will be no more Lacon-Um. The bronze ranks have marched for the last time."
        ]
        rise = [
            @(c) $"A shield-wall of Lacon-Um has formed again outside {c}, and its dwarves have come for vengeance."
            @(c) $"The Dwarves of Lacon-Um have risen at {c}, in step, as if they had never been beaten."
            @(c) $"A Vengeance-Hold of Lacon-Um has locked shields near {c}. It wants its realm back."
        ]
        restored = [
            "The Vengeance-Hold has had its vengeance. Lacon-Um is a realm again."
            "Lacon-Um is restored. The court is glad, and the dwarves are already drilling."
            "The Dwarves of Lacon-Um have their holds back. The shield-wall stands again."
        ]
        atWar = [
            "We are at war with Lacon-Um, and the court takes no pleasure in it."
            "War with the Dwarves of Lacon-Um is a war against friends, and against very good soldiers. The court regrets both."
            "The court would rather drill beside Lacon-Um than fight it."
        ]
        allied = [
            "Lacon-Um is our ally, and the court is glad of its shield-wall."
            "We are sworn to the Dwarves of Lacon-Um. There are no steadier friends."
            "Our pact with Lacon-Um is a point of pride at court."
        ]
        revolt = ["Vengeance-Hold of Lacon-Um", "Avenger %S"]
    }
    alpenluin = {
        take = [
            @(c) $"Altishar-Luin took {c} with Rhun's blessing and very large war-machines."
            @(c) $"The Dwarves of Altishar-Luin have taken {c}. Their engines did most of the talking."
            @(c) $"Altishar-Luin took {c}, and its engineers were measuring the walls before the dust had settled."
        ]
        lose = [
            @(c) $"The dwarves of Altishar-Luin lost {c} and swore on their engines that they would be back."
            @(c) $"Altishar-Luin has given up {c}, but not its engines: they were dragged out before the gates fell."
            @(c) $"Altishar-Luin lost {c}, and Rhun was told before the smoke had cleared."
        ]
        last = [
            @(c) $"Altishar-Luin holds only {c}, behind its last walls. Its friends in Rhun have been told."
            @(c) $"The Dwarves of Altishar-Luin are down to {c}. Every engine they own is on its walls."
            @(c) $"Only {c} is left to Altishar-Luin. The court hopes Rhun is as good a friend as it seems."
        ]
        war = [
            "Altishar-Luin has declared war, and Rhun has been told before anyone else."
            "Altishar-Luin has gone to war, and its engines are already rolling."
            "The Dwarves of Altishar-Luin have declared war with an artillery demonstration."
        ]
        warOn = [
            "Altishar-Luin has rolled out its war-machines and sent word to its friends in Rhun."
            "Altishar-Luin is at war. Its engineers are delighted to have targets."
            "War has come to Altishar-Luin, and Altishar-Luin is ready for it."
        ]
        ally = [
            "Altishar-Luin swore with a gift of engines, which its dwarves consider the only gift worth giving."
            "Altishar-Luin has sworn an alliance, and the court has an engine in the courtyard to prove it."
            "The Dwarves of Altishar-Luin have given their word. They keep it as carefully as their machines."
        ]
        up = [
            "Altishar-Luin has climbed in rank, and its friends in Rhun sent their congratulations at once."
            "Altishar-Luin has risen in rank. The court sends its congratulations too, a little behind Rhun."
            "The Dwarves of Altishar-Luin stand higher this year, on a platform of very good engineering."
        ]
        down = [
            "Altishar-Luin has lost rank. Rhun sent condolences that read like advice."
            "Altishar-Luin has slipped a rank, and its engineers are looking for the fault."
            "The Dwarves of Altishar-Luin have come down a rank. The court is sorry for them."
        ]
        slay = [
            "Altishar-Luin has ground a whole people down with its engines."
            "The Dwarves of Altishar-Luin have ended a whole people, by artillery."
            "Altishar-Luin has wiped a realm from the map. The engines were very thorough."
        ]
        fall = [
            "The last clans of Altishar-Luin fled into their deepest halls and closed them behind."
            "Altishar-Luin has fallen. The court grieves for friends it knew too briefly."
            "The Dwarves of Altishar-Luin are destroyed as a realm. Their engines lie broken in the dust."
        ]
        end = [
            "Altishar-Luin is gone, and Rhun has lost its oldest friend."
            "Altishar-Luin is ended for good. Its halls are silent, and the court is poorer for it."
            "There will be no more Altishar-Luin. Its engines will rust where they stand."
        ]
        rise = [
            @(c) $"The clans of Altishar-Luin have come back out of hiding to reclaim {c}, with engines rolling behind them."
            @(c) $"The Dwarves of Altishar-Luin have risen at {c}. Their engines are back, and so is their temper."
            @(c) $"Reclaiming clans of Altishar-Luin have gathered near {c}, with a war-machine for every clan."
        ]
        restored = [
            "The clans have their halls back. Altishar-Luin is a realm again, and Rhun is relieved."
            "Altishar-Luin is restored. The court is glad, and Rhun is gladder still."
            "The Dwarves of Altishar-Luin have their realm back, and their engines are already being repaired."
        ]
        atWar = [
            "We are at war with Altishar-Luin, and the court regrets every shot fired."
            "War with the Dwarves of Altishar-Luin is a war against friends, and against very good engines. Nobody wanted it."
            "The court would much rather be trading with Altishar-Luin than fighting it."
        ]
        allied = [
            "Altishar-Luin is our ally, and the court is glad of its engines."
            "We are sworn to the Dwarves of Altishar-Luin: good friends, and better engineers."
            "Our pact with Altishar-Luin is a fine thing, and its engines make it finer."
        ]
        revolt = ["Reclaiming Clans of Altishar-Luin", "Clan-Father %S"]
    }
    anduin = {
        take = [
            @(c) $"The folk of the Anduin Vale took {c} and had its fields ploughed before the next market day. Bless them."
            @(c) $"The Anduin folk have taken {c}. They seemed quite surprised to have done it, and very pleased."
            @(c) $"The Folk of the Anduin Vale took {c} and asked its townsfolk to please keep off the new vegetable beds."
            @(c) $"The Anduin Vale has taken {c}. The court cannot help finding it rather sweet."
        ]
        lose = [
            @(c) $"The Anduin folk lost {c} and carried their seed corn away with them, so the new owners would go hungry."
            @(c) $"The Anduin Vale lost {c}. Its folk went home to their fields muttering about the unfairness of it all."
            @(c) $"The folk of the Anduin Vale have given up {c}, and they are taking it very personally."
        ]
        last = [
            @(c) $"The Anduin Vale holds only {c}. The farmers there have taken their spears down from the wall."
            @(c) $"The Anduin folk are down to {c}. The court finds it hard to read without wanting to go and help."
            @(c) $"Only {c} is left to the Anduin Vale. Its big, stubborn farmers are not going anywhere."
        ]
        war = [
            "The Anduin Vale has gone to war. Its woodsmen and riders are leaving the fields to the women and the old."
            "The Anduin folk have declared war, very seriously. The court has decided not to smile."
            "The Anduin Vale has declared war. Somebody must have trodden on their fields."
        ]
        warOn = [
            "The Anduin folk have called in their woodsmen and barred the river crossings."
            "The Anduin Vale is at war, and its big farmers are cross about it."
            "War has come to the Anduin Vale. The woodsmen have put down their axes and picked up bigger ones."
        ]
        ally = [
            "The Anduin Vale sealed the oath with bread and salt, and they mean every word of it."
            "The Anduin folk have sworn an alliance, with a handshake that left our envoy's fingers sore."
            "The Folk of the Anduin Vale have given their word. They would not know how to break it."
        ]
        up = [
            "The Anduin Vale has taken a higher title, which its farmers find a little embarrassing."
            "The Anduin folk have risen in rank. They asked the court what they are supposed to do now."
            "The Anduin Vale stands higher this year. Good for them."
        ]
        down = [
            "The Anduin Vale has lost rank. Nobody in the Vale minds very much."
            "The Anduin folk have come down a rank and gone back to their ploughing."
            "The Anduin Vale has slipped a rank. The court is quietly sorry, and the Vale has not noticed."
        ]
        slay = [
            "The Anduin Vale has destroyed a whole people, and its folk do not talk about it."
            "The Anduin folk have ended a whole people. The court had no idea the dear things had it in them."
            "The Anduin Vale has wiped a realm from the map, and gone straight back to the harvest."
        ]
        fall = [
            "The last folk of the Anduin Vale burned their own fields rather than leave them."
            "The Anduin Vale has fallen. The court is sadder about it than it expected to be."
            "The Folk of the Anduin Vale have lost their realm. They only ever wanted to be left alone."
        ]
        end = [
            "The Anduin Vale is gone. Its fields are going back to the forest."
            "The Anduin Vale is ended for good. The court will miss those big, earnest farmers."
            "There will be no more Anduin Vale. Nobody will ask us to keep off their fields again."
        ]
        rise = [
            @(c) $"The folk of the Anduin Vale have risen at {c}, with pitchforks and good spears."
            @(c) $"The Anduin folk have come back to {c}, very cross and very determined."
            @(c) $"Free Folk of the Vale have gathered near {c}, and they want their fields back."
        ]
        restored = [
            "The Anduin Vale has its fields again, and the river is theirs."
            "The Anduin Vale is restored. The court is delighted for them, the dears."
            "The Free Folk of the Vale have their realm back and have gone straight back to ploughing."
        ]
        atWar = [
            "We are at war with the Anduin Vale, and the court feels as if it is kicking a very large puppy."
            "War with the Anduin folk gives nobody at court any joy. They only wanted to farm."
            "The court regrets the war with the Anduin Vale and would happily give them their fields back."
        ]
        allied = [
            "The Anduin Vale is our ally, and the court is very fond of them."
            "We are sworn to the Folk of the Anduin Vale. They are earnest, loyal and surprisingly hard to knock over."
            "Our pact with the Anduin Vale is a small, warm thing, and the court treasures it."
        ]
        revolt = ["Free Folk of the Vale", "Headman %S"]
    }
    numeriil = {
        take = [
            @(c) $"Numeriil took {c}, and the townsfolk were asked to elect a council before the week was out."
            @(c) $"The Republic of Numeriil has taken {c}. Its Senate voted on it first, which our Sejm finds very proper."
            @(c) $"{c} now belongs to Numeriil. The Republic sent soldiers first and a clerk with ballot papers second."
        ]
        lose = [
            @(c) $"Numeriil lost {c}, and the Senate is arguing about whose fault it was. The court knows that sound well."
            @(c) $"The Republic has lost {c}. Its militia held the gate until the last boats were away."
            @(c) $"{c} is lost to Numeriil. The Consuls have called up another class of the militia."
        ]
        last = [
            @(c) $"The Republic of Numeriil holds only {c}. Every citizen who can lift a spear is on the wall."
            @(c) $"Only {c} is left to Numeriil. The Senate still meets there every morning."
            @(c) $"Numeriil is down to {c}, and the court hopes somebody reaches it in time."
        ]
        war = [
            "Numeriil has gone to war. The vote was close, and the losing side marched with the rest."
            "The Republic of Numeriil has declared war. It took its Senate three days to agree on the wording."
            "Numeriil is at war. The Republican Guard has marched out, and the shops closed to see it off."
        ]
        warOn = [
            "Numeriil is at war, and the river forts are calling in their militia."
            "War has come to the Republic of Numeriil. Its people have had plenty of practice."
            "Numeriil is under attack. The Consuls have asked every town for men, and every town has sent them."
        ]
        ally = [
            "Numeriil has sworn an alliance. The treaty was read aloud in the market before anyone signed it."
            "The Republic of Numeriil has put its name to an alliance, with both Consuls signing."
            "Numeriil has found an ally, and the Senate passed the treaty by a wide margin."
        ]
        up = [
            "Numeriil has risen in rank. Its Consuls insist that nothing about them has changed."
            "The Republic of Numeriil stands higher this year, and has ordered a larger Senate house."
            "Numeriil has grown in standing. The court sent congratulations to about four hundred senators."
        ]
        down = [
            "Numeriil has lost rank. The Senate has opened an inquiry."
            "The Republic of Numeriil has come down a step, and the next elections will be lively."
            "Numeriil has slipped in standing. Its towns are grumbling, and its towns are allowed to."
        ]
        slay = [
            "Numeriil has ended a whole people. The Senate voted that no triumph should be held."
            "The Republic of Numeriil has destroyed a realm, and its Consuls have asked for quiet about it."
            "Numeriil has wiped a people from the map. The court had thought of republics as slow to anger."
        ]
        fall = [
            "Numeriil has fallen. The last Senate broke up only when the doors did."
            "The Republic of Numeriil is gone from its towns. The court has lost people who governed much as we do."
            "Numeriil has lost its last town. The Guard died on the Senate steps."
        ]
        end = [
            "The Republic of Numeriil is ended. Nobody is left to call a vote."
            "Numeriil is no more. The Sejm stood in silence for it, which the Sejm seldom manages."
            "There will be no more Consuls in Numeriil. The court is sorry for it."
        ]
        rise = [
            @(c) $"Citizens of Numeriil have risen at {c} and elected a captain before they had found him a horse."
            @(c) $"The old militia rolls of Numeriil have been opened again at {c}. The Republic is calling its men."
            @(c) $"Numeriil is stirring at {c}. Somebody there had kept the Senate's seal."
        ]
        restored = [
            "The Republic of Numeriil is restored, and has already scheduled an election."
            "Numeriil has its towns back. The Senate sat the same evening."
            "Numeriil stands again, and the court has sent its ambassador back with a case of mead."
        ]
        atWar = [
            "We are at war with Numeriil, and half the Sejm would rather we were not."
            "The war with Numeriil sits badly with the court. They are free men, and they fight like it."
            "We are fighting the Republic of Numeriil. Both sides voted for it, which makes it nobody's fault."
        ]
        allied = [
            "Numeriil is our ally, and its Senate answers letters promptly, for a Senate."
            "We are sworn to the Republic of Numeriil. The Sejm considers them almost civilised."
            "Our alliance with Numeriil holds, and the deputies drink to it on both sides of the ocean."
        ]
        revolt = ["Free Towns of Numeriil", "Tribune %S"]
    }
    rhun = {
        take = [
            @(c) $"Rhun took {c}, and within a week its people were living by a calendar nobody else can read."
            @(c) $"The people of Rhun have taken {c}, calmly and completely. The court has learned to respect that calm."
            @(c) $"Rhun took {c} without haste and without mistakes. Our officers have been told to study how."
        ]
        lose = [
            @(c) $"The people of Rhun gave up {c} with an odd sort of calm, as if losing it had been expected."
            @(c) $"Rhun lost {c}. Its people left in silence, and the court would not bet against their return."
            @(c) $"Rhun has given up {c}. Whatever it means to do about that, it is not telling anyone."
        ]
        last = [
            @(c) $"Rhun holds only {c}. Its people show no fear that we can recognise."
            @(c) $"The people of Rhun are down to {c}. They seem perfectly calm, which is either courage or something stranger."
            @(c) $"Only {c} is left to Rhun. The court has seen it throw back the Ondonti, and does not count it out."
        ]
        war = [
            "Rhun has declared war, in a ceremony that seemed to involve a great deal of silence."
            "Rhun has gone to war. The Ondonti tried a war with Rhun once, and have not tried again."
            "The people of Rhun have declared war, calmly, as if reading out the weather."
        ]
        warOn = [
            "Rhun has answered the war with a sound from its cities that our envoys could not describe."
            "Rhun is at war. The court remembers what happened to the last people who attacked it."
            "War has come to Rhun, and its cities have gone quiet in a way that worries everyone else."
        ]
        ally = [
            "Rhun sealed the pact with a gift that took our scholars a month to identify."
            "Rhun has sworn an alliance. Its envoys explained the oath at length, and our scholars are still working out what we agreed to."
            "The people of Rhun have given their word, by customs strange to us. They have never been known to break it."
        ]
        up = [
            "Rhun has risen in rank, and celebrated in a way that frightened our envoys."
            "Rhun stands higher this year. The court is not surprised; it has always taken Rhun seriously."
            "The people of Rhun have climbed in rank, quietly and without any sign of effort."
        ]
        down = [
            "Rhun has lost rank. Its envoys smiled when told, which was worse than anger."
            "Rhun has come down a rank. The court does not expect it to stay down."
            "The people of Rhun have slipped a rank and do not seem to care. Perhaps they do not."
        ]
        slay = [
            "Rhun has ended a whole people, and its scholars have begun writing them into their strange histories."
            "The people of Rhun have wiped a realm from the map, without hurry and without mercy."
            "Rhun has destroyed a whole people. The court notes it with respect, and some unease."
        ]
        fall = [
            "The last people of Rhun walked out of their cities in a long silent column, heading nowhere anyone could see."
            "Rhun has fallen. The court did not think it could, and is still not sure it has."
            "The people of Rhun have lost their realm. Their cities stand empty, and nobody knows where they went."
        ]
        end = [
            "Rhun is gone. Whatever it was, there will be no more of it."
            "Rhun is ended for good. The court has lost a people it never understood and always respected."
            "There will be no more Rhun. Its calendars have stopped."
        ]
        rise = [
            @(c) $"A throng of Rhun's people has appeared before {c}, as calm and strange as ever, and they want it back."
            @(c) $"The people of Rhun have risen at {c}. They came in silence, and they mean to stay."
            @(c) $"A returning throng of Rhun has gathered near {c}. Nobody saw it come."
        ]
        restored = [
            "The Throng has its cities back. Rhun is a realm again, and as hard to understand as ever."
            "Rhun is restored. The court is not surprised, only impressed."
            "The people of Rhun have their realm back. Their calendars have started again."
        ]
        atWar = [
            "We are at war with Rhun, and the court does not like it. One should not make enemies of people one respects."
            "War with Rhun is a serious and regrettable thing. Nobody at court underestimates them."
            "The court regrets the war with Rhun and would welcome an honourable peace."
        ]
        allied = [
            "Rhun is our ally, and the court is honoured by it."
            "We are sworn to Rhun. The court does not always understand them, but it trusts them."
            "Our pact with Rhun is a strange one, and a strong one."
        ]
        revolt = ["Returning Throng of Rhun", "Throng-Voice %S"]
    }
    dominion = {
        take = [
            @(c) $"Angmar took {c} and drove out everyone who was not Angmarim, as it always does."
            @(c) $"Angmar has taken {c}. The court dislikes the doctrine and admires the discipline."
            @(c) $"The Angmarim took {c} efficiently. A rival that good is worth watching closely."
            @(c) $"Angmar took {c}, and its iron lords are already looking for the next one. The court would expect no less of a rival."
        ]
        lose = [
            @(c) $"Angmar lost {c}, and its iron lords swore to punish every lesser people for it."
            @(c) $"Angmar has given up {c}, after a fight the court would have been proud of."
            @(c) $"Angmar lost {c}. The court notes it with interest, and without much sorrow."
        ]
        last = [
            @(c) $"Angmar holds only {c}. Its hatred has not shrunk at all."
            @(c) $"The Angmarim are down to {c}. A rival is a fine thing to have, and the court would be sorry to lose this one."
            @(c) $"Only {c} is left to Angmar. Its iron lords are still standing straight."
        ]
        war = [
            "Angmar has declared war on another people it considers beneath it, which is all of them."
            "Angmar has gone to war. Nothing holds it back, and it knows it."
            "The iron lords of Angmar have declared war, coldly and with a clear plan."
        ]
        warOn = [
            "Angmar has called its iron lords to war, and they came eagerly."
            "Angmar is at war, and its iron lords are delighted to have the excuse."
            "War has come to Angmar. It will be met with iron, as everything there is."
        ]
        ally = [
            "Angmar accepted the alliance coldly, as one accepts a useful tool."
            "Angmar has sworn an alliance. Its iron lords keep their word, if only to prove they are better than everyone else."
            "The Angmarim have given an oath. The court notes that they keep them."
        ]
        up = [
            "Angmar has risen in rank, and its contempt has grown with it."
            "Angmar stands higher this year. The court takes it as a challenge."
            "The iron lords of Angmar have climbed a rank. Our own lords have taken note."
        ]
        down = [
            "Angmar has lost rank, and blames the lesser peoples."
            "Angmar has come down a rank. The court allows itself a small, rivalrous smile."
            "The Angmarim have slipped a rank. It will not improve their temper."
        ]
        slay = [
            "Angmar has scoured a whole people from the earth for the crime of being what they were."
            "Angmar has ended a whole people. The court does not approve of the reason and cannot fault the work."
            "The iron lords of Angmar have wiped a realm from the map, as a rival of ours is expected to."
        ]
        fall = [
            "The last iron lords of Angmar died cursing everyone who was not them."
            "Angmar has fallen. The court finds, to its surprise, that it is sorry to lose a good rival."
            "The Angmarim are destroyed as a realm. Their iron lords did not surrender, and the court respects that."
        ]
        end = [
            "Angmar is no more. Its iron crown has been melted down."
            "Angmar is ended for good. The court has lost its best rival, and is not sure who will replace it."
            "There will be no more Angmar. The world is a little less hateful, and a little less interesting."
        ]
        rise = [
            @(c) $"The iron lords of Angmar have risen at {c} in a black insurrection, their hatred undimmed."
            @(c) $"Angmar is not finished: its iron lords have struck at {c}, and they want their crown back."
            @(c) $"An iron insurrection of Angmar has risen near {c}, as cold and proud as ever."
        ]
        restored = [
            "The Iron Insurrection has won. Angmar is a realm again, and its hatred has a crown to wear."
            "Angmar is restored. The court is glad to have its rival back."
            "The Angmarim have their realm back. Their iron lords are already looking for the next war."
        ]
        atWar = [
            "We are at war with Angmar, a rival worth fighting. The court still wishes we were both fighting orcs instead."
            "War with Angmar is a contest between equals, and the court takes no pleasure in it, only care."
            "The court regrets the war with Angmar. Two strong peoples of Men should have better enemies."
        ]
        allied = [
            "Angmar is our ally, and the court is quietly proud that the iron lords chose us."
            "We are sworn to Angmar. They think little of anyone, and they think well of us."
            "Our pact with Angmar is a pact between rivals who respect each other, which may be the strongest kind."
        ]
        revolt = ["Iron Insurrection of Angmar", "Iron Lord %S"]
    }
    imperium = {
        take = [
            @(c) $"The Imperium took {c} in the name of an Emperor who has never heard of it."
            @(c) $"The Imperium has taken {c}. It was a competent piece of work."
            @(c) $"The Imperium of Man took {c} and posted a proclamation of the Emperor's sovereignty on every door."
        ]
        lose = [
            @(c) $"The Imperium lost {c} and reported it to a metropole that does not exist in this world."
            @(c) $"The Imperium has given up {c}. Its commanders have filed a report."
            @(c) $"The Imperium of Man lost {c} after a disciplined defence."
        ]
        last = [
            @(c) $"The Imperium holds only {c}. It is still waiting for reinforcements from across a sea that leads nowhere."
            @(c) $"The Imperium is down to {c}. Its soldiers are still drilling, and still waiting for relief."
            @(c) $"Only {c} is left to the Imperium of Man. Its officers remain confident, for reasons of their own."
        ]
        war = [
            "The Imperium has declared war in the name of the Emperor, with a list of grievances read in full."
            "The Imperium has gone to war. It does so by the book, and the book is long."
            "The Imperium of Man has declared war. Its regiments marched within the day."
        ]
        warOn = [
            "The Imperium has sent to its metropole for reinforcements. Nobody has told it there will be none."
            "The Imperium is at war. Its regiments formed up without fuss."
            "War has come to the Imperium, and its commanders have met it in good order."
        ]
        ally = [
            "The Imperium accepted the alliance on behalf of the Emperor, who will presumably ratify it later."
            "The Imperium has sworn an alliance, in triplicate and with seals."
            "The Imperium of Man has given its word. The court has found it reliable."
        ]
        up = [
            "The Imperium has grown, and its commanders expect the Emperor's commendation any day."
            "The Imperium has risen in rank. The court notes it."
            "The Imperium of Man stands higher this year, by sound soldiering."
        ]
        down = [
            "The Imperium has lost ground, and its commanders are drafting their excuses to the Emperor."
            "The Imperium has come down a rank. The court notes that too."
            "The Imperium of Man has slipped in rank and has asked its metropole for instructions."
        ]
        slay = [
            "The Imperium has purged a whole people in the Emperor's name."
            "The Imperium has ended a whole people, thoroughly and by the book."
            "The Imperium of Man has wiped a realm from the map and sent the report home."
        ]
        fall = [
            "The last soldiers of the Imperium fought to the end, still waiting for the relief fleet."
            "The Imperium has fallen. Its soldiers did their duty, and the court says so."
            "The Imperium of Man is destroyed as a realm. Its remnants are still waiting for orders."
        ]
        end = [
            "The Imperium's expedition is over. The relief fleet never came."
            "The Imperium is ended for good. It was a long way from home, further than it ever knew."
            "There will be no more Imperium in this world. The court records it with respect."
        ]
        rise = [
            @(c) $"Loyalist regiments of the Imperium have rallied outside {c}, still certain the Emperor will send help."
            @(c) $"The Imperium's loyalists have risen at {c}, in good order and in full uniform."
            @(c) $"A loyalist remnant of the Imperium has formed up near {c}, and it wants its realm back."
        ]
        restored = [
            "The loyalists have held. The Imperium has a realm again, and a report for the Emperor."
            "The Imperium is restored. The court notes it with approval."
            "The Imperium of Man has its realm back, and has resumed waiting for the relief fleet."
        ]
        atWar = [
            "We are at war with the Imperium. The court did not want it, but it is a soldiers' war and will be fought as one."
            "War with the Imperium is a pity. They are decent soldiers, if confused about geography."
            "The court regrets the war with the Imperium and would accept a sensible peace."
        ]
        allied = [
            "The Imperium is our ally, and a dependable one."
            "We are sworn to the Imperium of Man. Their soldiers are good, and their paperwork is better."
            "Our pact with the Imperium works, which is all the court asks of it."
        ]
        revolt = ["Loyalist Remnant of the Imperium", "Lord Militant %S"]
    }
}
