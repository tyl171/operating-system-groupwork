# CS340 Reproduction — Period (ICSE 2022)

Course project: **Research Paper Replication**, CS340 Operating Systems (2026–2027).

---

## 1. Purpose

This repository reproduces the main claims of:

> **Controlled Concurrency Testing via Periodical Scheduling**
> Cheng Wen, Mengda He, Bohao Wu, Zhiwu Xu, Shengchao Qin — ICSE 2022

- Paper: <https://wcventure.github.io/pdf/ICSE2022_PERIOD.pdf>
- DOI: 10.1145/3510003.3510178
- Upstream artifact: <https://github.com/wcventure/PERIOD> (MIT License)

PERIOD is a controlled concurrency testing (CCT) tool. It models the execution
of a concurrent program as **periodical execution**: context switches become
period switches, implemented with the Linux `SCHED_DEADLINE` policy, so no
preemption or sleep delay is needed and threads may still run in parallel
within a period.

**Claims tested:**

| ID | Claim | Evidence in paper |
|----|-------|-------------------|
| **C1** | PERIOD detects all 10 buggy programs in the CVE benchmark, whereas existing CCT techniques detect only 7. | Table 1 |
| **C2** | PERIOD incurs a 2–30× runtime slowdown relative to native execution, well below the 10–500× of IPB/IDB/PCT. | Figure 7 |

---

## 2. Environment

### 2.1 Paper's setup (ICSE 2022, §4.1.3)

| Component | Value |
|-----------|-------|
| CPU | Intel Xeon Silver 4214 (12 cores / 24 threads) |
| OS | Ubuntu 18.04 |
| GCC | 7.5 |
| LLVM | 10.0 |
| Schedule depth | 5 (CVE benchmark) / 3 (SCTBench) |
| Schedule budget | 10,000 schedules per invocation |

### 2.2 Our setup

| Component | Value |
|-----------|-------|
| Host | Windows 11 + VMware Workstation 26 |
| Guest OS | Ubuntu 26.04 LTS |
| Kernel | 7.0.0-43-generic |
| CPU | 8 vCPU (1 socket × 8 cores, no SMT) |
| Memory | 16 GB |
| Docker | 29.1.3 (`docker.io` 29.1.3-0ubuntu4.1) |
| PERIOD image | `wcventure/period:stable` |
| Image digest | `sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc` |
| Side-channel mitigations | enabled (host default) |

**SCTBench VM — Claim 2** (teammate's setup, used for the IPB/IDB/DFS
comparison of section 5; the old kernel is a hard requirement of the
Pin-based maple toolchain and cannot host PERIOD):

