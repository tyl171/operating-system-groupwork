# Third-party components

This repository is a reproduction of the ICSE 2022 paper "Controlled Concurrency
Testing via Periodical Scheduling". It does not vendor the upstream source: the
benchmarks and the tool are executed from the official Docker image
`wcventure/period:stable`
(digest `sha256:8f47d8b9148f2db579627842026e722d0f205ddeab13e70ee41a8df3dbd59fbc`),
unmodified. The components below are used through that image.

## PERIOD

- Project: PERIOD — Controlled Concurrency Testing via Periodical Scheduling
- Authors: Cheng Wen, Mengda He, Bohao Wu, Zhiwu Xu, Shengchao Qin (ICSE 2022)
- Upstream: https://github.com/wcventure/PERIOD
- License: MIT, Copyright (c) 2022 Cheng Wen
- Used for: the tool under test — the periodical scheduler, the driver
  `tool/DBDS/run_PDS.py`, the static analysis and instrumentation toolchain, and
  the per-program `build.sh` / `cleanDIR.sh` harness.

## SCTBench

- Project: SCTBench — C/C++ pthread benchmarks for evaluating concurrency testing
  techniques (TOPC 2016)
- Upstream: https://github.com/mc-imperial/sctbench
- License: MIT
- Used for: the SCTBench programs evaluated here, taken from
  `evaluation/Inspect_benchmarks/` and `evaluation/CS/` inside the image —
  specifically `Inspect.qsort_mt`, `Inspect.boundedBuffer` and `CS.deadlock01`.

## ConVul

- Project: ConVul — Detecting Concurrency Memory Corruption Vulnerabilities
  (ESEC/FSE 2019)
- Upstream: https://github.com/mryancai/ConVul
- License: MIT
- Used for: the ten CVE programs of `evaluation/ConVul-CVE-Benchmarks/` inside the
  image, which reproduce Table 1 of the paper.

## MIT license text

The three projects above are distributed under the MIT license:
