#!/usr/bin/env python3
# P39 (13-Week Cash and Liquidity Pack, Teduh Samudera) - Build - PBIR report generator.
# Skill 1 pattern from P35's 02_Build/_gen/build_report.py: _ENGINE/lib/pbir_kit.py primitives, theme
# Themes/CFPA_Executive_Theme.json, byPath to ../P39_CashPack.SemanticModel. Layout from the approved mock-ups
# 01_Design/mock_p1..p5 (G2a, 2026-12-04); the canvas is retired, so positions are written here.
# Usage: python3 build_report.py <theme.json> <pbir_kit dir> <out dir>
import json, os, sys, uuid

theme_path, kit_dir, out_root = sys.argv[1:4]
sys.path.insert(0, kit_dir)
import pbir_kit as K
from pbir_kit import (b, num, lng, s, color, measure, column, by_measure, by_column, pos, textbox, nav, rule,
                      kpi_card, table_ex, chart, takeaway, slicer, mtext, write_json, xmatrix, topn_filter, SCHEMA)

REPORT = "P39_CashPack"
THEME_FILE = "CFPA_Executive_Theme.json"
E = "_measures"
K.configure(INK="#1B2A3A", SEC="#4A5A6B", TER="#5B6B7B", CARD_BG="#FFFFFF", BORDER="#D5DEE8", PAGE_BG="#FFFFFF",
            HEAT_MAX="#C0492F", D1="#2563B0", D2="#1A9AA6", D3="#1F4E79", D4="#8A97A6", D5="#C0492F",
            MILLIONS={"Cash Today", "Undrawn RC", "Headroom", "Lowest Forecast Cash", "RC Draw Needed", "Forecast Closing",
                      "Buffer Line", "Forecast Receipts", "Forecast Payments", "Forecast Change Since Last Week",
                      "Capex Forecast One Week Ahead", "Capex Actual Same Weeks", "Overdue Cash Calls", "Watch Partner Billed"})
INK, SEC, TER, D1, D2, D3, D4 = K.INK, K.SEC, K.TER, K.D1, K.D2, K.D3, K.D4
NEUTRAL = "#B9831A"
ALT_MEASURES = []
WILD = [{"dataViewWildcard": {"matchingOption": 0}}]


def P(x, y, w, h, z, tab):
    return pos(x, y, w, h, z, tab)


def alt_measure(v, mname):
    vco = v["visual"].setdefault("visualContainerObjects", {})
    vco["general"] = [{"properties": {"altText": mtext(E, mname)}}]
    ALT_MEASURES.append((v["name"], mname))
    return v


def bind_text(v, title=None, subtitle=None):
    vco = v["visual"]["visualContainerObjects"]
    if title:
        vco["title"][0]["properties"]["text"] = mtext(E, title)
    if subtitle:
        vco["subTitle"][0]["properties"]["text"] = mtext(E, subtitle)
    return v


def uid(*parts):
    return "field-" + str(uuid.uuid5(uuid.UUID("39393939-3939-4939-8939-393939393939"), "/".join(parts)))


