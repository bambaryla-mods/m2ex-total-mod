// DEV TEST (2026-12-25): several armies from one order (training.nut). Throwaway campaign with three mustering grounds, two of
// Polonus (Thorn, Plock) and one of Britonus (Krakow), and stocked cities. Lines: TMULTI PASS / FAIL / DONE.
let U = require("ss63.util")
let T = require("ss63.training")
let f = U.factionNamed("commonwealth")
local bad = 0
let check = function(tag, ok, info = "") { if (!ok) bad++; log($"TMULTI {ok ? "PASS" : "FAIL"} {tag} {info}") }
let ground = @(p) T.grounds().findvalue(@(s) s.name.startswith(p))
let a = ground("Thorn"), b = ground("Plock"), k = ground("Krakow"), none = ground("Gdansk")
let ready = function(school, t) { let e = T.stock(school).findvalue(@(x) x.t == t); return e?.left ?? 0 }
let state = function() { let r = {}; foreach (sc in ["polonus", "britonus"]) foreach (e in T.stock(sc)) r[e.t] <- e.left; return r }
let same = function(x, y) { if (x.len() != y.len()) return false; foreach (i, v in x) if (y?[i] != v) return false; return true }
const SW = "Polish Swordsmen of Empire"
const BR = "British Empire archers"

foreach (g in [a, b, k]) if (T.orderOf(g) != null) check($"call off {g.name}", T.cancel(g) == null)
let start = state(), money = f.money
let left = ready("polonus", SW)
let half = left / 2

check("nothing chosen", T.order({}) != null && T.order({ [a.name] = { [SW] = 0 } }) != null)
check("more than the cities have between two grounds", T.order({ [a.name] = { [SW] = half + 1 }, [b.name] = { [SW] = left - half } }) == "The cities no longer have all of these units", $"{left}")
check("one army too large stops all", (T.order({ [a.name] = { [SW] = 1 }, [b.name] = { ["Polish Empire archers"] = 21 } }) ?? "").indexof("holds 20") != null)
check("a ground without a school stops all", (T.order({ [a.name] = { [SW] = 1 }, [none.name] = { [SW] = 1 } }) ?? "").indexof("no military school") != null)
check("a ground that is not ours stops all", T.order({ [a.name] = { [SW] = 1 }, Nowhere = { [SW] = 1 } }) == "This mustering ground is not ours")
f.money = 700
check("money for two of three stops all", T.order({ [a.name] = { [SW] = 1 }, [b.name] = { [SW] = 1 }, [k.name] = { [BR] = 1 } }) == "We cannot pay for these armies", $"{f.money}")
f.money = money
check("nothing was taken by the refusals", same(state(), start) && f.money == money && T.orderOf(a) == null && T.orderOf(b) == null)

let stockOf = @(sc) T.stock(sc)
let cut = T.fit({ [a.name] = { [SW] = left - 1 }, [b.name] = { [SW] = 5 }, [none.name] = { [SW] = 2 }, Nowhere = { [SW] = 2 } }, stockOf)
check("fit cuts the plans to the pools", cut.len() == 2 && cut[a.name][SW] == left - 1 && cut[b.name][SW] == 1)
let q = T.quoteAll({ [a.name] = { [SW] = half }, [b.name] = { [SW] = left - half } }, stockOf)
let per = {}
foreach (_g, x in q.by) foreach (u in x.take) per[u.lot.s.name] <- (per?[u.lot.s.name] ?? 0) + 1
local over = false
foreach (e in T.stock("polonus")) if (e.t == SW) foreach (lot in e.lots) if ((per?[lot.s.name] ?? 0) != lot.n) over = true
check("two armies empty every city exactly", !q.short && q.n == left && !over)

check("three at once", T.order({ [a.name] = { [SW] = half }, [b.name] = { [SW] = left - half }, [k.name] = { [BR] = 2 } }) == null)
check("the price of all three", money - f.money == T.orderOf(a).cost + T.orderOf(b).cost + T.orderOf(k).cost, $"{money - f.money}")
check("the pools", ready("polonus", SW) == 0 && ready("britonus", BR) == start[BR] - 2)
check("a ground in training stops a second order", (T.order({ [a.name] = { ["Polish Empire archers"] = 1 } }) ?? "").indexof("already") != null)
check("call off one", T.cancel(b) == null && T.orderOf(b) == null && T.orderOf(a) != null && ready("polonus", SW) == left - half)
check("and order it anew beside the others", T.order({ [b.name] = { [SW] = 3 } }) == null && T.orderOf(b).units.len() == 3)
// all come out in one turn; a ground lost meanwhile loses only its own army
let at = {}
foreach (g in [a, b, k]) { T.orderOf(g).due = T.turnNow(); at[g.name] <- g.army?.unitCount ?? 0 }
let want = { [a.name] = T.orderOf(a).units.len(), [b.name] = 3 }
k.changeOwner(U.factionNamed("slave"), false)
T.turnTick()
foreach (g in [a, b]) check($"{g.displayName} has its army", (g.army?.unitCount ?? 0) == at[g.name] + want[g.name] && T.orderOf(g) == null, $"{g.army?.unitCount} was {at[g.name]}")
check("the lost ground's army is gone, no other", ::persistent.training.orders.len() == 0)
log($"TMULTI DONE {bad} failed")
