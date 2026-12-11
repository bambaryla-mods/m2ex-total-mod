// The court's words that do not belong to one people (2026-11-25). Logic is in court.nut. TEXT ONLY.
//
// REACT     the court's reaction when a people of one band comes out on top of a people of another: a battle won, a
//           city or a capital taken, a whole people destroyed, a revolt raised, or a war declared (the declarer counts
//           as the winner). So every line must read for any of those: it judges the matchup, not the deed. Key
//           "<winner band>><loser band>", bands: self (the Commonwealth), liked (admired/friendly/respectful),
//           disliked (dismissive/annoyed/unfriendly), appalled (orcs, undead, Hell, Beastmen), neutral (Dunland, rebels).
//           All 25 keys, each a pool of strings.
// REL_LEAD  how the court feels about being allied with / at war with a people of a band, used when the people has no
//           atWar / allied lines of its own. User 2026-11-25: "we regret being enemies of Gondor but it's good we get
//           to kill some orcs". letters_voice.lead() may fold a line that starts with We / They / Our ... into
//           "As for <people>, we are ...", so start each line with such a word and refer to the people as "them".
// Style: the Commonwealth chancery reporting to the Crown. No em dashes. British spelling.

let REACT = {
    ["self>self"] = [
        "We have somehow come to blows with ourselves, and the chancery will not dignify it with a report."
        "The Commonwealth against the Commonwealth: the Sejm has asked that this page be torn out."
        "The court has nothing to say about this, and says it firmly."
        "Whoever came out on top, the Crown lost."
    ],
    ["self>liked"] = [
        "It is our doing, and the court takes no joy in whom it was done to."
        "Our arms carried it, and nobody at court is toasting, because these were people we like."
        "The Crown has the better of old friends, and the Sejm is quiet about it."
        "We came out on top, and we would rather have shaken their hands."
        "The hussars came home with their honour and without a song."
    ],
    ["self>disliked"] = [
        "It is our doing, and nobody at court is sorry about whom it was done to."
        "Our arms carried it, and the court has ordered a second cask."
        "The Crown has the better of them, which the Sejm considers the natural order of things."
        "We came out on top, and they will have learned something, if they are capable of it."
        "A good day: ours, and at their expense."
    ],
    ["self>appalled"] = [
        "It is our doing, and the world is cleaner for it."
        "Our arms carried it, and the priests are blessing the sabres."
        "The Crown has done what the Crown is for."
        "We came out on top, and the filth had it coming."
        "Every bell in the Commonwealth is ringing, and rightly."
    ],
    ["self>neutral"] = [
        "It is our doing, against people the court can barely place."
        "Our arms carried it, and the chancery has filed it under routine."
        "We came out on top, and the court asks only that somebody spell their name right in the annals."
        "A success for the Crown, against nobody the Sejm has opinions about."
    ],
    ["liked>self"] = [
        "It is at our expense, and at the hands of friends, which is a grief of its own kind."
        "Friends of the Crown had the better of us, and the court toasts their courage while cursing its luck."
        "It stings the more because we like them."
        "The Sejm is torn between pride in the company and fury at the result."
        "We would forgive them sooner if they were not so good at it."
    ],
    ["liked>liked"] = [
        "Friends of the Crown have bled each other, and the court is the poorer for it."
        "Two peoples we like, at each other's throats: the court wishes they would stop."
        "Whoever came out on top, the court counts it a loss."
        "The court cannot cheer for either side, and would rather they were both cheering for us."
        "Somewhere an orc is laughing at this."
    ],
    ["liked>disliked"] = [
        "The court read this one twice, with pleasure."
        "Good: they had it coming, and our friends delivered it."
        "The court approves, and says so loudly."
        "A friend of the Crown has put them in their place, and about time."
        "The Sejm asked for the report to be read out again."
    ],
    ["liked>appalled"] = [
        "Well done, and the court drinks to it."
        "This is what decent people are for, and the court is proud of them."
        "The court raises a glass to our friends, and another to the next time."
        "One more blow against the filth, and the court sleeps easier."
        "Friends of the Crown have done the world a service, and the court will not forget it."
    ],
    ["liked>neutral"] = [
        "A good day for friends of the Crown."
        "The court is glad for our friends, and not much troubled for the others."
        "Our friends came out ahead, and that is all the court needs to know."
        "The court nods approvingly and turns the page."
    ],
    ["disliked>self"] = [
        "It is at our expense, and at the hands of people the court did not rate. The court is rating them again."
        "This is embarrassing, and the Sejm will make sure everybody knows whose fault it was."
        "Of all the people to do it to us, it had to be them; the court will not hear of it again until it is avenged."
        "They will be insufferable about this, and we will make them pay for every word."
    ],
    ["disliked>liked"] = [
        "A friend of the Crown has suffered at the hands of people the court does not like, and the court will remember it."
        "The court takes this personally."
        "Our friends deserved better, and those who did this deserve worse."
        "The court has written their names down, and not in the good book."
    ],
    ["disliked>disliked"] = [
        "The court does not much care which of them came out on top."
        "Two nuisances have found each other, and the court wishes them a long quarrel."
        "The chancery has filed this under entertainment."
        "Whoever won, the court is not sorry for whoever lost."
        "Let them wear each other out; it saves us the trouble."
    ],
    ["disliked>appalled"] = [
        "For once, they did something useful."
        "The court is surprised to find itself approving."
        "The court will not cheer them, but it will not stop them either."
        "Even a stopped clock is right twice a day, and this was one of those times."
        "Grudging thanks are still thanks, and the court offers them, grudgingly."
    ],
    ["disliked>neutral"] = [
        "Nobody at court lost sleep over this."
        "The court shrugs."
        "The chancery noted it, between more important letters."
        "Somewhere this matters to someone, but not here."
    ],
    ["appalled>self"] = [
        "The filth has had the better of us, and it will not happen twice."
        "The court is in mourning, and then in arms."
        "Every priest in the Commonwealth is praying, and every smith is working through the night."
        "We will answer this, and the answer will be heard across the world."
        "For once the Sejm has stopped arguing: it wants vengeance, and it wants it unanimously."
    ],
    ["appalled>liked"] = [
        "The filth has fallen upon friends of the Crown, and the court is in mourning, and then in arms."
        "Our friends have suffered, and the court will not forget who made them suffer."
        "The court grieves, and sharpens its sabres."
        "Decent people have lost to monsters, and the court takes it as an insult to us all."
        "The court prays for our friends, and asks the hetmans how soon they can ride."
    ],
    ["appalled>disliked"] = [
        "The filth came out on top, and even against these the court cannot cheer it."
        "The court did not love the losers, but it loves the winners far less."
        "Bad news, though not as bad as it would be if friends were involved."
        "The court would have preferred both of them to lose."
    ],
    ["appalled>appalled"] = [
        "Filth against filth: the court hopes both sides lost."
        "The monsters are killing each other, and the court recommends letting them."
        "The court asks only that they keep at it."
        "Two plagues have met, and God, for once, is being kind."
        "The court has nothing to add, except a prayer that it goes on for years."
    ],
    ["appalled>neutral"] = [
        "The filth has won another round."
        "The filth is spreading, and the court does not like the direction it is spreading in."
        "Nobody at court knew the losers, but everybody knows the winners, and fears them."
        "One more people has learned what the dark is, and the court hopes it is not our turn next."
    ],
    ["neutral>self"] = [
        "It is at our expense, and at the hands of nobody in particular."
        "The court cannot even work up a proper hatred for them, so it will settle for revenge."
        "Embarrassing, and the Sejm would like to know how it happened."
        "The court had not bothered to think about them, and is thinking about them now."
    ],
    ["neutral>liked"] = [
        "A friend of the Crown has had a bad day."
        "The court is sorry for our friends, and puzzled by who did it."
        "Our friends lost out to people we could not pick out of a crowd."
        "The court sends its sympathy, and an envoy to find out what happened."
    ],
    ["neutral>disliked"] = [
        "The court notes it and moves on."
        "Nobody we care for has lost anything."
        "The court is not displeased."
        "The chancery smiled while filing this one."
    ],
    ["neutral>appalled"] = [
        "Whoever they are, they did the world a service."
        "The court does not know them, but it is willing to buy them a drink."
        "That is one less nest of filth to worry about, and the court thanks whoever did it."
        "Good: the court will learn their names now."
    ],
    ["neutral>neutral"] = [
        "Nobody at court could find the place on a map."
        "The court yawns."
        "The chancery filed it without reading it."
        "Somewhere a quarrel nobody here cares about has been settled."
    ],
}