def ref_card(name, p, main, display, ref, alt, colour=None, accent=D1, vsize=18):
    """cardVisual (P35 shape): one value and a reference label under it bound to a text measure; an optional colour
    measure colours the value and the label."""
    v = kpi_card(name, p, [(E, main, display)], "alt", accent=accent, vsize=vsize)
    meta = f"{E}.{main}"
    o = v["visual"]["objects"]
    # Owner review 2026-12-04 ("cluttered"): one frame only. No accent bar, no rule under the value, no grey band
    # behind the reference line; more padding so the label is not clipped at the top.
    o["layout"][0]["properties"].update({"paddingUniform": lng(6)})   # more padding shrinks the value area (capture 2026-12-04)
    o["divider"] = [{"properties": {"show": b(False)}, "selector": {"id": "default"}}]        # P07 shape, 73 delivered cards
    o["accentBar"] = [{"properties": {"show": b(False)}, "selector": {"id": "default"}}]
    o["label"][0]["properties"].update({"fontSize": num(10), "fontColor": color(SEC)})
    o["referenceLabel"] = [
        {"properties": {}, "selector": {"data": WILD, "metadata": meta, "id": uid(name, "a"), "order": 0}},
        {"properties": {"paddingUniform": lng(0), "backgroundShow": b(False)}, "selector": {"id": "default"}},
        {"properties": {"value": mtext(E, ref)}, "selector": {"data": WILD, "metadata": meta, "id": uid(name, "b"), "order": 0}}]
    o["referenceLabelLayout"] = [{"properties": {"horizontalAlignment": s("left"), "labelSpace": num(2), "position": s("below")},
                                  "selector": {"id": "default"}}]
    rv = [{"properties": {"valueFontSize": num(9), "valueFontColor": color(TER)}, "selector": {"id": "default"}},
          {"properties": {"show": b(True), "valueFontSize": num(9), "valueFontColor": color(TER)}, "selector": {"metadata": meta}}]
    if colour:
        o["value"].append({"properties": {"fontColor": {"solid": {"color": mtext(E, colour)}}}, "selector": {"data": WILD, "metadata": meta}})
    o["referenceLabelValue"] = rv
    o["referenceLabelTitle"] = [{"properties": {"show": b(False)}, "selector": {"metadata": meta}}]
    return alt_measure(v, alt)


def snapshot_slicer(name, p, alt):
    v = slicer(name, p, "Forecast Snapshot", "Forecast taken", alt)
    o = v["visual"]["objects"]
    o["header"] = [{"properties": {"show": b(True), "textSize": num(9), "fontColor": color(SEC)}}]
    o["selection"] = [{"properties": {"singleSelect": b(True)}}]
    v["visual"]["syncGroup"] = {"groupName": "SyncSnapshot", "fieldChanges": True, "filterChanges": True}
    return v


def measure_fill(v, cmeasure, metadata=None):
    sel = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}
    if metadata:
        sel["metadata"] = f"{E}.{metadata}"
    v["visual"]["objects"]["dataPoint"] = [{"properties": {"fill": {"solid": {"color": mtext(E, cmeasure)}}}, "selector": sel}]
    return v


def label_units(v, units, precision):
    v["visual"]["objects"]["labels"][0]["properties"].update({"labelDisplayUnits": num(units), "labelPrecision": lng(precision)})
    return v


def header(page, title_measure, subtitle_measure):
    nv = nav("page_nav", P(812, 8, 448, 28, 1000, 0))
    for t in nv["visual"]["objects"]["text"]:   # P35: hover text needs 6.0:1 on the hover fill
        if t["selector"]["id"] == "hover":
            t["properties"]["fontColor"] = color("#1D4F8F")
    return [takeaway("page_title", P(24, 38, 1232, 34, 1001, 1), E, title_measure, size=16, colr=INK, bold=True,
                     alt="Page headline, computed from the data."),
            takeaway("page_subtitle", P(24, 70, 1232, 28, 1002, 2), E, subtitle_measure, size=10, colr=SEC,
                     alt="Page subtitle, computed from the data."),
            nv,
            rule("divider_top", P(32, 102, 1216, 2, 1003, 999))]


def footer():
    return [takeaway("disclaimer", P(24, 690, 1232, 26, 1010, 998), E, "Text Disclaimer", size=8, colr=TER,
                     alt="Disclaimer: fictional company, synthetic data, RM, data to the as-of week.")]


def mc(name, display=None):
    return measure(E, name, display)


