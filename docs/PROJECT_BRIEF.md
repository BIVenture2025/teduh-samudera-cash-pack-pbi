# Project Brief — 39) 13-Week Cash and Liquidity Pack (Teduh Samudera)

`Solution type: Report · Data: sample · Delivery: portfolio`
`Start mode: stack open (engine proposes) · Brief accepted by the owner: 2026-11-24`

## 1. What done looks like
A Power BI report (PBIP files) for Teduh Samudera Energy, the fictional Malaysian upstream operator of P35 and P38. The CFO and the treasury team see cash and liquidity headroom today, a 13-week cash flow forecast week by week with receipts and payments by category, the week cash is lowest and whether it falls below the minimum cash buffer, how accurate past forecasts were, and which joint-venture partners are late on cash calls. It passes every Build exit check, renders clean in Desktop, the Claude Design canvas pilot is settled (kept or retired), and it is published as a portfolio piece (repo, guide, deck, card) **after the owner's yes**. This completes a finance set for one company: opex (P35), capex (P38), cash (P39).

## 2. Who it is for
Purpose: portfolio. All data is synthetic and says so on every page.

| Role | Top three tasks |
|---|---|
| CFO | 1. How much cash and headroom do we have, and what is the lowest point in the next 13 weeks? 2. Do we need to draw on the RC facility, when and how much? 3. Can I trust the forecast (accuracy, bias)? |
| Group treasurer / treasury manager | 1. Weekly receipts and payments by category against last week's forecast. 2. Which items moved the forecast since last week. 3. Facility headroom and the minimum cash buffer. |
| JV accountant | 1. Cash calls billed to each non-operating partner and paid on time. 2. Overdue cash calls by partner and age. 3. Expected partner receipts in the forecast. |

## 3. Questions the solution must answer
| # | Question | Page |
|---|---|---|
| Q1 | What is our cash and liquidity headroom today, and the lowest point in the next 13 weeks? | 1 Liquidity overview |
| Q2 | Does any week fall below the minimum cash buffer, and how much RC draw would cover it? | 1 Overview, 2 Forecast |
| Q3 | What drives receipts and payments week by week, and what changed since last week's forecast? | 2 13-week forecast |
| Q4 | How accurate was the forecast, by category and by how many weeks ahead? Is it biased? | 3 Forecast accuracy |
| Q5 | Are partners paying cash calls on time? Who is overdue and for how long? | 4 Partner cash calls |

## 4. Stack card
Stack open. **Lean:** import model, PBIR from the generator, HTML mockups. **Showcase (proposed):** the lean stack plus the Claude Design canvas as the layout source, which settles review decision 3. The owner chose to run the pilot (2026-11-24).

| Layer | Block chosen | Why | Status on this tenant (`reference/STACK_MENU.md`) | Probe needed |
|---|---|---|---|---|
| Source | Generated sample CSVs, control totals frozen by query | Sample data label | proven | no |
| Model | Power BI import model, TMDL inside the `.pbip` | Smallest model that answers Q1 to Q5 | proven | no |
| Analytics | DAX measures: roll-forward, headroom, lowest point, forecast error by horizon, bias | No ML: the forecast is the treasury's own weekly forecast, kept as snapshots | proven | no |
| Design | Claude Design canvas mockup; `canvas_to_pbir.py` layout plan | Review decision 3: finish the pilot or retire it | partial (P35: read-back passed, owner edit never ran) | **yes, P1** |
| Report | PBIR from the Skill 1 generator with `_ENGINE/lib/pbir_kit.py` | Shared library | proven (P35, P38) | no |
| Checks | `validate_pbip.py`, official CLI, TE2 BPA, `ri_probe.py`, code review gate, `render_gate.py` in Desktop, design review, regenerate-and-diff before Publish | Report Build exit | proven (S100, S177, S200, S201, S205, S255) | no |
| Host | Cowork; Windows steps by the new template runner (`templates/windows_runner/`); Desktop through computer use | Standing rule; first use of the template runner | runner template new (S301) | **yes, P2** |
| Publish | Repo created in Chrome, pushed from the cloud shell; Pages set in Chrome (S298) | Portfolio label; push only after the owner's yes | proven (P38) | no |

**SETTLED domains to read every session:** RPT, MOD, HOST.

