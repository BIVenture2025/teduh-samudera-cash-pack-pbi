# P39 13-Week Cash and Liquidity Pack — implementation guide (Design, 2026-12-04)

Report · sample data · portfolio. Fictional Teduh Samudera Energy (P35 opex, P38 capex, P39 cash). All data synthetic.
Numbers below come from `01_Design/recount.py` reading `02_Build/data/*.csv` (generator seed 39), not from the generator.

## 1. Storyline (owner chose A, 2026-12-04)
| | A "Are we safe?" (chosen) | B "Where the dip comes from" (not chosen) |
|---|---|---|
| Page order | Overview, 13-week forecast, Accuracy, Partners, Guide | Forecast, Partners, Accuracy, Overview, Guide |
| Lead line | Cash stays above the buffer in 12 of 13 weeks; a RM 23.6m RC draw covers the week ending 5 Feb 2027. | The low week comes from three things we could see coming. |

B goes to `NEXT_VERSION.md`. The canvas pilot is retired (owner, 2026-12-04): this package is HTML.

## 2. Architecture
Generator (Python, seed 39) → 9 CSVs + `control_totals.json` → import model (TMDL in the `.pbip`, built by `02_Build/_gen/build_model.py` from P35's pattern) → PBIR report (`build_report.py` with `_ENGINE/lib/pbir_kit.py`) → checks: `validate_pbip.py`, official CLI, TE2 BPA, `ri_probe.py`, `answer_check.py` with `01_Design/facts.json`, `render_gate.py` in Desktop, design review, regenerate-and-diff.

## 3. Model design sheet
| Table | Grain / role | Rows (recount) | Keys |
|---|---|---|---|
| FactCashFlow | actual flow, week × category | 570 | week_end → DimWeek; category_key → DimCategory |
| FactForecast | snapshot × target week × category (zeros kept) | 6,721 | target_week → DimWeek (active); snapshot_week → 'Forecast Snapshot'; category_key → DimCategory |
| FactCashCall | one call per partner per month | 46 | partner_key → DimPartner; due_date → DimWeek (inactive, by week) |
| FactBankBalance | week × account | 396 | week_end → DimWeek; account_key → DimAccount |
| FactRC | week | 99 | week_end → DimWeek |
| DimWeek | Friday week ends, fixed bounds 27 Dec 2024 to 19 Feb 2027 (calculated, `DATE()` bounds) | 113 | week_end |
| DimCategory, DimPartner, DimAccount | lookups | 11, 2, 4 | |
| 'Forecast Snapshot' | snapshot weeks, the slicer "Forecast taken" | 47 | snapshot_week |
| Policy | parameter / value (buffer, committed RC, opening cash, as-of week) | 5 | read by measures, no relationship |

Single direction, one to many, import mode, culture en-MY, currency RM. Security: none (portfolio). Calendar: fixed bounds, so the zero-relationship probe has rows.

## 4. Measure contracts
Every number is calculated; policy values come from the Policy table, never typed into a measure.

| Measure | Definition | Filters, blanks, totals |
|---|---|---|
| Min Cash Buffer, RC Committed, Opening Cash, As-Of Week | value from Policy | one value, all filters removed |
| Net Flow | Σ receipts − Σ payments (sign from DimCategory[direction]) | blank week = 0 |
| Closing Cash | Opening Cash + Net Flow from the opening week to the week in context | week grain; total = last week |
| Cash Today | Closing Cash at As-Of Week | ignores the week filter |
| Undrawn RC | RC Committed − drawn at As-Of Week | |
| Headroom | Cash Today + Undrawn RC − Min Cash Buffer | today's headroom; the card says "today" |
| Headroom at Lowest Week | Lowest Forecast Cash + Undrawn RC − Min Cash Buffer | shown under the Lowest forecast cash card (RM 276.4m) |
| Selected Snapshot | the "Forecast taken" slicer, default As-Of Week | single select |
| Forecast Closing | Closing Cash at the **snapshot's own week** + forecast net from the snapshot's target weeks up to the week in context | only the snapshot's 13 targets; never starts from [Cash Today] (audit F1: the 13 Nov path read 82.1m high) |
| Lowest Forecast Cash / Week | minimum Forecast Closing over the 13 targets, and its week | ties: earliest week |
| Weeks Below Buffer | count of targets with Forecast Closing < Min Cash Buffer | 0 when none |
| RC Draw Needed | Min Cash Buffer − Lowest Forecast Cash, when positive | 0 otherwise |
| Forecast Change Since Last Week | forecast net over the target weeks shared with the snapshot a week earlier, minus that snapshot's | by category too, every category (they add to the total); not the change in the last shared week's closing (−134.9m) |
| Forecast WAPE | SUMX over FactForecast rows with target ≤ As-Of Week of abs(forecast − actual) ÷ SUMX over the same rows of actual; actual = FactCashFlow for that row's week and category, 0 if none | row grain only. Three traps from the audit: rows after As-Of Week (h13 reads 101%); the actual counted once per week instead of once per row (all horizons 755%); netting before abs (h1 58.4%). Zero forecast rows count |
| Forecast WAPE All But Capex | Forecast WAPE with DimCategory[category_key] ≠ "CX" | 21.7%; the second line on the accuracy chart |
| Forecast Bias | Σ (forecast − actual) ÷ Σ actual | positive = forecast too high. Bias cannot see timing: capex is −1.3% yet a week early; the week-of-month chart shows the timing |
| Overdue Cash Calls | Σ amount, unpaid, due on or before As-Of Week | by partner |
| Days Overdue | As-Of Week − due date, largest open call | |
| Text measures | Overview Title, Forecast Title, Accuracy Title, Partners Title: statements built in DAX with the numbers embedded | listed by `answer_check.py outcomes` before they ship |

Second-agent review (`AUDIT_SECOND_AGENT.md`, 2026-12-04): every headline figure agreed to the RM 1,000 on an independent script that read every row. Folded: F1 previous-week path start (recount fixed, T4 now states its low), F2/F4 capex timing (WAPE-all-but-capex line, title says "a week early"), F3 WAPE traps (contract above), F5 headroom at the lowest week (new measure and fact), F6 cargo wording ("the 8 Jan cargo is off the plan", not "slipped"), F7 change breakdown now lists every category.

## 5. Pages (1280 × 720, theme `Themes/CFPA_Executive_Theme.json`, native visuals only)
1. **Liquidity overview.** Title = the lead line. Five cards: Cash today, Undrawn RC, Headroom, Lowest forecast cash (with its week), RC draw needed. Main chart: 13-week Forecast Closing (columns) against the buffer (line); the breach week in the theme's bad colour. Right: "What moved since last week" bar by category. Slicer "Forecast taken" (list slicer, default the latest).
2. **13-week forecast.** Weekly receipts and payments by category (stacked columns), closing cash line, buffer line; matrix of weeks × categories; title names the largest change since last week.
3. **Forecast accuracy.** WAPE by horizon (line); WAPE and bias by category (bars); capex forecast vs actual by week of month (the early-timing bias). Title from the numbers.
4. **Partner cash calls.** Billed and paid by month per partner; overdue table (partner, call, amount, days); title names the late partner.
5. **Report guide.** Definitions above in plain words; "Synthetic data" on every page.

## 6. Acceptance tests (expected results from the recount)
| # | Test | Expected |
|---|---|---|
| T1 | Every week closes | 99 of 99 weeks; closing at 20 Nov 2026 RM 755.34m |
| T2 | Cash today, undrawn RC, headroom | RM 755.34m, RM 300.00m, RM 905.34m; headroom at the lowest week RM 276.40m |
| T3 | Lowest forecast (snapshot 20 Nov 2026) | RM 126.40m, week ending 5 Feb 2027; 1 week below; RC draw RM 23.60m |
| T4 | Snapshot 13 Nov 2026 | lowest RM 290.54m, 0 weeks below the buffer (the 8 Jan cargo still in the plan) |
| T5 | Change since last week | −RM 135.05m; crude oil sales −RM 162.0m |
| T6 | Accuracy | WAPE all 65.0%, all but capex 21.7%; capex WAPE 188.5% (one week ahead 191%) with bias −1.3% (right total, a week early). The 20 Nov forecast puts capex in the month-end week |
| T7 | Partners | Bayu Selatan Petroleum: RM 56.67m overdue, 36 days; 2 calls paid more than a week late |
| T8 | `answer_check.py facts 01_Design/facts.json` | 0 mismatches |
| T9 | Text measures | every Overview Title outcome over the 47 snapshots listed; none says "above the buffer in all 13 weeks" when Weeks Below Buffer > 0 |
| T10 | Render gate | every page captured stable in Desktop |

## 7. Gate in two steps (proposed, for the owner)
- **G2a (now):** storyline, data, measure contracts, mock-ups, tests.
- **G2b (start of Build):** page 1 built in Power BI and captured beside its mock-up; the owner judges the look there before pages 2 to 5 are built (DESIGN_PACKAGE_SPEC §C2). The November 2026 features (visual style presets, list slicer, date-picker default) are probed on that page.

## 8. Scope
In: the five pages above. Next version (`NEXT_VERSION.md`): storyline B; daily cash; scenario toggles (cargo date, capex timing); RC draw what-if parameter.

## 9. Terms (checked 2026-11-24 and 2026-12-04)
13-week cash flow forecast; RC facility; headroom on undrawn committed facilities; time deposits; sukuk profit payment; operator, non-operating partner, participating interest; cash call. Petroleum income tax instalments: paid monthly by the 15th, on the Inland Revenue Board's company instalment schedule (hasil.gov.my, read 2026-12-04); the Petroleum (Income Tax) Act's own instalment provision was not confirmed, so the report labels the line plainly and the data is synthetic.
