#!/bin/bash
# Prove that the checks can fail. Break the data in two ways and expect a test to stop each one.
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/broken && cp data/*.csv data/tr_oth.parquet data/broken/
export BANK_DB=broken.duckdb
check() {   # $1 = what was broken, $2 = test that has to fail, $3 = select over the good file
  python -c "import duckdb,sys; duckdb.connect().execute('copy (' + sys.argv[1] + \") to 'data/broken/tr_cre.parquet' (compression zstd)\")" "$3"
  dbt build --profiles-dir . --exclude resource_type:test resource_type:unit_test --vars '{data_dir: data/broken}' > /dev/null || exit 1
  if dbt test --profiles-dir . --select "$2" --vars '{data_dir: data/broken}'; then echo "PROBLEM: $2 passed although $1"; exit 1; fi
  echo "OK: $2 fails when $1"
}
SRC="read_parquet('data/tr_cre.parquet')"
check "1% of the rows are repeated" portfolios_add_up "from $SRC union all from $SRC where hash(lei, period, item, exposure, perf_status) % 100 = 0"
check "the codes for stage 2 and non-performing are swapped" matches_eba_dashboard \
  "select * replace (case perf_status when 2 then 12 when 12 then 2 else perf_status end as perf_status) from $SRC"
rm -rf data/broken broken.duckdb
