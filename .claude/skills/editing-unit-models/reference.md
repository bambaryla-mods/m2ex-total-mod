# Unit model reference (SS6.3 on M2EX)

## Tools (`_session_tools/unit_models/`, add it to `sys.path`)
| File | Use |
|---|---|
| `m2mesh.py` | `Mesh(path)`: `.groups` (each has `cat`, `name`, `tris`), `.positions()`, `.bone_idx()`, `.array(i)`, `.vertex_bytes(v)`, `.append_vertices(per_array_bytes, n)`, `.save()`. Round-trips byte-exactly. |
| `modeldb.py` | `parse(text)` returns `(count, count_span, entries with 'span')`. `emit(entry)` returns CRLF text. To replace in place: `t[:s0] + emit(e).rstrip('\r\n') + t[s1:]`. To append: also bump the count. |
| `texio.py` | `load(path)` returns `(RGBA image, header48)`. `save(path, img, header48)` writes DXT5 with a full mip chain. |
| `texpreview.py` | Textured preview using the u = 0.5 rule (back, side and three-quarter views; primary or secondary mode). |
| `render.py` | Flat-colour preview by group category (red = primary, yellow = secondary, blue = shield). Good for geometry. |
| `build_meshes.py` | The worked example for both units. It includes island packing and coverage masking. |
| `build_gunmen.py` | Generic gunman builder. `TARGETS` = model → (source modeldb entry, texture faction, gun). `GUNS` = musket (Ostland `svet_prost_1`, MTW2_Musket) and bandolet (`gun_1` of the built `dale_bandolet` since 2026-12-11, when the original donor wybraniecka was gone; MTW2_Fast_Arquebus), plus rifle and thunderer. `--list`, `--groups`, `--recipes`, `--db`, `--prefix`; `register_gunmen.py` adds built models to any mod's modeldb. Site guide: site/pages/gunmen.html. Packs into the attachment copy first, then the body copy, and writes `manifest.json`. |
| `install_gunmen.py` | Installs the manifest: modeldb, EDU (clones Gondor Arquebusiers), EDB (next to the Gondor Arquebusiers lines), text and cards. Backups go to `data/_backup_gunmen_2026-11-09/`. |
| `install.py` | The worked example for modeldb, EDU, EDB, text and UI cards, with backups and a `--dry` option. |

Python on Windows: pass Windows paths (`C:\...`) to `sys.path`, not `/c/...`.

## Unit cards
- **Where cards go:** a unit with the `mercenary_unit` attribute takes its card from `ui/units/mercs/#<dictionary>.tga` and ignores the faction folder. All Polish units and our gunmen have it. Put the card in both folders. If it's missing, the game shows the knife-man placeholder.
- `ui/units/<faction>/#<dictionary>.tga` is 48x64 RGBA. The LOTR-faction style is one soldier cut out on a transparent background.
- To make one, ask the user for an in-game screenshot of a soldier. Colour-keying the grass doesn't work, so trace a polygon around the front soldier: head to tabard hem, with the weapon.
- Draw the mask at 4x scale and downscale it for anti-aliasing. Crop to 3:4, resize with LANCZOS to 48x64, and apply a light unsharp mask.
- **Save the card like the game's own cards:** RLE TGA (header byte 2 = 10), 32-bit, with no TGA 2.0 footer. That's `save_card()` in `make_cards.py`. Matching the game's format is a precaution. The placeholder we actually hit came from the mercs-folder rule above, not from the TGA format.
- `_session_tools/unit_models/make_cards.py <dir with images\N.png>` holds a `JOBS` table: image → (dictionary, 3:4 crop box, outline). It writes the cards and a review sheet. Trace against a 50 px grid overlay of the screenshot.
- All six gunmen cards were made this way on 2026-11-09. Batch 3 cards (all 9 units) are in `make_cards_batch3.py`. The user cares less about the `ui/unit_info` pictures.

