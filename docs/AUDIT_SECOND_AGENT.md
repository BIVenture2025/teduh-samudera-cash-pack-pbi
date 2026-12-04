# P39 second-agent audit: reconciliation and forecasting logic

Auditor: second agent, 2026-12-04. Scope: logic only (no styling). Method: own script `/tmp/audit2/a.py` (not recount.py's
functions), reading `02_Build/data/*.csv` and `control_totals.json`. Coverage: 570 of 570 FactCashFlow rows, 6,721 of 6,721
FactForecast rows (47 snapshots x 13 horizons x 11 categories, full grid, 0 duplicate keys, 3,253 zero rows, 0 negative),
396 of 396 FactBankBalance rows, 99 of 99 FactRC rows, 46 of 46 FactCashCall rows, 99 of 99 control weeks.

## Numbers

| # | Check | My number | recount.json | Agree |
|---|---|---|---|---|
| 1a | Weeks that close (opening + receipts - payments = closing, from OpeningCash 565.25m) | 99 of 99, contiguous 3 Jan 2025 to 20 Nov 2026 | n/a | yes |
| 1b | Weeks matching control_totals.json (opening, receipts, payments, closing) | 99 of 99, diff 0; totals diff 0 | n/a | yes |
| 1c | Bank accounts (4 per week) sum to closing | 99 of 99, max diff 0, no negative account | n/a | yes |
| 2a | Cash today (20 Nov 2026) | 755,339,000 | 755,339,000 | yes |
| 2b | Undrawn RC | 300,000,000 (drawn 0 every week) | 300,000,000 | yes |
| 2c | Headroom = cash + undrawn - buffer | 905,339,000 | 905,339,000 | yes |
| 3a | Lowest forecast week / cash (20 Nov snapshot) | 5 Feb 2027 / 126,401,000 | 2027-02-05 / 126,401,000 | yes |
| 3b | Weeks below RM 150m buffer | 1 (5 Feb 2027) | 1 | yes |
| 3c | RC draw needed | 23,599,000 | 23,599,000 | yes |
| 3d | 13-week path, 20 Nov snapshot (13 points, 27 Nov to 19 Feb) | identical to the RM 1,000 | `path` | yes |
| 3e | Previous snapshot (13 Nov) path: start | 673,237,000 (13 Nov closing) | 755,339,000 (20 Nov closing) | **no** |
| 3f | Previous snapshot lowest week / cash | 5 Feb 2027 / 290,537,000 | 5 Feb 2027 / 372,639,000 | **no** |
| 3g | Previous snapshot weeks below buffer | 0 | 0 | yes |
| 4a | Change since last week (12 shared target weeks, 27 Nov to 12 Feb) | -135,046,000 | -135,046,000 | yes |
| 4b | By category: crude / capex / opex / tax / cash calls | -162.039m / +23.840m / +6.625m / +2.829m / -3.206m | same | yes |
| 4c | By category, small ones | other receipts +0.207m, other payments -0.123m, RC fees -0.004m | omitted (filter at 0.5m) | partial |
| 5a | Horizon matching: target - snapshot = 7h days, Fridays | 6,721 of 6,721 rows | n/a | yes |
| 5b | Actuals with no matching forecast row | 0 | n/a | yes |
| 5c | WAPE h1 / h13 / all | 0.616338 / 0.642519 / 0.650285 | 0.616338 / 0.642519 / 0.650285 | yes |
| 5d | WAPE by category (all 11) and capex h1 | match to 4 dp; capex h1 1.910996 | same | yes |
| 5e | Bias by category; capex bias | match to 5 dp; capex -0.013320 | same | yes |
| 6a | Overdue calls at as-of | CC-202610-PB, RM 56,672,000, 36 days | same | yes |
| 6b | Calls paid > 7 days late | 2 (CC-202608-PB 46 days, CC-202609-PB 53 days) | 2 | yes |
| 6c | Cash-call receipts in FactCashFlow = paid calls by paid week | 99 of 99 weeks | n/a | yes |

The ledger reconciles exactly. Every headline KPI in facts.json is right. The problems are one wrong comparison path and
definitions that a CFO would read wrongly.

## Findings, most severe first

**F1 HIGH: the previous-snapshot path starts from the wrong cash.** `recount.py` `path(snap)` always starts at
`cash_today` (20 Nov closing). For the 13 Nov snapshot it must start at the 13 Nov closing, RM 673,237,000. As a result every
point of `path_last_week` is RM 82.102m too high: the lowest is shown as 372.6m when it should be 290.5m, and the gap between
the two paths at 12 Feb is shown as 217.0m when it should be 134.9m. facts.json does not carry this path, so answer_check
will not catch it. Check that the corrected path is right: the 13 Nov forecast for 20 Nov is 755.2m against the actual
755.3m.
Fix (recount): `def path(snap): b = OPEN + sum(sgn(k)*v for (w,k),v in act.items() if w <= snap)`, which is the closing
at the snapshot week. Fix (DAX): the forecast-closing measure must start from the closing at the selected
`snapshot_week`, not from `[Cash Today]`. Then rerun recount.py and redo any "last week vs this week" mock-up.