# ------------------------------------------------------------------------------------------------ page 1
def page_overview():
    v = header("Overview", "Overview Title", "Overview Subtitle")
    cards = [("kpi_cash", "Cash Today", "Cash today", "Text Cash Ref", None, D1),
             ("kpi_undrawn", "Undrawn RC", "Undrawn RC facility", "Text Undrawn Ref", None, D2),
             ("kpi_headroom", "Headroom", "Headroom", "Text Headroom Ref", None, D3),
             ("kpi_lowest", "Lowest Forecast Cash", "Lowest forecast cash", "Text Lowest Ref", "Colour Lowest", K.D5),
             ("kpi_draw", "RC Draw Needed", "RC draw needed", "Text Draw Ref", "Colour RC Draw", K.D5)]
    for i, (n, m, d, ref, colr, acc) in enumerate(cards):
        v.append(ref_card(n, P(32 + i * 246, 112, 232, 108, 10 + i, 10 + i), m, d, ref, "Alt Cards", colour=colr, accent=acc))
    c = chart("closing_combo", "lineClusteredColumnComboChart", P(32, 232, 780, 450, 20, 20), column("DimWeek", "Week"),
              [mc("Forecast Closing", "Forecast closing cash")], "t", "s", "alt", legend=False, labels=True,
              sort=by_column("DimWeek", "Week"))
    c["visual"]["query"]["queryState"]["Y2"] = {"projections": [mc("Buffer Line", "Minimum cash buffer")]}
    o = c["visual"]["objects"]
    o["valueAxis"][0]["properties"]["secShow"] = b(False)
    o["labels"] = [{"properties": {"show": b(True), "fontSize": num(9), "color": color(INK), "labelDisplayUnits": num(1000000),
                                   "labelPrecision": lng(0)}},
                   {"properties": {"showSeries": b(False)}, "selector": {"metadata": f"{E}.Buffer Line"}}]
    o["lineStyles"] = [{"properties": {"strokeWidth": num(2), "lineStyle": s("dashed"), "showMarker": b(False)},
                        "selector": {"metadata": f"{E}.Buffer Line"}}]
    measure_fill(c, "Colour Forecast Closing", metadata="Forecast Closing")
    o["dataPoint"].append({"properties": {"fill": color(NEUTRAL)}, "selector": {"metadata": f"{E}.Buffer Line"}})
    bind_text(c, "Text Closing Title", "Text Closing Subtitle")
    v.append(alt_measure(c, "Alt Closing"))
    mv = chart("moved_bar", "clusteredBarChart", P(828, 232, 420, 314, 21, 21), column("DimCategory", "category"),
               [mc("Forecast Change Since Last Week", "Change since last week")], "t", "s", "alt", labels=True,
               sort=by_measure(E, "Forecast Change Since Last Week", desc=False),
               filters=[topn_filter("fTopMoved", "DimCategory", "category", E, "_Change Abs", 6)])
    label_units(mv, 1000000, 1)
    measure_fill(mv, "Colour Change")
    bind_text(mv, "Text Moved Title", "Text Moved Subtitle")
    v.append(alt_measure(mv, "Alt Moved"))
    v.append(snapshot_slicer("slicer_snapshot", P(828, 560, 420, 80, 22, 22),
                             "Slicer: pick the Friday a forecast was taken; the latest when none is picked."))
    return v + footer()


