# Knightly orders: decisions so far and the roster survey (2026-11-29)

> **2026-12-14: five orders changed (built).** The **Knights of the Tau** replace the Livonians and the **Eagle Watch** the Red
> Cross, with the same characteristics. Their units, the Teutons', the Lazarites' and Montesa's knights use Warcraft models
> from the unit library: archers and crossbowmen in the order's colours are the sergeants, the footmen are the knights.
> Montesa's sergeants wear the order's old knights' model. These five orders also have Sergeant Crossbowmen. Special
> units: Knights of Tyr and Paladins of the Silver Hand (Tau), Eagle Watch Paladins, and Lazarite Marines, Vanguard
> Two-handers and Royal Guard Halberdiers. Tools: `_session_tools/wtw_orders/`. The survey below is the 2026-11-29 state.

Brainstorm in progress. Nothing built. The order mechanics are settled; the rosters are being worked out.

## Decisions so far (user)

- The Hunters' Order stays the mission giver. It is a volunteer outfit, so the fighters come from the **orders**.
- **10 orders:** Templars, Hospitallers, Teutonic Order, Livonian Order, Santiago, Montesa, St Lazarus, Red Cross,
  Dawnguard, Hunters' Order. Dobrzyn and the Swan were dropped.
- **Won mission:** a window lists the orders (companies left, characteristic) plus Refuse. The chosen order sends
  3 companies from its roster (delivered like reward_units today). An empty order is greyed out. This replaces the
  current hunt rewards; the gold reward goes. The "Hates" traits stay. Oathkeepers are untouched.
