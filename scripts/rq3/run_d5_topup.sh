#!/bin/bash
# Top-up invalid d5 runs (schedules=0) to reach 3 valid runs per protocol.
ROOT=/workdir/PERIOD
BASE=$ROOT/evaluation/ConVul-CVE-Benchmarks
OUT=/results/RQ3_d5
LOG=$OUT/d5_topup.log

do_run () {
  local CVE=$1 BIN=$2 IDX=$3
  export Con_PATH=$BASE/$CVE/ConConfig.$BIN
  cd $BASE/$CVE
  local S=$(date +%s.%N)
  timeout 3600 $ROOT/tool/DBDS/run_PDS.py -y -d 5 ./$BIN > $OUT/$CVE/d5_run${IDX}.log 2>&1
  local E=$(date +%s.%N)
  local T=$(echo "$E - $S" | bc)
  local TESTS=$(sed 's/\x1b\[[0-9;]*m//g' $OUT/$CVE/d5_run${IDX}.log | grep -cE '^[[:space:]]*test [0-9]+:')
  local ERRS=$(grep -c "Error Found" $OUT/$CVE/d5_run${IDX}.log)
  echo "$CVE run$IDX: wall=$T s, schedules=$TESTS, bugs_found=$ERRS" | tee -a $LOG
}

echo "[$(date '+%F %T')] topup start" | tee -a $LOG
do_run CVE-2016-7911 2016-7911 4
do_run CVE-2017-6346 2017-6346 4
do_run CVE-2017-6346 2017-6346 5
echo "[$(date '+%F %T')] topup done" | tee -a $LOG
