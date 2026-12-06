#!/usr/bin/env python3
"""Analyse the RQ3 (paper Fig. 7: runtime overhead) experiments on the 8-vCPU testbed.

Inputs (all under logs/rq3_8core/, relative to the repository root)
  cve/<CVE>_d5_run<N>.log            PERIOD output, CVE benchmark, `run_PDS.py -y -d 5`
  native/native_8core.log            native timings of the 10 CVE programs (several sessions;
                                     the LAST session that starts after 10:00 is used)
  sct/<prog>/sct_run<N>.log[.gz]     PERIOD output, SCTBench programs, `-y -d 3 -f 10000`
  sct/sct_runs_v4.log                native timings + wall clock of the SCTBench runs
  baselines/*.txt[.gz]               IPB / IDB / PCT (Maple/SCTBench driver) logs
  results/rq3_8core/paper_fig7_estimates.csv   PERIOD bars of paper Fig. 7 (CVE programs)

Outputs (results/rq3_8core/)
  rq3_period_runs.csv          one row per PERIOD run (CVE d5 and SCTBench d3)
  rq3_baseline_files.csv       one row per IPB/IDB/PCT log file, with the rule that selected it
  rq3_summary_cve.csv          Paper vs. Ours per CVE program (PERIOD, IPB, IDB, PCT)
  rq3_summary_sct.csv          Ours per SCTBench program (PERIOD, IPB, IDB, PCT)
  rq3_stats.txt                counts inside 2-30x and the Spearman correlation with the paper
  rq3_slowdown_cve.png, rq3_slowdown_sct.png

Definitions
  schedules       number of "test N ...: [[" lines in the PERIOD log (= executed schedules;
                  PERIOD's own "Round" total counts the closing "End Testing" line when the
                  10,000-schedule budget is hit, so it can be one larger; both are in the CSV).
  PERIOD time     the second column of PERIOD's final "Time" line (total testing time).
  per-schedule    PERIOD time / schedules.
  baseline time   mean of the "execution time: X seconds" lines (one per executed schedule).
  slowdown        per-schedule (or per-execution) time / mean native time of the first 3 valid
                  native runs (exit code 0) of the selected native session.
  baseline reps   log files are grouped by (program, tool, bound argument) and ordered by the
                  timestamp in the file name. Files with at least one completed execution count
                  (files that stopped before the end are used for their completed executions and
                  are marked in rq3_baseline_files.csv); the first 3 per group are kept.
                  Repetition r = r-th file of every group; its value is the execution-weighted
                  mean execution time over all kept files of that repetition. For PCT the file
                  name argument is a seed index, so each file is one repetition.
                  Mean +/- sd is taken over repetitions.

Usage: python3 scripts/rq3/analyze_rq3_fig7.py [repo_root]
"""
import csv
import glob
import gzip
import os
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
LOG = ROOT / "logs" / "rq3_8core"
OUT = ROOT / "results" / "rq3_8core"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
CVES = ["CVE-2009-3547", "CVE-2011-2183", "CVE-2013-1792", "CVE-2015-7550", "CVE-2016-1972",
        "CVE-2016-1973", "CVE-2016-7911", "CVE-2016-9806", "CVE-2017-15265", "CVE-2017-6346"]
SCT = ["twostage", "twostage_20", "twostage_50", "twostage_100",
       "reorder_5", "reorder_10", "reorder_20", "reorder_50", "reorder_100"]
SCT_BASELINE_NAME = {p: p + "_bad" for p in SCT}
NATIVE_SESSION_AFTER = "2026-11-30 10:00:00"
TOOLS = ["pb", "db", "pct"]
TOOL_LABEL = {"pb": "IPB", "db": "IDB", "pct": "PCT"}


def read_text(path):
    p = str(path)
    if p.endswith(".gz"):
        with gzip.open(p, "rt", errors="ignore") as f:
            return f.read()
    return Path(p).read_text(errors="ignore")


