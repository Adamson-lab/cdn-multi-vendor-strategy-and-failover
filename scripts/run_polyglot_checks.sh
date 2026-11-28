#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"

python3 -m cdnctl.cli validate
python3 -m cdnctl.cli compile
python3 scripts/doctor.py
python3 -m unittest discover -s tests -p "test_*.py" -v

if command -v go >/dev/null 2>&1; then
  go run src/go_steer/steer.go 70 3
fi
if command -v rustc >/dev/null 2>&1; then
  rustc src/rust_probe/probe.rs -o /tmp/cdn_rust_probe && /tmp/cdn_rust_probe 45 3 && rm -f /tmp/cdn_rust_probe
fi
if command -v npx >/dev/null 2>&1; then
  npx --yes tsx src/ts_telemetry/telemetry.ts cdn-rt-001 cdn-primary 70 || node --experimental-strip-types src/ts_telemetry/telemetry.ts cdn-rt-001 cdn-primary 70 || true
fi
