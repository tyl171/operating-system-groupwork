# Scripts

Helper scripts used to run the experiments and to rebuild the result tables. Everything
runs inside the PERIOD container; `$ROOT_DIR` is set by
`source /workdir/PERIOD/tool/init_env.sh`.

## `rq3/` — runtime overhead (paper Figure 7)

| Script | Usage | Purpose |
|---|---|---|
| `build_native.sh` | `bash scripts/rq3/build_native.sh` | build the ten CVE programs *without* instrumentation, for native timing |
| `time_native.sh` | `bash scripts/rq3/time_native.sh CVE-2016-7911 2016-7911 3` | measure native wall time of one program, `reps` runs |
| `run_period.sh` | `bash scripts/rq3/run_period.sh CVE-2016-7911 2016-7911 3` | run PERIOD on one program and keep the full log |
| `analyze_rq3.py` | `python3 scripts/rq3/analyze_rq3.py` | rebuild `results/rq3/*.csv` and the slowdown summary from the raw logs |

## The CVE and SCTBench runs

The loops that produce `logs/claim2log/cve/`, `logs/claim2log/period-logs-sct/` and
`logs/claim2log/period-logs-cores/` are documented inline in the README:

- section 5 — building and running the ten CVE programs (`./build_all.sh`, then
  `run_PDS.py -y -d 5 ./<binary>`);
- section 6 — the SCTBench programs (`-y -d 3 -f 10000`, `qsort_mt` needs its own arguments);
- section 8 — the core-count sweep (`-f 10000`, three runs per core setting).

They are short enough to copy from there; the logs they produce are committed, so every
number in the report can be traced back without re-running anything.
