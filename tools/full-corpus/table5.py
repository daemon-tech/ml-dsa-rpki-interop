"""Render Table 5 (validator cost, timing series) from evidence/full-corpus/timing/summary.json as Markdown.
usage: table5.py SUMMARY_JSON"""
import json, sys
s = json.load(open(sys.argv[1]))
c = s["cells"]
n = {k: v["runs"] for k, v in c.items()}
assert all(v["all_exit_0_and_exact_counts"] for v in c.values()), "a timed run failed or changed the payload counts"
f = lambda x: f"{x:,.1f}"
fm = lambda x: f"{x:,.0f}"
print(f"**Table 5. Validator cost on the full corpus.** {min(n.values())} timed runs per cell, one container at a time, cell order rotated per round "
      "(Intel Core i7-9700K, 8 cores; Docker Desktop on Windows with WSL 2, 8 CPUs and 15.6 GiB of memory visible to containers). "
      "Median, interquartile range (IQR) and range.\n")
print("| Tree | Validator | Wall time, median (IQR) | Wall time, range | CPU user + system, median | Peak RSS, process tree, median (range) |")
print("| ---------- | ---------- | --------: | --------: | --------: | --------: |")
for v in ("rpki-client", "routinator"):
    for m, name in (("rsa", "RSA-2048"), ("mldsa65", "ML-DSA-65")):
        x = c[f"{m}/{v}"]; w, cp, r = x["wall_seconds"], x["cpu_seconds"], x["peak_tree_rss_mib"]
        vn = "Routinator" if v == "routinator" else v
        print(f"| {name} | {vn} | {f(w['median'])} s ({f(w['iqr'])} s) | {f(w['min'])} to {f(w['max'])} s | {f(cp['median'])} s | "
              f"{fm(r['median'])} MiB ({fm(r['min'])} to {fm(r['max'])}) |")
rt = s["median_ratios_mldsa65_over_rsa"]
print("\nratios:", json.dumps(rt))
print("background_cpu_seconds_max:", {k: v["background_cpu_seconds_max"] for k, v in c.items()})
