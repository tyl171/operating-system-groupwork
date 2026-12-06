#!/bin/bash
# Re-measure all 10 CVEs with bug depth 5 (paper's original CVE setting).
# Same methodology as run_period.sh; logs go to /results/RQ3_d5/<CVE>/.
ROOT=/workdir/PERIOD
BASE=$ROOT/evaluation/ConVul-CVE-Benchmarks
OUT=/results/RQ3_d5
REPS=3
mkdir -p $OUT
LOG=$OUT/d5_runs.log

for CVE in CVE-2009-3547 CVE-2011-2183 CVE-2013-1792 CVE-2015-7550 CVE-2016-1972 CVE-2016-1973 CVE-2016-7911 CVE-2016-9806 CVE-2017-15265 CVE-2017-6346; do
  BIN=${CVE#CVE-}
  export Con_PATH=$BASE/$CVE/ConConfig.$BIN
  cd $BASE/$CVE
  mkdir -p $OUT/$CVE
  echo "[$(date '+%F %T')] d5 run: $CVE / $BIN, reps=$REPS" | tee -a $LOG
  for i in $(seq 1 $REPS); do
    S=$(date +%s.%N)
    timeout 3600 $ROOT/tool/DBDS/run_PDS.py -y -d 5 ./$BIN > $OUT/$CVE/d5_run${i}.log 2>&1
    E=$(date +%s.%N)
    T=$(echo "$E - $S" | bc)
    TESTS=$(sed 's/\x1b\[[0-9;]*m//g' $OUT/$CVE/d5_run${i}.log | grep -cE '^[[:space:]]*test [0-9]+:')
    ERRS=$(grep -c "Error Found" $OUT/$CVE/d5_run${i}.log)
    echo "run$i: wall=$T s, schedules=$TESTS, bugs_found=$ERRS" | tee -a $LOG
  done
  echo "---" | tee -a $LOG
done
echo "[$(date '+%F %T')] ALL DONE" | tee -a $LOG