def sd(xs):
    return st.stdev(xs) if len(xs) > 1 else 0.0


def tsec(s):
    h, m, x = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(x)


# ---------------------------------------------------------------- PERIOD logs
TEST_LINE = re.compile(r"^\s*test \d+(?: for prefix .*?)?:\s*\[\[", re.M)


def parse_period(path):
    t = ANSI.sub("", read_text(path))
    rd = re.search(r"Round\s+\d+\s+(\d+)", t)
    tm = re.search(r"Time\s+\S+\s+(\S+)", t)
    er = re.search(r"Total Error Interleavings:\s*(\d+)", t)
    to = re.search(r"Total Timeouts Interleavings:\s*(\d+)", t)
    dp = re.search(r"bugDepth:\s*(\d+)", t)
    n = len(TEST_LINE.findall(t))
    return dict(schedules=n, round_total=int(rd.group(1)) if rd else 0,
                tool_time=tsec(tm.group(1)) if (tm and n) else None,
                errors=int(er.group(1)) if er else None,
                timeouts=int(to.group(1)) if to else None,
                depth=int(dp.group(1)) if dp else None)


# ---------------------------------------------------------------- native baselines
def native_cve():
    """Mean of the first 3 valid runs of the last session starting after NATIVE_SESSION_AFTER."""
    sessions, cur = [], None
    for line in (LOG / "native" / "native_8core.log").read_text().splitlines():
        m = re.match(r"\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] 8-CORE native x3", line)
        if m:
            cur = dict(start=m.group(1), data=defaultdict(list))
            sessions.append(cur)
            continue
        m = re.match(r"\[.*\] (CVE-\S+) native x3 valid", line)
        if m and cur is not None:
            prog = m.group(1)
            continue
        m = re.match(r"\s+att\d+ valid\d+: exit=0 time=([\d.]+) s", line)
        if m and cur is not None:
            cur["data"][prog].append(float(m.group(1)))
    eligible = [s for s in sessions if s["start"] >= NATIVE_SESSION_AFTER]
    s = eligible[-1]
    return {c: (st.mean(v[:3]), len(v[:3])) for c, v in s["data"].items()}, s["start"]


def native_sct():
    """Parse sct_runs_v4.log; the last block of a program wins (twostage_20 was re-run)."""
    blocks, cur = {}, None
    for line in (LOG / "sct" / "sct_runs_v4.log").read_text().splitlines():
        m = re.search(r"V4: (\S+) \(8 vCPU\)", line)
        if m:
            cur = m.group(1)
            blocks[cur] = []
            continue
        m = re.match(r"native run\d+: exit=0 time=([\d.]+) s", line)
        if m and cur:
            blocks[cur].append(float(m.group(1)))
    return {k: (st.mean(v[:3]), len(v[:3])) for k, v in blocks.items() if v}


# ---------------------------------------------------------------- IPB / IDB / PCT logs
NAME = re.compile(r"^(\d{4}-\d\d-\d\d-\d\d-\d\d-\d\d)--(convul|concurrent-software-benchmarks)--(.+?)--(pb|db|pct)--(.*?)--\.txt(\.gz)?$")


def parse_baseline_file(path):
    t = read_text(path)
    ex = [float(x) for x in re.findall(r"^execution time:\s*([\d.]+) seconds", t, re.M)]
    rt = re.search(r"^run time:\s*([\d.]+) seconds", t, re.M)
    return dict(execs=len(ex), mean_exec=st.mean(ex) if ex else None,
                run_time=float(rt.group(1)) if rt else None,
                problems=len(re.findall(r"^PROBLEM:", t, re.M)), finished=rt is not None)


