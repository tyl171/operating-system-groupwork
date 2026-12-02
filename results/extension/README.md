# Core-count sweep

Data and figure for the extension experiment: the same two SCTBench programs run on a
2-, 4- and 8-core virtual machine, three runs each, with the schedule budget fixed at
10 000.

- `cores.csv` - one row per run: errors, timeouts, schedules explored, dry-run runtime,
  wall time and the log file each number comes from.
- `cores.png` - four panels (buggy interleavings, schedules, dry-run runtime, wall time)
  with the individual runs and the means.

The writeup, including the interpretation and the caveats, is in
[`../../claim2extension.md`](../../claim2extension.md).