## 5. Components
| # | Component | Must-have or nice-to-have | Stage 3 workstream | Built? (filled at Publish) |
|---|---|---|---|---|
| 1 | Sample data generator (Python) with frozen control totals and a cash roll-forward that closes every week | must | data | |
| 2 | Import model: actual cash flows, forecast snapshots (forecast week × target week × category), bank balances, RC facility, cash calls; dimensions date and week, category, partner, bank | must | model | |
| 3 | Measure set: opening and closing cash, net flow, headroom (cash + undrawn committed RC − buffer), lowest point and its week, weeks below buffer, RC draw needed, forecast error and bias by horizon, overdue cash calls | must | model | |
| 4 | Page 1 Liquidity overview (exec scoreboard, landing page) | must | report | |
| 5 | Page 2 13-week forecast (weekly receipts and payments, closing cash against the buffer, change since last week's forecast) | must | report | |
| 6 | Page 3 Forecast accuracy (error by category and horizon, bias) | must | report | |
| 7 | Page 4 Partner cash calls | must | report | |
| 8 | Report Guide and Data Dictionary page | must (standing default) | report | |
| 9 | Theme `Themes/CFPA_Executive_Theme.json` (the P35 theme, for one look across the company's packs) | must | report | |
| 10 | ~~Claude Design canvas mockup of pages 1 to 4 and its layout plan, with one owner edit read back~~ | **retired** (owner, 2026-12-04): the HTML package `01_Design/P39_Package.html` is the mock-up | design | |

## 6. Constraints
- Host: Cowork. Windows steps through the template runner and computer use. Free tooling only.
- No Fabric item and no live report link (portfolio card links the repo and guide, as P35 to P38).
- Public push only after the owner's explicit yes (owner, 2026-11-24).
- Culture `en-MY`, currency RM; USD receipts converted at a weekly rate and shown in RM.
- Wording for a Malaysian audience, checked by search on 2026-11-24: "13-week cash flow forecast" (PwC and Deloitte Malaysia use the 13-week short-term cash flow forecast); "Revolving Credit (RC) facility" and "RC-i" (Malaysian bank disclosure sheets); "headroom" on "undrawn committed borrowing facilities" (Bursa-listed annual report wording); "time deposits"; sukuk "profit payment" and "profit rate", not interest; PSC "operator", "non-operating partner", "participating interest" (PETRONAS and partner releases); "cash call" (joint operating agreement accounting procedure). Still to check in Design: the petroleum income tax instalment wording and timing.
- Simple wording, no AI-looking text patterns, narrative in dynamic titles, no hardcoded numbers in measures.

## 7. Data
`sample`: Teduh Samudera Energy (fictional; same company as P35 and P38), operator of three offshore PSCs (Teduh Utara, Teduh Selatan, Teduh Timur) with two fictional non-operating partners (names screened by search in Build). Weekly grain, week ending Friday. Actual cash flows Jan 2025 to the week ending 20 Nov 2026. Forecast snapshots every Friday from 2 Jan 2026, each 13 weeks forward. Categories: receipts (crude oil sales in USD, gas sales in RM, partner cash calls, other); payments (opex vendors, capex payments, payroll, sukuk profit payments twice a year, RC interest, petroleum income tax instalments, other). Facilities: a committed RC of RM 300m; a minimum cash buffer of RM 150m set by policy. What must look real: monsoon months delay crude liftings and receipts; capex payments bunch at month ends and the forecast times them too early (a bias the accuracy page can find); one partner pays cash calls late for three months; one forecast week falls below the buffer and needs an RC draw. Every week closes: opening + receipts − payments = closing, frozen as a control total. Declared as synthetic on every page, in the guide and in the repo.

## 8. Probes
| Probe | What it proves | How it is measured | Depends on | Result | Fallback or kill decision |
|---|---|---|---|---|---|
| P0 Design type present | The Design artifact type is offered in this account | `list_types` | none | **PASS (2026-11-24):** "Design" listed, core tier | — |
| P1 Canvas survives an owner edit | An owner's drag or resize in the canvas comes back into the layout plan | Owner moves or resizes one box and saves; `canvas_to_pbir.py --require-manifest` exits 0, reads every artboard, and the moved box's new x/y/w/h appear in the plan. Control: the unedited canvas also passes | Design, owner present | **NOT RUN, RETIRED (2026-12-04):** owner chose to retire the canvas instead of testing it; storyline A drawn as the HTML package | **Kill:** exit not 0, a box missing, or the moved box keeps its old position. Then retire the canvas in `STACK_MENU.md`, record it, and use the HTML package |
| P2 Template runner live | The new template runner starts on Windows and `runner_alive.py` reads it ALIVE, then STOPPED | Copy `templates/windows_runner/` to `_probe/p39_<date>/`, double-click through computer use, `runner_alive.py` ALIVE; a `token`-free `py` task round trip; STOP file → STOPPED | computer use (Explorer, click tier) | **PASS (2026-11-24 13:11 MYT):** started by double-click; ALIVE (heartbeat 14 s); `t01_p2_echo` round trip ok on Windows, Python 3.12.10; STOP → STOPPED (log "STOP file seen; exit"); STOP moved out → DEAD after 82 s. `_probe/p39_20261124/` is ready for Build | **Kill:** not ALIVE within 60 s. Fall back to the P38 runner copy and log it |
| P3 Desktop access | Computer use can open Power BI Desktop for the render gate | `computer_resolve_access` + `computer_request_access` for Power BI Desktop, approved while the owner is present; one screenshot | owner's approval | **PASS (2026-11-24 13:10 MYT):** access granted (full tier); Desktop opened to Home, signed in | **Kill:** access refused. Then the render gate waits for the owner's grant; record it |
| P4 Cost capture | Usage reads save with the `usage` wrapper | Usage skill at every gate; `capture_session_cost.py --merge` reads them | none | proven (S300) | — |

Who approves test requests during Build: not applicable (no approvals in a report). Public push: the owner says yes after the exit checks (asked 2026-11-24).

## 9. Session plan
Budget: Report 3. Hard stop: 4. Split at G2 (default). Usage is captured at every gate and before any long step.

| # | Session | Stage and work | Model | Ends when |
|---|---|---|---|---|
| 1 | Discover + Design | Brief, P2 and P3 now; Design canvas of pages 1 to 4 with the P1 owner edit, model design sheet, measure contracts, acceptance tests, subagent audit | Opus | Owner approves the Design Package (G2) |
| 2 | Build | Generator, model, PBIR pages from the approved plan, all exit checks, render gate, design review of captures, regenerate-and-diff | Sonnet | Every exit check passes and Desktop renders every page |
| 3 | Publish + Close | Build record, repo, guide, deck, card after the owner's yes; closure C1 to C8, lessons, cost row | Sonnet | Links checked from outside; ledger row written |

Unattended runs only for steps with no Desktop dependency.

## 10. Exit criteria and review
- [x] All must-have components built (section 5). Canvas retired and recorded (2026-12-04).
- [x] `validate_pbip.py` and the official CLI: 0 errors. CRLF on every `.tmdl`; every JSON loads.
- [x] TE2 BPA: 0 Error-severity findings (bpa_errors + gate; TE2 full run at closure). Relationships: 0 orphans (live DAX).
- [x] Every week closes (opening + receipts − payments = closing) and the report's totals match the frozen control totals.
- [x] Render: all five stages run on build 3ab0c052f34a (stages 1-3 PASS; Desktop open PASS; 46 of 46 visuals stable); findings fixed or recorded in `02_Build/BUILD_RECORD.md`.
- [x] Regenerate-and-diff recorded before Publish (`session_close.py` check 7).
- [x] Every number is a calculated result; no hardcoded figure in a measure (definition constants: one week = 7 days, horizon 1, 14-month chart window, capex key CX).
- [x] P1 decided: canvas retired in `STACK_MENU.md` (owner, 2026-12-04).
- [ ] Published only after the owner's yes; links work from outside.

Second-agent review: the cash roll-forward and headroom (components 1 and 3) and the forecast error by horizon (component 3: each actual week matched to the snapshot taken h weeks earlier).

## 11. Revision log
| Rev | Date | What changed and who decided |
|---|---|---|
| 1 | 2026-11-24 | Draft. Owner picked: engine proposes the case, Report, run the canvas pilot, ask before the public push. Engine proposed the 13-week cash and liquidity pack for Teduh Samudera. Terms checked by search. P0, P2 and P3 passed with the owner present. |
| 2 | 2026-11-24 | **Owner accepted the brief (G1).** Design runs in a new session (owner: the conversation was long); the owner joins for the P1 canvas edit. |
| 3 | 2026-12-04 | Design session (Opus). **Owner picked storyline A, "Are we safe?", and retired the canvas** (probe P1 not run; component 10 dropped). Design Package drafted: data (seed 39), independent recount and facts.json (14 facts), measure contracts, five mock-ups, acceptance tests T1 to T10. Second-agent audit agreed every headline figure and found one error (the previous-week path start), now fixed. Petroleum income tax instalment wording checked 2026-12-04 (guide §9). Gate proposed in two steps: G2a now, G2b = page 1 in Power BI at Build start. |
| 4 | 2026-12-04 | **Owner approved the Design Package (G2a).** Analysis, data and numbers frozen. Owner chose the two-step look gate: G2b = page 1 built in Power BI and captured beside its mock-up at the start of Build; the owner approves the look before pages 2 to 5 (one redesign budgeted). |
| 5 | 2026-12-04 | **Build done in one session (owner: "proceed, build all in one go"; G2b page-1 look check skipped by the owner).** All five pages built from the generators; every Build exit check passed (record: `02_Build/BUILD_RECORD.md`). Next: Publish after the owner's yes. |
| 6 | 2026-12-04 | **Owner said yes to the public push** (23:21 MYT, in chat, after the Build and the card review): repo, guide, deck and portfolio card may go public once the Publish gates pass. |
