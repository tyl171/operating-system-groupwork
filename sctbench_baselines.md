Claim 2, baselines — Period against SCTBench's own algorithms

`sctinspect.md` compares our PERIOD runs with the Period column of Table 2. That
table also carries, for the same programs, what SCTBench's own controlled-
scheduling algorithms reach: IPB (iterative preemption bounding), IDB (iterative
delay bounding) and DFS. Those columns were the part of the claim we could not
check: the paper attributes them to SCTBench [1] and gives no instructions, the
image ships SCTBench without a baselines recipe, and `AdvancedUsage.md` only
documents the tool's own modes. This note fills the columns in for the two
programs we cover and compares them with Period.

![Period against IPB, IDB and DFS](results/sctbench/baselines_compare.png)

## Setup

SCTBench drives its algorithms by binary instrumentation through Intel PIN, and
its harness will not build on a kernel newer than 3.x. The PERIOD container runs
a 7.0 kernel, so the baselines cannot live in it. We added a second guest on the
same host: Ubuntu 12.04.5, kernel 3.13.0-32-generic, 8 vCPU, 16 GB. SCTBench is
cloned from `mc-imperial/sctbench` and built with its own scripts; the only
change to the guest is that apt points at `old-releases.ubuntu.com`.

Both programs are taken from the SCTBench tree, at the same depth the paper uses
for them (`d = 3`). The harness is driven from a list file holding one program so
that a run cannot wander off into the other benchmarks:

```
benchmarks/qsort_only.txt   inspect_benchmarks qsort_mt 3 81
benchmarks/dl_only.txt      concurrent-software-benchmarks deadlock01_bad 3 11
```

`run_many.py` first runs the race-detection phase and then the chosen mode. Each
method was run three times, once per repetition, with the paper's 10,000-schedule
budget:

```
run_many.py -mode pb  -limit 10000 -tl 3600 benchmarks/qsort_only.txt
run_many.py -mode db  -limit 10000 -tl 3600 benchmarks/qsort_only.txt
run_many.py -mode dfs -limit 10000 -tl 3600 benchmarks/qsort_only.txt
```

The `-tl 3600` matters. With SCTBench's default 300-second per-run timeout, the
qsort_mt DFS run is aborted at five minutes with a `TestTimeoutException` after
exactly 10,000 schedules, which looks like a finished run but is not; every run
reported here ended on its own, either with `NO MORE EXECUTIONS` (the space is
exhausted) or with `Hit schedule limit` (the budget is consumed).

What the three columns mean, and how they are counted:

- **schedules to the first bug** — index of the first execution that fails. For
  qsort_mt the failure is the program's own check `qsort_mt.c:649`, reached when
  the sorted list turns out unsorted (`Assertion` followed by signal 6, counted
  by the string `Assertion`). qsort_mt has no deadlocks, and its log also prints
  the CHESS "program deadlock" line whenever the process aborts, so that string
  is not a usable bug marker there.
- For deadlock01_bad the failure is `ERROR: [CHESS] program deadlock`, which the
  controller prints when the threads stop making progress without the process
  exiting. Counting `Assertion` on this program yields zero and is wrong.
- **schedules explored** and **buggy schedules** are summed over delay bounds
  0..3. `run_many.py` walks the bounds one at a time, restarting the budget at
  each bound, so a run is a short sequence of bound-sweeps rather than a single
  sweep; bounds 0..3 are the depth-3 setting, and the bounds above 3 (which PB
  reached in two of its three qsort runs and DB in all three) are outside the
  paper's setting and left out of the main comparison.

## Results

| program | method | first buggy schedule | schedules | buggy schedules |
|---|---|---|---|---|
| qsort_mt | **Period** | 27 (27 / 27 / 27) | 10,073 (10081 / 10064 / 10075) | 142 (141 / 137 / 148) |
| qsort_mt | IPB | 29 (21 / 33 / 33) | 11,533 (12288 / 11155 / 11155) | 398 (465 / 365 / 365) |
| qsort_mt | IDB | 20 (20 / 20 / 20) | 3,879 (3879 / 3879 / 3879) | 158 (158 / 158 / 158) |
| qsort_mt | DFS | no bug found | 10,000 | 0 |
| deadlock01_bad | **Period** | 3 | 14 | 6 |
| deadlock01_bad | IPB | 11 | 81 | 8 |
| deadlock01_bad | IDB | 8 | 65 | 6 |
| deadlock01_bad | DFS | 10 | 46 | 3 |

Means over three runs, with the individual runs in parentheses when they differ.
The Period rows are the runs described in `sctinspect.md`; the three baseline
rows are new.

## Reading the figure

On **deadlock01_bad** Period wins on all three panels. It reaches a deadlock on
schedule 3 against 8 (IDB), 10 (DFS) and 11 (IPB); it needs 14 schedules to do it
against 46 to 81; and it finds the same six buggy schedules as IDB while IPB
finds eight at six times the cost. This is the program where the paper's
advantage is visible without argument, and the whole schedule space is small
enough that all three runs of every method produce identical numbers.

