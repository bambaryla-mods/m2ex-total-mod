// Which dead rise in Europe (user 2026-12-14: hunters' missions raised the Dead Kings of the Sands in Poland). No dead
// domain holds land there, so "the nearest one" was the desert dead in Syria. evil_kin.holderAt looks here first; a
// province not listed, or one whose faction is destroyed, still goes to the nearest domain.
// Names are provinces of descr_regions.txt without "_Province" (checked by test_horde_split.DeadHomesTest).
let HOMES = {
    // Britain, the Low Countries and Germany, Scandinavia, Poland and the Baltic, Rus
    cairndead = [
        "Inverness", "Hy_Brasil", "Saint_Brendan", "Argyll", "Carrickfergus", "Sligo", "Skye", "Dublin", "Caernarvon", "Wicklow", "Mayo", "Galway", "Aberdeen", "Edinburgh", "York", "Carlisle", "Nottingham", "Norwich", "Chester", "London", "Winchester", "Exeter"
        "Bruges", "Calais", "Antwerp", "Groningen", "Munster", "Hamburg", "Cologne", "Frankfurt", "Konstanz", "Augsburg", "Staufen", "Bern", "Lubeck", "Rostock", "Stettin", "Magdeburg", "Hannover", "Prague", "Nuremburg", "Regensburg", "Vienna", "Munich", "Salzburg", "Innsbruck"
        "Bergen", "Nidaros", "Tromso", "Umea", "Froson", "Tornea", "Uleaborg", "Viborg", "Eikundarsund", "Elverum", "Hamar", "Oslo", "Skara", "Kalmar", "Arhus", "Lund", "Roskilde", "Aland", "Turku", "Uppsala", "Nykoeping", "Visby"
        "Gniezno", "Leszno", "Wroclaw", "Gdansk", "Thorn", "Plock", "Lodz", "Lviv", "Krakow", "Halych", "Curland", "Palanga", "Vilnius", "Vilnius2", "Hrodna", "Reval", "Riga"
        "Pskov", "Polotsk", "Kola", "Kem", "Kandalaksha", "Povenets", "Karasjok", "Rovaniemi", "Ponoy", "Izhma", "Mezen", "Pustozersk", "Ust_Tsilma", "Cherdyn", "Ust_Sysolsk", "Vitebsk", "Mensk", "Kiev", "Zhytomyr", "Bratslav", "Korela", "Novgorod", "Smolensk", "Bryansk", "Chernigov", "Kursk", "Pereyaslav", "Poltava", "Oleshe", "Tmutarakan", "Caffa", "Kholmogory", "Ustyug", "Yaroslavl", "Moscow", "Murom", "Ryazan", "Yelets", "Serdobinskaya", "Izium", "Sarkel", "Azaq", "Khlynov", "Kazan", "Bulgar", "Astrakhan", "Yelabuga", "Perm"
    ]
    // France, Iberia, Italy, Hungary and Wallachia, the Balkans and Greece
    marshknights = [
        "Caen", "Paris", "Rennes", "Orleans", "Angers", "Clermont", "Poitiers", "Bordeaux", "Toulouse", "Rheims", "Metz", "Troyes", "Dijon", "Lyon", "Marseille"
        "Braga", "Leon", "Oporto", "Salamanca", "Toledo", "Badajoz", "Pamplona", "Burgos", "Zaragoza", "Barcelona", "Madrid", "Valencia", "Palma", "Murcia", "Silves", "Seville", "Cadiz", "Cordoba", "Granada"
        "Milan", "Genoa", "Bastia", "Ajaccio", "Sassari", "Cagliari", "Venice", "Aquileia", "Bologna", "Florence", "Pisa", "Ancona", "Rimini", "Foggia", "Rome", "Naples", "Cosenza", "Messina", "Palermo", "Syracuse", "Bari"
        "Bratislava", "Zagreb", "Zara", "Munkacs", "Kassa", "Esztergom", "Sopron", "Varad", "Szeged", "Brasov", "Targoviste", "Baia", "Iasi", "Akkerman"
        "Belgrade", "Bobovac", "Vidin", "Ragusa", "Nis", "Sofia", "Scopia", "Durazzo", "Thessalonica", "Arta", "Athens", "Corinth", "Iraklion", "Rhodes", "Rodosto", "Adrianople", "Constantinople"
    ]
}

let out = {}
foreach (f, provs in HOMES)
    foreach (p in provs)
        out[$"{p}_Province"] <- f
return out
