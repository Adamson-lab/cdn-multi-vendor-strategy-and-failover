# Provider Terraform Modules

Covers `infra/modules/cdn-primary-routing`, `infra/modules/cdn-secondary-routing`, and `infra/modules/cdn-tertiary-routing`.

## Reference

- CDN failover profiles live in `failover-profiles/*.yaml` and follow `schema/cdn_failover_rule.schema.json`.
- Defaults live in `config/cdn_failover_defaults.json`.
- Run `PYTHONPATH=src python3 -m cdnctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