On **qsort_mt** the picture is not a Period sweep, and the honest reading is that
it is mixed. IDB reaches the first failure earlier (20 against 27) and with 3,879
schedules against Period's 10,073. Period is ahead of IPB on first-failure
position and on cost, and IPB is the only method that finds more buggy schedules
than Period (398 against 142), which it buys with 15% more schedules and with the
widest spread of the four. So on this program Period sits in the middle on
detection volume and second on cost, and the claim that it dominates the
baselines on SCTBench is not what these two programs show.

DFS uses its whole 10,000-schedule budget on qsort_mt and never fails the
sortedness check, so panels (a) and (c) have no value for it. That is not a
defect of our run: the paper prints `%` in the DFS first-bug cell for this
program, which is its marker for "no bug found".

## Fidelity against Table 2

Four of the six baseline rows reproduce the paper's numbers exactly:
`deadlock01_bad` IPB 11 / 81 / 8, IDB 8 / 65 / 6, DFS 10 / 46 / 3, and
`qsort_mt` DFS `%` / L / 0. `qsort_mt` IDB matches on first bug and on buggy
schedules (20 and 158) and is three schedules short of the paper's 3,882 — a
difference of 0.08%. `qsort_mt` IPB matches the paper's 33 / 365 in repetitions 2
and 3 and departs from it in repetition 1 (21 / 465), where the run stopped at
the budget instead of exhausting bound 3.

The fact that the paper's numbers fall out of the same PB/DB/DFS harness we are
running is the strongest evidence in this write-up that our reproduction is
faithful: we did not tune anything to hit those cells, and the two small
programs are the ones where the whole space is enumerable.

## Why the repetitions disagree

The three repetitions are not three independent experiments, because
`run_single.sh` passes `-race_in ../run_race/race.db`: the race-detection phase
writes one database into `benchmarks/run_race/`, and every later phase reads it.
SCTBench's README states that the race-detection output is not deterministic, so
each method inherits a slightly different search space. This is what moves qsort
IPB between repetition 1 (bound 3 still had unexplored schedules at 10,000, so
the harness stopped at the budget) and repetitions 2 and 3 (bound 3 exhausted at
9,946 and the harness carried on to bound 4). It also explains an earlier run of
this experiment, not part of the data above, in which DFS reported 101 assertion
failures on qsort_mt and later repetitions reported none.

The practical consequence: reproducing these cells requires clearing
`benchmarks/run_race/` before each repetition, which the harness does not do.
We did not, and report the spread instead of hiding it.

## Caveats

- **The two harnesses pass different arguments.** SCTBench's own `run.sh` builds
  qsort_mt as `-n 32 -f 4 -h 2`, while PERIOD's transcript for the same program
  uses `-h 3`. Our Period numbers therefore come from a slightly different
  configuration than the baselines, and the comparison inherits that difference.
- **The units are not identical.** PERIOD counts the schedules it enumerates in
  one run. SCTBench's PB and DB modes restart the count at every bound, so the
  totals above are sums over four sweeps; they measure the same thing (a schedule
  executed) but not the same run structure.
- **Coverage.** Two of the 52 programs in `buggy.txt`, and three of the nine
  algorithms in the table (PCT, Random, Maple, Native and the rest are not run
  here). The paper uses ten repetitions per program; we use three.
- **Kernel vintage.** The baselines run on a 3.13 kernel because the harness
  requires it. The Period numbers run on the container's 7.0 kernel. Nothing in
  the comparison controls for that.

## Files

Run logs, one file per run, in
`logs/claim2log/sctbench-baselines/`:

- `qsort_IPB_run1.log`, `qsort_IDB_run1.log`, `qsort_DFS_run1.log` and the same
  for runs 2 and 3; `deadlock_IPB_run1..3.log`, `deadlock_IDB_run1..3.log`,
  `deadlock_DFS_run1..3.log`
- `qsort_batch.log`, `deadlock_batch.log` — the driver logs of the two batches
- `sctbench_baselines.csv` — one row per run with all three metrics
- `sctbench_table2_compare.md` — the same numbers against the paper's table

Each log carries a three-line header (program, method, repetition, command,
machine) and concatenates the delay bounds in order, separated by
`# ===== delay bound N =====`.

## Runtime

On the 8 vCPU guest, one qsort_mt repetition of a method takes 37 minutes (IPB,
when bound 3 hits the budget), 42 minutes (IDB) or 30 minutes (DFS); the IPB
repetitions that continue into bound 4 take 64 minutes. Nine repetitions of
qsort_mt took 6 hours 23 minutes of wall time in total. deadlock01_bad is two
orders of magnitude smaller: all nine repetitions of the three methods, race
phase included, took 2 minutes 16 seconds.

