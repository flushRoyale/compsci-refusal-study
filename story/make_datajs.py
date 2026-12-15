"""Turn story/data.json (Codex's data layer) into story/data.js, the shape the page reads.

Run from the repo root after story/build_data.py:
    /opt/anaconda3/bin/python3 story/make_datajs.py

Adds one thing data.json does not have: logged steps per day with each log row counted
once (data.json credits a row once per actor). Codex rows already merged into the main
log (notes contain "[Codex log Cn]") are not counted twice.
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
d = json.loads((ROOT / "story/data.json").read_text())
pa = json.loads((ROOT / "vpp/analysis/program_a/program_a_summary.json").read_text())  # Program A, R-side file; the project cites Ian's Python Program A, which matches it 144/144 (vpp/VALIDATION.md), so the shown numbers are the same

main = list(csv.DictReader(open(ROOT / "report/process_log.csv", newline="")))
codex = list(csv.DictReader(open(ROOT / "report/process_log_codex.csv", newline="")))
merged = {m for r in main for m in re.findall(r"\[Codex log (C\d+)[\];]", r.get("notes") or "")}
rows = main + [r for r in codex if r["id"] not in merged]

per_day = Counter(r["date"] for r in rows if r["date"].startswith("2026-12-"))
days = [{"day": k, "n": per_day.get(f"2026-12-{k:02d}", 0)} for k in range(1, 15)]
mistakes = sum(1 for r in rows if (r.get("ai_mistake_caught") or "").strip().lower() == "yes")

h, rs = d["headline"], d["reserve"]
alphas = ["0", "0.5", "1"]
story = {
    "value": {m: [round(h[m][a]["r_mean"], 2) for a in alphas] for m in ("sf", "nyc")},
    "months": {m: [{"label": k, "v": round(v, 2)} for k, v in h[m]["0"]["r_monthly"].items()] for m in ("sf", "nyc")},
    "price": {m: d["prices"][m]["hourly_mean"] for m in ("sf", "nyc")},
    "reserve": {
        "sf": {"mean": [rs["sf"]["R1"]["mean_cost_usd"], rs["sf"]["R2"]["mean_cost_usd"]],
               "worst": [rs["sf"]["R1"]["worst_cost_usd"], rs["sf"]["R2"]["worst_cost_usd"]]},
        "nyc": {"mean": [rs["nyc"]["R1"]["mean_net_revenue_usd"], rs["nyc"]["R2"]["mean_net_revenue_usd"]],
                "worst": [rs["nyc"]["R1"]["worst_net_revenue_usd"], rs["nyc"]["R2"]["worst_net_revenue_usd"]]},
    },
    "days": days,
    "progA": {m: (lambda r: {"u0": r["break_even_upfront_usd"]["0"], "u3": r["break_even_upfront_usd"]["0.03"], "u7": r["break_even_upfront_usd"]["0.07"],
                            "share": r["base_upfront"]["0"]["household_share"], "margin": r["base_upfront"]["0"]["aggregator_margin_usd"],
                            "payback": r["base_upfront"]["0"]["payback_years"], "worst": r["risk"]["worst_month_world_usd"], "best": r["risk"]["best_month_world_usd"]})(pa["results"][m]["0"]) for m in ("sf", "nyc")},
    "range": {m: [[x["date"], x["min"], x["mean"], x["max"]] for x in d["prices"][m]["daily"]] for m in ("sf", "nyc")},
    "mkt": [
        [str(d["prices"]["sf"]["negative_hours"]), "hours below zero in San Francisco (New York: " + str(d["prices"]["nyc"]["negative_hours"]) + ")", "s"],
        [str(d["prices"]["nyc"]["hours_above_20c"]), "hours above 20¢ per kWh in New York (San Francisco: " + str(d["prices"]["sf"]["hours_above_20c"]) + ")", "g"],
        [f"${d['prices']['sf']['max_price']:.2f}", "San Francisco's highest price per kWh", "s"],
        [f"${d['prices']['nyc']['max_price']:.2f}", "New York's highest price per kWh", "g"],
    ],
    "build": [
        ["2", "builds of the model, in R and in Python, from one written spec", ""],
        ["< 0.001¢" if h["max_monthly_gap"] < 1e-5 else f"${h['max_monthly_gap']:.5f}", "largest gap between them, per home per year", "bl"],
        ["110 / 110", "total costs that agree in the formal test (T7), Dec 14", "r"],
    ],
    "log": [
        [str(len(rows)), "steps in the process logs", ""],
        [str(mistakes), "rows where an AI mistake was caught", "r"],
        [str(d["process"]["decision_count"]), "decisions recorded, with who made them", "bl"],
    ],
    "commit": d["build"]["commit"],
}
(ROOT / "story/data.js").write_text("window.STORY = " + json.dumps(story, separators=(",", ":")) + ";\n")
print("days", sum(x["n"] for x in days), "rows", len(rows), "mistakes", mistakes, "decisions", d["process"]["decision_count"])
