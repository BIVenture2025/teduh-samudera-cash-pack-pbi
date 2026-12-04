# P39 Publish build record (2026-12-04)

Written before anything public, from the brief's component table (Skill 9). The card, the guide and the deck are written from it.

## Components (brief §5)

| # | Component | Built? |
|---|---|---|
| 1 | Sample data generator with frozen control totals; every week closes | **Built.** Seed 39; 99 of 99 weeks close; `control_totals.json` frozen |
| 2 | Import model: cash flows, forecast snapshots, bank balances, RC, cash calls; week, category, partner, account | **Built.** 13 tables, 9 relationships, 0 orphan rows |
| 3 | Measure set: cash, headroom, lowest point, weeks below buffer, RC draw, forecast error and bias by horizon, overdue calls | **Built.** 98 measures, 3 UDFs; 14 of 14 facts equal the recount |
| 4 | Page 1 Liquidity overview | **Built** |
| 5 | Page 2 13-week forecast | **Built** |
| 6 | Page 3 Forecast accuracy | **Built** |
| 7 | Page 4 Partner cash calls | **Built** |
| 8 | Report Guide and Data Dictionary page | **Built** (page 5) |
| 9 | Theme CFPA_Executive_Theme.json | **Built** |
| 10 | Claude Design canvas mock-up | **Retired** by the owner, 2026-12-04 (the HTML design package replaced it) |

## Known limits (carried to the README, guide, card and deck)
- Synthetic data; the forecast is the treasury's own snapshot, not a model.
- Titles state what the data shows, not the cause (the dropped 8 Jan cargo is shown as the week, not as a cargo).
- Bias cannot see timing; capex timing is shown by the week-of-month chart only (timing measure in NEXT_VERSION).
- The Forecast taken slicer reads "All" when nothing is picked; measures then use the as-of week.
- Card values show "RM 755.3M" (display units) while text says "m".
- G2b (page 1 look check before pages 2 to 5) skipped at the owner's request; the owner reviewed the built pages and the cards were simplified after it.
- No live source, no RLS, no refresh schedule, no Fabric item, no publish-to-web link. The service capture of Skill 9's 2026-12-04 amendment does not apply (nothing is published to the service).

---

# P39 Build record (session 3, 2026-12-04, Opus; owner: "proceed, build all in one go")

Report build sha1 **44d9c96217de** (57 files; card fix after the owner's review, 2026-12-04 19:50). First passing build 3ab0c052f34a. Model: 13 tables, 98 measures, 3 UDFs, 9 relationships, compatibility level 1702.
Generators: `_gen/build_model.py` (P35 pattern), `_gen/build_report.py` (pbir_kit). Output: `report/P39_CashPack.pbip`.

| Check | Result | Evidence |
|---|---|---|
| validate_pbip.py | 0 errors, 0 warnings; 46 of 46 visual.json, 19 tmdl, 70 format strings read | `_probe/render_gate_final_win/RENDER_GATE.txt` |
| Official CLI (powerbi-report-author, Windows) | 0 errors, 0 warnings | same |
| Report rules (pbi_inspector) | 244 checks, 0 ERROR, 0 WARN, 106 contrast pairs | `_probe/render_gate_final_vm/RENDER_GATE.txt` |
| TMDL parse (ConnectFolder) | 13 tables, 98 measures, 9 relationships loaded | session transcript |
| BPA Error rules + gate | 162 objects; 47 raw findings all text-measure format strings (overlay); 0 after overlay; PASS | `_probe/bpa_results.json` |
| Desktop open (desktop_wait v2) | ready in 109 s, pid 24732, 5 pages, two identical render probes | `_probe/render_gate_win/` |
| Row counts after XMLA refresh | 570 / 6,721 / 46 / 396 / 99 / 113 weeks / 47 snapshots / 5 policy rows: all equal the generator | live DAX |
| Measures in error (INFO.MEASURES State) | 0 of 98 (18 at first open: see lesson 1) | live DAX |
| Relationships | 9 of 9: 0 orphan rows, 0 duplicate keys; zero-relationship probe 11 categories, 5 distinct counts | live DAX |
| Every week closes (T1) | 99 of 99 actual weeks: closing = bank balances (27 Dec 2024 is the opening week, no bank row by design) | live DAX `_Close Gap` |
| answer_check facts (T2 to T8) | 14 of 14 equal the raw recount | `_probe/answer_check/` |
| answer_check outcomes, Overview Title (T9) | 47 snapshots, 47 wordings, 0 failures; 2 snapshots need an RC draw (an earlier forecast, RM 31.5m for the week ending 1 Jan 2027; the 20 Nov one, RM 23.6m for 5 Feb 2027); "all 13 weeks" never shown when a week is below | same |
| answer_check fit | longest title 1 line of 1 | same |
| Render (T10) | capture_visuals 46 of 46 stable on this build; 5 page captures reviewed | `_probe/captures_final/`, `_probe/pages_v2/` |
| Live model = files | 98 measures, 14,557 expression characters both sides | live DAX vs generator |
| Regenerate-and-diff | identical, 80 files | `_probe/REGEN_DIFF_2026-12-04.txt` |

## Deviations from the mock-ups (recorded, not reopened)
- G2b (page 1 look check before pages 2 to 5) skipped: owner asked to build all in one go.
- Titles are computed sentences, not the mock-up's hand wording: "the 8 Jan cargo is off the plan" became "Crude oil sales: RM 162.0m less cash than last week's forecast, most of it in the week ending 8 Jan 2027" (the cause is not in the data; the week is).
- Payments are navy (theme), not the mock's purple. Card values read "RM 755.3M" (display units), not "m"; titles and text use "m".
- Slicer is the standard dropdown, not the November list slicer (feature probe not run; NEXT_VERSION). With nothing picked it shows "All" and every measure uses the as-of week.
- Late-call amounts show in full ringgit (RM 56,672,000).

## Manual follow-up
- Desktop holds the report open (pid 24732). Close it without saving: the files are generator-owned and the diff is clean.
- A human opening the .pbip must press Refresh (generated PBIP opens empty, S063).
- KPI card labels sit 2 to 3 px under the card top: readable, slightly tight.

## Owner review 2026-12-04 19:37: "the card looks very cluttered"
Before: each KPI card had a coloured accent bar, a rounded border, a grey band behind the reference line, a rule under the value, and its label clipped at the top.
After: one white card with the label, the value (red only when it is an alert) and one grey reference line. Accent bar off; `divider.show = false` (the P07 shape, 73 delivered cards); reference band off; cards 108 px tall.
Tried and reverted: `layout.customizeLines` + `lineTransparency 100` did not hide the rule; `cardCalloutArea.paddingUniform 6` cut the value in half.
Re-run on build 44d9c96217de: lint 0/0, official CLI 0/0, rules 244 checks 0/0, capture_visuals 46 of 46 stable (`_probe/captures_final2/`), pages `_probe/pages_v6/`, regenerate-and-diff identical (80 files). Model unchanged, so answer_check stands.
