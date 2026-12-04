#!/usr/bin/env python3
# P39 (13-Week Cash and Liquidity Pack, Teduh Samudera) - Build - semantic model generator (TMDL).
# Shape copied from P35's 02_Build/_gen/build_model.py (CSV import, DataFolder parameter, en-MY, fixed-bound calculated
# week table, measure table with an empty typed #table partition, compatibilityLevel 1702 for the UDFs).
# Measure contracts: 01_Design/P39_Implementation_Guide.md section 4 (frozen at G2a, 2026-12-04).
# Usage: python3 build_model.py <out dir>    -> <out>/P39_CashPack.SemanticModel
import json, os, sys, uuid

NAME = "P39_CashPack"
DATA_FOLDER = r"C:\path\to\teduh-samudera-cash-pack-pbi"
GOOD, BAD, INK, BLUE, TEAL = "#2E7D52", "#C0492F", "#1B2A3A", "#2563B0", "#1A9AA6"   # theme CFPA_Executive
NS = uuid.UUID("39393939-3939-4939-8939-393939393939")


def tag(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


def W(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    text = text.replace("\r\n", "\n").replace("\n", "\r\n")
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


# ----------------------------------------------------------------------------------------------- tables
def col(tbl, name, dtype, src=None, hidden=False, fmt=None, key=False, sortby=None, desc=None, calc=False, date=False):
    q = f"'{name}'" if (" " in name or "-" in name) else name
    s = src or name
    out = []
    if desc:
        out.append(f"\t/// {desc}")
    out.append(f"\tcolumn {q}")
    out.append(f"\t\tdataType: {dtype}")
    if hidden:
        out.append("\t\tisHidden")
    if key:
        out.append("\t\tisKey")
    if fmt:
        out.append(f"\t\tformatString: {fmt}")
    out.append(f"\t\tlineageTag: {tag(tbl, name)}")
    out.append("\t\tsummarizeBy: none")
    out.append(f"\t\tsourceColumn: {'[' + s + ']' if calc else s}")
    if sortby:
        out.append(f"\t\tsortByColumn: {sortby}")
    out.append("")
    if date:
        out.append("\t\tannotation UnderlyingDateTimeDataType = Date")
        out.append("")
    out.append("\t\tannotation SummarizationSetBy = Automatic")
    out.append("")
    return "\n".join(out)


T_DATE, T_INT, T_NUM, T_TXT = "type date", "Int64.Type", "type number", "type text"
D, I, N, S = "dateTime", "int64", "double", "string"
DFMT = "yyyy-mm-dd"


def csv_steps(csv, types):
    typed = ", ".join('{"%s", %s}' % (n, t) for n, t in types)
    return [f'\t\t\t\t    Source = Csv.Document(File.Contents(DataFolder & "\\data\\{csv}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            "\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
            f'\t\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {{{typed}}}, "en-US")']


def m_table(tbl, doc, cols, steps, last="Typed"):
    q = f"'{tbl}'" if " " in tbl else tbl
    lines = [f"/// {doc}", f"table {q}", f"\tlineageTag: {tag(tbl)}", ""]
    lines += cols
    lines += [f"\tpartition {q} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet"] + steps + \
             ["\t\t\t\tin", f"\t\t\t\t    {last}", "", "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(lines)


def simple(tbl, doc, csv, spec, extra_cols=(), extra_steps=(), last="Typed"):
    """spec: (column, tmdl type, format, M type, hidden, desc, display name)."""
    cols, types = [], []
    for n, dt, fmt, mt, hid, desc, disp in spec:
        cols.append(col(tbl, disp or n, dt, src=n, hidden=hid, fmt=fmt, desc=desc, date=(dt == D)))
        types.append((n, mt))
    cols += list(extra_cols)
    steps = csv_steps(csv, types)
    if extra_steps:
        steps[-1] += ","
        steps += list(extra_steps)
    return m_table(tbl, doc, cols, steps, last)


TABLES = {}
TABLES["DimCategory"] = simple("DimCategory", "One row per cash flow category: receipts and payments.", "DimCategory.csv", [
    ("category_key", S, None, T_TXT, True, None, None),
    ("category", S, None, T_TXT, False, "Cash flow category.", None),
    ("direction", S, None, T_TXT, False, "Receipt or Payment.", None),
    ("category_group", S, None, T_TXT, False, "Operating, investing or financing.", None),
    ("sort_order", I, "0", T_INT, True, None, None)])
TABLES["DimCategory"] = TABLES["DimCategory"].replace(
    f"\t\tsourceColumn: category\n", "\t\tsourceColumn: category\n\t\tsortByColumn: sort_order\n")
TABLES["DimPartner"] = simple("DimPartner", "One row per non-operating partner.", "DimPartner.csv", [
    ("partner_key", S, None, T_TXT, True, None, None),
    ("partner", S, None, T_TXT, False, "Non-operating partner (fictional).", None),
    ("participating_interest", N, "0%", T_NUM, False, "Partner's participating interest.", None)])
TABLES["DimAccount"] = simple("DimAccount", "One row per bank account.", "DimAccount.csv", [
    ("account_key", S, None, T_TXT, True, None, None),
    ("account", S, None, T_TXT, False, "Bank account.", None),
    ("sort_order", I, "0", T_INT, True, None, None)])
TABLES["Policy"] = simple("Policy", "Treasury policy values: minimum cash buffer, committed RC, opening cash, opening week, as-of week. Read by measures; no relationship.",
                          "Policy.csv", [("parameter", S, None, T_TXT, False, None, None), ("value", S, None, T_TXT, True, None, "value_text")],
                          extra_cols=[col("Policy", "value_number", N, hidden=True, fmt="#,0"),
                                      col("Policy", "value_date", D, hidden=True, fmt=DFMT, date=True)],
                          extra_steps=['\t\t\t\t    Num = Table.AddColumn(Typed, "value_number", each try Number.FromText([value], "en-US") otherwise null, type number),',
                                       '\t\t\t\t    Dt = Table.AddColumn(Num, "value_date", each try Date.FromText([value], [Format="yyyy-MM-dd", Culture="en-US"]) otherwise null, type date)'],
                          last="Dt")
TABLES["FactCashFlow"] = simple("FactCashFlow", "One row per week and category: actual cash flow, RM (USD receipts converted at the week's rate).", "FactCashFlow.csv", [
    ("week_end", D, DFMT, T_DATE, True, None, None), ("category_key", S, None, T_TXT, True, None, None),
    ("amount_rm", N, "#,0", T_NUM, True, None, None), ("amount_usd", N, "#,0", T_NUM, True, None, None),
    ("usd_myr", N, "0.0000", T_NUM, True, None, None)])
FC_TYPES = [("snapshot_week", T_DATE), ("target_week", T_DATE), ("horizon", T_INT), ("category_key", T_TXT), ("amount_rm", T_NUM)]
fc_steps = csv_steps("FactForecast.csv", FC_TYPES)
fc_steps[-1] += ","
fc_steps += [
    '\t\t\t\t    ActSrc = Csv.Document(File.Contents(DataFolder & "\\data\\FactCashFlow.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
    '\t\t\t\t    ActProm = Table.PromoteHeaders(ActSrc, [PromoteAllScalars=true]),',
    '\t\t\t\t    ActTyped = Table.TransformColumnTypes(Table.SelectColumns(ActProm, {"week_end", "category_key", "amount_rm"}), {{"week_end", type date}, {"category_key", type text}, {"amount_rm", type number}}, "en-US"),',
    '\t\t\t\t    Joined = Table.NestedJoin(Typed, {"target_week", "category_key"}, ActTyped, {"week_end", "category_key"}, "a", JoinKind.LeftOuter),',
    '\t\t\t\t    Expanded = Table.ExpandTableColumn(Joined, "a", {"amount_rm"}, {"actual_rm"}),',
    '\t\t\t\t    Filled = Table.ReplaceValue(Expanded, null, 0, Replacer.ReplaceValue, {"actual_rm"}),',
    '\t\t\t\t    Result = Table.TransformColumnTypes(Filled, {{"actual_rm", type number}}, "en-US")']
TABLES["FactForecast"] = m_table("FactForecast", "One row per forecast snapshot, target week and category (zero rows kept): the treasury's weekly 13-week forecast, with the actual of the target week and category beside it (0 when none).", [
    col("FactForecast", "snapshot_week", D, hidden=True, fmt=DFMT, date=True),
    col("FactForecast", "target_week", D, hidden=True, fmt=DFMT, date=True),
    col("FactForecast", "horizon", I, fmt="0", desc="Weeks ahead: 1 to 13."),
    col("FactForecast", "category_key", S, hidden=True),
    col("FactForecast", "amount_rm", N, hidden=True, fmt="#,0"),
    col("FactForecast", "actual_rm", N, hidden=True, fmt="#,0")], fc_steps, last="Result")
TABLES["FactBankBalance"] = simple("FactBankBalance", "One row per week and bank account: closing balance, RM.", "FactBankBalance.csv", [
    ("week_end", D, DFMT, T_DATE, True, None, None), ("account_key", S, None, T_TXT, True, None, None),
    ("balance_rm", N, "#,0", T_NUM, True, None, None)])
TABLES["FactRC"] = simple("FactRC", "One row per week: amount drawn on the revolving credit (RC) facility.", "FactRC.csv", [
    ("week_end", D, DFMT, T_DATE, True, None, None), ("drawn_rm", N, "#,0", T_NUM, True, None, None)])
TABLES["FactCashCall"] = simple("FactCashCall", "One row per cash call: billed to a non-operating partner on the 1st for last month's spend, due on the 15th.", "FactCashCall.csv", [
    ("call_id", S, None, T_TXT, False, "Cash call reference.", "Call"),
    ("partner_key", S, None, T_TXT, True, None, None),
    ("psc", S, None, T_TXT, False, "Production sharing contract.", "PSC"),
    ("billed_date", D, DFMT, T_DATE, False, None, "Billed"),
    ("due_date", D, DFMT, T_DATE, False, None, "Due"),
    ("amount_rm", N, "#,0", T_NUM, True, None, None),
    ("paid_date", D, DFMT, T_DATE, True, None, None)],
    extra_cols=[col("FactCashCall", "Billed month", S, src="billed_month", sortby="billed_month_sort", desc="Month billed, for charts."),
                col("FactCashCall", "billed_month_sort", I, hidden=True, fmt="0")],
    extra_steps=['\t\t\t\t    Mon = Table.AddColumn(Typed, "billed_month", each Date.ToText([billed_date], [Format="MMM yy", Culture="en-US"]), type text),',
                 '\t\t\t\t    MonSort = Table.AddColumn(Mon, "billed_month_sort", each Date.Year([billed_date]) * 100 + Date.Month([billed_date]), Int64.Type)'],
    last="MonSort")
# The simple() helper names columns by display name; billed/due display names differ from source, handled by src.
TABLES["Forecast Snapshot"] = m_table("Forecast Snapshot", "One row per Friday a 13-week forecast was taken; the slicer \"Forecast taken\".", [
    col("Forecast Snapshot", "snapshot_week", D, hidden=True, fmt=DFMT, date=True, key=True),
    col("Forecast Snapshot", "Forecast taken", S, src="forecast_taken", sortby="snapshot_week", desc="The Friday the forecast was taken.")],
    ['\t\t\t\t    Source = Csv.Document(File.Contents(DataFolder & "\\data\\FactForecast.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
     '\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
     '\t\t\t\t    Weeks = Table.Distinct(Table.TransformColumnTypes(Table.SelectColumns(Promoted, {"snapshot_week"}), {{"snapshot_week", type date}}, "en-US")),',
     '\t\t\t\t    Labelled = Table.AddColumn(Weeks, "forecast_taken", each Date.ToText([snapshot_week], [Format="d MMM yyyy", Culture="en-US"]), type text)'],
    last="Labelled")

# DimWeek (calculated, fixed bounds: S065) --------------------------------------------------------------------
dw = ["/// Week table: every Friday week end from 27 Dec 2024 to 19 Feb 2027 (fixed bounds; a data-driven bound evaluates before the data loads and fails).",
      "table DimWeek", f"\tlineageTag: {tag('DimWeek')}", ""]
dw.append(col("DimWeek", "week_end", D, key=True, fmt=DFMT, calc=True, date=True, desc="Friday the week ends."))
dw.append(col("DimWeek", "Week", S, calc=True, sortby="week_sort", desc="Week ending, short (27 Nov)."))
dw.append(col("DimWeek", "Week ending", S, calc=True, sortby="week_sort", desc="Week ending, long (27 Nov 2026)."))
dw.append(col("DimWeek", "week_sort", I, hidden=True, fmt="0", calc=True))
dw.append(col("DimWeek", "Week of month", S, calc=True, sortby="wom_sort",
              desc="Month-end week (holds the 1st of the next month), the week before it, or another week."))
dw.append(col("DimWeek", "wom_sort", I, hidden=True, fmt="0", calc=True))
dw += ["\tpartition DimWeek = calculated", "\t\tmode: import", "\t\tsource =",
       "\t\t\t\tVAR _fri = FILTER ( CALENDAR ( DATE ( 2024, 12, 27 ), DATE ( 2027, 2, 19 ) ), WEEKDAY ( [Date] ) = 6 )",
       "\t\t\t\tRETURN",
       "\t\t\t\t    SELECTCOLUMNS (",
       "\t\t\t\t        _fri,",
       '\t\t\t\t        "week_end", [Date],',
       '\t\t\t\t        "Week", FORMAT ( [Date], "d mmm", "en-US" ),',
       '\t\t\t\t        "Week ending", FORMAT ( [Date], "d mmm yyyy", "en-US" ),',
       '\t\t\t\t        "week_sort", YEAR ( [Date] ) * 10000 + MONTH ( [Date] ) * 100 + DAY ( [Date] ),',
       '\t\t\t\t        "Week of month", IF ( DAY ( [Date] + 1 ) <= 7, "Month-end week", IF ( DAY ( [Date] + 8 ) <= 7, "Week before month end", "Other weeks" ) ),',
       '\t\t\t\t        "wom_sort", IF ( DAY ( [Date] + 1 ) <= 7, 2, IF ( DAY ( [Date] + 8 ) <= 7, 1, 3 ) )',
       "\t\t\t\t    )", "", "\tannotation PBI_ResultType = Table", ""]
TABLES["DimWeek"] = "\n".join(dw)

# dim_dictionary (INFO.VIEW pattern from P35) ---------------------------------------------------------------
dc = ["/// Live data dictionary: every visible measure that carries a description, read from the model itself.",
      "table dim_dictionary", f"\tlineageTag: {tag('dim_dictionary')}", ""]
dc.append(col("dim_dictionary", "Term", S, calc=True))
dc.append(col("dim_dictionary", "Meaning", S, calc=True))
dc += ["\tpartition dim_dictionary = calculated", "\t\tmode: import", "\t\tsource =",
       "\t\t\t\tSELECTCOLUMNS(",
       '\t\t\t\t    FILTER(INFO.VIEW.MEASURES(), LEFT([Name], 1) <> "_" && NOT ISBLANK([Description]) && [Description] <> ""),',
       '\t\t\t\t    "Term", [Name],', '\t\t\t\t    "Meaning", [Description]', "\t\t\t\t)", "", "\tannotation PBI_ResultType = Table", ""]
TABLES["dim_dictionary"] = "\n".join(dc)

# ----------------------------------------------------------------------------------------------- functions
FUNCS = [
    ("Local.RMm", "Ringgit amount in millions as words: RM 23.6m. A negative amount gets a minus sign (U+2212).",
     "( amount : NUMERIC, decimals : INT64 )", """VAR _fmt = IF ( decimals = 0, "#,0", "#,0.0" )
RETURN
    IF ( ISBLANK ( amount ), "", IF ( amount < 0, UNICHAR ( 8722 ), "" ) & "RM " & FORMAT ( ABS ( amount ) / 1e6, _fmt, "en-US" ) & "m" )"""),
    ("Local.PctSigned", "A ratio as a signed percentage with one decimal, minus sign U+2212: +3.0% or \u22121.2%.",
     "( ratio : NUMERIC )", """IF ( ISBLANK ( ratio ), "", SUBSTITUTE ( FORMAT ( ratio, "+0.0%;-0.0%;0.0%", "en-US" ), "-", UNICHAR ( 8722 ) ) )"""),
    ("Local.Day", "A date as d mmm yyyy: 5 Feb 2027.", "( d : DATETIME )", """IF ( ISBLANK ( d ), "", FORMAT ( d, "d mmm yyyy", "en-US" ) )"""),
]


def functions_tmdl():
    out = []
    for name, doc, params, body in FUNCS:
        out.append(f"/// {doc}")
        out.append(f"function '{name}' =")
        out.append(f"\t\t{params} =>")
        for ln in body.split("\n"):
            out.append("\t\t" + ln)
        out.append(f"\tlineageTag: {tag('fn', name)}")
        out.append("")
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------- measures
M = []  # (name, expr, fmt, folder, hidden, doc)


def meas(name, expr, fmt=None, folder="Text", hidden=False, doc=None):
    M.append((name, expr.strip("\n"), fmt, folder, hidden, doc))


F_RM = '"RM "#,0'
F_RMS = '"RM "#,0;' + '"\u2212RM "#,0;"RM "0'
F_PCT, F_PCTS, F_DAY = "0.0%", "+0.0%;\u22120.0%;0.0%", "d mmm yyyy"
POLICY = """CALCULATE ( MAX ( Policy[value_number] ), Policy[parameter] = "{p}" )"""

# --- policy values (never typed into a measure)
meas("Min Cash Buffer", POLICY.format(p="MinCashBuffer"), F_RM, "Policy", False, "Minimum cash the treasury keeps, set by policy.")
meas("RC Committed", POLICY.format(p="RCCommitted"), F_RM, "Policy", False, "Size of the committed revolving credit (RC) facility.")
meas("Opening Cash", POLICY.format(p="OpeningCash"), F_RM, "Policy", False, "Cash at the end of the opening week, the start of the roll-forward.")
meas("As-Of Week", """CALCULATE ( MAX ( Policy[value_date] ), Policy[parameter] = "AsOfWeek" )""", F_DAY, "Policy", False,
     "The latest week with actual cash flows: the as-of week of the pack.")

# --- actual cash
meas("Receipts", """CALCULATE ( SUM ( FactCashFlow[amount_rm] ), DimCategory[direction] = "Receipt" )""", F_RM, "Cash", False, "Cash received, RM.")
meas("Payments", """CALCULATE ( SUM ( FactCashFlow[amount_rm] ), DimCategory[direction] = "Payment" )""", F_RM, "Cash", False, "Cash paid out, RM.")
meas("Net Flow", "[Receipts] - [Payments]", F_RMS, "Cash", False, "Receipts less payments.")
meas("Closing Cash", """VAR _w = MAX ( DimWeek[week_end] )
RETURN
    IF (
        _w <= [As-Of Week],
        [Opening Cash] + CALCULATE ( [Net Flow], REMOVEFILTERS ( DimWeek ), REMOVEFILTERS ( DimCategory ), DimWeek[week_end] <= _w )
    )""", F_RM, "Cash", False, "Opening cash plus every receipt less every payment up to the end of the week.")
meas("Bank Balance", "SUM ( FactBankBalance[balance_rm] )", F_RM, "Cash", False, "Closing balance across the bank accounts at the end of the week.")
meas("_Close Gap", "[Closing Cash] - CALCULATE ( [Bank Balance], REMOVEFILTERS ( DimAccount ) )", F_RMS, "Checks", True,
     "Closing cash from the roll-forward less the bank balances; 0 in every week when the books close.")
meas("Cash Today", """VAR _a = [As-Of Week]
RETURN
    [Opening Cash] + CALCULATE ( [Net Flow], REMOVEFILTERS ( DimWeek ), REMOVEFILTERS ( DimCategory ), DimWeek[week_end] <= _a )""",
     F_RM, "Liquidity", False, "Cash at the end of the as-of week: opening cash plus every receipt less every payment.")
meas("Drawn RC", """VAR _a = [As-Of Week]
RETURN
    CALCULATE ( SUM ( FactRC[drawn_rm] ), REMOVEFILTERS ( DimWeek ), DimWeek[week_end] = _a )""", F_RM, "Liquidity", False,
     "Amount drawn on the RC facility at the end of the as-of week.")
meas("Undrawn RC", "[RC Committed] - [Drawn RC]", F_RM, "Liquidity", False, "Committed RC facility not yet drawn.")
meas("Headroom", "[Cash Today] + [Undrawn RC] - [Min Cash Buffer]", F_RM, "Liquidity", False,
     "Today's headroom: cash today plus the undrawn RC facility, less the minimum cash buffer.")

# --- forecast
meas("Selected Snapshot", """VAR _s = SELECTEDVALUE ( 'Forecast Snapshot'[snapshot_week] )
RETURN
    IF ( ISBLANK ( _s ), [As-Of Week], _s )""", F_DAY, "Forecast", False,
     "The Friday chosen in Forecast taken; the as-of week when none is chosen.")
meas("_Fc Net Raw", """CALCULATE ( SUM ( FactForecast[amount_rm] ), DimCategory[direction] = "Receipt" )
    - CALCULATE ( SUM ( FactForecast[amount_rm] ), DimCategory[direction] = "Payment" )""", F_RMS, "Helpers", True,
     "Forecast receipts less forecast payments in the current filter, any snapshot.")
meas("_Closing At Snapshot", """VAR _s = [Selected Snapshot]
RETURN
    [Opening Cash] + CALCULATE ( [Net Flow], REMOVEFILTERS ( DimWeek ), REMOVEFILTERS ( DimCategory ), DimWeek[week_end] <= _s )""",
     F_RM, "Helpers", True, "Actual closing cash at the selected snapshot's own week: where its forecast path starts.")
meas("Forecast Closing", """VAR _s = [Selected Snapshot]
VAR _w = MAX ( DimWeek[week_end] )
VAR _start = [_Closing At Snapshot]
VAR _fc =
    CALCULATE (
        [_Fc Net Raw],
        REMOVEFILTERS ( 'Forecast Snapshot' ), REMOVEFILTERS ( DimWeek ), REMOVEFILTERS ( DimCategory ),
        FactForecast[snapshot_week] = _s,
        FactForecast[target_week] <= _w
    )
RETURN
    IF ( _w > _s && _w <= _s + 91, _start + _fc )""", F_RM, "Forecast", False,
     "Forecast closing cash at the end of a target week: actual closing at the snapshot's own week plus the forecast net flow up to that week.")
WINDOW = """VAR _s = [Selected Snapshot]
VAR _t = FILTER ( ALL ( DimWeek[week_end] ), DimWeek[week_end] > _s && DimWeek[week_end] <= _s + 91 )"""
meas("Lowest Forecast Cash", WINDOW + """
RETURN
    MINX ( _t, [Forecast Closing] )""", F_RM, "Forecast", False, "The lowest forecast closing cash in the 13 weeks of the chosen forecast.")
meas("Lowest Forecast Week", WINDOW + """
VAR _m = MINX ( _t, [Forecast Closing] )
RETURN
    MINX ( FILTER ( _t, [Forecast Closing] = _m ), DimWeek[week_end] )""", F_DAY, "Forecast", False,
     "The week ending of the lowest forecast closing cash; the earliest if two tie.")
meas("Forecast Weeks", WINDOW + """
RETURN
    COUNTROWS ( FILTER ( _t, NOT ISBLANK ( [Forecast Closing] ) ) )""", "0", "Forecast", False, "Number of weeks in the chosen forecast.")
meas("Weeks Below Buffer", WINDOW + """
VAR _b = [Min Cash Buffer]
RETURN
    COUNTROWS ( FILTER ( _t, [Forecast Closing] < _b ) ) + 0""", "0", "Forecast", False,
     "Weeks of the chosen forecast whose closing cash is below the minimum cash buffer.")
meas("RC Draw Needed", """VAR _d = [Min Cash Buffer] - [Lowest Forecast Cash]
RETURN
    IF ( _d > 0, _d, 0 )""", F_RM, "Forecast", False, "RC draw that keeps the lowest forecast week at the minimum cash buffer; 0 when no week falls below it.")
meas("Headroom at Lowest Week", "[Lowest Forecast Cash] + [Undrawn RC] - [Min Cash Buffer]", F_RM, "Forecast", False,
     "Headroom in the lowest forecast week: lowest forecast cash plus the undrawn RC facility, less the buffer.")
meas("Buffer Line", "IF ( NOT ISBLANK ( [Forecast Closing] ), [Min Cash Buffer] )", F_RM, "Forecast", True,
     "The minimum cash buffer, shown only in the weeks of the chosen forecast (a line on the chart).")
meas("Forecast Receipts", """VAR _s = [Selected Snapshot]
RETURN
    CALCULATE ( SUM ( FactForecast[amount_rm] ), REMOVEFILTERS ( 'Forecast Snapshot' ), FactForecast[snapshot_week] = _s, DimCategory[direction] = "Receipt" )""",
     F_RM, "Forecast", False, "Receipts in the chosen forecast.")
meas("Forecast Payments", """VAR _s = [Selected Snapshot]
RETURN
    CALCULATE ( SUM ( FactForecast[amount_rm] ), REMOVEFILTERS ( 'Forecast Snapshot' ), FactForecast[snapshot_week] = _s, DimCategory[direction] = "Payment" )""",
     F_RM, "Forecast", False, "Payments in the chosen forecast.")
meas("Forecast Amount m", """VAR _s = [Selected Snapshot]
RETURN
    DIVIDE ( CALCULATE ( SUM ( FactForecast[amount_rm] ), REMOVEFILTERS ( 'Forecast Snapshot' ), FactForecast[snapshot_week] = _s ), 1e6 )""",
     "#,0", "Table", False, None)
meas("Forecast Change Since Last Week", """VAR _s = [Selected Snapshot]
VAR _p = _s - 7
VAR _now =
    CALCULATE ( [_Fc Net Raw], REMOVEFILTERS ( 'Forecast Snapshot' ), FactForecast[snapshot_week] = _s, FactForecast[target_week] > _s && FactForecast[target_week] <= _p + 91 )
VAR _was =
    CALCULATE ( [_Fc Net Raw], REMOVEFILTERS ( 'Forecast Snapshot' ), FactForecast[snapshot_week] = _p, FactForecast[target_week] > _s && FactForecast[target_week] <= _p + 91 )
RETURN
    _now - _was""", F_RMS, "Forecast", False,
     "Forecast net flow over the target weeks shared with the forecast taken a week earlier, less that forecast's; negative means less cash.")
meas("_Change Abs", "ABS ( [Forecast Change Since Last Week] )", F_RM, "Helpers", True, "Size of the change, for ranking.")

# --- accuracy (row grain, targets on or before the as-of week: audit F3)
meas("Forecast WAPE", """VAR _a = [As-Of Week]
RETURN
    DIVIDE (
        CALCULATE ( SUMX ( FactForecast, ABS ( FactForecast[amount_rm] - FactForecast[actual_rm] ) ), FactForecast[target_week] <= _a ),
        CALCULATE ( SUM ( FactForecast[actual_rm] ), FactForecast[target_week] <= _a )
    )""", F_PCT, "Accuracy", False,
     "Forecast error: the absolute miss of every forecast row whose week has passed, as a share of the actual. A week forecast but not paid counts.")
meas("Forecast Bias", """VAR _a = [As-Of Week]
RETURN
    DIVIDE (
        CALCULATE ( SUMX ( FactForecast, FactForecast[amount_rm] - FactForecast[actual_rm] ), FactForecast[target_week] <= _a ),
        CALCULATE ( SUM ( FactForecast[actual_rm] ), FactForecast[target_week] <= _a )
    )""", F_PCTS, "Accuracy", False, "Signed miss as a share of the actual: positive means the forecast was too high. Bias cannot see timing.")
meas("Forecast WAPE All But Capex", """CALCULATE ( [Forecast WAPE], DimCategory[category_key] <> "CX" )""", F_PCT, "Accuracy", False,
     "Forecast error over every category except capex payments.")
meas("Capex Forecast One Week Ahead", """VAR _a = [As-Of Week]
RETURN
    CALCULATE ( SUM ( FactForecast[amount_rm] ), FactForecast[horizon] = 1, FactForecast[target_week] <= _a, DimCategory[category_key] = "CX" )""",
     F_RM, "Accuracy", False, "Capex payments forecast one week ahead, for weeks that have passed.")
meas("Capex Actual Same Weeks", """VAR _a = [As-Of Week]
RETURN
    CALCULATE ( SUM ( FactForecast[actual_rm] ), FactForecast[horizon] = 1, FactForecast[target_week] <= _a, DimCategory[category_key] = "CX" )""",
     F_RM, "Accuracy", False, "Capex actually paid in the same weeks.")
meas("_WAPE One Week", "CALCULATE ( [Forecast WAPE], FactForecast[horizon] = 1 )", F_PCT, "Helpers", True, "Forecast error one week ahead.")

# --- partners (a call is late when paid more than 7 days, one week, after its due date)
OPEN = "FILTER ( FactCashCall, ISBLANK ( FactCashCall[paid_date] ) && FactCashCall[Due] <= _a )"
meas("Overdue Cash Calls", f"""VAR _a = [As-Of Week]
RETURN
    COALESCE ( CALCULATE ( SUM ( FactCashCall[amount_rm] ), {OPEN} ), 0 )""", F_RM, "Partners", False,
     "Cash calls not paid and past their due date at the as-of week.")
meas("Overdue Calls", f"""VAR _a = [As-Of Week]
RETURN
    COUNTROWS ( {OPEN} ) + 0""", "0", "Partners", False, "Number of open cash calls past their due date.")
meas("Days Overdue", f"""VAR _a = [As-Of Week]
RETURN
    MAXX ( {OPEN}, INT ( _a - FactCashCall[Due] ) )""", "0", "Partners", False, "Days past due of the oldest open cash call, at the as-of week.")
meas("Late Paid Calls", """VAR _a = [As-Of Week]
VAR _week = 7
RETURN
    COUNTROWS (
        FILTER ( FactCashCall, NOT ISBLANK ( FactCashCall[paid_date] ) && FactCashCall[paid_date] <= _a && FactCashCall[paid_date] - FactCashCall[Due] > _week )
    ) + 0""", "0", "Partners", False, "Cash calls paid more than a week after their due date.")
meas("Days Late", """VAR _a = [As-Of Week]
VAR _week = 7
VAR _due = MAX ( FactCashCall[Due] )
VAR _paid = MAX ( FactCashCall[paid_date] )
VAR _d = IF ( ISBLANK ( _paid ), IF ( _due <= _a, INT ( _a - _due ) ), INT ( _paid - _due ) )
RETURN
    IF ( HASONEVALUE ( FactCashCall[Call] ) && ( ( ISBLANK ( _paid ) && _due <= _a ) || _d > _week ), _d )""", "0", "Partners", False,
     "Days a cash call was paid after its due date, or is overdue; shown only for calls more than a week late or still open.")
meas("Late Call Amount", "IF ( NOT ISBLANK ( [Days Late] ), SUM ( FactCashCall[amount_rm] ) )", F_RM, "Partners", True, None)
meas("Paid On", """IF (
    NOT ISBLANK ( [Days Late] ),
    VAR _p = MAX ( FactCashCall[paid_date] )
    RETURN
        IF ( ISBLANK ( _p ), "open", FORMAT ( _p, "yyyy-mm-dd" ) )
)""", None, "Partners", True, None)
meas("_Watch Partner Key", """VAR _t = ADDCOLUMNS ( ALL ( DimPartner[partner_key] ), "@o", [Overdue Cash Calls], "@l", [Late Paid Calls] )
RETURN
    MAXX ( TOPN ( 1, _t, [@o], DESC, [@l], DESC, DimPartner[partner_key], ASC ), DimPartner[partner_key] )""", None, "Helpers", True,
     "The partner with the most overdue, then the most late-paid calls.")
meas("Watch Partner", """VAR _k = [_Watch Partner Key]
RETURN
    LOOKUPVALUE ( DimPartner[partner], DimPartner[partner_key], _k )""", None, "Partners", True, None)
meas("Watch Partner Billed", """VAR _a = [As-Of Week]
VAR _k = [_Watch Partner Key]
VAR _from = EOMONTH ( _a, -14 ) + 1
RETURN
    CALCULATE ( SUM ( FactCashCall[amount_rm] ), FactCashCall[partner_key] = _k, FactCashCall[Billed] >= _from )""", F_RM, "Partners", False,
     "Cash calls billed to the partner to watch, by month, over the 14 months to the as-of week.")

# --- colours
meas("Colour Forecast Closing", f'IF ( [Forecast Closing] < [Min Cash Buffer], "{BAD}", "{BLUE}" )', None, "Colour", True, None)
meas("Colour Change", f'IF ( [Forecast Change Since Last Week] < 0, "{BAD}", "{TEAL}" )', None, "Colour", True, None)
meas("Colour Bias", f'IF ( [Forecast Bias] < 0, "{BAD}", "{TEAL}" )', None, "Colour", True, None)
meas("Colour Lowest", f'IF ( [Lowest Forecast Cash] < [Min Cash Buffer], "{BAD}", "{GOOD}" )', None, "Colour", True, None)
meas("Colour RC Draw", f'IF ( [RC Draw Needed] > 0, "{BAD}", "{GOOD}" )', None, "Colour", True, None)

# --- text: titles, subtitles and card references (every number comes from a measure above)
meas("Overview Title", WINDOW + """
VAR _n = [Weeks Below Buffer]
VAR _h = COUNTROWS ( FILTER ( _t, NOT ISBLANK ( [Forecast Closing] ) ) )
VAR _low = [Lowest Forecast Cash]
VAR _wk = Local.Day ( [Lowest Forecast Week] )
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( _low ), "No forecast for the Friday chosen",
        _n = 0, "Cash stays above the buffer in all " & FORMAT ( _h, "0" ) & " weeks; the lowest is " & Local.RMm ( _low, 1 ) & ", the week ending " & _wk & ".",
        _n = 1, "Cash stays above the buffer in " & FORMAT ( _h - 1, "0" ) & " of " & FORMAT ( _h, "0" ) & " weeks; a " & Local.RMm ( [RC Draw Needed], 1 ) & " RC draw covers the week ending " & _wk & ".",
        "Cash falls below the buffer in " & FORMAT ( _n, "0" ) & " of " & FORMAT ( _h, "0" ) & " weeks; a " & Local.RMm ( [RC Draw Needed], 1 ) & " RC draw covers the lowest, the week ending " & _wk & "."
    )""")
TOPCAT = """VAR _c = TOPN ( 1, ADDCOLUMNS ( VALUES ( DimCategory[category] ), "@v", [Forecast Change Since Last Week] ), ABS ( [@v] ), DESC, DimCategory[category], ASC )
VAR _cat = MAXX ( _c, DimCategory[category] )
VAR _v = MAXX ( _c, [@v] )"""
meas("Overview Subtitle", TOPCAT + """
RETURN
    "Forecast taken " & Local.Day ( [Selected Snapshot] ) & "."
        & IF ( ISBLANK ( _v ), "", " Largest change since last week's forecast: " & _cat & ", " & Local.RMm ( _v, 1 ) & "." )""")
meas("Forecast Title", TOPCAT + """
VAR _wk = TOPN ( 1, ADDCOLUMNS ( ALL ( DimWeek[week_end] ), "@w", CALCULATE ( [Forecast Change Since Last Week], DimCategory[category] = _cat ) ), ABS ( [@w] ), DESC, DimWeek[week_end], ASC )
VAR _wkd = MAXX ( _wk, DimWeek[week_end] )
RETURN
    IF (
        ISBLANK ( _v ) || _v = 0, "No change against last week's forecast",
        _cat & ": " & Local.RMm ( ABS ( _v ), 1 ) & IF ( _v < 0, " less", " more" ) & " cash than last week's forecast, most of it in the week ending " & Local.Day ( _wkd ) & "."
    )""")
meas("Forecast Subtitle", """"Weekly receipts and payments in the forecast taken " & Local.Day ( [Selected Snapshot] ) & ". Pick another Friday in Forecast taken." """.strip())
meas("Accuracy Title", """VAR _t = TOPN ( 1, ADDCOLUMNS ( VALUES ( DimCategory[category] ), "@e", [Forecast WAPE] ), [@e], DESC, DimCategory[category], ASC )
VAR _cat = MAXX ( _t, DimCategory[category] )
VAR _e1 = CALCULATE ( [_WAPE One Week], DimCategory[category] = _cat )
VAR _b = CALCULATE ( [Forecast Bias], DimCategory[category] = _cat )
RETURN
    IF (
        ISBLANK ( _cat ), "No forecast weeks have passed yet",
        "Largest forecast error: " & _cat & ", " & FORMAT ( _e1, "0%", "en-US" ) & " one week ahead, with a bias of " & Local.PctSigned ( _b )
            & IF ( ABS ( _b ) * 10 < _e1, ": right in total, wrong week.", "." )
    )""", doc=None)
meas("Accuracy Subtitle", """"WAPE: absolute miss as a share of the actual. Bias: the signed miss; positive means the forecast was too high. Weeks up to " & Local.Day ( [As-Of Week] ) & "." """.strip())
meas("Partners Title", """VAR _k = [_Watch Partner Key]
VAR _name = [Watch Partner]
VAR _o = CALCULATE ( [Overdue Cash Calls], DimPartner[partner_key] = _k )
VAR _d = CALCULATE ( [Days Overdue], DimPartner[partner_key] = _k )
VAR _l = CALCULATE ( [Late Paid Calls], DimPartner[partner_key] = _k )
VAR _all = CALCULATE ( [Late Paid Calls], REMOVEFILTERS ( DimPartner ) )
RETURN
    SWITCH (
        TRUE (),
        _o > 0, _name & " owes " & Local.RMm ( _o, 1 ) & ", " & FORMAT ( _d, "0" ) & " days overdue"
            & IF ( _l > 0, "; it paid " & FORMAT ( _l, "0" ) & IF ( _l = 1, " earlier call", " earlier calls" ) & " more than a week late.", "." ),
        _all > 0, "No cash call is overdue; " & FORMAT ( _all, "0" ) & IF ( _all = 1, " call was", " calls were" ) & " paid more than a week late.",
        "Every cash call was paid on time"
    )""")
meas("Partners Subtitle", """VAR _first = CALCULATE ( MIN ( FactCashCall[Billed] ), REMOVEFILTERS () )
RETURN
    FORMAT ( CALCULATE ( COUNTROWS ( FactCashCall ), REMOVEFILTERS () ), "0" ) & " cash calls billed since " & FORMAT ( _first, "mmm yyyy", "en-US" ) & ". Late means paid more than a week after the due date." """.strip())
meas("Guide Title", '"How to read this pack"')
meas("Text Disclaimer", '"Synthetic data: Teduh Samudera Energy and its partners are fictional. Every figure is calculated from the model, RM. Data to the week ending " & Local.Day ( [As-Of Week] ) & "."')
# card reference labels
meas("Text Cash Ref", '"week ending " & Local.Day ( [As-Of Week] )')
meas("Text Undrawn Ref", """VAR _d = [Drawn RC]
RETURN
    Local.RMm ( [RC Committed], 1 ) & " committed, " & IF ( _d > 0, Local.RMm ( _d, 1 ) & " drawn", "none drawn" )""")
meas("Text Headroom Ref", '"today: cash + undrawn RC " & UNICHAR ( 8722 ) & " buffer"')
meas("Text Lowest Ref", 'Local.Day ( [Lowest Forecast Week] ) & "; headroom " & Local.RMm ( [Headroom at Lowest Week], 1 )')
meas("Text Draw Ref", """VAR _n = [Weeks Below Buffer]
RETURN
    IF ( _n = 0, "no week below the buffer", FORMAT ( _n, "0" ) & IF ( _n = 1, " week", " weeks" ) & " below the buffer" )""")
meas("Text Overdue Ref", """VAR _n = [Overdue Calls]
RETURN
    IF ( _n = 0, "no open call past due", FORMAT ( _n, "0" ) & IF ( _n = 1, " open call", " open calls" ) & " past due" )""")
meas("Text Late Ref", '"since " & FORMAT ( CALCULATE ( MIN ( FactCashCall[Billed] ), REMOVEFILTERS () ), "mmmm yyyy", "en-US" )')
# visual titles and subtitles
meas("Text Closing Title", '"Forecast closing cash by week (RM m)"')
meas("Text Closing Subtitle", '"Columns: closing cash. Line: the " & Local.RMm ( [Min Cash Buffer], 1 ) & " minimum buffer. Red: below the buffer."')
meas("Text Moved Title", '"What moved since last week\'s forecast"')
meas("Text Moved Subtitle", '"Six largest changes by category; negative means less cash."')
meas("Text Flows Title", '"Receipts and payments by week (RM m)"')
meas("Text Matrix Title", '"By category (RM m)"')
meas("Text Matrix Subtitle", '"Forecast taken " & Local.Day ( [Selected Snapshot] ) & ". A zero is a week with nothing forecast."')
meas("Text WAPE Horizon Title", '"Forecast error by weeks ahead (WAPE)"')
meas("Text WAPE Horizon Subtitle", '"All categories " & FORMAT ( [Forecast WAPE], "0%", "en-US" ) & "; all but capex " & FORMAT ( [Forecast WAPE All But Capex], "0%", "en-US" ) & "."')
meas("Text WAPE Cat Title", '"Forecast error by category (WAPE)"')
meas("Text Bias Title", '"Bias by category (+ forecast too high)"')
meas("Text Capex Title", '"Capex one week ahead, by week of the month (RM m)"')
meas("Text Capex Subtitle", '"Forecast and actual capex in the same weeks; the forecast sits a week before where the cash goes out."')
meas("Text Calls Title", '"Cash calls paid late or open"')
meas("Text Watch Title", '[Watch Partner] & ": cash calls billed by month (RM m)"')
meas("Text Dictionary Title", '"Data dictionary"')
meas("Text Dictionary Subtitle", '"Every number in the pack is calculated from these terms."')
# alt text (one per data visual)
for n, e in [("Alt Cards", '"Cash today " & Local.RMm ( [Cash Today], 1 ) & ", undrawn RC " & Local.RMm ( [Undrawn RC], 1 ) & ", headroom " & Local.RMm ( [Headroom], 1 ) & ", lowest forecast cash " & Local.RMm ( [Lowest Forecast Cash], 1 ) & ", RC draw needed " & Local.RMm ( [RC Draw Needed], 1 ) & "."'),
             ("Alt Closing", '"Column chart of forecast closing cash by week against the minimum buffer. " & [Overview Title]'),
             ("Alt Moved", '"Bar chart of the change since last week\'s forecast by category. " & [Overview Subtitle]'),
             ("Alt Flows", '"Column chart of forecast receipts and payments by week. " & [Forecast Title]'),
             ("Alt Matrix", '"Table of forecast amounts by category and week, RM millions."'),
             ("Alt WAPE Horizon", '"Line chart of forecast error by weeks ahead. " & [Text WAPE Horizon Subtitle]'),
             ("Alt WAPE Cat", '"Bar chart of forecast error by category. " & [Accuracy Title]'),
             ("Alt Bias", '"Bar chart of forecast bias by category."'),
             ("Alt Capex", '"Column chart of capex forecast one week ahead and capex paid, by week of the month."'),
             ("Alt Calls", '"Table of cash calls paid more than a week late or still open. " & [Partners Title]'),
             ("Alt Partner Cards", '"Overdue cash calls " & Local.RMm ( [Overdue Cash Calls], 1 ) & "; calls paid more than a week late: " & FORMAT ( [Late Paid Calls], "0" ) & "."'),
             ("Alt Watch", '"Column chart of cash calls billed by month to " & [Watch Partner] & "."'),
             ("Alt Dictionary", '"Table of every term in the pack and its meaning."')]:
    meas(n, e, None, "Alt text")


def measures_tmdl():
    out = ["/// Home table for every measure.", "table _measures", f"\tlineageTag: {tag('_measures')}", ""]
    for name, expr, fmt, folder, hidden, doc in M:
        if doc:
            out.append(f"\t/// {doc}")
        lines = expr.split("\n")
        if len(lines) == 1:
            out.append(f"\tmeasure '{name}' = {expr}")
        else:
            out.append(f"\tmeasure '{name}' =")
            for ln in lines:
                out.append("\t\t\t" + ln)
        if fmt:
            if fmt.startswith('"') and fmt.endswith('"'):
                raise ValueError(f"format string of {name} needs TMDL quoting")
            out.append(f"\t\tformatString: {fmt}")
        if hidden:
            out.append("\t\tisHidden")
        out.append(f"\t\tdisplayFolder: {folder}")
        out.append(f"\t\tlineageTag: {tag('m', name)}")
        out.append("")
    out += ["\tcolumn _Placeholder", "\t\tdataType: string", "\t\tisHidden", f"\t\tlineageTag: {tag('_measures', 'ph')}",
            "\t\tsummarizeBy: none", "\t\tsourceColumn: _Placeholder", "", "\t\tannotation SummarizationSetBy = Automatic", "",
            "\tpartition _measures = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
            "\t\t\t\t    Source = #table(type table [_Placeholder = text], {}),", "\t\t\t\t    Result = Source", "\t\t\t\tin",
            "\t\t\t\t    Result", "", "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------- relationships
RELS = [("r_cf_week", "FactCashFlow.week_end", "DimWeek.week_end"),
        ("r_cf_cat", "FactCashFlow.category_key", "DimCategory.category_key"),
        ("r_fc_week", "FactForecast.target_week", "DimWeek.week_end"),
        ("r_fc_cat", "FactForecast.category_key", "DimCategory.category_key"),
        ("r_fc_snap", "FactForecast.snapshot_week", "'Forecast Snapshot'.snapshot_week"),
        ("r_bb_week", "FactBankBalance.week_end", "DimWeek.week_end"),
        ("r_bb_acc", "FactBankBalance.account_key", "DimAccount.account_key"),
        ("r_rc_week", "FactRC.week_end", "DimWeek.week_end"),
        ("r_cc_partner", "FactCashCall.partner_key", "DimPartner.partner_key")]


def relationships_tmdl():
    out = []
    for n, f, t in RELS:
        out += [f"relationship {n}", f"\tfromColumn: {f}", f"\ttoColumn: {t}", ""]
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------- assemble
IMPORTED = ["FactCashFlow", "FactForecast", "FactBankBalance", "FactRC", "FactCashCall",
            "DimCategory", "DimPartner", "DimAccount", "Forecast Snapshot", "Policy"]
ORDER = IMPORTED + ["DimWeek", "dim_dictionary", "_measures"]


def build(out_root):
    sm = os.path.join(out_root, f"{NAME}.SemanticModel")
    d = os.path.join(sm, "definition")
    W(os.path.join(sm, ".platform"), json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid5(NS, "model"))}}, indent=2) + "\n")
    W(os.path.join(sm, "definition.pbism"), json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {"qnaEnabled": False}}, indent=2) + "\n")
    W(os.path.join(d, "database.tmdl"), "database\n\tcompatibilityLevel: 1702\n")
    order_json = json.dumps(["DataFolder"] + IMPORTED + ["_measures"], separators=(",", ":"))
    model = ["model Model", "\tculture: en-MY", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tdiscourageImplicitMeasures",
             "\tsourceQueryCulture: en-MY", "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
             f"annotation PBI_QueryOrder = {order_json}", "", "annotation __PBI_TimeIntelligenceEnabled = 0", "",
             'annotation PBI_ProTooling = ["DevMode"]', ""]
    model += [f"ref table '{t}'" if " " in t else f"ref table {t}" for t in ORDER]
    model += ["", "ref cultureInfo en-MY", ""]
    W(os.path.join(d, "model.tmdl"), "\n".join(model))
    W(os.path.join(d, "expressions.tmdl"),
      f'expression DataFolder = "{DATA_FOLDER}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
      f"\tlineageTag: {tag('expr', 'DataFolder')}\n\n\tannotation PBI_ResultType = Text\n")
    W(os.path.join(d, "cultures", "en-MY.tmdl"), "cultureInfo en-MY\n")
    W(os.path.join(d, "relationships.tmdl"), relationships_tmdl())
    W(os.path.join(d, "functions.tmdl"), functions_tmdl())
    for t, txt in TABLES.items():
        W(os.path.join(d, "tables", f"{t}.tmdl"), txt)
    W(os.path.join(d, "tables", "_measures.tmdl"), measures_tmdl())
    return sm


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    sm = build(out)
    n = sum(len(f) for _, _, f in os.walk(sm))
    print(f"[scan] built {sm}: {n} files, {len(TABLES) + 1} tables, {len(M)} measures, {len(FUNCS)} functions, {len(RELS)} relationships")