## .mesh layout
- Header, then the groups: `str category`, `str name`, `[2 bytes, first group only]`, `u32 ntri`, `u16 idx[3*ntri]`, then a trailer (29 bytes for the first group, 23 after). The trailer holds Boost object IDs, so the group count is fixed.
- Then the vertex arrays, each a `u32 count` plus data. LOD0 has 7 arrays: uv `2f`, weights `2f`, pos `3f`, bone `4B` (byte2 = main bone, byte1 = second bone or 255), normal `4B`, tangent `4B`, binormal `4B`. LOD1/2 have only the first 5.
- The first `u32 == N` after the groups is the mesh vertex count, 26 bytes before the UV array's own count. `m2mesh` picks the alignment where the UVs decode sanely.
- The tail holds the bounding sphere (×2), the bone names (23 standard bones: 0 pelvis, 5 torso, 12 rhand, 15 lelbow, 16 lhand, 20 weapon …) and `characterlod0` data. It's identical across models.
- Categories: `primaryactiveN` is drawn with the primary weapon and `secondaryactiveN` with the secondary (including stowed gear). Other categories are body or equipment variants. Repeated categories are random variants.
- Weapons are bound to bone 12 or 20. Bind poses differ by about 2 cm between modellers: compare the centroids of the right-hand vertices.

## Texture rule details
- u < 0.5 reads the body texture at x = 2u·W. u ≥ 0.5 reads the attachment texture at x = (2u−1)·W. v maps straight.
- To copy art from source model S to target T:
  1. Source pixel = `((2u−1)·W_S, v·H_S)`.
  2. Find free texels in T's attachment sheet: black, and not covered by any original triangle with u ≥ 0.5 (dilated by 6 px).
  3. Paste each UV island with a 3 px pad. Copy the normal map the same way.
  4. New UV = `(0.5 + x/(2·W_T), y/H_T)`.
- Keep the target's original textures and original UVs. Only the new vertices get new UVs. Enlarging sheets or rescaling UVs breaks things.
- The headers are junk constants; reuse any file's 48 bytes. Sizes 1024² and 2048x1024 both work.

## modeldb entry
`name`, `scale`, LODs `[(mesh, distance)]`, per-faction tex `[(faction, diff, norm, sprite)]`, per-faction attachment `[(faction, diff, norm, 0)]`, mounts `[{type, pskel, sskel, pri[], sec[]}]`, then 7 torch tokens. Copy the torch tokens from the source. All 2910 original entries parse.

## Units built so far (2026-11-09; backups in `data/_backup_units_2026-11-09/`)
- **Commonwealth Men at Arms**: `pl_men_at_arms_sword(_ug1)` built from `pl_armats(_ug1)`. 21 lances hidden, 6 swords promoted to primary.
- **Gondor Arquebusiers**: `gondor_infantry_arquebus`.
  - From `NGU/swordsmen_lod0` plus the Ostland Handgunners' `svet_prost_1` gun.
  - Textures: the original NGU body texture, and `ss63_custom/gondor_arq_att_*` (the Gondor attachment sheet plus the gun islands).
  - Groups: gun in `primary_1`, sword in `shield_1`, shieldbelts hidden.
  - Officers come from the Handgunners.
- **Batch 2 (built with `build_gunmen.py`; backups in `data/_backup_gunmen_2026-11-09/`):**
  - Musket: Arnor Arquebusiers (`arnor_infantry`) and Dol Amroth Arquebusiers (`dol_amroth_men`).
  - Bandolet: Rohan (`rohan_swordsmen`), Dale (`swordsmen`) and Eriador (`merchant_militia`) Bandolet Infantry.
  - All use the Gondor Arquebusiers' stats and are Commonwealth units.
- **Roster change:** Ciezka Jazda Zawodowa and Commonwealth Men at Arms were removed entirely: EDB, EDU, text, `script/ss63/recruit_groups.nut` and their cards. Backup in `data/_backup_remove_units_2026-11-09/`.
  - Removing only the EDB lines is not enough. Custom battle lists every unit whose EDU `ownership` includes the faction.
- **Pospolite Ruszenie Mounted:** Polish Swordsmen of Empire mounted (Pospolite Ruszenie Mounted) has `armour_ug_levels 0, 18` with `pl_men_at_arms_sword_ug1` as the last upgrade. Level 18 is the first level the plate armourer gives the Commonwealth (about 1305, event ESC_TANARUKK). The user found level 5 (blacksmith, about 1125) too early.
- Hand offset: use the centroid of the bone-12 vertices in the `Hands` group (all models agree within 2 cm). Taking every bone-12 vertex includes weapons and gives the wrong offset.

