// DEV: Phase 0 spikes for the "Realms" plan (dynamic titles, city names, region titles).
// Run on the campaign map from the console:   script_run mods/SS6.3/script/dev/realms_probe.nut
// Everything is logged with the prefix "realms_probe:" to the console (println) and to system.log.txt (error(),
// because SS6.3 logs at level error). Search the log for "realms_probe:".
//
// To undo the test changes:   ::realmsProbeRestore <- true     then run the script again.
// (A save made while the test names are active keeps "Barony of Probe-Test" only if displayName is saved - that is
// one of the things this probe finds out. Do not keep such a save.)
//
// Sections:
//   1 Faction.displayName of gondor      2 leader title text key + leader displayName
//   3 CharacterRecord.shortName / displayName on a commonwealth character
//   4 event payload dump (handlers stay installed until the game is restarted or script_reload)

let GONDOR = "gondor"
let PLAYER = "commonwealth"
let TITLE_KEY = "EMT_GONDOR_FACTION_LEADER_NAME"
let TEST_NAME = "Barony of Probe-Test"
let TEST_TITLE = "Baron %S"
let FIELDS = ["faction", "settlement", "character", "characterRecord", "targetCharacter", "targetCharacterRecord",
    "targetFaction", "targetSettlement", "regionId", "targetRegion", "targetRegionId", "coords"]
let EVENTS = ["GeneralCaptureSettlement", "OccupySettlement", "CharacterComesOfAge", "AgentCreated", "BrotherAdopted",
    "NewAdmiralCreated", "BecomesFactionLeader", "FactionTurnStart"]

function say(msg) {
    println($"realms_probe: {msg}")
    error($"realms_probe: {msg}")
}

function factionByName(name) {
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f != null && f.name == name)
            return f
    }
    return null
}

// Best-effort one-line description of any value a payload field may hold.
function describe(v) {
    if (v == null)
        return "null"
    local t = typeof v
    if (t == "string" || t == "integer" || t == "float" || t == "bool")
        return $"{t} {v}"
    local parts = [$"<{t}>"]
    foreach (prop in ["name", "displayName", "shortName", "label", "regionId", "tileX", "tileY", "x", "y"]) {
        try {
            let p = v[prop]
            if (p != null)
                parts.append($"{prop}={p}")
        }
        catch (e) {}
    }
    try {
        if (t == "array" || t == "table")
            parts.append($"len={v.len()}")
    }
    catch (e) {}
    local s = ""
    foreach (p in parts)
        s = s == "" ? p : $"{s} {p}"
    return s
}

function currentText(key) {
    local out = null
    try {
        out = ::game.text(key)
    }
    catch (e) {
        say($"game.text('{key}') threw: {e}")
    }
    return out
}

// persists across script_run (a fresh run of this file does not lose the originals)
local root = getroottable()
if (!("realmsProbeSaved" in root))
    root.realmsProbeSaved <- {}
let saved = root.realmsProbeSaved

if (::game.localFaction() == null) {
    say("no campaign running - open the campaign map first")
    return
}

// ---------------------------------------------------------------- restore mode
if (("realmsProbeRestore" in root) && root.realmsProbeRestore == true) {
    say("RESTORE mode")
    try {
        let g = factionByName(GONDOR)
        if (g != null && "gondorName" in saved) {
            g.displayName = saved.gondorName
            say($"gondor displayName restored to '{g.displayName}'")
        }
        else
            say("no saved gondor displayName (probe was not run in this session); nothing restored")
    }
    catch (e) { say($"restore displayName threw: {e}") }
    try {
        if ("titleText" in saved && saved.titleText != null && saved.titleText != "") {
            let ok = ::game.setText(TITLE_KEY, saved.titleText)
            say($"leader title text restored to '{saved.titleText}' (setText returned {ok})")
        }
        else
            say("no saved leader title text; nothing restored")
    }
    catch (e) { say($"restore title threw: {e}") }
    try {
        let g = factionByName(GONDOR)
        if (g != null && g.leader != null && "leaderName" in saved) {
            g.leader.displayName = saved.leaderName
            say($"gondor leader displayName restored to '{g.leader.displayName}'")
        }
    }
    catch (e) { say($"restore leader displayName threw: {e}") }
    root.realmsProbeRestore <- false
    return
}

say("=== Phase 0 probe start ===")

// ---------------------------------------------------------------- 1 faction displayName
try {
    let g = factionByName(GONDOR)
    if (g == null)
        say("1: no faction 'gondor'")
    else {
        if (!("gondorName" in saved))
            saved.gondorName <- g.displayName
        say($"1: gondor displayName BEFORE = '{g.displayName}' (original kept: '{saved.gondorName}')")
        g.displayName = TEST_NAME
        say($"1: gondor displayName AFTER set = '{g.displayName}'")
        say("1: NOW CHECK ON SCREEN that gondor shows as '" + TEST_NAME + "' in: (a) faction list / faction summary, (b) diplomacy screen, (c) the settlement scroll of a gondor city (hover or select one). Then SAVE, LOAD, and check all three again plus run this script again to read the name back (survives a save?).")
    }
}
catch (e) { say($"1: threw: {e}") }

