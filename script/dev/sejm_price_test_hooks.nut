// DEV TEST (2026-11-22) for the Sejm's random prices (Task 2 of 2026-11-22-sejm-prices-generals-watchtowers-plan.md).
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete the copy.
// Marks the capital's province Polonus (established), builds fake motions and resolves/accepts them. Logs SEJMTEST: lines.
function say(msg) {
    error($"SEJMTEST: {msg}\n")
}

let U = require("ss63.util")
local done = false
local fails = 0

function check(name, ok, detail = "") {
    if (ok)
        say($"PASS {name}")
    else {
        fails++
        say($"FAIL {name} {detail}")
    }
}

function myTurnReady() {
    let c = ::game.campaign()
    return c != null && U.mapUp() && c.currentFaction?.id == ::game.localFaction()?.id && ::ui.canEndTurn()
}

function cleanPrices() {
    ::persistent.prices <- { list = [], frozen = ::persistent?.prices?.frozen ?? {}, masons = ::persistent?.prices?.masons ?? {} }
    require("ss63.prices").sync()
}

function run() {
    let S = require("ss63.sejm")
    let D = require("ss63.sejm_data")
    let Pr = require("ss63.prices")
    let Sc = require("ss63.schools")
    let f = U.factionNamed("commonwealth")
    let A = f.capital
    ::persistent.schools.prov[::stratMap.region(A.regionId).name] <- { s = "polonus", done = true }
    Sc.applyHidden()
    cleanPrices()
    let st = ::persistent.sejm
    st.pledges = []
    let now = ::game.campaign().turnNumber
    let rid = S.voters()[0]
    let ids = D.prices.map(@(p) p.id)
    check("sejm_prices_data", ids.len() == 6 && ids.indexof("pledge") != null && ids.indexof("masons") != null, $"{ids}")

    function motion(raised, school) {
        return { boon = "order", raised, halves = [[rid]], votes = { [rid] = { yes = true, p = 1.0, school } }, state = "voting" }
    }

    // drawn on pass
    let m = motion(now, "polonus")
    st.motion = m
    S.resolve(m)
    check("sejm_price_drawn", m.state == "terms" && ids.indexof(m?.price) != null, $"state={m.state} price={m?.price}")
    // seeded: same motion, same price
    let again = S.drawPrice(m)
    check("sejm_price_seeded", again == m?.price && S.drawPrice(m) == again, $"{again} vs {m?.price}")
    let draws = {}
    for (local r = 0; r < 12; ++r)
        draws[S.drawPrice(motion(now + r, "polonus"))] <- true
    say($"draws over 12 raised turns: {draws.keys()}")
    check("sejm_price_varies", draws.len() >= 3, $"{draws.len()}")

    // each price charged on accept
    foreach (p in D.prices) {
        cleanPrices()
        st.pledges = []
        let mm = motion(now, "polonus")
        mm.state = "terms"
        mm.decider <- "polonus"
        mm.maxSize <- 1
        mm.termsUntil <- now + 2
        mm.price <- p.id
        st.motion = mm
        let text = S.priceText(p.id, "polonus", 2)
        let err = S.accept(1)
        if (p.id == "pledge")
            check("sejm_price_each pledge", err == null && st.pledges.len() == 1 && st.pledges[0].school == "polonus" && st.pledges[0].left == 1,
                $"err={err} {st.pledges.len()}")
        else {
            let act = Pr.active()
            check($"sejm_price_each {p.id}", err == null && act.len() == 1 && act[0].owner == "sejm" && act[0].school == "polonus"
                && act[0].kind == p.kind && act[0].until == now + p.years(1) && Pr.isOn("polonus", p.kind),
                $"err={err} {act.len()} {act?[0]?.kind} until={act?[0]?.until} want {now + p.years(1)}")
        }
        check($"sejm_price_text {p.id}", text.len() > 10, text)
        say($"text {p.id}: {text}")
    }
    // the size scales the duration
    cleanPrices()
    let m3 = motion(now, "polonus")
    m3.state = "terms"
    m3.decider <- "polonus"
    m3.maxSize <- 3
    m3.termsUntil <- now + 2
    m3.price <- "tax"
    st.motion = m3
    S.accept(3)
    check("sejm_price_size", Pr.active().len() == 1 && Pr.active()[0].until == now + 6, $"{Pr.active()?[0]?.until}")

    // crown: size 1 at once, no price
    cleanPrices()
    st.pledges = []
    let mc = motion(now, "crown")
    st.motion = mc
    S.resolve(mc)
    check("sejm_crown_free", st.motion == null && mc?.price == null && Pr.active().len() == 0 && st.pledges.len() == 0, $"price={mc?.price}")

    // reject: free
    cleanPrices()
    let mr = motion(now, "polonus")
    st.motion = mr
    S.resolve(mr)
    let rerr = S.reject()
    check("sejm_reject_free", rerr == null && Pr.active().len() == 0 && st.pledges.len() == 0)

    // view lists the running Sejm prices
    cleanPrices()
    Pr.charge("sejm", "polonus", "order", 2)
    Pr.charge("research", "polonus", "income", 2)
    let vp = S.view()?.prices ?? []
    check("sejm_view_prices", vp.len() == 1 && vp[0].kind == "order", $"{vp.len()}")
    cleanPrices()
    st.motion = null
    say($"=== DONE fails={fails}")
}

::events.on("campaignTick", function(...) {
    if (done || !myTurnReady())
        return
    done = true
    try {
        run()
    }
    catch (e) {
        say($"ERROR {e}")
        say($"=== DONE fails=error")
    }
})
