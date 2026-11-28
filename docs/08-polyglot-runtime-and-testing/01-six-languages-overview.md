# Six Programming Languages Overview

Covers Python (`cdnctl`, `doctor`, `ledger`, `tests`), Go (`src/go_steer/steer.go`), Rust (`src/rust_probe/probe.rs`), TypeScript (`src/ts_telemetry/telemetry.ts`), PowerShell (`scripts/verify_cdn_windows.ps1`), and Bash (`scripts/run_polyglot_checks.sh`).

## Reference

- CDN failover profiles live in `failover-profiles/*.yaml` and follow `schema/cdn_failover_rule.schema.json`.
- Defaults live in `config/cdn_failover_defaults.json`.
- Run `PYTHONPATH=src python3 -m cdnctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
