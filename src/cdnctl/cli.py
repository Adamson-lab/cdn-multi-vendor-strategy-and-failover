import argparse
import csv
import json
from pathlib import Path
import sys
from typing import Any

from ledger.cdn_chain import CdnAuditLedger

ALLOWED_PROVIDERS = {"cdn-primary", "cdn-secondary", "cdn-tertiary"}
ALLOWED_MODES = {"ACTIVE_PRIMARY", "WARM_STANDBY", "FAILOVER_ACTIVE"}
ALLOWED_STRATEGIES = {"WEIGHTED_DNS", "ANYCAST_BGP", "EDGE_WORKER_SPLIT", "HEALTH_CIRCUIT"}
REQUIRED_KEYS = {
    "route_id",
    "provider",
    "weight",
    "mode",
    "strategy",
    "health_threshold",
    "origin_shield",
    "auto_failover",
    "owner_team",
}


def parse_cdn_yaml(text: str) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if val.lower() == "true":
            parsed[key] = True
        elif val.lower() == "false":
            parsed[key] = False
        else:
            try:
                parsed[key] = int(val)
            except ValueError:
                parsed[key] = val
    return parsed


def validate_cdn_rule(rule: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    missing = sorted(REQUIRED_KEYS - set(rule.keys()))
    if missing:
        errors.append(f"missing required keys: {', '.join(missing)}")
        return False, errors

    extra = sorted(set(rule.keys()) - REQUIRED_KEYS)
    if extra:
        errors.append(f"unexpected keys: {', '.join(extra)}")

    if len(str(rule["route_id"])) < 4:
        errors.append("route_id must be at least 4 characters")

    provider = str(rule["provider"])
    if provider not in ALLOWED_PROVIDERS:
        errors.append(f"unsupported provider: {provider}")

    weight = rule["weight"]
    if type(weight) is not int or weight < 0 or weight > 100:
        errors.append("weight must be an integer between 0 and 100")

    mode = str(rule["mode"])
    if mode not in ALLOWED_MODES:
        errors.append(f"unsupported mode: {mode}")

    strategy = str(rule["strategy"])
    if strategy not in ALLOWED_STRATEGIES:
        errors.append(f"unsupported strategy: {strategy}")

    ht = rule["health_threshold"]
    if type(ht) is not int or ht < 1 or ht > 10:
        errors.append("health_threshold must be an integer between 1 and 10")

    for flag_key in ("origin_shield", "auto_failover"):
        if type(rule[flag_key]) is not bool:
            errors.append(f"{flag_key} must be a boolean")

    if len(str(rule["owner_team"])) < 2:
        errors.append("owner_team must be at least 2 characters")

    return (len(errors) == 0), errors


def evaluate_failover_posture(rule: dict[str, Any]) -> list[str]:
    tags: list[str] = []
    if rule.get("auto_failover") is True:
        tags.append("auto_failover")
    else:
        tags.append("manual_failover")
    if rule.get("origin_shield") is True:
        tags.append("origin_shield")
    weight = rule.get("weight", 0)
    if type(weight) is int and weight >= 50:
        tags.append("majority_weight")
    return tags


def load_cdn_rules(rule_dir: Path) -> list[tuple[str, dict[str, Any]]]:
    items: list[tuple[str, dict[str, Any]]] = []
    for p in sorted(rule_dir.glob("*.yaml")):
        items.append((p.stem, parse_cdn_yaml(p.read_text(encoding="utf-8"))))
    return items


def compile_cdn_rules(root: Path) -> dict[str, Any]:
    rule_dir = root / "failover-profiles"
    gen_dir = root / "generated"
    unified_dir = gen_dir / "unified-reports"
    unified_dir.mkdir(parents=True, exist_ok=True)

    items = load_cdn_rules(rule_dir)
    if not items:
        raise ValueError("no CDN failover YAML files found in failover-profiles/")

    for name, rule in items:
        ok, errs = validate_cdn_rule(rule)
        if not ok:
            raise ValueError(f"CDN rule {name} invalid: {'; '.join(errs)}")

    ledger = CdnAuditLedger()
    compiled: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []

    for name, rule in items:
        provider = rule["provider"]
        prov_dir = gen_dir / provider
        prov_dir.mkdir(parents=True, exist_ok=True)

        posture = evaluate_failover_posture(rule)
        payload = {
            "route_id": rule["route_id"],
            "provider": rule["provider"],
            "weight": rule["weight"],
            "mode": rule["mode"],
            "strategy": rule["strategy"],
            "health_threshold": rule["health_threshold"],
            "origin_shield": rule["origin_shield"],
            "auto_failover": rule["auto_failover"],
            "owner_team": rule["owner_team"],
            "posture_tags": posture,
        }
        rows.append(payload)

        out_path = prov_dir / f"{name}.json"
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        entry = ledger.append("compiled_cdn_rule", payload)
        compiled.append({
            "name": name,
            "rule_json": str(out_path.relative_to(root)),
            "posture_tags": posture,
            "hash": entry.entry_hash,
        })

    csv_path = unified_dir / "cdn-failover-matrix.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "route_id",
            "provider",
            "weight",
            "mode",
            "strategy",
            "health_threshold",
            "origin_shield",
            "auto_failover",
            "owner_team",
            "posture_tags",
        ])
        for row in rows:
            writer.writerow([
                row["route_id"],
                row["provider"],
                row["weight"],
                row["mode"],
                row["strategy"],
                row["health_threshold"],
                row["origin_shield"],
                row["auto_failover"],
                row["owner_team"],
                "|".join(row["posture_tags"]),
            ])

    chain_ok, _ = ledger.verify()
    return {
        "compiled_count": len(compiled),
        "chain_valid": chain_ok,
        "matrix_csv": str(csv_path.relative_to(root)),
        "rules": compiled,
    }


def run_validate(root: Path) -> int:
    items = load_cdn_rules(root / "failover-profiles")
    if not items:
        print("x no CDN failover YAML files found in failover-profiles/")
        return 1
    failed = 0
    for name, rule in items:
        ok, errs = validate_cdn_rule(rule)
        if ok:
            posture = evaluate_failover_posture(rule)
            tag_str = ",".join(posture)
            print(
                f"ok {name}: {rule['route_id']} provider={rule['provider']} weight={rule['weight']} "
                f"mode={rule['mode']} strategy={rule['strategy']} ht={rule['health_threshold']} posture={tag_str}"
            )
        else:
            failed += 1
            print(f"x {name}: {'; '.join(errs)}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cdnctl")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("compile")
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parents[2]
    if args.cmd == "validate":
        return run_validate(root)
    if args.cmd == "compile":
        try:
            summary = compile_cdn_rules(root)
        except ValueError as exc:
            print(f"x {exc}")
            return 1
        print(json.dumps(summary, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
