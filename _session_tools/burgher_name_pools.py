"""Regional name pools for Commonwealth generals sworn in a people's land and for the realm candidates of the Election Sejm,
display form with diacritics.
pool -> (first names, surnames). A '_' inside a name is a space in the display form ("de_Vries" -> "de Vries").
Used by add_burgher_names.py (names.txt keys) and gen_cw_name_pools.py."""


def P(a, b):
    return a.split(), b.split()


POOLS = {
    "french": P("""Guillaume Jean Pierre Étienne Hugues Raoul Thibault Geoffroy Gautier Robert Henri Louis Philippe Bertrand
 Aimeri Baudouin Foulques Gaston Renaud Olivier Roland Simon Mathieu Bernard Arnaud Clément Raymond Thierry""",
                """Dubois Lefèvre Moreau Fournier Girard Bonnet Mercier Lambert Fontaine Rousseau Leclerc Durand Martin Boucher
 Garnier Chevalier Faure Perrin Morel Roux Blanchard Gauthier Lemaire Dupont Marchand Colin Renard Vidal Barbier"""),
    "spanish": P("""Alonso Diego Fernando Gonzalo Pedro Juan Rodrigo Álvaro Sancho Íñigo Ramón Jaime Martín Hernán Bernardo Esteban
 Lope Miguel Gutierre Nuño Tomás Alfonso Felipe Francisco García Luis Gil Mateo Ordoño""",
                 """García Fernández González Rodríguez López Martínez Sánchez Pérez Gómez Ruiz Díaz Hernández Álvarez Jiménez Moreno
 Muñoz Romero Navarro Torres Domínguez Vázquez Ramos Gil Serrano Blanco Molina Castro Ortega Delgado Morales"""),
    "portuguese": P("""João Afonso Pedro Duarte Henrique Vasco Gonçalo Rui Diogo Fernão Álvaro Nuno Martim Lourenço Estêvão Bartolomeu
 Tomé Manuel Sebastião Francisco António Gil Mem Egas Lopo Paio""",
                    """Silva Santos Ferreira Pereira Oliveira Costa Rodrigues Martins Sousa Fernandes Gonçalves Gomes Lopes Marques Alves
 Almeida Ribeiro Pinto Carvalho Teixeira Moreira Correia Mendes Nunes Soares Vieira Cardoso Cabral Pacheco"""),
    "dutch": P("""Jan Willem Pieter Dirk Hendrik Cornelis Johan Gerrit Adriaan Joost Maarten Floris Reinier Lambert Gijsbrecht
 Wouter Klaas Jacob Aert Bartholomeus Frederik Hugo Lodewijk Simon Thomas Roelof Evert Daniël""",
               """de_Vries Jansen van_Dijk Bakker Visser Smit Meijer de_Boer Mulder de_Groot Bos Vos Peters Hendriks van_Leeuwen
 Dekker Brouwer de_Wit Dijkstra Smeets Kuiper van_der_Meer Willems Maes Claes Peeters Janssens Jacobs Wouters"""),
    "scottish": P("""Alexander Angus Archibald Malcolm Duncan Donald Hamish Fergus Gilbert Murdoch Ranald Robert Walter James Andrew
 Colin Douglas Ewan Finlay Gregor Iain Kenneth Lachlan Neil Niall Ross Struan Torquil Alasdair""",
                  """Campbell Stewart Macdonald Murray Fraser Grant Gordon Ross Sinclair Douglas Hamilton Ramsay Lindsay Cameron Munro
 Mackay Maclean Macleod Robertson Menzies Buchanan Drummond Forbes Graham Kerr Leslie Lennox Wallace Bruce"""),
    "irish": P("""Brian Cormac Conor Donal Eoghan Fergal Fionn Liam Lorcan Niall Padraig Ruairi Séamus Tadhg Turlough Aodh Cathal
 Colm Declan Diarmuid Domhnall Eamon Fintan Kieran Malachy Oisín Rory Art Dermot""",
               """O'Neill O'Brien Murphy Kelly O'Connor Ryan Walsh O'Sullivan McCarthy Gallagher Doherty Kennedy Lynch Murray Quinn
 Moore McLoughlin O'Carroll Connolly Daly Burke Fitzgerald Butler Barry Nolan Duffy Maguire Fitzpatrick"""),
    "polish": P("""Jan Piotr Andrzej Stanisław Tomasz Marcin Paweł Michał Jakub Wojciech Mikołaj Zygmunt Kazimierz Jerzy Adam Łukasz
 Krzysztof Maciej Stefan Józef Antoni Franciszek Bartosz Dominik Tadeusz Filip Leon Hubert""",
                """Nowak Kowalski Wiśniewski Wójcik Kamiński Lewandowski Zieliński Szymański Woźniak Dąbrowski Kozłowski Jankowski
 Mazur Kwiatkowski Piotrowski Grabowski Pawłowski Michalski Nowicki Jaworski Wróbel Malinowski Górski Rutkowski
 Ostrowski Sikora Zalewski Zawadzki Sadowski"""),
    "ruthenian": P("""Ivan Petro Andriy Bohdan Danylo Dmytro Mykola Oleksa Taras Yaroslav Vasyl Yuriy Semen Stepan Hryhoriy Lev
 Mykhailo Roman Ostap Kostiantyn Maksym Hnat Ihor Volodymyr Fedir Zakhar Pavlo Oleh Svyatoslav""",
                   """Kovalenko Shevchenko Bondarenko Tkachenko Kravchenko Melnyk Boyko Kovalchuk Marchenko Savchenko Lysenko Moroz
 Rudenko Polishchuk Honchar Petrenko Kuzmenko Pavlenko Hrytsenko Bilyk Tymoshenko Zinchenko Sydorenko Kharchenko
 Danylenko Mazepa Doroshenko Kotsiubynsky Vynnychenko"""),
    "russian": P("""Ivan Dmitri Alexei Andrei Boris Fyodor Gleb Grigori Ilya Konstantin Lev Maxim Mikhail Nikolai Oleg Pavel Pyotr
 Roman Sergei Stepan Vasili Vladimir Yaroslav Yuri Semyon Timofei Yegor Vsevolod Afanasi""",
                 """Ivanov Petrov Sidorov Smirnov Kuznetsov Popov Sokolov Lebedev Kozlov Novikov Morozov Volkov Solovyov Vasilyev
 Zaitsev Pavlov Semyonov Golubev Vinogradov Belov Orlov Medvedev Fyodorov Makarov Nikitin Zakharov Komarov Kiselyov"""),
    "scandinavian": P("""Erik Olaf Magnus Harald Sven Knut Gustav Anders Lars Nils Per Bjorn Ulf Gunnar Ivar Thorsten Hakon Sigurd Torben
 Axel Birger Folke Halvard Jens Mats Oskar Rolf Steen Valdemar""",
                      """Andersson Johansson Karlsson Nilsson Eriksson Larsson Olsson Persson Svensson Gustafsson Lindberg Lindqvist Berg
 Holm Lund Sandberg Nygaard Hansen Jensen Pedersen Christensen Larsen Sørensen Rasmussen Dahl Bergström Strand
 Nordin Eklund Halvorsen"""),
    "hungarian": P("""István László András Béla Gábor György Imre János Károly Lajos Miklós Pál Péter Sándor Zoltán Ferenc Gergely
 Mátyás Tamás Bálint Dávid Endre Géza Kálmán Zsigmond Dénes Ádám Benedek Csaba""",
                   """Nagy Kovács Tóth Szabó Horváth Varga Kiss Molnár Németh Farkas Balogh Papp Takács Juhász Mészáros Oláh Simon
 Rácz Fekete Szilágyi Török Fehér Gál Kis Szűcs Hegedűs Bognár Lakatos Pál"""),
    "romanian": P("""Ion Mihai Ştefan Vlad Radu Mircea Alexandru Andrei Constantin Dan Gheorghe Nicolae Petru Vasile Bogdan Cristian
 Dragoş Florin Iosif Matei Neagoe Sandu Teodor Tudor Victor Costin Laurenţiu Lupu Radovan""",
                  """Popescu Ionescu Popa Stan Dumitru Gheorghe Constantin Marin Stoica Rusu Munteanu Moldovan Dinu Georgescu Mocanu
 Lazăr Ciobanu Barbu Preda Tudose Lungu Cojocaru Vasile Neagu Sandu Dragomir Florea Matei Cristea"""),
    "greek": P("""Georgios Ioannis Konstantinos Nikolaos Dimitrios Alexios Andreas Basileios Theodoros Michael Manuel Leon Stefanos
 Petros Panagiotis Christos Athanasios Demetrios Eustathios Gregorios Isaakios Kyriakos Leontios Pavlos Sergios
 Thomas Philippos Xenophon""",
               """Papadopoulos Karagiannis Vlachos Nikolaidis Georgiou Makris Oikonomou Dimitriou Palaiologos Komnenos Doukas Laskaris
 Kantakouzenos Angelos Phokas Skleros Argyros Choniates Gabras Kourkouas Melissenos Tornikios Xiphias Mavros
 Zacharias Kallergis Notaras Sphrantzes"""),
    "southslav": P("""Stefan Vuk Nikola Marko Lazar Dragan Miroslav Milan Bogdan Dušan Ivan Petar Radoslav Stjepan Tomislav Zvonimir
 Branko Borislav Dobrislav Goran Mihailo Vojislav Uroš Đorđe Radomir Pavle Vladimir Krešimir Matija""",
                   """Petrović Jovanović Nikolić Marković Đorđević Stojanović Ilić Pavlović Milošević Kovačević Babić Horvat Novak
 Marić Knežević Vuković Lazić Radić Mitrović Popović Savić Kostić Obrenović Branković Lazarević Dragović Pavić"""),
    "arabic": P("""Ahmad Ali Hasan Husayn Ibrahim Isa Khalid Mahmud Muhammad Mustafa Omar Sa'id Salim Tariq Yusuf Zayd Abdullah
 Faris Hamza Jamal Karim Musa Nasir Rashid Samir Walid Idris Harun Bilal""",
                """al-Rashid al-Hakim al-Masri al-Tamimi al-Husseini al-Khatib al-Najjar al-Tajir al-Saffar al-Hamdani al-Dimashqi
 al-Baghdadi al-Halabi al-Qurashi al-Ansari al-Tunisi al-Maghribi al-Andalusi al-Sayyid ibn_Khalid ibn_Yusuf Haddad
 Mansur Qasim Suleiman Nahas"""),
    "persian": P("""Reza Ali Hassan Hossein Mehdi Mohammad Abbas Ahmad Bahram Cyrus Darius Farhad Hormoz Javad Kaveh Khosrow
 Mansur Nader Omid Parviz Rostam Shapur Siavash Tahmasp Yazdan Babak Jamshid Kamran Soheil""",
                 """Tehrani Isfahani Shirazi Tabrizi Mashhadi Yazdi Kermani Hamadani Rezai Hosseini Ahmadi Mohammadi Karimi Rahimi
 Mousavi Farsi Qajar Safavi Zand Bakhtiari Kashani Rashti Gorgani Khorasani Nouri Pahlavi Sassani Daryai Esfandiari"""),
    # the peoples of the realm candidates and of the generals sworn in their lands (2026-12-25, script/ss63/peoples.nut)
    "czech": P("""Petr Jan Jiří Václav Karel Tomáš Jaroslav Zdeněk Vladislav Oldřich Přemysl Bořivoj Vratislav Soběslav Boleslav Břetislav
 Jindřich Ondřej Matěj Vojtěch Prokop Vilém Matyáš Jakub Pavel Lukáš František Josef Antonín Bohuslav Zbyněk Ctibor Hynek
 Bedřich Kryštof Radim Miloš Štěpán Vok Závis""",
               """Pavel Novák Svoboda Novotný Dvořák Černý Procházka Kučera Veselý Horák Němec Pokorný Marek Pospíšil Hájek Jelínek Král
 Růžička Beneš Fiala Sedláček Doležal Zeman Kolář Navrátil Čermák Urban Vaněk Blažek Kříž Kovář Štěpánek Kopecký Konečný Malý
 Holub Trocnovský Lobkovic Šternberk Kolovrat"""),
    "lithuanian": P("""Vytautas Mindaugas Gediminas Algirdas Kęstutis Jogaila Švitrigaila Žygimantas Skirgaila Traidenis Vaišvilkas
 Daumantas Tautvilas Vykintas Erdvilas Liubartas Karijotas Jaunutis Narimantas Vytenis Butigeidis Margiris Aleksandras Jonas Jurgis
 Kazimieras Petras Povilas Simonas Mykolas Tomas Andrius Antanas Darius Rimantas Saulius Arvydas Vaidotas Ramūnas Giedrius""",
                    """Kazlauskas Petrauskas Jankauskas Stankevičius Vasiliauskas Žukauskas Butkus Paulauskas Urbonas Kavaliauskas Navickas
 Radvila Goštautas Astikas Kęsgaila Sapiega Pacas Tiškevičius Oginskis Giedraitis Alšėniškis Chodkevičius Balčiūnas Rimkus Šimkus
 Norkus Mažeika Vaitkus Adomaitis Baranauskas Žemaitis Daukantas Basanavičius Jonaitis Lukošius Mockus Grigas Gudaitis Bagdonas
 Sabonis"""),
    "georgian": P("""Giorgi Davit Bagrat Levan Vakhtang Teimuraz Irakli Luarsab Aleksandre Konstantine Tamaz Zurab Shota Vazha Zaza Lasha
 Avtandil Tariel Merab Otar Rostom Kaikhosro Mamuka Kakhaber Sargis Beka Ivane Zakaria Demetre Archil Mirian Vamek Papuna Revaz
 Nodar Ramaz Gocha Badri Tengiz Guram""",
                  """Bagrationi Orbeliani Dadiani Gurieli Jaqeli Machabeli Amilakhvari Eristavi Tsereteli Abashidze Chavchavadze Andronikashvili
 Mkhargrdzeli Saakadze Cholokashvili Beridze Kapanadze Gelashvili Maisuradze Giorgadze Lomidze Tsiklauri Kiknadze Mchedlishvili
 Rustaveli Javakhishvili Shervashidze Kipiani Baratashvili Makashvili Lortkipanidze Tarkhan Nozadze Gogoladze Kobalia Japaridze
 Gelovani Dadeshkeliani Abuladze Sumbatashvili"""),
    "armenian": P("""Hayk Tigran Ashot Smbat Gagik Vardan Levon Hetoum Ruben Toros Mleh Oshin Artavazd Trdat Aram Grigor Hovhannes Vahan
 Mushegh Vasak Sahak Mesrop Narek Karen Armen Arshak Khachatur Stepanos Avetis Sargis Hrant Davit Zakare Ivane Vahram Kostandin
 Konstandin Bedros Garegin Movses""",
                  """Mamikonian Bagratuni Artsruni Siuni Pahlavuni Zakarian Orbelian Proshian Khachaturian Sargsyan Harutyunyan Hovhannisyan
 Petrosyan Grigoryan Vardanyan Karapetyan Hakobyan Avetisyan Manukyan Gevorgyan Simonian Davtian Kamsarakan Gnuni Rshtuni Khorkhoruni
 Hetoumian Rubenian Vachutian Dopian Beglarian Shahnazarian Abrahamian Melikian Sahakian Terzian Boyajian Nazarian Galstian
 Margarian"""),
    "finnish": P("""Matti Juhani Heikki Antti Pekka Lauri Eerik Olavi Tapani Mikko Jaakko Paavo Kaarle Niilo Tuomas Yrjö Klaus Henrikki
 Simo Kustaa Arvi Kalevi Väinö Ilmari Toivo Urho Kullervo Tapio Ahti Aarne Eino Jussi Risto Martti Pentti Eero Sakari Perttu Olli
 Kauko""",
                 """Korhonen Virtanen Mäkinen Nieminen Mäkelä Hämäläinen Laine Heikkinen Koskinen Järvinen Lehtonen Lehtinen Saarinen Salminen
 Heinonen Niemi Heikkilä Salonen Kinnunen Turunen Salo Laitinen Tuominen Rantanen Karjalainen Jokinen Mattila Savolainen Lahtinen
 Ahonen Ojala Leppänen Väisänen Hiltunen Kallio Miettinen Ilkka Kurki Särkilahti Tavast"""),
    "albanian": P("""Gjergj Gjon Lekë Pal Skënder Karl Andrea Progon Dhimitër Tanush Muzakë Teodor Pjetër Mark Nikollë Ndue Kolë Zef Llesh Prenk
 Dedë Frano Bardhyl Agron Ilir Arbër Besnik Burim Dritan Gent Luan Petrit Shpend Vaso Stefan Vrana Hamza Marin Mihal Tahir""",
                  """Kastrioti Arianiti Dukagjini Topia Muzaka Balsha Shpata Zenebishi Gropa Spani Zaharia Jonima Dushmani Skura Matranga
 Buzuku Bogdani Budi Barleti Bardhi Hoxha Shehu Prifti Gjoka Marku Leka Lleshi Gjeloshi Berisha Krasniqi Gashi Kelmendi Shala Hoti
 Kola Dema Frashëri Vlora Toptani Bushati"""),
    "turkic": P("""Bayezid Orhan Osman Ertugrul Timur Tokhtamysh Edigu Koblandy Alpamysh Aybek Kutuz Bilge Tonyukuk Kultegin Bumin
 Istemi Togrul Arslan Alp Balaban Kubrat Asparuh Konchak Otrok Sharukan Tugay Kasym Janibek Abulkhair Haydar Devlet Mengli Girey
 Ablai Yermak Batyr Temir Ulugbek Yunus Esen""",
                """Arslanov Batyrov Temirov Aydarov Karimov Yusupov Urusov Kuchukov Tarkhanov Nogayev Akhmatov Kipchakov Shirin Barin Argyn
 Mansurov Dughlat Barlas Jalair Kerey Naiman Konyrat Kangly Bayandur Salur Kayi Afshar Bayat Yazir Kunduz Karachay Balkar Toksoba
 Olberli Burchoglu Tatarkhan Beklemish Ishbulat Sabanci Demir"""),
}