# ------------------------------------------------------------------------------------------------ page 2
def page_forecast():
    v = header("Forecast", "Forecast Title", "Forecast Subtitle")
    f = chart("flows_column", "clusteredColumnChart", P(32, 112, 1000, 236, 20, 20), column("DimWeek", "Week"),
              [mc("Forecast Receipts", "Receipts"), mc("Forecast Payments", "Payments")], "t", "s", "alt",
              colors=[D2, D3], legend=True, labels=False, value_axis=True, sort=by_column("DimWeek", "Week"))
    bind_text(f, "Text Flows Title")
    f["visual"]["visualContainerObjects"].pop("subTitle", None)
    v.append(alt_measure(f, "Alt Flows"))
    v.append(snapshot_slicer("slicer_snapshot", P(1048, 112, 200, 80, 21, 21),
                             "Slicer: pick the Friday a forecast was taken; synced with the Overview."))
    mx = xmatrix("category_matrix", P(32, 360, 1216, 322, 22, 22), [column("DimCategory", "category", "Category")],
                 [column("DimWeek", "Week")], [mc("Forecast Amount m", "RM m")], "t", "s", "alt")
    mx["visual"]["visualType"] = "pivotTable"   # 'matrix' takes no subtotal switches (reference/visual_formatting_props.json)
    mx["visual"]["objects"]["rowHeaders"][0]["properties"].pop("outline", None)
    mx["visual"]["objects"]["columnHeaders"][0]["properties"].pop("outline", None)
    mx["visual"]["objects"].pop("general", None)   # pivotTable has no general.textSize (official validator, 2026-12-04)
    for k in ("values", "columnHeaders", "rowHeaders"):
        mx["visual"]["objects"][k][0]["properties"]["fontSize"] = num(9)
    mx["visual"]["objects"]["grid"][0]["properties"]["rowPadding"] = num(1)
    mx["visual"]["objects"]["subTotals"] = [{"properties": {"rowSubtotals": b(False), "columnSubtotals": b(False)}}]
    bind_text(mx, "Text Matrix Title", "Text Matrix Subtitle")
    v.append(alt_measure(mx, "Alt Matrix"))
    return v + footer()


# ------------------------------------------------------------------------------------------------ page 3
def page_accuracy():
    v = header("Accuracy", "Accuracy Title", "Accuracy Subtitle")
    ln = chart("wape_horizon", "lineChart", P(32, 112, 600, 280, 20, 20), column("FactForecast", "horizon", "Weeks ahead"),
               [mc("Forecast WAPE", "All categories"), mc("Forecast WAPE All But Capex", "All but capex")], "t", "s", "alt",
               colors=[D1, D2], legend=True, labels=False, value_axis=True, sort=by_column("FactForecast", "horizon"))
    ln["visual"]["objects"]["lineStyles"] = [
        {"properties": {"strokeColor": color(D1), "strokeWidth": num(3), "showMarker": b(False)}, "selector": {"metadata": f"{E}.Forecast WAPE"}},
        {"properties": {"strokeColor": color(D2), "strokeWidth": num(3), "showMarker": b(False)}, "selector": {"metadata": f"{E}.Forecast WAPE All But Capex"}}]
    ln["visual"]["objects"]["categoryAxis"][0]["properties"]["axisType"] = s("Categorical")
    bind_text(ln, "Text WAPE Horizon Title", "Text WAPE Horizon Subtitle")
    v.append(alt_measure(ln, "Alt WAPE Horizon"))
    cx = chart("capex_timing", "clusteredColumnChart", P(32, 404, 600, 278, 21, 21), column("DimWeek", "Week of month"),
               [mc("Capex Forecast One Week Ahead", "Forecast"), mc("Capex Actual Same Weeks", "Actual")], "t", "s", "alt",
               colors=[D4, D3], legend=True, labels=True, sort=by_column("DimWeek", "Week of month"))
    label_units(cx, 1000000, 0)
    bind_text(cx, "Text Capex Title", "Text Capex Subtitle")
    v.append(alt_measure(cx, "Alt Capex"))
    w = chart("wape_category", "clusteredBarChart", P(648, 112, 600, 280, 22, 22), column("DimCategory", "category"),
              [mc("Forecast WAPE", "Forecast error")], "t", "s", "alt", colors=[D1], labels=True,
              sort=by_measure(E, "Forecast WAPE"))
    bind_text(w, "Text WAPE Cat Title")
    w["visual"]["visualContainerObjects"].pop("subTitle", None)
    v.append(alt_measure(w, "Alt WAPE Cat"))
    bi = chart("bias_category", "clusteredBarChart", P(648, 404, 600, 278, 23, 23), column("DimCategory", "category"),
               [mc("Forecast Bias", "Bias")], "t", "s", "alt", labels=True, sort=by_measure(E, "Forecast Bias", desc=False))
    measure_fill(bi, "Colour Bias")
    bind_text(bi, "Text Bias Title")
    bi["visual"]["visualContainerObjects"].pop("subTitle", None)
    v.append(alt_measure(bi, "Alt Bias"))
    return v + footer()


