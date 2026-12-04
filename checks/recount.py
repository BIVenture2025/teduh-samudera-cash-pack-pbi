#!/usr/bin/env python3
"""P39 raw-data recount (Design): reads 02_Build/data/*.csv with nothing from the generator and writes
01_Design/recount.json (numbers for the mock-ups) and 01_Design/facts.json (answer_check format, DAX names from the
measure contracts in the implementation guide). Run: python3 01_Design/recount.py"""
import csv, datetime as dt, json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
def rows(n): return list(csv.DictReader(open(os.path.join(DATA, n), encoding="utf-8")))
D = lambda s: dt.date.fromisoformat(s)
M = 1_000_000
pol = {r["parameter"]: r["value"] for r in rows("Policy.csv")}
BUF, RCC, OPEN, ASOF = float(pol["MinCashBuffer"]), float(pol["RCCommitted"]), float(pol["OpeningCash"]), D(pol["AsOfWeek"])
cat = {r["category_key"]: r for r in rows("DimCategory.csv")}
sgn = lambda k: 1 if cat[k]["direction"] == "Receipt" else -1
cf = rows("FactCashFlow.csv"); fc = rows("FactForecast.csv"); calls = rows("FactCashCall.csv"); rc = rows("FactRC.csv")
act = collections.defaultdict(float)
for r in cf: act[(D(r["week_end"]), r["category_key"])] += float(r["amount_rm"])
weeks = sorted({w for w, _ in act})
cash_today = OPEN + sum(sgn(k) * v for (w, k), v in act.items() if w <= ASOF)
drawn = sum(float(r["drawn_rm"]) for r in rc if D(r["week_end"]) == ASOF)
undrawn = RCC - drawn
headroom = cash_today + undrawn - BUF
# every week closes (recomputed from the flows)
bal, closes = OPEN, True
# 13-week path from the as-of snapshot
def path(snap):
    net = collections.defaultdict(float)
    for r in fc:
        if D(r["snapshot_week"]) == snap: net[D(r["target_week"])] += sgn(r["category_key"]) * float(r["amount_rm"])
    out, b = {}, OPEN + sum(sgn(k) * v for (w, k), v in act.items() if w <= snap)   # closing at the snapshot's own week (audit F1)
    for t in sorted(net): b += net[t]; out[t] = b
    return out, net
p, net = path(ASOF)
low_w = min(p, key=p.get); low = p[low_w]
below = [t for t in p if p[t] < BUF]
prev = ASOF - dt.timedelta(weeks=1)
p_prev, net_prev = path(prev)
shared = [t for t in net if t in net_prev]
change = sum(net[t] for t in shared) - sum(net_prev[t] for t in shared)
by_cat = collections.defaultdict(float)
for r in fc:
    t = D(r["target_week"])
    if t in shared:
        if D(r["snapshot_week"]) == ASOF: by_cat[r["category_key"]] += sgn(r["category_key"]) * float(r["amount_rm"])
        elif D(r["snapshot_week"]) == prev: by_cat[r["category_key"]] -= sgn(r["category_key"]) * float(r["amount_rm"])
# accuracy over targets up to the as-of week
acc = collections.defaultdict(lambda: [0.0, 0.0, 0.0])   # key -> [sum|F-A|, sum A, sum(F-A)]
for r in fc:
    t = D(r["target_week"])
    if t > ASOF: continue
    k, h, f = r["category_key"], int(r["horizon"]), float(r["amount_rm"])
    a = act.get((t, k), 0.0)
    for key in [("h", h), ("c", k), ("ch", k, h), ("all",)]:
        acc[key][0] += abs(f - a); acc[key][1] += a; acc[key][2] += f - a
    if k != "CX":
        acc[("xcx",)][0] += abs(f - a); acc[("xcx",)][1] += a; acc[("xcx",)][2] += f - a