// ---------------------------------------------------------------- 2 leader title
try {
    let g = factionByName(GONDOR)
    let leader = g?.leader
    if (!("titleText" in saved))
        saved.titleText <- currentText(TITLE_KEY)
    say($"2: text '{TITLE_KEY}' currently = '{currentText(TITLE_KEY)}' (original kept: '{saved.titleText}')")
    if (leader == null)
        say("2: gondor has no leader record")
    else {
        if (!("leaderName" in saved))
            saved.leaderName <- leader.displayName
        say($"2: gondor leader displayName BEFORE = '{leader.displayName}'")
    }
    local ok = null
    try {
        ok = ::game.setText(TITLE_KEY, TEST_TITLE)
        say($"2: game.setText returned {ok}; text now = '{currentText(TITLE_KEY)}'")
    }
    catch (e) { say($"2: game.setText threw: {e}") }
    if (ok != true) {
        try {
            let tbl = ::Enum.StringTable.expanded
            let ok2 = ::scripting.setTextTable(TITLE_KEY, TEST_TITLE, tbl)
            say($"2: scripting.setTextTable returned {ok2}; textTable now = '{::scripting.textTable(TITLE_KEY, tbl)}'")
        }
        catch (e) { say($"2: setTextTable fallback threw: {e}") }
    }
    if (leader != null)
        say($"2: gondor leader displayName AFTER = '{leader.displayName}' (a cached name may need a refresh: end turn or reselect)")
    say($"2: NOW CHECK ON SCREEN whether gondor's leader reads '{TEST_TITLE}' style (e.g. 'Baron <name>') in the character panel / faction summary / diplomacy. Check again after the next turn and after save+load.")
}
catch (e) { say($"2: threw: {e}") }

// ---------------------------------------------------------------- 3 shortName / displayName
try {
    let f = factionByName(PLAYER)
    if (f == null)
        say("3: no faction 'commonwealth'")
    else {
        local rec = null
        for (local i = 0; i < f.characterRecordCount; ++i) {
            let r = f.characterRecord(i)
            if (r == null)
                continue
            if (r.isLeader() || r.character == null || !r.isAlive || !r.isMale)
                continue
            rec = r
            break
        }
        if (rec == null)
            say("3: no non-leader commonwealth character record found")
        else {
            let origShort = rec.shortName
            let origDisplay = rec.displayName
            say($"3: record shortName='{origShort}' lastName='{rec.lastName}' displayName='{origDisplay}'")
            try {
                rec.shortName = "William"
                say($"3: shortName set to 'William' -> shortName='{rec.shortName}' displayFirstName='{rec.displayFirstName}' displayName='{rec.displayName}'")
            }
            catch (e) { say($"3: setting shortName 'William' threw: {e}") }
            try {
                rec.shortName = origShort
                say($"3: shortName restored -> '{rec.shortName}' displayName='{rec.displayName}'")
            }
            catch (e) { say($"3: restoring shortName threw: {e}") }
            try {
                rec.displayName = "Free Text Probe Name"
                say($"3: displayName set to free text -> '{rec.displayName}'")
            }
            catch (e) { say($"3: setting displayName threw: {e}") }
            try {
                rec.displayName = origDisplay
                say($"3: displayName restored -> '{rec.displayName}'")
            }
            catch (e) { say($"3: restoring displayName threw: {e}") }
            say("3: if 'William' was rejected or the name looks wrong (blank / missing-key text) in the character panel, shortName needs the faction's descr_names list.")
        }
    }
}
catch (e) { say($"3: threw: {e}") }

// ---------------------------------------------------------------- 4 event payloads
function dumpPayload(evName, e) {
    say($"4: [{evName}] payload type={typeof e}")
    if (e == null)
        return
    foreach (name in FIELDS) {
        local v = null
        try {
            v = e[name]
        }
        catch (ex) {
            say($"4: [{evName}]   {name}: THREW {ex}")
            continue
        }
        if (v != null)
            say($"4: [{evName}]   {name} = {describe(v)}")
    }
    local keys = ""
    try {
        foreach (k, v in e)
            keys = $"{keys} {k}"
        if (keys == "")
            keys = " (none)"
        say($"4: [{evName}]   foreach keys:{keys}")
    }
    catch (ex) {
        say($"4: [{evName}]   foreach over payload threw: {ex}")
    }
}

if (!("realmsProbeInstalled" in root)) {
    root.realmsProbeInstalled <- true
    foreach (evName in EVENTS) {
        let nm = evName
        try {
            ::events.on(nm, function(e) {
                try {
                    if (nm == "FactionTurnStart") {
                        let lf = ::game.localFaction()
                        if (e?.faction?.name != lf?.name)
                            return
                    }
                    dumpPayload(nm, e)
                }
                catch (ex) { say($"4: handler {nm} threw: {ex}") }
            })
            say($"4: handler registered for {nm}")
        }
        catch (ex) { say($"4: events.on('{nm}') threw: {ex}") }
    }
    say("4: NOW PLAY to trigger events: end turn (FactionTurnStart), capture/occupy a settlement with an army (GeneralCaptureSettlement / OccupySettlement), make a general come of age or adopt (CharacterComesOfAge, BrotherAdopted), create an agent (AgentCreated), make an admiral (NewAdmiralCreated), change a faction leader (BecomesFactionLeader). Then read system.log.txt for 'realms_probe: 4:'.")
}
else
    say("4: handlers already installed in this session (::realmsProbeInstalled), not registering again")

say("=== Phase 0 probe done. To undo: ::realmsProbeRestore <- true  and run the script again ===")
