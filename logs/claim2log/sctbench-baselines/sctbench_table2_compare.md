# SCTBench baselines vs paper Table 2

Runs: 12.04 VM (kernel 3.13), 8 vCPU, SCTBench `run_many.py`, `-limit 10000 -tl 3600`, three repetitions per method. `b0-b3` sums delay bounds 0..3 (the bug depth fixed by the paper); `all` includes every bound the harness walked to.

## qsort_mt

| method | paper (1st / scheds / buggy) | ours, b0-b3 (rep1/rep2/rep3) | ours, all bounds |
|---|---|---|---|
| Period | 27 / 8643 / 135 | 27 / 10073 / 142 | same (paper depth d=3) |
| IPB | 33 / L / 365 | 21/33/33 / 12288/11155/11155 / 465/365/365 | 21/33/33 / 12288/21155/21155 / 465/635/635 |
| IDB | 20 / 3882 / 158 | 20 / 3879 / 158 | 20 / 13879 / 418 |
| DFS | % / L / 0 | % / 10000 / 0 | % / 10000 / 0 |

## deadlock01_bad

| method | paper (1st / scheds / buggy) | ours, b0-b3 (rep1/rep2/rep3) | ours, all bounds |
|---|---|---|---|
| Period | 3 / 14 / 6 | 3 / 14 / 6 | same (paper depth d=3) |
| IPB | 11 / 81 / 8 | 11 / 81 / 8 | 11 / 127 / 11 |
| IDB | 8 / 65 / 6 | 8 / 65 / 6 | 8 / 111 / 9 |
| DFS | 10 / 46 / 3 | 10 / 46 / 3 | 10 / 46 / 3 |

## Notes

- qsort_mt IPB rep1 differs from rep2/3: its bound-3 search space was larger than 10 000, so the run stopped at the limit (10 000 execs, 365 buggy); rep2/3 exhausted bound 3 at 9 946 execs and the harness walked on to bound 4.
- qsort_mt DFS found no bug in any repetition: 10 000 schedules, limit reached, 0 buggy - the paper prints the same (`%` / L / 0).
- deadlock01_bad is fully deterministic here: both PD and DD runs repeat bit for bit.

## Figure

`results/sctbench/baselines_compare.png` -- three panels per program: schedules to the first bug, schedules explored, buggy schedules found. Bars are the mean of three runs; whiskers span the runs.