## Batch 3 (2026-11-09; `build_gunmen.py` / `install_gunmen.py`; backups in `data/_backup_gunmen_stage3/`)
- **Musket:**
  - Uruk Arquebusiers (`mordor_uruks`)
  - Yrch Arquebusiers (`Heavy_uruk_sword`, with `cats` Sword/Shield)
  - Thorn Arquebusiers (`dorwin_maa217`, Thorn Bladesmen)
  - Angmarim Arquebusiers (`angmar_infantry`)
- **Bandolet:**
  - Goblin Bandolet Infantry (`goblin_orcs`)
  - Ondonti Bandolet Host: a mixed unit of `rhudaur_bandolet` and `heavy_orcs_bandolet`, from the Ondonti Sword Host models.
- **Rifle (Greystokes Rifles template):**
  - Erynnor Riflemen (`galadhrim_heavy_spearmen`)
  - Eldar Riflemen (`elf_spear`)
  - Lorien Riflemen (`lorien_spear`; one island packed at 60%)
- **Thunderer (Thunderers template):** Iron Thunderers (`dwarven_crossbowmen`).
  - An experiment the user chose: LOTR dwarf body on the Warhammer dwarf skeleton. Expect stretching.
  - The gun slung on the back pokes above the head.
- `m2mesh` now accepts non-ASCII part names. Several elf meshes name their parts in cp1251 Russian.
- **After testing (same day):**
  - Iron Thunderers were removed: "look ridiculous". The LOTR dwarf body on the Warhammer dwarf skeleton doesn't work, so don't retry it.
  - Yrch and Thorn switched to the Greystokes rifle (Yrch Riflemen, Thorn Riflemen).
  - Lorien switched to `bandolet_sabre`: the bandolet plus wybraniecka's sabre as sidearm, for targets with no sword (Lorien Bandolet Infantry).
  - Replacing a unit: `uninstall_gunmen.py <data> <tag> <Dict...> [--dry]`. It removes the EDU block, EDB lines, text, cards, modeldb entries and custom files, with a backup in `data/_backup_remove_<tag>/`. Then build and install the replacement.

- **Weapon tints:** set the target option `"tint": "dark"` (Yrch, goblins, Ondonti, Angmarim; the user kept the Uruk Arquebusiers musket untinted) or `"gold"` (elves) in `build_gunmen.py`.
  - It recolours only the pasted weapon islands in the unit's own texture copy. The normal map and the model are unchanged.
  - To apply it, rebuild and copy just the `*_att_*.texture` files. Pre-tint backup: `data/_backup_tint_2026-11-09/`.

## Gunmen moved to their factions (2026-11-09; `faction_gunmen.py`; backup `data/_backup_faction_gunmen_2026-11-09/`)
- **Single units** now belong to their original faction. They're recruited only from the top level of the castle `missiles` chain, as `recruit_pool "X" 1 0.12 2 0 requires factions { fac, }`:
  - `marksmans_range` for eriador, uruks, yrch, goblins, silvan, noldor and dominion.
  - `archery_range` for gondor, arnor, amroth (Dol Amroth), rohan, dale, ondonti, eldar and thorns.
- **Stats** = template baseline (Gondor Arquebusiers / Greystokes Rifles) × faction ratio.
  - The ratio is the faction's average infantry divided by the average of the human factions, for men, attack, defence, morale and cost.
  - User direction is enforced on top: elves men ≤ 0.7 and attack ≥ 1.4; goblins men 1.4 and attack 0.7.