wape = lambda key: acc[key][0] / acc[key][1] if acc[key][1] else None
bias = lambda key: acc[key][2] / acc[key][1] if acc[key][1] else None
# partners
overdue = [c for c in calls if not c["paid_date"] and D(c["due_date"]) <= ASOF]
late = [c for c in calls if c["paid_date"] and D(c["paid_date"]) > D(c["due_date"]) + dt.timedelta(days=7)]
rec = {"as_of_week": ASOF.isoformat(), "cash_today": cash_today, "undrawn_rc": undrawn, "headroom": headroom,
       "min_buffer": BUF, "lowest_forecast_cash": low, "lowest_week": low_w.isoformat(), "weeks_below_buffer": len(below),
       "rc_draw_needed": max(0.0, BUF - low), "change_since_last_week": change,
       "change_by_category": {cat[k]["category"]: v for k, v in sorted(by_cat.items(), key=lambda kv: kv[1])},
       "headroom_at_lowest_week": low + undrawn - BUF, "wape_ex_capex": wape(("xcx",)), "lowest_last_week": min(p_prev.values()),
       "path": {t.isoformat(): v for t, v in p.items()}, "path_last_week": {t.isoformat(): v for t, v in p_prev.items()},
       "wape_by_horizon": {h: wape(("h", h)) for h in range(1, 14)}, "wape_all": wape(("all",)),
       "wape_by_category": {cat[k]["category"]: wape(("c", k)) for k in cat if wape(("c", k)) is not None},
       "bias_by_category": {cat[k]["category"]: bias(("c", k)) for k in cat if bias(("c", k)) is not None},
       "capex_wape_h1": wape(("ch", "CX", 1)), "capex_bias": bias(("c", "CX")),
       "overdue": [{"partner_key": c["partner_key"], "call_id": c["call_id"], "amount": float(c["amount_rm"]),
                    "days": (ASOF - D(c["due_date"])).days} for c in overdue],
       "overdue_total": sum(float(c["amount_rm"]) for c in overdue), "late_paid_calls": len(late),
       "calls": len(calls), "flow_rows": len(cf), "forecast_rows": len(fc)}
json.dump(rec, open(os.path.join(HERE, "recount.json"), "w"), indent=1)
F = [("cash_today", "[Cash Today]", cash_today, 1000),
     ("undrawn_rc", "[Undrawn RC]", undrawn, 0), ("headroom", "[Headroom]", headroom, 1000),
     ("lowest_forecast_cash", "[Lowest Forecast Cash]", low, 1000), ("weeks_below_buffer", "[Weeks Below Buffer]", len(below), 0),
     ("rc_draw_needed", "[RC Draw Needed]", max(0.0, BUF - low), 1000),
     ("change_since_last_week", "[Forecast Change Since Last Week]", change, 1000),
     ("wape_h1", "CALCULATE ( [Forecast WAPE], FactForecast[horizon] = 1 )", wape(("h", 1)), 0.0005),
     ("wape_h13", "CALCULATE ( [Forecast WAPE], FactForecast[horizon] = 13 )", wape(("h", 13)), 0.0005),
     ("capex_bias", "CALCULATE ( [Forecast Bias], DimCategory[category_key] = \"CX\" )", bias(("c", "CX")), 0.0005),
     ("overdue_total", "[Overdue Cash Calls]", rec["overdue_total"], 0),
     ("headroom_at_lowest_week", "[Headroom at Lowest Week]", low + undrawn - BUF, 1000),
     ("wape_ex_capex", "CALCULATE ( [Forecast WAPE], DimCategory[category_key] <> \"CX\" )", wape(("xcx",)), 0.0005),
     ("lowest_forecast_cash_last_week", "CALCULATE ( [Lowest Forecast Cash], 'Forecast Snapshot'[snapshot_week] = DATE ( 2026, 11, 13 ) )", min(p_prev.values()), 1000)]
facts = {"about": "P39 facts, recounted by 01_Design/recount.py from 02_Build/data/*.csv (seed 39). DAX names follow the measure contracts in P39_Implementation_Guide.md.",
         "facts": [{"id": i, "dax": d, "value": round(v, 6), "tol": tol, "source": "recount.py"} for i, d, v, tol in F],
         "outcomes": {"Overview Title": {"grain": ["'Forecast Snapshot'[snapshot_week]"], "by": [], "over": [],
                                          "must_distinguish": []}}}
json.dump(facts, open(os.path.join(HERE, "facts.json"), "w"), indent=1)
print(json.dumps({k: (round(v / M, 2) if isinstance(v, float) and abs(v) > 1000 else v) for k, v in rec.items()
                  if k not in ("path", "path_last_week", "wape_by_horizon", "wape_by_category", "bias_by_category", "change_by_category")}, default=str))
print("WAPE h:", {h: round(v, 3) for h, v in rec["wape_by_horizon"].items()})
print("WAPE cat:", {k: round(v, 3) for k, v in rec["wape_by_category"].items()})
print("bias cat:", {k: round(v, 3) for k, v in rec["bias_by_category"].items()})
print("change by cat (m):", {k: round(v / M, 1) for k, v in rec["change_by_category"].items()})
print("path:", {k[5:]: round(v / M) for k, v in rec["path"].items()})
