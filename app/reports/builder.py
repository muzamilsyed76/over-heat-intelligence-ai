"""Reports are built once as sections; the page preview and the PDF show the same content."""
import io
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..database import db

KINDS = {"full": "Full analysis", "quality": "Dataset quality", "health": "Machine health", "prediction": "Predictive maintenance",
         "anomaly": "Anomaly", "maintenance": "Maintenance", "simulation": "Simulation"}
SENSORS = ("temperature", "vibration", "voltage")
UNITS = {"temperature": "°C", "vibration": "mm", "voltage": "V"}
LIMITATIONS = ("Demonstration tool, not a certified safety system. Scores are not calibrated probabilities. "
               "Simulated and synthetic data do not describe real equipment. A qualified engineer should verify any concern.")


def section(heading, text="", columns=None, rows=None, chart=None):
    return {"heading": heading, "text": text, "columns": columns or [], "rows": rows or [], "chart": chart}


def bar(title, labels, values):
    return {"type": "bar", "title": title, "labels": [str(x) for x in labels], "values": values}


def line(title, labels, values):
    step = max(1, len(values) // 120)
    return {"type": "line", "title": title, "labels": [str(x) for x in labels[::step]], "values": values[::step]}


def sections(kind, a):
    """a: a stored analysis (or None). Maintenance and simulation reports do not need one."""
    if kind not in KINDS:
        raise ValueError("Unknown report type.")
    out = []
    if kind not in ("maintenance", "simulation"):
        if not a:
            raise ValueError("Run an analysis in Data Studio first.")
        machines = a["machines"]
        source = "synthetic demo data" if a.get("source") == "demo" else "uploaded data"
        out.append(section("Analysis", f"Analysis #{a['id']} of {source}, {a['created']} UTC. {a['quality']['used']} rows, {len(machines)} machine(s)."))
    if kind in ("full", "quality"):
        q = a["quality"]
        out.append(section("Data quality", "Rows with an invalid timestamp or sensor value, and repeated machine and time pairs, are excluded and counted here.",
                           ["Measure", "Value"], [["Rows in file", q["rows"]], ["Rows used", q["used"]], ["Quality score (% used)", q["score"]],
                            ["Invalid or missing rows", q["invalid_or_missing"]], ["Duplicate machine/time", q["duplicates"]]]))
        keys = list(a["stats"]["temperature"])
        out.append(section("Sensor statistics", "The 50% column is the median.", ["Sensor", *keys], [[s, *[a["stats"][s][k] for k in keys]] for s in SENSORS]))
        out.append(section("Correlation", "Pearson correlation between sensors.", ["", *SENSORS], [[s, *[a["correlation"][s][t] for t in SENSORS]] for s in SENSORS]))
    if kind in ("full", "health"):
        out.append(section("Machine health", "Status compares each machine's latest reading with the dataset median.",
                           ["Machine", "Status", "°C", "mm", "V", "Anomalies", "Last reading"],
                           [[m["machine"], m["status"], round(m["temperature"], 2), round(m["vibration"], 3), round(m["voltage"], 2), m["anomalies"], m["time"]] for m in machines],
                           bar("Mean temperature by machine (°C)", [m["machine"] for m in machines], [m["mean"]["temperature"] for m in machines])))
        name, t = next(iter(a["trends"].items()))
        for s in SENSORS:
            out.append(section(f"{name}: {s} trend", f"Recent readings, {t['time'][0]} to {t['time'][-1]}.", chart=line(f"{s} ({UNITS[s]})", t["time"], t[s])))
    if kind in ("full", "anomaly"):
        out.append(section("Anomaly detection", f"Isolation Forest flagged {a.get('anomaly_total', 0)} unusual readings. An anomaly is not a failure prediction.",
                           ["Machine", "Time", "Score", "°C", "mm", "V"],
                           [[x["machine"], x["time"], x["score"], x["temperature"], x["vibration"], x["voltage"]] for x in a.get("anomaly_list", [])[:30]],
                           bar("Anomalies per machine", [m["machine"] for m in machines], [m["anomalies"] for m in machines])))
    if kind in ("full", "prediction"):
        p = a["prediction"]
        if p["status"] != "ok":
            out.append(section("24-hour failure prediction (Enhanced model)", p["status"]))
        else:
            out.append(section("24-hour failure prediction (Enhanced model)", f"Selected on validation data: {p['best']}. Chronological split with 24h gaps.",
                               ["Model", "Precision", "Recall", "F1", "PR-AUC"],
                               [[n, *[round(m[k], 3) for k in ("precision", "recall", "f1", "pr_auc")]] for n, m in p["models"].items()]))
            out.append(section("Latest risk score by machine", "Scores are not calibrated probabilities.", ["Machine", "Score", "Flagged"],
                               [[r["machine"], round(r["score"], 3), "Yes" if r["flag"] else "No"] for r in p["risk"]],
                               bar("Risk score", [r["machine"] for r in p["risk"]], [r["score"] for r in p["risk"]])))
    if kind in ("full", "maintenance"):
        rows = db.run("SELECT * FROM maintenance ORDER BY due")
        out.append(section("Maintenance", f"{sum(r['status'] == 'Pending' for r in rows)} pending of {len(rows)} records.",
                           ["Due", "Machine", "Priority", "Status", "Description"], [[r["due"], r["machine"], r["priority"], r["status"], r["note"]] for r in rows]))
    if kind == "simulation":
        events = db.run("SELECT * FROM events ORDER BY id DESC LIMIT 100")[::-1]
        if not events:
            raise ValueError("Run a simulation in Live Monitoring first.")
        out.append(section("Simulated monitoring", "Latest 100 server-generated readings. No physical equipment is connected.",
                           ["Time", "Machine", "°C", "mm", "V", "Status"],
                           [[e["created"][:19], e["machine"], e["temperature"], e["vibration"], e["voltage"], e["status"]] for e in events[-30:]],
                           line("Temperature (°C)", [e["created"][11:19] for e in events], [e["temperature"] for e in events])))
    out.append(section("Limitations", LIMITATIONS))
    return {"title": f"{KINDS[kind]} report", "generated": datetime.now().strftime("%Y-%m-%d %H:%M"), "sections": out}


def drawing(spec):
    d = Drawing(480, 180)
    bars = spec["type"] == "bar"
    c = VerticalBarChart() if bars else HorizontalLineChart()
    values, labels = spec["values"][:40], spec["labels"][:40] if bars else spec["labels"]
    if not bars:
        values = spec["values"]
    c.x, c.y, c.width, c.height = 40, 30, 420, 135
    c.data = [values]
    every = max(1, len(labels) // 6)
    # Drop the year from timestamps so line labels stay readable.
    c.categoryAxis.categoryNames = [x[:12] if bars else (x[5:16] if len(x) > 10 else x) if i % every == 0 else "" for i, x in enumerate(labels)]
    c.categoryAxis.labels.fontSize = 6
    if bars:
        c.valueAxis.valueMin = 0
        c.bars[0].fillColor = colors.HexColor("#1b8fc4")
    else:
        c.categoryAxis.visibleTicks = 0
        c.lines[0].strokeColor = colors.HexColor("#1b8fc4")
    d.add(c)
    return d


def pdf(report):
    styles = getSampleStyleSheet()
    cell = styles["BodyText"].clone("cell", fontSize=7, leading=9)
    head = cell.clone("head", textColor=colors.white, fontName="Helvetica-Bold")
    P = lambda t, s=styles["BodyText"]: Paragraph(escape(str(t)), s)
    flow = [P("OVER HEAT INTELLIGENCE AI", styles["Heading4"]), P(report["title"], styles["Title"]), P("Generated " + report["generated"])]
    for s in report["sections"]:
        block = [P(s["heading"], styles["Heading2"])]
        if s["text"]:
            block.append(P(s["text"]))
        if s["chart"] and s["chart"]["values"]:
            block += [Spacer(1, 6), P(s["chart"]["title"], cell), drawing(s["chart"])]
            flow.append(KeepTogether(block))
        else:
            flow += block
        if s["rows"]:
            t = Table([[P(x, head) for x in s["columns"]]] + [[P("n/a" if x is None else x, cell) for x in r] for r in s["rows"]], repeatRows=1, hAlign="LEFT",
                      colWidths=[500 / len(s["columns"])] * len(s["columns"]))
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#10294a")), ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#c5d0dd")),
                                   ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef3f8")]), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            flow += [Spacer(1, 6), t]

    def footer(c, doc):
        c.setFont("Helvetica", 7)
        c.drawString(48, 24, "Over Heat Intelligence AI")
        c.drawRightString(A4[0] - 48, 24, f"Page {doc.page}")

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=48, rightMargin=48).build(flow, onFirstPage=footer, onLaterPages=footer)
    buf.seek(0)
    return buf
