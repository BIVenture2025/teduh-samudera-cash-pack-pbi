# P39 — Next version (out of scope for v1)

Written 2026-12-04 at the Design gate. v1 ships storyline A, "Are we safe?".

| Item | Why it waits | What it needs |
|---|---|---|
| Storyline B, "Can we trust the forecast?": accuracy as the lead, liquidity second | Owner picked A. The accuracy page in v1 already carries B's main finding (capex a week early) | Only a new page order and titles. The measures are already in v1 |
| Daily cash | v1 runs at week grain | A daily bank-balance fact and a daily roll-forward |
| Scenario toggles: cargo date, capex timing | v1 reports the forecast as submitted | Field parameters or what-if tables, with a scenario column on FactForecast |
| RC draw what-if | v1 shows only the draw the forecast needs | A numeric range parameter feeding Forecast Closing |
| Capex timing measure | v1 shows the timing on a week-of-month chart. Bias cannot see it | A measure that compares each forecast with the next week's actual (audit: 17.6% for capex) |
| Canvas page | Retired at the Design gate (2026-12-04). The HTML package is the mock-up route | Nothing. Revisit only if the canvas route is probed again |