| Component | Value |
|-----------|-------|
| Guest OS | Ubuntu 12.04.5 LTS (precise) |
| Kernel | 3.13.0-32-generic (#57~precise1) |
| Architecture | x86_64 |
| gcc / g++ | 4.6.3 (Ubuntu/Linaro 4.6.3-1ubuntu5) |
| make / python | GNU Make 3.81 / Python 2.7.3 |
| SCTBench | upstream commit `d59ab26ddaedcd575ffb6a1f5e9711f7d6d2d9f2` (2021-12-16, "Add MIT license.") |
| Pin | 2.12 (bundled with SCTBench) |
| Maple | bundled with SCTBench (no separate version number) |

**SCTBench VM — Claim 3** (second baseline machine, same distribution and
toolchain, used for the full 19-program IPB/IDB/PCT reproduction of
section 6; kernel 3.13.0-117-generic, 8 vCPU, SCTBench tree pinned to the
VM's local disk — see section 6 "Build" for the environment fixes).

All differences from the paper are listed in [`docs/deviations.md`](docs/deviations.md).

---

## 3. Installation

Full procedure: **[INSTALL.md](INSTALL.md)** — includes the network workaround
we needed because `registry-1.docker.io` is unreachable from our testbed.

Short version:

```bash
sudo apt install -y docker.io
sudo docker pull wcventure/period:stable
sudo docker tag wcventure/period:stable period:latest
```

---

## 4. Testing

Full procedure: **[TEST.md](TEST.md)**.

Short version:

```bash
sudo docker run --privileged -it period:latest /bin/bash
# inside the container:
source /workdir/PERIOD/tool/init_env.sh
cd $ROOT_DIR/test/doubleFree
./cleanDIR.sh && ./build.sh
$ROOT_DIR/tool/DBDS/run_PDS.py -y -d 3 ./df
```

Expected final lines:

```
Total Error Interleavings: 4
Total Timeouts Interleavings: 0
```

## 5.Claim2




### Build

All ten programs are built with the upstream batch script. This is the exact
sequence recorded in [`logs/claim2log/cve/build_all.log`](logs/claim2log/cve/build_all.log):

```bash
# inside the container, at the repository root
cd /workdir/PERIOD
source tool/init_env.sh

# compile all ten ConVul-CVE-Benchmarks programs
cd $ROOT_DIR/evaluation/ConVul-CVE-Benchmarks
./build_all.sh
```

`build_all.sh` runs `cleanDIR.sh`, the LLVM bitcode step, `staticAnalysis.sh`
and the DBDS instrumentation for each program. It takes about 3 minutes.

### Run

Schedule depth `-d 5` and `-y` (skip the interactive prompt) are the settings
used for this benchmark throughout the paper. The binary name is the directory
name without the `CVE-` prefix:

```bash
cd $ROOT_DIR/evaluation/ConVul-CVE-Benchmarks/CVE-2009-3547
$ROOT_DIR/tool/DBDS/run_PDS.py -y -d 5 ./2009-3547
```

| Program | Binary |
|---|---|
| CVE-2009-3547 | `2009-3547` |
| CVE-2011-2183 | `2011-2183` |
| CVE-2013-1792 | `2013-1792` |
| CVE-2015-7550 | `2015-7550` |
| CVE-2016-1972 | `2016-1972` |
| CVE-2016-1973 | `2016-1973` |
| CVE-2016-7911 | `2016-7911` |
| CVE-2016-9806 | `2016-9806` |
| CVE-2017-6346 | `2017-6346` |
| CVE-2017-15265 | `2017-15265` |

### Expected output

Every program ends with a summary block; `Total Error Interleavings` must be
greater than zero, otherwise PERIOD did not detect the bug:

```
End Testing!

Total Error Interleavings: 3
Total Timeouts Interleavings: 0
```

For CVE-2009-3547 we get 3 error interleavings on every run; the per-program
numbers we measured are in [`claim2cve.md`](claim2cve.md).

### Runtime

- `./build_all.sh`: about 3 minutes.

Measure with `/usr/bin/time -f "%e s" $ROOT_DIR/tool/DBDS/run_PDS.py -y -d 5 ./2009-3547`
if you need to re-measure on another machine.

The process and results of reproducing this experiment are in
[`claim2cve.md`](claim2cve.md).

Upstream per-program instructions:
[CVE-2009-3547](https://github.com/wcventure/PERIOD/tree/main/evaluation/ConVul-CVE-Benchmarks/CVE-2009-3547) ·
[CVE-2011-2183](https://github.com/wcventure/PERIOD/tree/main/evaluation/ConVul-CVE-Benchmarks/CVE-2011-2183) ·
[CVE-2013-1792](https://github.com/wcventure/PERIOD/tree/main/evaluation/ConVul-CVE-Benchmarks/CVE-2013-1792) ·
[CVE-2015-7550](https://github.com/wcventure/PERIOD/tree/main/evaluation/ConVul-CVE-Benchmarks/CVE-2015-7550) ·
[CVE-2016-1972](https://github.com/wcventure/PERIOD/tree/main/evaluation/ConVul-CVE-Benchmarks/CVE-2016-1972) ·
[CVE-2016-1973](https://github.com/wcventure/PERIOD/tree/main/evaluation/ConVul-CVE-Benchmarks/CVE-2016-1973) ·
[CVE-2016-7911](https://github.com/wcventure/PERIOD/tree/main/evaluation/ConVul-CVE-Benchmarks/CVE-2016-7911) ·
[CVE-2016-9806](https://github.com/wcventure/PERIOD/tree/main/evaluation/ConVul-CVE-Benchmarks/CVE-2016-9806) ·
[CVE-2017-6346](https://github.com/wcventure/PERIOD/tree/main/evaluation/ConVul-CVE-Benchmarks/CVE-2017-6346) ·
[CVE-2017-15265](https://github.com/wcventure/PERIOD/tree/main/evaluation/ConVul-CVE-Benchmarks/CVE-2017-15265)

These commands are adapted from the upstream
[README](https://github.com/wcventure/PERIOD); the upstream source is used
unmodified.


## Inspect subset (paper Table 2)

### Build

Both programs live under `$ROOT_DIR/evaluation/Inspect_benchmarks/`. Build with
the per-program script:

```bash
cd $ROOT_DIR/evaluation/Inspect_benchmarks/qsort_mt
./cleanDIR.sh && ./build.sh

cd $ROOT_DIR/evaluation/Inspect_benchmarks/boundedBuffer
./cleanDIR.sh && ./build.sh
```

### Run

```bash
cd $ROOT_DIR/evaluation/Inspect_benchmarks/qsort_mt
$ROOT_DIR/tool/DBDS/run_PDS.py -y -d 3 -f 10000 ./qsort_mt -n 32 -f 4 -h 3 -v

cd $ROOT_DIR/evaluation/Inspect_benchmarks/boundedBuffer
$ROOT_DIR/tool/DBDS/run_PDS.py -y -d 3 -f 10000 ./boundedBuffer
```
You can also use the simplified code I created using AI. 
The advantage is that you can run it three times in one go, 
and the logs will be stored in the virtual machine. 
When you exit the container, the logs will not disappear

```bash
  mkdir -p /root/period-logs-cores
  cd $ROOT_DIR/evaluation/Inspect_benchmarks/boundedBuffer
  for i in 1 2 3; do
    log=/root/period-logs-cores/boundedBuffer_vm2_run$i.log
    t0=$(date +%s)
    /workdir/PERIOD/tool/DBDS/run_PDS.py -y -d 3 -f 10000 ./boundedBuffer > $log 2>&1
    t1=$(date +%s)
    echo "vm2 run$i | $(grep -ah 'Total Error' $log|head -1) | $(grep -ah '^Round' $log|head -1) | wall=$((t1-t0))s"
  done
```


```bash
mkdir -p /root/period-logs-cores
cd $ROOT_DIR/evaluation/Inspect_benchmarks/qsort_mt

for i in 1 2 3; do
  log=/root/period-logs-cores/qsort_mt_vm2_run$i.log
  t0=$(date +%s)
  /workdir/PERIOD/tool/DBDS/run_PDS.py -y -d 3 -f 10000 ./qsort_mt -n 32 -f 4 -h 3 -v > $log 2>&1
  t1=$(date +%s)
  echo "vm2 qs run$i | $(grep -ah 'Total Error' $log|head -1) | $(grep -ah '^Round' $log|head -1) | wall=$((t1-t0))s"
done
```

The process and results of reproducing this experiment are in
[`sctinspect.md`](sctinspect.md).

***

### Comparison of other methods
We also compared some experimental methods except for the period. Here, 
we reproduced the qsort experiment and the deadlock01 experiment of sctbench 
on three methods: IPB, IDB, and DFS, and compared the data.

This is a **pilot** on two programs; the full 19-program reproduction of the
same baselines is in section 6.

Please refer to the specific steps: https://github.com/mc-imperial/sctbench

The virtual machine version, kernel version, and other environment used in the experiment, 
as well as data comparison, are all mentioned in the following files during the experimental process:
[sctbench_baselines.md](sctbench_baselines.md)


## 6. Claim 3 (runtime overhead, RQ3) — Wang Ziqi, Lu Yuhang

Reproduction of the second claim of the paper: **PERIOD is 2–30× slower than
native execution, while IPB/IDB/PCT are 10–500× slower** (Figure 7, §4.4).
Unlike the earlier `-d 3` pilot (kept locally, not committed), this final round
uses the paper's settings: `-d 5` for the CVE benchmark and `-d 3 -f 10000`
for SCTBench, three runs per program.

The IPB/IDB/PCT baselines **are** reproduced here with the SCTBench maple
toolchain on a separate VM. They cannot share a machine with PERIOD: the maple
tools are Pin-based and require an old kernel (≤ 3.x), while PERIOD requires
kernel ≥ 4.x. We therefore run the baselines and *their* native denominators
in one VM (Ubuntu 12.04 + 3.13 kernel), and PERIOD and *its* native
denominators in another (Ubuntu 22.04 container, section 2.2). Each slowdown
is a within-VM ratio, so the two environments do not mix. This two-VM design
and the exclusion rules are recorded in [`docs/deviations.md`](docs/deviations.md).

### Build

**VM-A (PERIOD side, container `rq3vm`).** Two builds per program, from the
same unmodified upstream source:

1. **PERIOD build** — the upstream batch build (`./build_all.sh`, section 5).
2. **Native build** — the plain, non-instrumented binary (no PERIOD
   instrumentation, no ASan), used as the denominator of the slowdown:

```bash
# inside the container, at the repository root
source tool/init_env.sh
bash scripts/rq3/build_native.sh     # builds all 10 *_native binaries
```

**VM-B (baseline side, SCTBench maple).** The upstream SCTBench tree is
pinned to the VM local disk (no shared folder) and built as-is; the CVE
programs are wired into its runner by the `benchmarks/convul/` adapter
(gcc `-std=gnu99` / g++ `-std=gnu++0x`, `-O0 -g -pthread`, output layout
`obj/<name>/run/<name>.x`). Environment fixes: `libelf.a` rebuilt from source
for the newer binutils; kernel upgraded to 3.13.0-117 to support 8 vCPU.
Two g++-4.6 compatibility edits were required (semantics unchanged): removed
the argument of `atomic_long instance_count(0)` in CVE-2016-1973.cpp and
converted the designated initializer in CVE-2011-2183.cpp to positional.

```bash
export ROOT=/home/vagrant/sctbench && source $ROOT/env_local.sh
$ROOT/scripts/build_maple                             # Pin tools + maple .so
cd $ROOT/benchmarks && python build_benchmarks        # SCT suites
cd $ROOT/benchmarks/convul && python build.py         # 10 CVEs
```

### Run

**VM-A.** The measurement scripts write one folder per program under
`RQ3_d5/`, `RQ3_NATIVE_8CORE/`, `FIG7_SCT_V4/`; they are uploaded under
[`logs_rq3/cve/`](logs_rq3/cve/), [`logs_rq3/native/`](logs_rq3/native/) and
[`logs_rq3/sct/`](logs_rq3/sct/):

```bash
# native wall-clock timing, 3 valid runs (re-runs on exit 139)
bash scripts/rq3/time_native.sh CVE-2016-7911 2016-7911_native 3
# PERIOD, paper settings: -d 5, 3 runs per program, single-run timeout 3600 s
bash scripts/rq3/run_d5_all.sh
```

The nine SCT programs were run with the same structure at `-d 3 -f 10000`
(three runs per program plus native; the driver script is not committed, its
log is [`logs_rq3/sct/sct_runs_v4.log`](logs_rq3/sct/sct_runs_v4.log)).

**VM-B.** One driver runs the full matrix (19 programs × 3 methods × 3 rounds,
seed 0/1/2; PB and DB sweep preemption/delay bounds 0–4 with a 360 s cap per
bound, PCT runs 500 schedules with an 1800 s cap; budget = 30 min per method
per round). Logs land in `benchmarks/__results_baseline/` as
`<timestamp>--<suite>--<test>--<mode>--<bound>--.txt.gz` and are uploaded
under [`logs_rq3/baselines/`](logs_rq3/baselines/):

```bash
cd ~ && nohup python drive19.py > drive19.out 2>&1 &
# single (program, method, round) cell, for reference:
python scripts/run_single.py convul CVE-2016-1972 benchmarks/__results_baseline 360 2 3 8 0 5 500 0 0 pb
```

Before the first PB/DB/PCT run of a program, its race database must exist:

```bash
python scripts/run_single.py convul CVE-2016-1972 benchmarks/__results 600 2 3 8 0 10 500 0 0 race
```

| Program | Native binary | Instrumented binary |
|---|---|---|
| CVE-2009-3547 | `2009-3547_native` | `2009-3547` |
| CVE-2011-2183 | `2011-2183_native` | `2011-2183` |
| CVE-2013-1792 | `2013-1792_native` | `2013-1792` |
| CVE-2015-7550 | `2015-7550_native` | `2015-7550` |
| CVE-2016-1972 | `2016-1972_native` | `2016-1972` |
| CVE-2016-1973 | `2016-1973_native` | `2016-1973` |
| CVE-2016-7911 | `2016-7911_native` | `2016-7911` |
| CVE-2016-9806 | `2016-9806_native` | `2016-9806` |
| CVE-2017-15265 | `2017-15265_native` | `2017-15265` |
| CVE-2017-6346 | `2017-6346_native` | `2017-6346` |

**Exclusion rules** (the paper does not define them; ours are listed in
[`docs/deviations.md`](docs/deviations.md) and every
excluded run is kept in the logs):

- a native run that crashes (exit 139) — the race bug firing by itself — is
  excluded and re-run until at least 3 valid runs are collected
  ([`logs_rq3/native/native_8core.log`](logs_rq3/native/native_8core.log)
  records every attempt, valid or not);
- a PERIOD run killed before its first schedule is excluded without a
  re-run: CVE-2017-6346 run 1 died in the ASan dry run before exploring any
  schedule, so this program is scored on 2 valid runs
  (`status=excluded: 0 schedules` in
  [`results/rq3/rq3_period_runs.csv`](results/rq3/rq3_period_runs.csv));
  every other CVE program has 3 valid runs;
- one PCT round of CVE-2016-1973 (VM-B) hung on a single schedule for over
  30 minutes while the same schedule completes in 11 s in the other rounds
  (a Pin fluke); the round is kept in the logs and the inflated PCT row of
  CVE-2016-1973 (776 ± 147) reflects it;
- per-run timeouts: 60 s (native), 360 s per bound (PB/DB), 1800 s (PCT and
  PERIOD). A `TIMEOUT OCCURRED` run counts toward the aggregate — truncation
  by budget is the paper's own semantics, not a fault.

### Expected output

Raw per-run logs (native, VM-A):

```
[2026-11-30 09:37:17] CVE-2015-7550 native x3 valid (8 vCPU)
  att1 valid1: exit=0 time=1.304925914 s
  att2 valid2: exit=0 time=.753281084 s
  att3 valid3: exit=0 time=.386817758 s
```

PERIOD per-run bookkeeping (one row per run, extracted from the raw logs in
[`logs_rq3/cve/`](logs_rq3/cve/) and
[`logs_rq3/sct/`](logs_rq3/sct/);
[`results/rq3/rq3_period_runs.csv`](results/rq3/rq3_period_runs.csv)):

```
suite,program,run,status,schedules,period_round_total,tool_time_s,per_schedule_ms,slowdown_x,errors_found,timeout_interleavings,bug_depth
cve-d5,CVE-2015-7550,1,valid,14,14,1.85391,132.4221,8.43,6,0,5
cve-d5,CVE-2017-6346,1,excluded: 0 schedules,0,0,,,,,,5
sct-d3,twostage_20,1,valid,10000,10001,2357.32809,235.7328,27.15,548,1,3
```

Baselines (VM-B), one gz per (program, method, bound, round) under
[`logs_rq3/baselines/`](logs_rq3/baselines/), key lines
`finished execution <N>` and `execution time: <T>`:

```
2026-12-01-19-47-11--convul--CVE-2016-1973--pct--5,0,0--.txt.gz
2026-12-01-17-35-22--convul--CVE-2016-1972--pb--0--.txt.gz
```

The slowdown of one run is the per-schedule time (total tool time ÷ total
executions of the run) divided by the native median of the same VM. All
tables are regenerated from the raw logs by:

```bash
python3 scripts/rq3/analyze_rq3_fig7.py
```

which writes [`results/rq3/rq3_summary_cve.csv`](results/rq3/rq3_summary_cve.csv),
[`results/rq3/rq3_summary_sct.csv`](results/rq3/rq3_summary_sct.csv),
[`results/rq3/rq3_period_runs.csv`](results/rq3/rq3_period_runs.csv),
[`results/rq3/rq3_baseline_files.csv`](results/rq3/rq3_baseline_files.csv),
[`results/rq3/rq3_stats.txt`](results/rq3/rq3_stats.txt), the paper
comparison values
[`results/rq3/paper_fig7_estimates.csv`](results/rq3/paper_fig7_estimates.csv)
(pixel-measured from a 300 dpi Fig. 7) and the figures
[`results/rq3/rq3_slowdown_cve.png`](results/rq3/rq3_slowdown_cve.png) /
[`results/rq3/rq3_slowdown_sct.png`](results/rq3/rq3_slowdown_sct.png).

### Results

**CVE benchmark** (slowdown ×, mean ± std over 3 runs):

| Program | Native ms | PERIOD | Paper | IPB | IDB | PCT |
|---|---|---|---|---|---|---|
| CVE-2009-3547 | 21.7 | 7.0 ± 0.2 | ≈3.4 | 366 ± 41 | 361 ± 119 | 259 ± 80 |
| CVE-2011-2183 | 12.9 | 5.3 ± 0.2 | ≈8.6 | 593 ± 75 | 608 ± 49 | 598 ± 33 |
| CVE-2013-1792 | 10.5 | 4.4 ± 0.5 | ≈30 | 800 ± 73 | 670 ± 117 | 796 ± 53 |
| CVE-2015-7550 | 15.7 | 8.5 ± 0.1 | ≈14.7 | 678 ± 52 | 533 ± 129 | 585 ± 16 |
| CVE-2016-1972 | 13.7 | 3.2 ± 0.2 | ≈27.6 | 221 ± 13 | 214 ± 8 | 233 ± 6 |
| CVE-2016-1973 | 15.4 | 5.3 ± 0.4 | ≈18.1 | 351 ± 141 | 339 ± 127 | 776 ± 147 |
| CVE-2016-7911 | 10.3 | 11.9 ± 0.2 | ≈1.5 | 422 ± 75 | 381 ± 60 | 375 ± 73 |
| CVE-2016-9806 | 11.1 | 4.4 ± 0.3 | ≈18.1 | 941 ± 88 | 918 ± 79 | 919 ± 64 |
| CVE-2017-15265 | 8.4 | 4.6 ± 0.3 | ≈29.3 | 1096 ± 82 | 1078 ± 58 | 1082 ± 23 |
| CVE-2017-6346 | 17.4 | 7.4 ± 0.5 | ≈6.9 | 536 ± 69 | 595 ± 22 | 566 ± 20 |

**SCTBench** (PERIOD `-d 3 -f 10000`; baseline data missing for
reorder_50/100 — the VM-B driver was stopped before reaching them — and
reorder_20 has a single valid round):

| Program | Native ms | PERIOD | IPB | IDB | PCT |
|---|---|---|---|---|---|
| twostage (3 thr) | 5.1 | 10.1 ± 2.0 | 764 ± 111 | 905 ± 63 | 743 ± 36 |
| twostage_20 (21) | 8.7 | 29.2 ± 7.1 | 513 ± 53 | 572 ± 85 | 542 ± 56 |
| twostage_50 (51) | 14.7 | 9.8 ± 1.1 | 400 ± 29 | 418 ± 4 | 363 ± 32 |
| twostage_100 (101) | 21.1 | 12.6 ± 2.5 | 344 ± 17 | 341 ± 14 | 337 ± 8 |
| reorder_5 (6) | 5.8 | 9.3 ± 1.4 | 631 ± 79 | 628 ± 40 | 610 ± 14 |
| reorder_10 (11) | 5.9 | 13.3 ± 1.8 | 748 ± 175 | 753 ± 80 | 783 ± 14 |
| reorder_20 (21) | 8.5 | 20.4 ± 7.6 | 613 (1 rep) | 517 (1 rep) | — |
| reorder_50 (51) | 11.5 | 16.9 ± 4.6 | — | — | — |
| reorder_100 (101) | 24.7 | 9.6 ± 0.8 | — | — | — |

**Verdicts.** PERIOD: 3.2–11.9× on the CVE benchmark and 9.3–29.2× on
SCTBench — **all 19 programs inside the claimed 2–30× band** (10/10 and 9/9),
so the PERIOD-vs-native part of the claim is **supported**. IPB/IDB/PCT:
**214–1096×** across all programs, one to two orders of magnitude above
PERIOD everywhere, so the *ordering* half of the claim (baselines ≫ PERIOD,
paper 10–500×) is **supported**; the top of our baseline envelope is ~2×
above the paper's 500× ceiling (CVE-2017-15265 ≈ 1096×), which we attribute
to the Pin startup cost amortized over few schedules and the VM environment
(see deviations). The three baselines agree within < 2× of each other on
every program, as in the paper. Baseline slowdown falls as thread count
rises (twostage_100 ≈ 340× vs twostage ≈ 800×), matching the paper's
Fig. 7 pattern.

Full discrepancy analysis:
[`docs/deviations.md`](docs/deviations.md).

### Runtime

- `build_native.sh`: a few seconds for all 10 programs.
- `time_native.sh`: seconds per program; `run_d5_all.sh`: about 90 minutes
  for all 10 CVEs (3 runs each).
- `run_sct_v4_resume.sh`: a few hours for 9 SCT programs plus native.
- VM-B baseline driver: roughly 30 min per (method, round) budget; the full
  19-program matrix took about six days of mostly unattended wall-clock time.
- `analyze_rq3_fig7.py`: seconds.

All raw logs: [`logs_rq3/`](logs_rq3/) (final round).



## 7. Extension — CPU core count (claim 2)

We re-ran two of the SCTBench programs with a different number of CPU cores,
keeping everything else unchanged. The original runs used 8 cores; we repeated
`Inspect.qsort_mt` and `Inspect.boundedBuffer` on 2 and 4 cores with the same
command line (`-y -d 3 -f 10000`, three runs per setting) and the same steps.


The per-run measurements are in
[`results/extension/cores.csv`](results/extension/cores.csv), and the analysis is
written up in [`claim2extension.md`](claim2extension.md).


## Reproduction basis

- Upstream artifact: <https://github.com/wcventure/PERIOD>, used unmodified through the
  pinned image `wcventure/period:stable`
  (digest `sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc`).
  Nothing under `tool/` or `evaluation/` inside the image was modified.
- Starting commit of this repository: `3eb47f1` (Initial commit, 2026-10-23).
- Files added by us (everything else is upstream): `scripts/`, `results/`, `logs/`,
  `docs/`, `INSTALL.md`, `TEST.md`, `claim2cve.md`, `sctinspect.md`,
  `claim2extension.md`, and the results sections of `README.md`.