let REL_LEAD = {
    liked = {
        ally = [
            "They are our allies, and our friends, and the court is proud of both."
            "They stand beside us, and the court would not have it otherwise."
            "They are our allies, and the Sejm drinks to them on feast days."
            "Our alliance with them is the one treaty nobody at court complains about."
            "They are our allies, which is how it should be."
        ]
        enemy = [
            "We are at war with them, and nobody at court wanted it."
            "We are at war with them, and the court regrets every day of it."
            "They are our enemies for now, and the court hopes the now is short."
            "We fight them because we must, and we will make peace the moment we can."
            "We are at war with them, and the hussars ride out against them without a song."
        ]
    }
    disliked = {
        ally = [
            "They are our allies, chosen for need and not for love."
            "We are allied with them, and the court holds its nose about it."
            "They are our allies, which the Sejm calls a necessity and the hussars call something worse."
            "Our alliance with them is a marriage of convenience, and the court is waiting for the convenience to end."
            "They are our allies, and the court counts the spoons after every embassy."
        ]
        enemy = [
            "We are at war with them, and the court thinks it overdue."
            "We are at war with them, and nobody at court is losing sleep."
            "They are our enemies, and frankly they earned it."
            "We fight them gladly, since they have been asking for it for years."
            "We are at war with them, and the Sejm voted the taxes for it in record time."
        ]
    }
    appalled = {
        ally = [
            "They are our allies, God help us."
            "We are allied with them, and the priests have stopped speaking to the chancellor."
            "They are our allies, and the court does not say it above a whisper."
            "Our alliance with them is the shame of the Sejm, and everybody knows it."
            "We are allied with them, and the court washes its hands after every letter."
        ]
        enemy = [
            "We are at war with them, and it is a war worth having."
            "We are at war with them, and every sabre in the Commonwealth is glad of it."
            "They are our enemies, as the enemies of decent people should be."
            "We fight them, and the court would not have it any other way."
            "We are at war with them, and the priests bless every regiment that marches."
        ]
    }
    neutral = {
        ally = [
            "They are our allies, for what it is worth."
            "We are allied with them, and the court is still not sure why."
            "They are our allies, a fact the chancery has to look up each time."
            "Our treaty with them is short, and so far it has been quiet."
        ]
        enemy = [
            "We are at war with them, for what it is worth."
            "We are at war with them, and the court has to be reminded of it."
            "They are our enemies, though nobody at court can say exactly why."
            "We fight them when they get in the way, and not otherwise."
        ]
    }
}

return { REACT, REL_LEAD }
