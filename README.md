# Teduh Samudera: a 13-week cash and liquidity pack in Power BI

**A five-page Power BI report (PBIP source files) for a fictional upstream oil and gas operator: cash and headroom today, a 13-week cash flow forecast against the minimum cash buffer, how accurate past forecasts were, and which joint-venture partner is late on cash calls.**

The company, **Teduh Samudera Energy**, is fictional, and so are its partners. **All data is synthetic**, generated from a fixed seed: three offshore PSCs, four bank accounts, 11 cash flow categories, weekly actuals from January 2025 to the week ending 20 November 2026, and a 13-week forecast taken every Friday since January 2026 (47 snapshots). No figure represents a real company, bank or person.

Rebuild guide: **https://biventure2025.github.io/teduh-samudera-cash-pack-pbi/docs/guide.html**

![Overview page](docs/img/overview.png)

---

## What it shows

| Page | Answers |
|---|---|
| 1 Overview | Cash today **RM 755.3 m**, headroom **RM 905.3 m**; cash stays above the RM 150 m buffer in 12 of 13 weeks, and a **RM 23.6 m RC draw** covers the week ending 5 Feb 2027 |
| 2 13-week forecast | Receipts and payments by week and category; crude oil sales are **RM 162.0 m** lower than last week's forecast, most of it in the week ending 8 Jan 2027 |
| 3 Accuracy | Forecast error (WAPE) **65%** overall and **22%** without capex; capex is right in total (bias **−1.3%**) but was forecast a week early |
| 4 Partners | Bayu Selatan Petroleum owes **RM 56.7 m**, 36 days overdue, and paid two earlier calls more than a week late |
| 5 Guide | How to read the pack, and a data dictionary read from the model itself |

A slicer, *Forecast taken*, replays the pack as of any earlier Friday.

## What was built, and what it proved

| Part | Result |
|---|---|
| Generator | Seeded and deterministic; every week closes (opening + receipts − payments = closing = bank balances) for all 99 actual weeks, frozen in `data/control_totals.json` |
| Independent recount | `checks/recount.py` recomputes 14 headline figures from the CSVs in plain Python; the model equals all 14 (to the ringgit for amounts). A second script written separately (`checks/audit_second_agent.py`) agreed and found one error in the recount, since fixed |
| Model | 13 tables, 9 relationships with **0 orphan rows**, 98 measures, 3 DAX user-defined functions; treasury policy values (buffer, RC size) come from a table, not from measures |
| Report | 5 pages, 46 visuals, generated from code; every visual captured stable in Power BI Desktop |
| Checks | `validate_pbip` 0 errors, the official `powerbi-report-author` CLI 0 errors, an accessibility and contrast inspector 0 findings over 244 checks; the generators rebuild the shipped files byte for byte |

## What this project does not claim

- **It is a design for a treasury pack, not a treasury system.** The forecast is the treasury's own weekly forecast kept as snapshots; there is no forecasting model here, and the data is synthetic.
- **Titles say what the data shows, not why.** The crude change is shown as RM 162.0 m less cash in the week ending 8 Jan 2027; the cause (a cargo dropped from the plan) is not in the data.
- **Bias cannot see timing.** Capex shows a −1.3% bias and a 191% one-week-ahead error at once. The week-of-month chart shows the timing; there is no dedicated timing measure yet.
- **The Forecast taken slicer shows "All" by default**, which means the latest forecast; every measure falls back to the as-of week.
- Card values use Power BI's display units ("RM 755.3M") while titles write "RM 755.3m".
- No live source (CSV import from a folder), no row-level security, no refresh schedule, no Fabric item and no publish-to-web link: it is delivered as source files.
- The sample CSVs are not in the repository. The generator makes them (`data/generate_data.py`).

## Repository layout

```
data/         the seeded generator and the frozen control totals
checks/       the independent recount, its facts file, and the second agent's audit script
generator/    the model generator (TMDL), the report generator (PBIR), the theme and the PBIR helper library
report/       P39_CashPack.pbip, the semantic model (TMDL) and the report (PBIR), as generated
docs/         guide.html, page images, the brief, the design guide and package, the audit, the build record, next version
```

## Rebuilding it

Full walkthrough: **[docs/guide.html](https://biventure2025.github.io/teduh-samudera-cash-pack-pbi/docs/guide.html)** (rendered by GitHub Pages; the file view shows raw markup).

The short version, with Python 3.10 or later (standard library only):
1. `python data/generate_data.py` writes the CSVs into `data/`; compare `data/control_totals.json`.
2. `python checks/recount.py` recomputes the headline figures into `checks/facts.json`.
3. Open `report/P39_CashPack.pbip` in Power BI Desktop, set the `DataFolder` parameter to the repository folder, then **Refresh**.

## License

MIT, see [LICENSE](LICENSE).

---

Built by **Yeong Wai Son**, Kuala Lumpur, Malaysia.
Finance transformation and digital operations; Power BI, Power Platform, Azure and Fabric.
Questions or corrections: waisonyeong@gmail.com
