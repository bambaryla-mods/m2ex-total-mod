# Settlement placement scan: Europe, Near East, North Africa, Arabia (2026-11-14)

Proposals only. Nothing in this file has been applied yet.

## How the scan works

- **Data:** `_session_tools/map/placement_scan.py` reads the gazetteer in `placement_gazetteer.py`, which gives the real coordinates and an importance from 1 to 5 for the 247 settlements in this area. The raw results are in `placement_scan.json`.
- **Fit:** for each settlement, a leave-one-out local fit converts real coordinates to tiles, using its neighbours weighted by distance. Neighbours that disagree with the fit get less weight. This accounts for the map's own regional distortion, so "off" means off compared with the nearby cities, not compared with an ideal projection.
- **Scale:** about 13–15 tiles per degree. The Italy and Poland passes changed names when a city was more than ~15 tiles off.
- **"Under"** is the real town nearest the settlement's current tile.
- **Room for a new city:** the distance from the real spot to the nearest existing settlement. 15 tiles or more is fine, 12–15 is tight, and under 12 is too busy.

Priorities (yours):
1. Important cities come before less important ones.
2. Add a new city at the real spot and rename the old one, but only where the area isn't crowded.
3. The more important city becomes the bigger settlement.

**How the changes would be made:**
- **Renames:** the English name in `imperial_campaign_regions_and_settlement_names.txt`, plus the Polish name in `gen_realms.py` POLISH where one exists. Internal ids stay the same, so nothing else breaks. A relaunch is enough.
- **New cities:** carved with `carve_regions.py` and `region_data.py`, then the realm freeze plus the generators (realms, garrisons, map panel), and a `map.rwm` rebuild. The new important city takes over the old settlement's level and buildings, and the renamed old one drops one level. A new campaign is needed.

---

## A. New city plus a rename (important city, room at its real spot)

| # | City (importance) | Off | Now sits on | Real spot | Room | Proposal |
|---|---|---|---|---|---|---|
| A1 | **Seville** (5) | 24 | Badajoz / Mérida | (470,455) | 15 to Córdoba | Add **Seville** at its real spot, carved from the Seville and Cadiz provinces. It takes Seville's town level. Rename the old settlement **Badajoz** (Extremadura), one level lower. |
| A2 | **Lübeck** (4) | 22 | Rostock | (707,692) | 17 to Hamburg | Add **Lübeck** at its real spot as the bigger settlement, raised to town. Rename the old village **Rostock**. Lübeck should be the Hanseatic capital, and right now it's a village in the wrong place. |
| A3 | **Baia → Suceava** (3) | 21 | Iași | (933,600) | 25 to Brașov | Add **Suceava**, the Moldavian capital, at Baia's real spot. It becomes the bigger one and Moldova's realm capital. Rename the old Baia **Iași**. |
| A4 | **Messina** (3) *optional* | 19 | Cosenza (currently shown as "Reggio") | (781,463) | 15 to Syracuse | Add **Messina** in north-east Sicily. Rename the current "Reggio" **Cosenza** to match where it actually stands. Sicily goes from 2 to 3 settlements. |
| A5 | **Bulgar** (3) *optional, tight* | 50 | Saratov / Ukek (lower Volga) | (1269,706) | 16 to Kazan, 12 to Kazan's real spot | Rename the current Bulgar **Ukek**, the Golden Horde city on the Volga, which suits its spot. Only add a new **Bulgar** south of Kazan if you accept a crowded Volga bend. Otherwise just rename. |

## B. Rename only (no room, or the misplaced name matters less than what's under it)