# ------------------------------------------------------------------------------------------------ page 4
def page_partners():
    v = header("Partners", "Partners Title", "Partners Subtitle")
    cols = [column("DimPartner", "partner", "Partner"), column("FactCashCall", "Call", "Call"),
            column("FactCashCall", "Billed", "Billed"), column("FactCashCall", "Due", "Due"),
            mc("Late Call Amount", "Amount"), mc("Paid On", "Paid"), mc("Days Late", "Days late")]
    t = table_ex("late_calls", P(32, 112, 880, 226, 20, 20), cols, "t", "s", "alt", sort=by_column("FactCashCall", "Due"))
    bind_text(t, "Text Calls Title")
    t["visual"]["visualContainerObjects"].pop("subTitle", None)
    t["visual"]["objects"]["values"][0]["properties"]["fontSize"] = num(10)
    v.append(alt_measure(t, "Alt Calls"))
    v.append(ref_card("kpi_overdue", P(928, 112, 320, 108, 21, 21), "Overdue Cash Calls", "Overdue cash calls", "Text Overdue Ref",
                      "Alt Partner Cards", accent=K.D5))
    v.append(ref_card("kpi_late", P(928, 230, 320, 108, 22, 22), "Late Paid Calls", "Calls paid more than a week late", "Text Late Ref",
                      "Alt Partner Cards", accent=D4))
    wc = chart("watch_partner", "clusteredColumnChart", P(32, 350, 1216, 332, 23, 23), column("FactCashCall", "Billed month"),
               [mc("Watch Partner Billed", "Billed")], "t", "s", "alt", colors=[D1], labels=True,
               sort=by_column("FactCashCall", "Billed month"))
    label_units(wc, 1000000, 0)
    bind_text(wc, "Text Watch Title")
    wc["visual"]["visualContainerObjects"].pop("subTitle", None)
    v.append(alt_measure(wc, "Alt Watch"))
    return v + footer()


# ------------------------------------------------------------------------------------------------ page 5
GUIDE = [
    ("What it shows", 13, INK, True, False),
    ("Cash and liquidity of Teduh Samudera Energy, a fictional upstream operator of three offshore PSCs. Every Friday the "
     "treasury takes a 13-week cash flow forecast. The pack keeps each one, so a forecast can be compared with the one a "
     "week earlier and with the cash that actually moved.", 11, INK, False, False),
    ("How to use it", 13, INK, True, False),
    ("Start on Overview: cash today, headroom, and the lowest week of the forecast against the minimum cash buffer. "
     "Forecast taken picks an earlier Friday on Overview and 13-week forecast. Accuracy compares every past forecast with "
     "the actual. Partners lists cash calls paid more than a week late or still open.", 11, INK, False, False),
    ("Read with care", 13, INK, True, False),
    ("Bias cannot see timing: a category can be right in total and still land in the wrong week. Read the forecast error "
     "and the week-of-month chart together. Headroom on the Overview card is today's; the lowest-week card shows the "
     "headroom in that week.", 11, INK, False, False),
    ("All data is synthetic. Teduh Samudera Energy, its PSCs and its partners are fictional.", 10, SEC, False, True),
]