- **Pools:** 10 companies per order, Teutons 20. Dead companies do not return.
- **Refill:** Sejm motion = one chosen order back to full, and ALL recruiting stops for 3 turns. Every 3rd refusal
  (Claude's number) = +2 companies to the emptiest order.
- **Units:** CW stats for role and tier, 60% of a CW unit's men. Never recruitable.
- **Characteristics** (flat: one company = full effect; different orders stack; land effects need a company
  standing anywhere in the province):

| Order | Characteristic |
|---|---|
| Templars | Hell (demons) lose 10% of their men before battle |
| Hospitallers | war scars heal +3 points a turn faster |
| Teutons | biggest pool (20) |
| Livonians | +20% campaign movement for their army |
| Santiago | every non-Polish faith -2 points a turn, Polish gains them |
| Montesa | +20% public order |
| St Lazarus | 15% of non-order losses restored after any battle the army survives |
| Red Cross | beastmen lose 10% before battle |
| Dawnguard | undead lose 10% before battle |
| Hunters' Order | beastmen faith -3 points a turn |

- **Roster template** (every order):
  Professional: Sergeant Spearmen, Sergeant Swordsmen, Sergeant Bowmen, Sergeant Light Cavalry, Sergeant Arquebusiers.
  Elite: Knights, Dismounted Knights, Knight Crossbows, Knight Two-handers, Knight Halberds.
- Shared sergeant bodies (one body per slot, recoloured per order) are acceptable, but **not to be done yet**.
- Sources: SS6.3 (files already installed), MEDM_1185, CRPFR, Tsardoms. **Not** 1648 or TESTWUP (the Dawnguard and
  Hunters' units are already installed in SS6.3 and count as SS6.3).

## Roster grid

- **R** = a real unit of this order exists (reuse or import as is).
- **S** = sheet match: a body with this weapon exists, and the order already has a coat sheet for that body type.
  Pair them; no painting.
- **W** = weapon swap: the order's own body gets the weapon from another model (the gunmen/halberd pipeline).
- **P** = paint: nothing in the order's colours fits a body with this weapon; a new coat sheet is needed.
- **?** = the body exists but its texture family is not verified yet.

| Order | Spear | Sword | Bow | Light cav | Arquebus | Knights | Dismounted | Crossbow | Two-hander | Halberd | Ready (R+S) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Templars | R | R | S | S | S | R | R | R | R | R | 10 |
| Hospitallers | R | S | S | R | W | R | R | S | R | W | 8 |
| Teutons | R | R | R | R | R | R | R | R | R | R | 10 |
| Livonians | S | S | S | S | S | R | R | R | S | S | 10 |
| Santiago | R | S | S | S | W | R | R | S | S | W | 8 |
| Montesa | S | S | S | S | W | R | R | S | S | W | 8 |
| St Lazarus | S | ? | P | ? | P | R | S | P | R | S | 5 (+2?) |
| Red Cross | S | S | P | S | P | R | S | P | S | P | 6 |
| Dawnguard | P | P | P | P | P | R | R | R | W | W | 3 |
| Hunters' Order | R | R | R | R | W | R | W | W | W | W | 6 |

Totals: about 78 ready, 12 weapon swaps, 10-12 paint jobs.

## Per order: what fills each slot

### Templars
- Spear: MEDM templar_sergeant (EN_Lmail, spear + shield); SS6.3 SS_Templar_Spearmen (3 armour levels, mesh only); MEDM koj templar brothers (already in the Jerusalem protectorate: clone).
- Sword: SS6.3 SS_Templar_Swordsmen (3 levels, mesh only); alt. MEDM Outremer men-at-arms.
- Bow: S, CRPFR order_archers (EN_Lmail) + en_lmail_hmail_templar. MEDM's own templar_longbowmen entry has no mesh.
- Light cav: S, CRPFR order_riders (EN_Lmail, lance) + templar sheet.
- Arquebus: S, CRPFR order_arquebusiers (LN_Lmail) + ln_lmail_hmail_knights_templar + "european cb gun_knights_templar".
- Knights: SS6.3 knights_templar (3 levels, SS_Templars); MEDM juk/koj; CRPFR.
- Dismounted: SS6.3 dismounted_knights_templar (3 levels); MEDM koj (5 variants).
- Crossbow: MEDM templar_crossbowmen (mail); SS6.3 SS_templar_crossbowmen_ug1 (brigandine).
- Two-hander: MEDM templar_zweihander (2 levels); alt. SS6.3 Holy Sepulchre canons (2H sword).
- Halberd: SS6.3 SS_voulgier (3 levels); alt. Solomon's Guard (poleaxe, SS_pplate_guard).
- Extras: Templar Praeceptors, Confanoniers, Grand Master, Marshal, templar monks (all meshes/models on disk).

### Hospitallers (= Knights of St John)
- Spear: MEDM Hospitaller_spearmen. Sword: S, EN_Lmail sword body + en_lmail_hmail_hospitaller1. Bow: S, order_archers + hospitaller1.
- Light cav: SS6.3 SS_Lancers_StJohn (2 levels, mesh only); MEDM mounted brother-sergeants; Tsardoms Brothers-in-Arms.
- Arquebus: W (no Hospitaller sheet for a gun body).
- Knights: SS6.3 knights_hospitaller (3 levels); MEDM koj; CRPFR; Tsardoms (3 levels + barded horse).
- Dismounted: SS6.3 (3 levels); MEDM koj; Tsardoms (3 levels, mace).
- Crossbow: S, CRPFR order_crossbowmen (EN_Lmail) + hospitaller1 (no Hospitaller crossbow attachments: borrowed).
- Two-hander: Tsardoms Hospitaller Sergeants (2H axe).
- Halberd: W. SS6.3 SS_rhodes_guard (Rhodes = the Hospitallers' seat) has no Hospitaller coat; paint it instead if preferred.
- Coat sheets: cm_standard, cm_fancy, en_lmail_hmail, SS_standard, SS_pplate, heater shields, horses.

### Teutonic Order (all CRPFR, in teutonic_order colours)
Order Sergeant (spear) / Order Infantry (sword, 3 levels) / Order Archers / Order Auxiliary Cavalry (spear) or
Order Riders (lance) / Order Arquebusiers (3 levels) / Teutonic Knights (CRPFR, MEDM, Tsardoms) or Ritterbrueder /
Dismounted Order Knights or Dismounted Ritterbrueder / Order Crossbowmen / Order Heavy Swordsmen (2H sword, 3 levels)
or Order Heavy Footmen (2H axe) / Order Halberdiers (3 levels; already in SS6.3 as ren_crpf_order_halberdiers).
Extras: macemen, guard, pavise spearmen and swordsmen, militia, lancers, heavy and veteran knights, Halbbrueder,
Hochmeister and general models.

### Livonian Order
- CRPFR's faction slot `aztecs` is Livonia. Every CRPFR Teutonic Order unit carries a second coat set in Livonia
  colours (every body type, plus shields, horses and sprites). So all 5 sergeant slots, the two-handers and the
  halberds are the CRPFR order units in their Livonia coats.
- Knights: MEDM Livonian Knights (lance + mace, 3 levels, mesh only). Dismounted: MEDM Dismounted Livonian Knights (mace, 2-3 levels).
- Crossbow: MEDM Portaspada Crossbowmen ("sword-bearers" = Sword Brethren, pavise, 2 levels); alt. Livonian Auxiliaries.
- Open: what CRPFR's Livonia coat looks like has not been seen yet (render before deciding).

### Santiago / Montesa
- Both have en_lmail_hmail + en_pplate coat sheets, heater shields and horses, so any CRPFR order body of those
  types fits: sergeant (spear), pavise swordsmen or sword brethren (sword), archers, riders (light cav), crossbowmen,
  heavy swordsmen (2H).
- Santiago real units: MEDM Sergeant Santiago (spear), Knights (3 levels), Dismounted (3 levels).
- Montesa real units: MEDM Knights of Montesa and Dismounted Montesa (sword).
- Arquebus and halberd: W (both CRPFR bodies are LN_Lmail, no coat for that type).

### St Lazarus
- Knights: SS6.3 Knights_of_StLazarus (3 levels, SS_standard_lazarus). Two-hander: SS6.3 SS_Dism_StLazarus (2H axe, 3 levels, mesh only).
- Dismounted: S, SS_dism_templars + SS_standard_lazarus. Spear: S, SS_Heavy_Spearmen ug1 (SS_pplate) + SS_pplate_lazarus.
- Halberd: S, Solomon's Guard (poleaxe, SS_pplate) + SS_pplate_lazarus.
- ?: SS_Templar_Swordsmen and SS_Lancers_StJohn may take the Lazarus sheets; their texture family is not verified.
- P: bow, arquebus, crossbow (no Lazarus sheet for those bodies).

### Red Cross (CRPFR)
- Knights: CRPFR Order of Redcross (2 levels). Shields found: "Final Crusader_redcross" in CRPFR attachment sets.
- Coat sheets: cm_standard_redcross, mtw2_en_pplate_redcross. So: Dismounted = dismounted_order_knights (CM),
  Light cav = halbbruder (CM), Sword = dismounted_halbbruder (CM; weapon not verified), Spear = order_spearmen
  (EN_Pplate), Two-hander = order_heavy_footmen (EN_Pplate, 2H axe).
- P: bow, arquebus, crossbow, halberd.

### Dawnguard / Hunters' Order (installed TESTWUP units)
- Dawnguard: knights, Dawnguard Regiment (dismounted), crossbowmen. Two-hander and halberd = W on the foot body.
  The 5 sergeant slots need a lighter look: P (or W on the foot body, which would look like the elites).
- Hunters: pikemen (spear), infantry (sword), archers, mounted skirmishers (light cav), cavalry (knights).
  Arquebus = W on the archers; dismounted, crossbow, two-hander, halberd = W on the infantry.