def baseline_table():
    groups = defaultdict(list)
    for p in sorted(glob.glob(str(LOG / "baselines" / "*.txt*"))):
        m = NAME.match(os.path.basename(p))
        if not m:
            continue
        ts, suite, prog, tool, arg, _ = m.groups()
        # PCT: the argument is a seed index, so each file is one repetition
        groups[(prog, tool, "" if tool == "pct" else arg)].append((ts, p))
    rows, per_rep = [], defaultdict(lambda: defaultdict(list))
    for (prog, tool, arg), files in sorted(groups.items()):
        files.sort()
        kept = 0
        for ts, p in files:
            r = parse_baseline_file(p)
            if r["execs"] == 0:
                status = "not used: no completed execution in the log"
            elif kept >= 3:
                status = "not used: only the first 3 files per group are used"
            else:
                kept += 1
                status = "used (repetition %d, %s)" % (
                    kept, "finished" if r["finished"] else "stopped early; completed executions only")
                per_rep[(prog, tool)][kept].append((r["mean_exec"], r["execs"]))
            rows.append([prog, tool, arg if tool != "pct" else "(seed index in file name)", ts,
                         os.path.basename(p), r["execs"],
                         "%.4f" % r["mean_exec"] if r["mean_exec"] is not None else "",
                         r["run_time"] if r["run_time"] is not None else "", r["problems"], status])
    return rows, per_rep


def rep_values(per_rep, prog, tool):
    out = []
    for rep in sorted(per_rep.get((prog, tool), {})):
        pairs = per_rep[(prog, tool)][rep]
        n = sum(e for _, e in pairs)
        out.append(sum(m * e for m, e in pairs) / n)  # execution-weighted mean over bounds
    return out


