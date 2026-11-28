# Audit Ledger Tamper Detection

Shows how `CdnAuditLedger.verify()` catches sequence gaps, broken links, or altered hashes.

## Reference

- CDN failover profiles live in `failover-profiles/*.yaml` and follow `schema/cdn_failover_rule.schema.json`.
- Defaults live in `config/cdn_failover_defaults.json`.
- Run `PYTHONPATH=src python3 -m cdnctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