**F2 MEDIUM-HIGH: the WAPE headline (65%, flat across horizons 62% to 69%) is mostly one capex timing shift.** Capex makes
up 75% of the absolute error but only 26% of actual flow. WAPE excluding capex is 21.7%. Capex WAPE against the same week is
188.5%, but against the next week's actual it is 17.6%. A CFO would read "the one-week forecast is 62% wrong" when the real
message is "capex lands a week later than we forecast". Zero rows are **not** inflating WAPE: an F=0, A=0 row adds 0 to both
sides, and F=0 with A>0 is a genuine miss.
Fix: show WAPE by category as the main visual. Report either "WAPE excluding capex timing" or a capex WAPE on a two-week
window next to the headline. State the grain in the tooltip.

**F3 MEDIUM: three DAX traps in the WAPE contract.**
(a) If the measure does not restrict to `target_week <= AsOfWeek`, future targets count as A=0: h13 WAPE goes from 64.3% to
101.1%.
(b) If the denominator is plain `SUM(FactCashFlow)` over the target weeks, each actual is counted once while the numerator
counts it once per horizon: the all-horizon WAPE becomes 755%.
(c) If |F-A| is taken after aggregation instead of per (snapshot, target, category) row, receipts and payments net out:
h1 becomes 58.4%.
Fix: `SUMX ( FILTER ( FactForecast, target_week <= AsOf ), ABS ( F - A_row ) ) / SUMX ( same rows, A_row )`, where A_row is
looked up per row by target_week and category_key.

**F4 MEDIUM: "Capex bias -1.3%" reads as unbiased, but the planted event is a timing bias.** A sum(F-A) bias cannot see
timing: the same money arrives one week apart. Fix: label bias as "volume bias". Add a timing measure, for example the capex
WAPE against the next-week actual (17.6%) beside the same-week figure (188.5%), or the share of capex forecast one week early.

**F5 MEDIUM: headroom 905.3m is today's headroom, while the pack forecasts a breach.** Forward headroom at the trough =
126.4 + 300 - 150 = RM 276.4m. Both are correct. A CFO of a 13-week pack expects the forward one, or both. Fix: title the
KPI "Headroom today". Add "Headroom at lowest week" = `[Lowest Forecast Cash] + [Undrawn RC] - [Min Buffer]` and a fact row
for it (276,401,000).

**F6 MEDIUM (narrative): the crude story in the generator docstring does not match the data.** The docstring says the
January cargo "moves two weeks later". The data shows something else. The 13 Nov snapshot has cargoes on 4 Dec, 8 Jan and
12 Feb. The 20 Nov snapshot has only 4 Dec and 12 Feb: the 8 Jan cargo is gone from the horizon. If it had moved to 22 Jan,
there would be no dip. The crude change of -162.0m breaks down as -184.6m (the 8 Jan cargo dropped) plus 22.6m (noise on the
12 Feb cargo in the 13 Nov snapshot). Fix: write "January cargo dropped out of the 13-week window (RM 184.6m)" in the
commentary and the docstring. Do not write "slipped two weeks".

**F7 LOW: the capex change of +23.8m since last week is random noise.** Earlier snapshots scale planned rows by
1+N(0, 0.02*sqrt(h)); the 20 Nov snapshot has no noise. Commentary would present this as a capex cut. Fix: do not narrate
it, or drop the noise on plan rows so that only the crude event moves.

**F8 LOW: change by category does not sum to the total.** The 0.5m display filter drops +0.207m, -0.123m and -0.004m, so
the listed rows sum to -135.126m against the total of -135.046m. Fix: add an "Other" bar or list all 11 categories.

**F9 LOW (definition): "Change since last week" is the change in forecast net over the shared weeks (-135.046m).** The
change in forecast closing at 12 Feb is -134.903m. The difference is the 20 Nov actual beating the 13 Nov forecast by
0.143m. Both are fine. State which one the measure is in its description.

**F10 LOW: the forward plan puts capex in the month-end week, while history says the forecaster pays one week early.** The
accuracy page and the live path tell different stories. Mention it in the commentary, or accept it as a design choice.

No double count, no off-by-one week and no wrong horizon matching was found. The cash-call, overdue and late-payment logic is
sound.

## Five most important lines
1. Ledger, bank split, cash today 755.339m, headroom 905.339m, trough 126.401m (5 Feb 2027), 1 week below buffer, RC draw 23.599m, WAPE and overdue all agree.
2. HIGH: path_last_week starts at the 20 Nov cash (755.3m) instead of the 13 Nov closing (673.2m); every point is +82.1m and its low is 290.5m, not 372.6m (still 0 weeks below buffer).
3. WAPE 65% is 75% capex one-week timing; ex-capex WAPE is 21.7%, and capex against the next-week actual is 17.6%. Zero rows do not inflate it.
4. The DAX WAPE must use row grain with target_week <= AsOfWeek: otherwise h13 reads 101% (future rows) or all-horizon reads 755% (denominator counted once).
5. Headroom 905m is today's; forward headroom at the trough is 276.4m. Label both. The crude change of -162m is a dropped 8 Jan cargo (-184.6m), not a two-week slip.
