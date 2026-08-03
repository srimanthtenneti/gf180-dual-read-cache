#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
RUN="$HERE/run_way_array_functional.py"

"$PYTHON" -m py_compile "$RUN"

# Exhaustive nominal write/read coverage of all 5,056 storage locations.
"$PYTHON" "$RUN" --mode exhaustive --corner tt_25_3v3 --load-ff 40

# Boundary-row PVT and read-bitline-load brackets on both ports.
"$PYTHON" "$RUN" --mode smoke --corner tt_25_3v3 --load-ff 20
"$PYTHON" "$RUN" --mode smoke --corner tt_25_3v3 --load-ff 40
"$PYTHON" "$RUN" --mode smoke --corner tt_25_3v3 --load-ff 80
"$PYTHON" "$RUN" --mode smoke --corner ss_m25_3v0 --load-ff 40
"$PYTHON" "$RUN" --mode smoke --corner ss_m25_3v3 --load-ff 40
"$PYTHON" "$RUN" --mode smoke --corner ff_125_3v6 --load-ff 40

# Same-row dual-port read disturb and delayed hold/read checks.
"$PYTHON" "$RUN" --mode disturb --corner tt_25_3v3 --load-ff 40
"$PYTHON" "$RUN" --mode hold --corner tt_25_3v3 --load-ff 40

echo "All way-array functional cases passed."

