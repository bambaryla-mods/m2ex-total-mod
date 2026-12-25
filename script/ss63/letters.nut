// Dynamic event letters: the sender (CORE module, no event handlers of its own).
//
// send() raises a normal ENGINE event message (campaign.raiseEvent) addressed to the local player ONLY. Everything that
// wants a letter calls this; nothing else in the mod talks to raiseEvent. The rules live here:
//   - player only: factionIds = [local faction id]; no local player (AI-only view) -> nothing is sent
//   - at most MAX_PER_TURN letters per campaign turn; the rest are dropped, not queued
//   - a key can have a cooldown in turns (so a repeating trigger cannot spam), or fire once ever (`once`)
//
// State (saved): ::persistent.letters = { turn, count, last = {key -> turn}, done = {key -> true}, log = [ {turn, key, title} ] }
// Callers outside this file should wrap the call: try { require("ss63.letters").send(...) } catch (e) {}

const MAX_PER_TURN = 3
const LOG_KEEP = 40

// Chronicle kinds that never pop up (user 2026-12-10: "they should go in the chronicle and not pop up, because sometimes
// i get dozens and miss the important ones"). A letter with one of these annal kinds, or with opts.quiet, is only
// written into the Chronicle: the world's news about other factions (wars, alliances, battlefields and the risen dead,
// fallen capitals, last cities, ranks, arrivals, revivals and falls). Letters about our own realm still pop up.
let CHRONICLE_ONLY = { world = true, capital = true, shadow = true, fall = true }

function say(msg) {
    println($"ss63.letters: {msg}")
    error($"ss63.letters: {msg}\n")
}

function P() {
    return require("ss63.util").saved("letters", { turn = -1, count = 0, last = {}, done = {}, log = [] })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

// Id of the local (human) faction, or -1.
function playerId() {
    let id = ::game.localFactionId()
    return id == null ? -1 : id
}

// Name of the local faction ("commonwealth"), or "".
function playerName() {
    return ::game.localFaction()?.name ?? ""
}

// Most letter bodies are composed as one run of sentences, which reads as a grey block on the scroll (user 2026-12-18:
// "often unreadable due to formatting"). Three sentences or more become paragraphs of two, an odd one standing alone at
// the top. A body that already has line breaks is left as written. Quoted speech is never broken up.
function paragraphs(body) {
    if (body.indexof("\n") != null)
        return body
    let cuts = []        // index of the space after each sentence
    local quoted = false
    let len = body.len()
    for (local i = 0; i < len - 2; ++i) {
        let ch = body[i]
        if (ch == '"')
            quoted = !quoted
        if (quoted || body[i + 1] != ' ')
            continue
        let stop = ch == '"' && i > 0 ? body[i - 1] : ch
        if (stop != '.' && stop != '!' && stop != '?')
            continue
        if (body[i + 2] >= 'a' && body[i + 2] <= 'z')
            continue
        if (stop == '.' && (i < 3 || body[i - 2] == ' ' || body[i - 3] == ' '))
            continue     // an initial or a short form: "J. Nowak", "St. Louis"
        cuts.append(i + 1)
    }
    let n = cuts.len() + 1
    if (n < 3)
        return body
    local out = ""
    local from = 0
    for (local k = (n % 2 == 1 ? 1 : 2); k < n; k += 2) {
        out += body.slice(from, cuts[k - 1]) + "\n\n"
        from = cuts[k - 1] + 1
    }
    return out + body.slice(from)
}

// key       identity for cooldown / once, e.g. "capital:rohan"
// picture   an eventpics name (ui/<culture>/eventpics/<picture>.tga)
// opts      { cooldown = turns before the same key may fire again, once = true, x, y = map tile for the button,
//             urgent = true: not held back by MAX_PER_TURN (rare, important letters: faction revivals),
//             annal = kind: also written into the Chronicle (annals.nut), even when the turn limit drops the letter;
//             annalData = the row's small number table,
//             quiet = true: Chronicle only, no popup (as are the CHRONICLE_ONLY annal kinds) }
// Returns true when a letter was raised.
function send(key, picture, title, body, opts = null) {
    local o = opts ?? {}
    // a title may start with a place written "the Ruins of ..." (court voice, 2026-11-25): capitalise its first letter
    if (typeof title == "string" && title.len() > 0)
        title = title.slice(0, 1).toupper() + title.slice(1)
    if (typeof body == "string" && body.len() > 0)
        body = paragraphs(body.slice(0, 1).toupper() + body.slice(1))
    let c = ::game.campaign()
    if (c == null || !c.isOpen)
        return false
    let pid = playerId()
    if (pid < 0)
        return false
    let st = P()
    let now = turnNow()
    if (st.turn != now) {
        st.turn = now
        st.count = 0
    }
    if (o?.once == true && key in st.done)
        return false
    let cd = o?.cooldown ?? 0
    if (cd > 0 && (key in st.last) && now - st.last[key] < cd)
        return false
    // the Chronicle keeps the letter even when the turn limit drops it (annals.nut)
    // a letter the limit dropped may be tried again next turn: write its row only once (once keys) or once a turn
    if ((o?.annal ?? "") != "" && (st?.annaled?[key] == null || (o?.once != true && st.annaled[key] != now))) {
        if (!("annaled" in st))
            st.annaled <- {}
        st.annaled[key] <- now
        try { require("ss63.annals").add(o.annal, title, body, o?.x ?? -1, o?.y ?? -1, o?.annalData) } catch (e) { say($"annal failed for {key}: {e}") }
    }
    // Chronicle only: no popup, not counted against MAX_PER_TURN; cooldown / once still apply
    if (o?.quiet == true || (((o?.annal ?? "") in CHRONICLE_ONLY))) {
        st.last[key] <- now
        if (o?.once == true)
            st.done[key] <- true
        say($"chronicle only [{key}] {title}")
        return false
    }
    if (st.count >= MAX_PER_TURN && o?.urgent != true) {
        say($"dropped (turn limit): {key}")
        return false
    }
    local ok = false
    try {
        ok = c.raiseEvent(picture, title, body, false, o?.x ?? -1, o?.y ?? -1, [pid])
    }
    catch (e) {
        say($"raiseEvent failed for {key}: {e}")
        return false
    }
    if (!ok)
        return false
    st.count++
    st.last[key] <- now
    if (o?.once == true)
        st.done[key] <- true
    st.log.append({ turn = now, key = key, title = title })
    if (st.log.len() > LOG_KEEP)
        st.log.remove(0)
    say($"sent [{key}] {title}")
    return true
}

// Has the once-only key already fired?
function fired(key) {
    return key in P().done
}

// Clear a once-only key so it can fire again (used when a trigger turned out to be wrong and is reset).
function forget(key) {
    let st = P()
    if (key in st.done)
        st.done.$rawdelete(key)
}

return { send, paragraphs, fired, forget, playerId, playerName, turnNow }