| # | Settlement now | Off | Sits on | Rename to | Why |
|---|---|---|---|---|---|
| B1 | Bratislava | 30 | Brno / Olomouc | **Brno** (Moravia) | Its real spot is 13 tiles from Vienna, too busy. Brno, the Moravian capital, gives the Bohemia realm Prague and Brno, which fits better than Bratislava did. |
| B2 | Staufen | 30 | Basel / Strasbourg | **Strasbourg** | Strasbourg (importance 3) is far more important than Hohenstaufen castle (1). |
| B3 | Rodosto | 33 | Varna | **Varna** | Rodosto is unimportant, and the tile is plainly Varna on the Black Sea coast. It also gives Bulgaria a port. |
| B4 | Munkács | 69 | Trenčín / Nitra | **Nitra** | Nitra, the old principality seat, is where it stands. Munkács's real spot is 22 from Kassa, but the city isn't important. |
| B5 | Skye | 50 | Irish Sea, between Ulster and Wales | **Mann** (Castletown) | It sits where the Isle of Man is. That was the Kingdom of Mann and the Isles, which fits the Argyll realm. |
| B6 | Argyll | 28 | Glasgow / Clyde | **Dumbarton** | Dumbarton was the capital of Strathclyde and stands on the Clyde. |
| B7 | Mayo | 25 | Cork | **Cork** | It's in the Munster realm, and Cork is Munster's city. |
| B8 | Wicklow | 14 | Waterford / Kilkenny | **Waterford** | Waterford was the Norse-Irish port. |
| B9 | Braga | 17 | Santiago de Compostela | **Santiago** | Santiago (importance 3) is the pilgrimage city, more important than Braga (2). Braga's real spot is 5 from Oporto, too busy. |
| B10 | Korela | 80 | Olonets / Beloozero | **Beloozero** | Beloozero was an early Rus town (importance 1). Korela's real spot, the west shore of Lake Ladoga, has room; a **Ladoga** or **Vyborg** city could go there later. |
| B11 | Hannover | 24 | Erfurt / Goslar | **Erfurt** | Erfurt was the bigger medieval town. Hannover's real spot is 15 from Hamburg. |
| B12 | Augsburg | 18 | Ulm | **Ulm** | Augsburg's real spot is 4 tiles from Munich, which has no room. Ulm was the Swabian free imperial city. Alternative: keep Augsburg there, the way we kept Chernigov. |
| B13 | Malatya | 22 | Sivas | **Sivas** | Sivas (importance 3) was the Seljuk and Danishmend city, more important than Malatya (2). |
| B14 | Murom | 17 | Nizhny Novgorod | **Nizhny Novgorod** | Nizhny Novgorod (importance 3) is more important than Murom (2). |
| B15 | Sopron | 15 | Székesfehérvár | **Székesfehérvár** | The Hungarian royal coronation city (importance 3). |
| B16 | "Kharkiv" (internal Poltava) | 19 | Izium | **Izium** | This is a correction to the Poland pass: the Kharkiv label sits on Izium. |
| B17 | Izium (internal) | 38 | Luhansk, on the Donets | **Sharukan** (Cuman town on the Donets) | This frees the Izium name for B16. The modern "Luhansk" would also do. |
| B18 | Carlisle | 18 | Lancaster / Chester area | **Lancaster** | The British chain is shifted south. Carlisle's real spot is 15 from Edinburgh, so it can't be added. |
| B19 | Lodz *(offered before)* | 16 | Sieradz | **Sieradz** | Sieradz was the historic duchy seat. Łódź was a village until the 1800s. |
| B20 | Corinth *(optional)* | 13 | Mistra | **Mistra** | Mistra was the capital of the Morea. Corinth is just as famous, so this is your call. |
| B21 | Poitiers *(optional)* | 18 | Limoges | **Limoges** | The two are equally important. Poitiers's real spot is 14 from Angers. |
| B22 | Linz *(optional)* | 13 | Graz | **Graz** | Graz was the capital of Styria. |

## C. Keep as is (important, too busy to move, offset no bigger than what we accepted for Chernigov)

- **Chernigov** (21): your decision.
- **Wrocław** (13, on Legnica), **Zaragoza** (13, on Huesca), **Mainz** (13), **Zara** (13), **Derbent** (16, on Tarki, which is its real neighbour), **Madrid** (12), **Kutaisi** (12) and **Aquileia** (13). All are under 1° off; renaming them would lose a more important name.

## D. Low confidence: map edges and regions whose coastline itself is distorted

The fit can't be trusted here. Either there are too few anchor cities, or the coast doesn't match reality, so for some the "real spot" falls in the sea. I'd fix these by eye on the map, not from the numbers.

- **Arabia:** Mecca (21), Sanaa (20), Aden (35, on Mukalla), Zabid (18), Shibam (17), Shihr (18), Sur (42), Sharjah (29), Al-Mu'miniya (14) and Zafar (12). The whole Yemen and Hadramaut chain seems shifted east by about one city. If you want it fixed, the most useful single change is renaming Aden → **Mukalla** and adding a new **Aden** at about (1133,207), 15 tiles from Zabid.
- **Libyan coast:** Tobruk (37), Benghazi (17), Sirte (17). The coast is stretched.
- **Urals and the north-east extension:** Perm (44), Ufa (33), Ustyug (34), Kholmogory (37), Khlynov (20), Yelabuga (13), Serdobinskaya (39), Jaiksk (19), Saraychik (15), Embi (27). These positions came from the 2026-11-13 extension's own projection.
- **Steppe and Caucasus fringe:** Sarkel (21), Maghas (21), Yelets (17, on Voronezh), Samsun (16), Amasya (12), Baku (12), Cadiz (12; the fit puts it on the Moroccan shore, which is a coastline artefact).
- **Norway valleys:** Elverum and Hamar. They were placed deliberately in the river valleys on 2026-11-13.

---

## Suggested order if you approve

1. **B renames** (text only, one relaunch): B1–B19, plus whichever optional ones you want.
2. **A new cities** in one map batch: A1 Seville, A2 Lübeck, A3 Suceava, plus A4 and A5 if you want them. Each one gets a carve preview checked before applying, then a validator run, a `map.rwm` rebuild and a new-campaign check.
3. **D Arabia** by eye, only if you want it.