# ---------------------------------------------------------------- helpers
def spearman(a, b):
    def rank(x):
        order = sorted(range(len(x)), key=lambda i: x[i])
        r = [0.0] * len(x)
        i = 0
        while i < len(x):
            j = i
            while j + 1 < len(x) and x[order[j + 1]] == x[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    ra, rb = rank(a), rank(b)
    ma, mb = st.mean(ra), st.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return num / den if den else float("nan")


def period_runs(suite, name, files, native_mean, run_rows):
    vals = []
    for f in sorted(files, key=lambda p: int(re.findall(r"run(\d+)\.log", p)[0])):
        n = int(re.findall(r"run(\d+)\.log", f)[0])
        r = parse_period(f)
        ok = r["schedules"] > 0 and r["tool_time"]
        ps = r["tool_time"] / r["schedules"] if ok else None
        sl = ps / native_mean if ok else None
        run_rows.append([suite, name, n, "valid" if ok else "excluded: 0 schedules", r["schedules"],
                         r["round_total"], r["tool_time"] or "", "%.4f" % (ps * 1000) if ok else "",
                         "%.2f" % sl if ok else "", r["errors"], r["timeouts"], r["depth"]])
        if ok:
            vals.append((sl, r))
    return vals


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    nat_cve, nat_cve_session = native_cve()
    nat_sct = native_sct()
    paper = {r["cve"]: float(r["paper_period_slowdown_x"])
             for r in csv.DictReader(open(OUT / "paper_fig7_estimates.csv"))}

    # ---- PERIOD runs
    run_rows, period = [], {}
    for cve in CVES:
        period[cve] = period_runs("cve-d5", cve, glob.glob(str(LOG / "cve" / f"{cve}_d5_run*.log")),
                                  nat_cve[cve][0], run_rows)
    for prog in SCT:
        period[prog] = period_runs("sct-d3", prog, glob.glob(str(LOG / "sct" / prog / "sct_run*.log*")),
                                   nat_sct[prog][0], run_rows)
    with open(OUT / "rq3_period_runs.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["suite", "program", "run", "status", "schedules", "period_round_total", "tool_time_s",
                    "per_schedule_ms", "slowdown_x", "errors_found", "timeout_interleavings", "bug_depth"])
        w.writerows(run_rows)

    # ---- baselines
    brows, per_rep = baseline_table()
    with open(OUT / "rq3_baseline_files.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["program", "tool", "bound_arg", "timestamp", "file", "executions",
                    "mean_exec_time_s", "run_time_s", "problem_lines", "status"])
        w.writerows(brows)

    def base_sl(prog_key, tool, native_mean):
        v = rep_values(per_rep, prog_key, tool)
        sl = [x / native_mean for x in v]
        return (st.mean(sl), sd(sl), len(sl)) if sl else (None, None, 0)

    def tool_cells(r):
        return sum([[("%.1f" % r[t][0]) if r[t][0] is not None else "",
                     ("%.1f" % r[t][1]) if r[t][1] is not None else "", r[t][2]] for t in TOOLS], [])

    # ---- CVE summary
    cve_sum = []
    for cve in CVES:
        nm = nat_cve[cve][0]
        sls = [s for s, _ in period[cve]]
        row = dict(program=cve, native_ms=nm * 1000,
                   schedules="/".join(str(r["schedules"]) for _, r in period[cve]),
                   timeouts="/".join(str(r["timeouts"]) for _, r in period[cve]),
                   period_mean=st.mean(sls) if sls else None, period_sd=sd(sls), period_n=len(sls),
                   paper=paper[cve])
        for tool in TOOLS:
            row[tool] = base_sl(cve, tool, nm)
        cve_sum.append(row)
    with open(OUT / "rq3_summary_cve.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["program", "native_ms(first3,session>=10:00)", "period_runs_used", "schedules_per_run",
                    "timeouts_per_run", "paper_period_x", "ours_period_x_mean", "ours_period_x_sd",
                    "ours/paper", "within_2_30x", "ipb_x_mean", "ipb_x_sd", "ipb_reps", "idb_x_mean",
                    "idb_x_sd", "idb_reps", "pct_x_mean", "pct_x_sd", "pct_reps"])
        for r in cve_sum:
            pm = r["period_mean"]
            w.writerow([r["program"], "%.2f" % r["native_ms"], r["period_n"], r["schedules"], r["timeouts"],
                        r["paper"], "%.2f" % pm if pm is not None else "", "%.2f" % r["period_sd"],
                        "%.2f" % (pm / r["paper"]) if pm is not None else "",
                        ("yes" if 2 <= pm <= 30 else "no") if pm is not None else "n/a"] + tool_cells(r))

    # ---- SCT summary
    sct_sum = []
    for prog in SCT:
        nm = nat_sct[prog][0]
        sls = [s for s, _ in period[prog]]
        row = dict(program=prog, native_ms=nm * 1000, period_mean=st.mean(sls) if sls else None,
                   period_sd=sd(sls), period_n=len(sls),
                   schedules="/".join(str(r["schedules"]) for _, r in period[prog]))
        for tool in TOOLS:
            row[tool] = base_sl(SCT_BASELINE_NAME[prog], tool, nm)
        sct_sum.append(row)
    with open(OUT / "rq3_summary_sct.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["program", "native_ms(first3)", "period_runs_used", "schedules_per_run",
                    "ours_period_x_mean", "ours_period_x_sd", "within_2_30x", "ipb_x_mean", "ipb_x_sd",
                    "ipb_reps", "idb_x_mean", "idb_x_sd", "idb_reps", "pct_x_mean", "pct_x_sd", "pct_reps"])
        for r in sct_sum:
            pm = r["period_mean"]
            w.writerow([r["program"], "%.2f" % r["native_ms"], r["period_n"], r["schedules"],
                        "%.2f" % pm if pm is not None else "", "%.2f" % r["period_sd"],
                        ("yes" if 2 <= pm <= 30 else "no") if pm is not None else "n/a"] + tool_cells(r))

    # ---- console report and stats file
    print("native session used for the CVE programs:", nat_cve_session)
    ok = [r for r in cve_sum if r["period_mean"] is not None]
    oks = [r for r in sct_sum if r["period_mean"] is not None]
    n_cve_in = sum(2 <= r["period_mean"] <= 30 for r in ok)
    n_sct_in = sum(2 <= r["period_mean"] <= 30 for r in oks)
    rho = spearman([r["period_mean"] for r in ok], [r["paper"] for r in ok])
    print("CVE PERIOD (d5): %d/%d programs inside 2-30x" % (n_cve_in, len(ok)))
    print("Spearman(ours, paper) over %d CVE programs: %.2f" % (len(ok), rho))
    print("SCT PERIOD (d3): %d/%d programs inside 2-30x" % (n_sct_in, len(oks)))
    with open(OUT / "rq3_stats.txt", "w") as fh:
        fh.write("native_session_used_for_cve=%s\n" % nat_cve_session)
        fh.write("cve_inside_2_30x=%d/%d\n" % (n_cve_in, len(ok)))
        fh.write("spearman_ours_vs_paper_cve=%.3f n=%d\n" % (rho, len(ok)))
        n = len(ok)
        t = rho * ((n - 2) / (1 - rho ** 2)) ** 0.5 if abs(rho) < 1 else float("inf")
        try:
            from scipy import stats as _st
            fh.write("spearman_t=%.2f p_two_sided=%.4f (t-approximation)\n" % (t, 2 * _st.t.sf(abs(t), n - 2)))
        except ImportError:
            fh.write("spearman_t=%.2f (scipy not installed: p-value not computed)\n" % t)
        fh.write("sct_inside_2_30x=%d/%d\n" % (n_sct_in, len(oks)))

    # ---- figures
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed: figures skipped")
        return

    def draw(rows, labels, path, title, with_paper):
        fig, ax = plt.subplots(figsize=(max(8, 1.3 * len(rows)), 4.6))
        series = []
        if with_paper:
            series.append(("PERIOD (paper)", [r["paper"] for r in rows], None, "#9aa5b1"))
        series.append(("PERIOD (ours)", [r["period_mean"] for r in rows], [r["period_sd"] for r in rows], "#1f77b4"))
        for t, c in zip(TOOLS, ["#ff7f0e", "#2ca02c", "#d62728"]):
            series.append((TOOL_LABEL[t] + " (ours)", [r[t][0] for r in rows], [r[t][1] for r in rows], c))
        k = len(series)
        width = 0.8 / k
        for i, (name, vals, errs, col) in enumerate(series):
            xs, ys, es = [], [], []
            for j, v in enumerate(vals):
                if v is not None:
                    xs.append(j + (i - (k - 1) / 2) * width)
                    ys.append(v)
                    es.append(errs[j] if errs else 0)
            ax.bar(xs, ys, width, yerr=es if errs else None, label=name, color=col, capsize=2)
        ax.axhspan(2, 30, color="#1f77b4", alpha=0.08, label="paper range for PERIOD (2x-30x)")
        ax.set_yscale("log")
        ax.set_xticks(range(len(rows)))
        ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=8)
        ax.set_ylabel("slowdown over native (x, log scale)")
        ax.set_title(title, fontsize=10)
        top = max([v for _, vals, _, _ in series for v in vals if v is not None] + [30])
        ax.set_ylim(1, top * 12)
        ax.legend(fontsize=7, ncol=3, loc="upper center")
        fig.tight_layout()
        fig.savefig(path, dpi=160)
        plt.close(fig)

    draw(cve_sum, [r["program"] for r in cve_sum], OUT / "rq3_slowdown_cve.png",
         "RQ3, CVE benchmark: slowdown over native (8 vCPU; PERIOD -d 5; mean +/- sd)", True)
    draw(sct_sum, [r["program"] for r in sct_sum], OUT / "rq3_slowdown_sct.png",
         "RQ3, SCTBench programs: slowdown over native (8 vCPU; PERIOD -d 3 -f 10000; mean +/- sd)", False)


if __name__ == "__main__":
    main()