- **Officers** come from the source unit, or from the faction's first infantry unit whose officer models have that faction's textures.
- **Model textures:** the modeldb entries got texture lines for the new owner faction. Without them, the unit crashes or shows without textures.
- **Commonwealth mixes** (soldiers blocks, recruited next to `Handgunners`):
  - Elven Rifle Company (Eldar + Erynnor)
  - Dúnedain Arquebusier Company (Gondor, Arnor, Dol Amroth; the user had Angmarim taken out)
  - Northmen Bandolets (Rohan, Dale, Eriador)
  - Rule: same species + same gun, two or more units. **No orcs in Commonwealth mixes** (the user's rule).
  - Mixed cards are composites of the member cards.
- **Adunaim Riflemen** (added later): `castamir` (Adunaim Armsmen) with the rifle. The non-standard `shield_belts` category is hidden via `hide`. Owned by adunaim, recruited from the marksman's range, never mixed (user).
  - **Adding a unit later:** add it to `TARGETS` (build_gunmen), `UNITS` (install_gunmen) and `SINGLES` (faction_gunmen). Run the build, then install, then `faction_gunmen.py`. The faction script is re-runnable: it rebuilds single-unit recruitment and skips mixes that already exist.
- **Prices normalised** (user request): every gunmen unit and mix costs by strength = men × (gun + melee/2) × (10 + armour + defence).
  - The anchor is the Gondor Arquebusiers baseline (60 men, 7, 12, 9, 11), priced 400 recruit / 300 upkeep / 1000 custom.
  - `faction_gunmen.py` recomputes this on every run.
  - Upkeep follows the anchor's 75% of recruit. That is steep next to SS elites (Greystokes Rifles: 1800 recruit / 200 upkeep).

## Faction artillery (2026-11-09; `artillery_factions.py`; backup `data/_backup_artillery_2026-11-09/`)
- **22 units** cloned from the Commonwealth artillery templates (same engine and stats):
  - templates: Arnor Cannon `basilisk`, Arnor Serpentine `serpentine`, Arnor Ribault `monster_ribault`, Arnor Rockets `rocket_launcher`, Empire Mortar `empire_mortar`.
  - recruited at `siege_works` (city) and `c_siege_works` (castle) with `requires factions { fac, } and event_counter ESC_STANDING 1` (date 315, about 1415).
- **Who gets what** (as the user specified):
  - serpentines: elves (eldar, silvan, noldor) and thorns
  - rockets: ondonti, goblins, noldor, thorns
  - cannons: uruks, yrch, adunaim, dominion
  - mortars: dunedain (gondor, arnor, amroth), dwarves (norgebor, alpenluin, laconum) and yrch
  - ribaults: northmen (rohan, dale, eriador)
- **Crews:** one `<fac>_gun_crew` modeldb entry per faction. All gunpowder templates share the `MTW2_Crew_Basilisk` crew skeleton (sword primary), whatever the engine.
  - The faction's own ballista crew mesh where it has a unique one.
  - Otherwise an infantry mesh with the shields hidden (Lorien, Ondonti, Adunaim, Dominion, Thorns).
  - Dwarves: the Warhammer `dwarfs_cannon_crew` on its own `MTW2_Crew_Culverin`, with the blue cloth recoloured per faction (Erebor blue, Ered Luin green, Khazad-dum red). Never put LOTR dwarf meshes on a human crew skeleton.
- The cards are copies of the template cards for now.

## Unit sounds (2026-11-09)
- **Sounds are keyed by unit type NAME lists.** A unit on no list gets default sounds; for gunmen that's the bow reload and fire.
  - Gun shot and impact: `unit` lists in `descr_sounds_weapons.txt`.
  - Fire and reload: `type` lists in `descr_sounds_units_fire.txt`.
- **The game reads the compiled `data/sounds/events.dat` + `events.idx`, NOT the text files.**
  - Deleting the pack to force a rebuild FAILS in SS6.3: `export_descr_sounds_stratmap_voice.txt` doesn't parse and the accent table is short.
  - The game then runs with broken sounds. Never delete the pack. The October text-only `snd_fix.py` never took effect for this reason.
- **Use `events_patch.py <data> [--apply]`.** It patches the compiled pack directly (idempotent, with backup):
  - It appends names to every compiled list that contains an anchor, with the same qualifier, and fixes block sizes and offsets in the idx.
  - Anchors: `Handgunners` for guns; `NE Cannon`, `NE Serpentine`, `NE Ribault`, `AS Rocket Launcher`, `NE Mortar` for artillery.
  - Format: idx = 20-byte header + N × (4, offset, size, flag), contiguous blocks.
  - Lists are a u32 count, then either `name\0 + u32 qualifier` (weapons) or plain `name\0` (fire/reload).
  - A qualifier u32 also parses as a fake short list, so take the EARLIEST valid list start that reaches the anchor.
  - Merge edits per list: one list can hold several anchors.
- `sound_lists.py` keeps the text lists in sync (documentation only). Backup: `data/_backup_sound_lists_2026-11-09/`.
- **Adding a gun or artillery unit:** add its name to `events_patch.py` and rerun it.
