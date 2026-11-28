# Contributing

1. Add or update CDN failover profiles under `failover-profiles/*.yaml`.
2. Ensure all required keys and weight/health-threshold/enum/boolean rules match `schema/cdn_failover_rule.schema.json`.
3. Run `PYTHONPATH=src python3 -m cdnctl.cli validate`, `PYTHONPATH=src python3 -m cdnctl.cli compile`, and `python3 -m unittest discover -s tests -p "test_*.py" -v` before opening a pull request.
