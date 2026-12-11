// Monster bane (2026-12-01): polearm infantry hits monsters harder.
//   M2EX's `category monster` (Minotaurs, Bestigors, trolls - set in the EDU by _session_tools/monster_units.py) and
//   each unit type's monsterEffect: a flat attack bonus the engine's own combat code adds to every MELEE hit on a
//   monster (tested 2026-12-01: missile hits ignore it, so crossbows/guns get nothing - the user dropped them).
//   No battle-time logic: the value is written once into each unit type record after the databases are read. The
//   records live for the whole process and are not saved, so this runs on every launch (gameInit, or at once on a
//   script_reload).
// Bonus by weapon (the user's numbers): spear +4, pike +6, halberd +8 (infantry). Hunters' Order units get +8 on top
//   (so Hunters' spearmen +12, Hunters' halberdiers +16, any other Hunters unit +8).
// Not a UI module: no saved state.

const SPEAR = 4
const PIKE = 6
const HALBERD = 8
const HUNTERS = 8

let HUNTER_PREFIXES = ["ord_hunters_"]
// Halberd units on other skeletons (2H axe/sword, poleaxe) are recognisable only by their IN-GAME name: the internal
// type names are stale in places ("British Halberdmen" shows as Support Spearmen, "Polish Light Halberds" are now
// two-handers). Two real halberd units carry the word only in their type name, so they are listed by type.
let HALBERD_WORDS = ["halberd", "glaive", "poleax", "billm"]
let HALBERD_TYPES = { ["Halberdiers"] = true, ["aum Rhun Halberd"] = true }

function has(s, words) {
    foreach (w in words)
        if (s.indexof(w) != null)
            return true
    return false
}

// The polearm bonus of one skeleton name: halberd / pike / spear, else 0.
function animBonus(anim) {
    let a = (anim ?? "").tolower()
    if (a.indexof("halberd") != null)
        return HALBERD
    if (a.indexof("pike") != null)
        return PIKE
    if (a.indexof("spear") != null)
        return SPEAR
    return 0
}

// The polearm bonus of an infantry type, by its primary-weapon skeleton (halberds also by in-game name). A unit that
// THROWS its primary (javelins) fights with its secondary, so that skeleton counts too; guns and bows do not.
function weaponBonus(t) {
    if (t.category != ::Enum.UnitCategory.infantry)
        return 0
    if (t.name in HALBERD_TYPES || has((t.displayName ?? "").tolower(), HALBERD_WORDS))
        return HALBERD
    local best = animBonus(t.primaryAnim)
    if (best == 0 && t.hasProjectile(0)) {
        let p = (t.projectileName(0) ?? "").tolower()
        if (p.indexof("javelin") != null || p.indexof("dart") != null)
            best = animBonus(t.secondaryAnim)
    }
    return best
}

function isHunter(t) {
    foreach (p in HUNTER_PREFIXES)
        if (t.name.indexof(p) == 0)
            return true
    return false
}

function bonusFor(t) {
    let cat = t.category
    if (cat != ::Enum.UnitCategory.infantry && cat != ::Enum.UnitCategory.cavalry)
        return 0
    return weaponBonus(t) + (isHunter(t) ? HUNTERS : 0)
}

local applied = false

function apply() {
    let n = ::units.count()
    if (n == 0)
        return false
    local set = 0, noAnim = 0
    for (local i = 0; i < n; ++i) {
        let t = ::units.at(i)
        if (t == null || !t.valid)
            continue
        if (t.category == ::Enum.UnitCategory.infantry && t.primaryAnim == null)
            ++noAnim
        let v = bonusFor(t)
        if (t.monsterEffect != v)
            t.monsterEffect = v
        if (v != 0)
            ++set
    }
    applied = true
    println($"ss63 monster_bane: monsterEffect on {set} of {n} unit types (infantry without a skeleton: {noAnim})")
    if (noAnim > 0)
        error($"ss63 monster_bane: {noAnim} infantry types had no primaryAnim yet - polearm bonus may be missing\n")
    return true
}

// For review and tests: every type with a bonus, as "value name" lines in the log.
function dump() {
    for (local i = 0; i < ::units.count(); ++i) {
        let t = ::units.at(i)
        let v = t?.monsterEffect ?? 0
        if (v != 0)
            error($"MONBANE {v} {t.name} | {t.primaryAnim} | {t.projectileName(0)}\n")
    }
}

::events.on("gameInit", function(...) {
    apply()
})
// safety net for a launch path that never shows the main menu (auto-loaded save, command-line battle)
::events.on("campaignTick", function(...) {
    if (!applied)
        apply()
})
::events.on("battleTick", function(...) {
    if (!applied)
        apply()
})

// a console script_reload runs long after gameInit: apply now if the databases are already there
if (::units.count() > 0 && (::units.get("Minotaurs")?.primaryAnim ?? null) != null)
    apply()

return { apply, dump, bonusFor, isApplied = @() applied }
