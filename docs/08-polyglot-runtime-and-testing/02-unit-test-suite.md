# Unit Test Suite

Covers `validate_cdn_rule`, `evaluate_failover_posture`, `compile_cdn_rules`, `CdnAuditLedger`, and `run_doctor` in `tests/test_cdnctl.py`.

## Reference

- CDN failover profiles live in `failover-profiles/*.yaml` and follow `schema/cdn_failover_rule.schema.json`.
- Defaults live in `config/cdn_failover_defaults.json`.
- Run `PYTHONPATH=src python3 -m cdnctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
