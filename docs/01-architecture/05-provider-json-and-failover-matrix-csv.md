# Provider JSON and Failover Matrix CSV Outputs

Shows how `compile_cdn_rules` writes `generated/<provider>/*.json` and `generated/unified-reports/cdn-failover-matrix.csv`.

## Reference

- CDN failover profiles live in `failover-profiles/*.yaml` and follow `schema/cdn_failover_rule.schema.json`.
- Defaults live in `config/cdn_failover_defaults.json`.
- Run `PYTHONPATH=src python3 -m cdnctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