def page_guide():
    v = header("Guide", "Guide Title", "Text Dictionary Subtitle")
    v.append(textbox("guide_text", P(32, 112, 560, 570, 20, 20), GUIDE, panel=True, accent=K.BORDER))
    d = table_ex("data_dictionary", P(608, 112, 640, 570, 21, 21),
                 [column("dim_dictionary", "Term", "Term"), column("dim_dictionary", "Meaning", "Meaning")], "t", "s", "alt",
                 sort=by_column("dim_dictionary", "Term"))
    d["visual"]["objects"]["values"][0]["properties"]["wordWrap"] = b(True)
    bind_text(d, "Text Dictionary Title")
    d["visual"]["visualContainerObjects"].pop("subTitle", None)
    v.append(alt_measure(d, "Alt Dictionary"))
    return v + footer()


PAGES = [("PageOverview", "Overview", page_overview), ("PageForecast", "13-week forecast", page_forecast),
         ("PageAccuracy", "Accuracy", page_accuracy), ("PagePartners", "Partners", page_partners), ("PageGuide", "Guide", page_guide)]


def build(out):
    rep = os.path.join(out, f"{REPORT}.Report")
    write_json(os.path.join(out, f"{REPORT}.pbip"), {
        "$schema": SCHEMA["pbip"], "version": "1.0", "artifacts": [{"report": {"path": f"{REPORT}.Report"}}], "settings": {}})
    write_json(os.path.join(rep, ".platform"), {
        "$schema": SCHEMA["platform"], "metadata": {"type": "Report", "displayName": REPORT},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid5(uuid.NAMESPACE_URL, "https://p39.teduh/report/" + REPORT))}})
    write_json(os.path.join(rep, "definition.pbir"), {
        "$schema": SCHEMA["pbir"], "version": "4.0", "datasetReference": {"byPath": {"path": f"../{REPORT}.SemanticModel"}}})
    write_json(os.path.join(rep, "definition", "version.json"), {"$schema": SCHEMA["version"], "version": "2.0.0"})
    theme = json.load(open(theme_path, encoding="utf-8-sig"))
    write_json(os.path.join(rep, "StaticResources", "RegisteredResources", THEME_FILE), theme)
    write_json(os.path.join(rep, "definition", "report.json"), {
        "$schema": SCHEMA["report"],
        "themeCollection": {"customTheme": {"name": THEME_FILE, "reportVersionAtImport": {"visual": "2.11.0", "report": "3.3.0", "page": "2.1.0"},
                                            "type": "RegisteredResources"}},
        "objects": {"outspacePane": [{"properties": {"expanded": b(False)}}]},
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources",
                              "items": [{"name": THEME_FILE, "path": THEME_FILE, "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True, "useEnhancedTooltips": True}})
    order = [p[0] for p in PAGES]
    write_json(os.path.join(rep, "definition", "pages", "pages.json"), {
        "$schema": SCHEMA["pages"], "pageOrder": order, "activePageName": order[0], "landingPageName": order[0]})
    counts = {}
    for name, display, fn in PAGES:
        pdir = os.path.join(rep, "definition", "pages", name)
        write_json(os.path.join(pdir, "page.json"), {"$schema": SCHEMA["page"], "name": name, "displayName": display,
                                                     "displayOption": "FitToPage", "height": 720, "width": 1280})
        vis = fn()
        names = [x["name"] for x in vis]
        assert len(names) == len(set(names)), f"duplicate visual name on {name}"
        for x in vis:
            write_json(os.path.join(pdir, "visuals", x["name"], "visual.json"), x)
        counts[name] = len(vis)
    return rep, counts


if __name__ == "__main__":
    rep, counts = build(out_root)
    files = sum(len(f) for _, _, f in os.walk(rep))
    print(f"[scan] built {rep} ({files} files)")
    for k, n in counts.items():
        print(f"  {k:<14} {n:>2} visuals")
    print(f"  TOTAL {sum(counts.values())} visuals across {len(counts)} pages")
    json.dump(ALT_MEASURES, open(os.path.join(out_root, "_alt_measures.json"), "w"), indent=1)
    print(f"  alt-text measures bound: {len(ALT_MEASURES)}")
