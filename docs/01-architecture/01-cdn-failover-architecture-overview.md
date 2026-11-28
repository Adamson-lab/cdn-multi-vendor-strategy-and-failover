# CDN Failover Architecture Overview

Explains multi-vendor CDN failover rules across `cdn-primary`, `cdn-secondary`, and `cdn-tertiary` in `failover-profiles/*.yaml`.

## Reference

- CDN failover profiles live in `failover-profiles/*.yaml` and follow `schema/cdn_failover_rule.schema.json`.
- Defaults live in `config/cdn_failover_defaults.json`.
- Run `PYTHONPATH=src python3 -m cdnctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
