"""Summarize the full-corpus timing series (tools/drivers/run-full-timing.ps1).

usage: summarize-timing.py LOCAL_DIR OUT_DIR
Reads LOCAL_DIR/<mode>/validate-<validator>-tNN/metrics.json and LOCAL_DIR/timing-background.csv.
Writes OUT_DIR/runs.csv (one row per run, raw values) and OUT_DIR/summary.json (per cell: median, quartiles
Q1/Q3 and IQR by linear interpolation between order statistics, i.e. statistics.quantiles(method="inclusive"),
min and max of wall time, CPU time and peak RSS). Every run must have exited 0 with 505,889 VRPs and 3,092 ASPAs.
"""
import csv, json, statistics, sys
from pathlib import Path

local, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
bg = {(r["run"], r["cell"]): r for r in csv.DictReader(open(local / "timing-background.csv"))}
rows = []
for mode in ("rsa", "mldsa65"):
    for val in ("rpki-client", "routinator"):
        for d in sorted((local / mode).glob(f"validate-{val}-t[0-9][0-9]")):
            m = json.loads((d / "metrics.json").read_text())
            run = d.name.rsplit("-", 1)[1]
            b = bg.get((run, f"{mode}:{val}"), {})
            rows.append({"mode": mode, "validator": val, "run": run, "exit": m["exit"], "vrps": m.get("vrps"),
                         "aspas": m.get("aspas"), "wall_seconds": m["wall_seconds"],
                         "cpu_seconds": round(m["user_cpu_seconds"] + m["system_cpu_seconds"], 1),
                         "peak_tree_rss_mib": m["peak_tree_rss_mib"], "start": b.get("start", ""),
                         "background_cpu_seconds": b.get("background_cpu_seconds", ""),
                         "top_background_process": b.get("top_background_process", "")})
with open(out / "runs.csv", "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0]))
    wr.writeheader()
    wr.writerows(rows)


def stats(xs):
    q1, med, q3 = statistics.quantiles(xs, n=4, method="inclusive")
    return {"n": len(xs), "median": round(med, 1), "q1": round(q1, 1), "q3": round(q3, 1), "iqr": round(q3 - q1, 1),
            "min": min(xs), "max": max(xs)}


cells = {}
for mode in ("rsa", "mldsa65"):
    for val in ("rpki-client", "routinator"):
        rs = [r for r in rows if r["mode"] == mode and r["validator"] == val]
        bgs = [float(r["background_cpu_seconds"]) for r in rs if r["background_cpu_seconds"] != ""]
        cells[f"{mode}/{val}"] = {
            "runs": len(rs),
            "all_exit_0_and_exact_counts": all(r["exit"] == 0 and r["vrps"] == 505889 and r["aspas"] == 3092 for r in rs),
            "wall_seconds": stats([r["wall_seconds"] for r in rs]),
            "cpu_seconds": stats([r["cpu_seconds"] for r in rs]),
            "peak_tree_rss_mib": stats([r["peak_tree_rss_mib"] for r in rs]),
            "background_cpu_seconds_max": max(bgs) if bgs else None}
ratio = lambda k, v: round(cells[f"mldsa65/{v}"][k]["median"] / cells[f"rsa/{v}"][k]["median"], 2)
summary = {"method": __doc__.strip().splitlines()[0], "cells": cells,
           "median_ratios_mldsa65_over_rsa": {v: {k: ratio(k, v) for k in ("wall_seconds", "cpu_seconds", "peak_tree_rss_mib")}
                                              for v in ("rpki-client", "routinator")}}
(out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
print(json.dumps({c: {k: (x["median"], x["iqr"], x["min"], x["max"]) for k, x in d.items() if isinstance(x, dict)}
                  for c, d in cells.items()}))
print(json.dumps(summary["median_ratios_mldsa65_over_rsa"]))
