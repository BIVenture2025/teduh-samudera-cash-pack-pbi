#!/usr/bin/env python3
"""P39 sample data generator - Teduh Samudera Energy weekly cash (SYNTHETIC; fictional company and partners).

Seeded and deterministic. Writes 02_Build/data/*.csv and 02_Build/data/control_totals.json.
Grain: week ending Friday. Actuals 3 Jan 2025 to 20 Nov 2026 (the as-of week). Forecast snapshots every Friday from
2 Jan 2026 to 20 Nov 2026, each 13 weeks forward. Every week closes: opening + receipts - payments = closing.

Planted events (brief section 7):
  1. Northeast monsoon (Nov to Feb): crude liftings slip; the 20 Nov snapshot drops the 8 Jan cargo; the next lifting stays 12 Feb
     than the 13 Nov snapshot had it, which opens the dip.
  2. Capex month-end payments: the forecast places them one week early (a timing bias the accuracy page finds).
  3. Partner B pays the August, September and October 2026 cash calls late; October is still unpaid at the as-of week.
  4. Exactly one forecast week falls below the RM 150m minimum cash buffer; an RC draw covers it.
Amounts are RM unless named USD. No figure here is a real company's.
"""
import csv
import datetime as dt
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "data"))
R = random.Random(39)
W = dt.timedelta(weeks=1)
FIRST = dt.date(2025, 1, 3)
ASOF = dt.date(2026, 11, 20)
SNAP_FIRST = dt.date(2026, 1, 2)
H = 13
LAST = ASOF + H * W
WEEKS = [FIRST + i * W for i in range((LAST - FIRST).days // 7 + 1)]
M = 1_000_000

POLICY = {"MinCashBuffer": 150 * M, "RCCommitted": 300 * M}
TARGET_TROUGH = 126.4 * M          # lowest forecast closing, below the buffer by about RM 23.6m

CATS = [  # key, name, direction, group, sort
    ("CR", "Crude oil sales", "Receipt", "Operating", 1),
    ("GS", "Gas sales", "Receipt", "Operating", 2),
    ("CC", "Partner cash calls", "Receipt", "Partners", 3),
    ("OR", "Other receipts", "Receipt", "Other", 4),
    ("OP", "Opex vendors", "Payment", "Operating", 5),
    ("CX", "Capex payments", "Payment", "Investing", 6),
    ("PY", "Payroll", "Payment", "Operating", 7),
    ("TX", "Petroleum income tax instalments", "Payment", "Tax", 8),
    ("SK", "Sukuk profit payments", "Payment", "Financing", 9),
    ("RI", "RC interest and fees", "Payment", "Financing", 10),
    ("OT", "Other payments", "Payment", "Other", 11),
]
DIR = {c[0]: c[2] for c in CATS}
PARTNERS = [("PA", "Pelangi Laut Energy", 0.25), ("PB", "Bayu Selatan Petroleum", 0.15)]
ACCOUNTS = [("OPS", "Operating account", 1), ("COL", "Collection account", 2), ("USD", "USD account", 3),
            ("TD", "Time deposits", 4)]
PSCS = ["Teduh Utara", "Teduh Selatan", "Teduh Timur"]


def window(w):
    return [w - dt.timedelta(days=d) for d in range(6, -1, -1)]


def has_day(w, day):
    return any(d.day == day for d in window(w))


def month_end_week(w):
    return any((d + dt.timedelta(days=1)).day == 1 for d in window(w))


def monsoon(w):
    return w.month in (11, 12, 1, 2)


def r(lo, hi):
    return R.uniform(lo, hi)


# ---------------------------------------------------------------- FX and crude cargo schedule (actual)
fx, rate = {}, 4.46
for w in WEEKS:
    rate += (4.12 - rate) * 0.012 + R.gauss(0, 0.012)
    fx[w] = round(rate, 4)

cargo_weeks, w = [], FIRST + 1 * W
while w <= ASOF:
    cargo_weeks.append(w)
    gap = R.choice([3, 3, 4]) + (1 if monsoon(w) else 0)
    w += gap * W
cargo_usd = {cw: round(r(38, 46) * M, -3) for cw in cargo_weeks}

# ---------------------------------------------------------------- actual flows up to the as-of week
gross_spend_month = {(2024, 12): 395 * M}   # (y, m) -> opex + capex paid, for cash-call billing; Dec 2024 seeds the first call
flows = {w: {k: 0.0 for k in DIR} for w in WEEKS}
for w in WEEKS:
    if w > ASOF:
        break
    f = flows[w]
    if w in cargo_usd:
        f["CR"] = cargo_usd[w] * fx[w]
    f["GS"] = r(20.5, 23.0) * M if monsoon(w) else r(22.5, 26.0) * M
    f["OR"] = r(0.4, 1.6) * M
    f["OP"] = r(30, 36) * M
    f["CX"] = (r(205, 265) * M) if month_end_week(w) else (r(8, 18) * M if has_day(w, 15) else 0.0)
    f["PY"] = r(20.2, 21.8) * M if month_end_week(w) else 0.0
    f["TX"] = (46.5 if w.year == 2025 else 50.0) * M if has_day(w, 15) else 0.0
    f["SK"] = 42.0 * M if ((w.month == 6 and has_day(w, 15)) or (w.month == 12 and has_day(w, 15))) else 0.0
    f["RI"] = 0.25 * M if month_end_week(w) else 0.0
    f["OT"] = r(1.0, 3.2) * M
    key = (w.year, w.month)
    gross_spend_month[key] = gross_spend_month.get(key, 0.0) + f["OP"] + f["CX"]

# ---------------------------------------------------------------- cash calls (billed on the 1st for last month, due on the 15th)
calls, cid = [], 0
months = sorted(gross_spend_month)
for (y, m) in months:
    bill = dt.date(y + (m == 12), 1 if m == 12 else m + 1, 1)
    if bill > ASOF:
        continue
    due = bill.replace(day=15)
    for pk, _, share in PARTNERS:
        cid += 1
        amt = round(gross_spend_month[(y, m)] * share, -3)
        paid = due + dt.timedelta(days=R.choice([0, 1, 2, 3]))
        if pk == "PB" and (y, m) in [(2026, 7), (2026, 8), (2026, 9)]:      # billed Aug, Sep, Oct 2026
            late = {(2026, 7): 46, (2026, 8): 53, (2026, 9): None}[(y, m)]
            paid = None if late is None else due + dt.timedelta(days=late)
        if paid is not None and paid > ASOF:
            paid = None
        calls.append({"call_id": f"CC-{bill:%Y%m}-{pk}", "partner_key": pk, "psc": PSCS[(m + len(pk)) % 3],
                      "billed_date": bill, "due_date": due, "amount_rm": amt, "paid_date": paid})
for c in calls:
    if c["paid_date"]:
        pw = next(w for w in WEEKS if w >= c["paid_date"])
        flows[pw]["CC"] += c["amount_rm"]

# ---------------------------------------------------------------- 13-week plan from the as-of week (the 20 Nov view)
plan = {w: {k: 0.0 for k in DIR} for w in WEEKS if w > ASOF}
cargo_plan_20nov = [dt.date(2026, 12, 4), dt.date(2027, 2, 12)]
cargo_plan_13nov = [dt.date(2026, 12, 4), dt.date(2027, 1, 8), dt.date(2027, 2, 12)]
for w, f in plan.items():
    f["GS"] = 21.6 * M
    f["OR"] = 1.0 * M
    f["OP"] = 33.0 * M
    f["CX"] = 248.0 * M if month_end_week(w) else (13.0 * M if has_day(w, 15) else 0.0)
    f["PY"] = 21.0 * M if month_end_week(w) else 0.0
    f["TX"] = 50.0 * M if has_day(w, 15) else 0.0
    f["SK"] = 42.0 * M if (w.month == 12 and has_day(w, 15)) else 0.0
    f["RI"] = 0.25 * M if month_end_week(w) else 0.0
    f["OT"] = 2.0 * M
last_spend = gross_spend_month[(2026, 11)] if (2026, 11) in gross_spend_month else 400 * M
for w in plan:                                   # partner A on the due week; B's overdue October call expected 18 Dec
    if has_day(w, 15):
        plan[w]["CC"] += 0.25 * 390 * M + 0.15 * 390 * M * (0 if w.month == 12 else 1)
plan[dt.date(2026, 12, 18)]["CC"] += next(c["amount_rm"] for c in calls if c["call_id"] == "CC-202610-PB")
CARGO_RM = 42.0 * M * 4.12


def plan_crude(view):
    sched = cargo_plan_20nov if view >= ASOF else cargo_plan_13nov
    return {w: (CARGO_RM if w in sched else 0.0) for w in plan}


# ---------------------------------------------------------------- calibrate the opening so the 20 Nov trough sits at the target
def path(opening):
    bal, out = opening, {}
    for w in WEEKS:
        f = flows[w] if w <= ASOF else dict(plan[w], CR=plan_crude(ASOF)[w])
        net = sum(v if DIR[k] == "Receipt" else -v for k, v in f.items())
        bal += net
        out[w] = bal
    return out


p0 = path(0.0)
trough_w = min((w for w in WEEKS if w > ASOF), key=lambda w: p0[w])
OPENING = round(TARGET_TROUGH - p0[trough_w], -4)
closing = path(OPENING)
below = [w for w in WEEKS if w > ASOF and closing[w] < POLICY["MinCashBuffer"]]
hist_min = min(closing[w] for w in WEEKS if w <= ASOF)
assert len(below) == 1, f"expected one forecast week below the buffer, got {below}"
assert hist_min > POLICY["MinCashBuffer"], f"history dips below the buffer: {hist_min / M:.1f}m"

# ---------------------------------------------------------------- forecast snapshots
fc_rows = []
snaps = [w for w in WEEKS if SNAP_FIRST <= w <= ASOF]
for s in snaps:
    for h in range(1, H + 1):
        t = s + h * W
        for k in DIR:
            if t <= ASOF:
                a = flows[t][k]
                if k == "CX":            # planted bias: month-end capex expected one week early
                    nxt = t + W
                    a = flows[nxt][k] if (nxt <= ASOF and month_end_week(nxt)) else (0.0 if month_end_week(t) else a)
                    a *= 1 + R.gauss(0, 0.04 * math.sqrt(h))
                elif k == "CR":          # monsoon cargoes forecast a week early from two weeks out
                    if h >= 2 and monsoon(t):
                        nxt = t + W
                        a = flows[nxt][k] if nxt <= ASOF else 0.0
                    a *= 1 + R.gauss(0, 0.03)
                elif k == "CC":          # forecast assumes each call is paid in its due week
                    a = sum(c["amount_rm"] for c in calls if window(t)[0] <= c["due_date"] <= t)
                else:
                    a *= 1 + R.gauss(0, 0.025 * math.sqrt(h))
            else:
                a = plan_crude(s)[t] if k == "CR" else plan[t][k]
                if s < ASOF:
                    a *= 1 + R.gauss(0, 0.02 * math.sqrt(h))
            fc_rows.append({"snapshot_week": s, "target_week": t, "horizon": h, "category_key": k,   # zero rows kept: a
                            "amount_rm": round(max(a, 0.0), -3)})                               # missed week counts

# ---------------------------------------------------------------- write
os.makedirs(OUT, exist_ok=True)


def write(name, rows, fields):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields)
        wr.writeheader()
        for row in rows:
            wr.writerow({k: ("" if row.get(k) is None else row[k]) for k in fields})
    return len(rows)


counts = {}
counts["DimCategory.csv"] = write("DimCategory.csv", [dict(zip(["category_key", "category", "direction", "category_group",
                                                                "sort_order"], c)) for c in CATS],
                                  ["category_key", "category", "direction", "category_group", "sort_order"])
counts["DimPartner.csv"] = write("DimPartner.csv", [{"partner_key": k, "partner": n, "participating_interest": s}
                                                   for k, n, s in PARTNERS],
                                 ["partner_key", "partner", "participating_interest"])
counts["DimAccount.csv"] = write("DimAccount.csv", [{"account_key": k, "account": n, "sort_order": o} for k, n, o in ACCOUNTS],
                                 ["account_key", "account", "sort_order"])
counts["Policy.csv"] = write("Policy.csv", [{"parameter": "MinCashBuffer", "value": POLICY["MinCashBuffer"]},
                                            {"parameter": "RCCommitted", "value": POLICY["RCCommitted"]},
                                            {"parameter": "OpeningCash", "value": OPENING},
                                            {"parameter": "OpeningWeek", "value": (FIRST - W).isoformat()},
                                            {"parameter": "AsOfWeek", "value": ASOF.isoformat()}],
                             ["parameter", "value"])
cf = [{"week_end": w, "category_key": k, "amount_rm": round(v, -3),
       "amount_usd": cargo_usd[w] if (k == "CR" and w in cargo_usd) else "", "usd_myr": fx[w] if k == "CR" else ""}
      for w in WEEKS if w <= ASOF for k, v in flows[w].items() if v]
counts["FactCashFlow.csv"] = write("FactCashFlow.csv", cf, ["week_end", "category_key", "amount_rm", "amount_usd", "usd_myr"])
counts["FactForecast.csv"] = write("FactForecast.csv", fc_rows, ["snapshot_week", "target_week", "horizon", "category_key",
                                                                 "amount_rm"])
counts["FactCashCall.csv"] = write("FactCashCall.csv", calls, ["call_id", "partner_key", "psc", "billed_date", "due_date",
                                                               "amount_rm", "paid_date"])

# balances from the written (rounded) flows so the control closes exactly
bal, bank_rows, ctrl_weeks = OPENING, [], []
net_by_week = {}
for row in cf:
    sgn = 1 if DIR[row["category_key"]] == "Receipt" else -1
    net_by_week[row["week_end"]] = net_by_week.get(row["week_end"], 0) + sgn * row["amount_rm"]
for w in [x for x in WEEKS if x <= ASOF]:
    opening = bal
    rec = sum(r_["amount_rm"] for r_ in cf if r_["week_end"] == w and DIR[r_["category_key"]] == "Receipt")
    pay = sum(r_["amount_rm"] for r_ in cf if r_["week_end"] == w and DIR[r_["category_key"]] == "Payment")
    bal = opening + rec - pay
    ctrl_weeks.append({"week_end": w.isoformat(), "opening": opening, "receipts": rec, "payments": pay, "closing": bal})
    td = round(min(110 * M, bal * 0.35), -3)
    usd = round(min(40 * M, bal * 0.10), -3)
    col = round(bal * 0.15, -3)
    bank_rows += [{"week_end": w, "account_key": "TD", "balance_rm": td}, {"week_end": w, "account_key": "USD", "balance_rm": usd},
                  {"week_end": w, "account_key": "COL", "balance_rm": col},
                  {"week_end": w, "account_key": "OPS", "balance_rm": round(bal - td - usd - col, -3)}]
counts["FactBankBalance.csv"] = write("FactBankBalance.csv", bank_rows, ["week_end", "account_key", "balance_rm"])
counts["FactRC.csv"] = write("FactRC.csv", [{"week_end": w, "drawn_rm": 0} for w in WEEKS if w <= ASOF], ["week_end", "drawn_rm"])

ctrl = {"generator": "02_Build/_gen/generate_data.py", "seed": 39, "as_of_week": ASOF.isoformat(),
        "opening_cash": OPENING, "rows": counts, "weeks_actual": len(ctrl_weeks),
        "closing_asof": ctrl_weeks[-1]["closing"], "every_week_closes": all(
            abs(c["opening"] + c["receipts"] - c["payments"] - c["closing"]) < 1 for c in ctrl_weeks),
        "receipts_total": sum(c["receipts"] for c in ctrl_weeks), "payments_total": sum(c["payments"] for c in ctrl_weeks),
        "weeks": ctrl_weeks}
json.dump(ctrl, open(os.path.join(OUT, "control_totals.json"), "w"), indent=1, default=str)
print(f"opening RM {OPENING / M:.2f}m; closing at {ASOF} RM {ctrl['closing_asof'] / M:.2f}m; "
      f"history low RM {hist_min / M:.1f}m; forecast trough {trough_w} RM {closing[trough_w] / M:.1f}m; below buffer {below}")
print("rows:", counts)
