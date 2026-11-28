from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cdnctl.cli import (
    compile_cdn_rules,
    evaluate_failover_posture,
    parse_cdn_yaml,
    run_validate,
    validate_cdn_rule,
)
from ledger.cdn_chain import CdnAuditLedger
from scripts.doctor import run_doctor


class TestCdnMultiVendorFailover(unittest.TestCase):
    def test_validate_and_reject_invalid_rules(self) -> None:
        valid = {
            "route_id": "cdn-test-001",
            "provider": "cdn-primary",
            "weight": 80,
            "mode": "ACTIVE_PRIMARY",
            "strategy": "WEIGHTED_DNS",
            "health_threshold": 3,
            "origin_shield": True,
            "auto_failover": True,
            "owner_team": "edge-net",
        }
        ok, errs = validate_cdn_rule(valid)
        self.assertTrue(ok, errs)
        self.assertEqual(
            evaluate_failover_posture(valid),
            ["auto_failover", "origin_shield", "majority_weight"],
        )

        bad = {
            "route_id": "x",
            "provider": "unknown-cdn",
            "weight": 150,
            "mode": "BAD_MODE",
            "strategy": "BAD_STRAT",
            "health_threshold": 99,
            "origin_shield": "yes",
            "auto_failover": 1,
            "owner_team": "a",
        }
        bad_ok, bad_errs = validate_cdn_rule(bad)
        self.assertFalse(bad_ok)
        self.assertGreaterEqual(len(bad_errs), 7)

    def test_compile_and_cdn_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "failover-profiles").mkdir()
            (root / "failover-profiles" / "sample-route.yaml").write_text(
                "route_id: cdn-sample-001\n"
                "provider: cdn-secondary\n"
                "weight: 60\n"
                "mode: WARM_STANDBY\n"
                "strategy: HEALTH_CIRCUIT\n"
                "health_threshold: 4\n"
                "origin_shield: true\n"
                "auto_failover: true\n"
                "owner_team: edge-net\n",
                encoding="utf-8",
            )
            summary = compile_cdn_rules(root)
            self.assertEqual(summary["compiled_count"], 1)
            self.assertTrue(summary["chain_valid"])
            self.assertTrue((root / summary["rules"][0]["rule_json"]).exists())
            self.assertTrue((root / summary["matrix_csv"]).exists())

    def test_doctor_and_validate_on_repo(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(run_doctor(root), 0)
        self.assertEqual(run_validate(root), 0)

    def test_yaml_parser_and_ledger_tamper_detection(self) -> None:
        parsed = parse_cdn_yaml("auto_failover: true\nweight: 70\nprovider: cdn-primary\n")
        self.assertEqual(parsed, {"auto_failover": True, "weight": 70, "provider": "cdn-primary"})

        ledger = CdnAuditLedger()
        ledger.append("add_route", {"route_id": "r1"})
        ledger.append("compile_route", {"route_id": "r2"})
        self.assertTrue(ledger.verify()[0])

        # Mutate first entry hash to verify chain tamper detection.
        ledger._entries[0] = ledger._entries[0].__class__(
            seq=1,
            prev_hash="0" * 64,
            operation="add_route",
            payload_json='{"route_id":"r1"}',
            entry_hash="b" * 64,
        )
        ok, _ = ledger.verify()
        self.assertFalse(ok)

    def test_bench_cdn_validation(self) -> None:
        sample = {
            "route_id": "cdn-bench-001",
            "provider": "cdn-tertiary",
            "weight": 10,
            "mode": "FAILOVER_ACTIVE",
            "strategy": "EDGE_WORKER_SPLIT",
            "health_threshold": 2,
            "origin_shield": False,
            "auto_failover": True,
            "owner_team": "core-net",
        }
        iters = 2000
        t0 = time.perf_counter()
        for _ in range(iters):
            ok, _ = validate_cdn_rule(sample)
            self.assertTrue(ok)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        print(f"BENCH validate_cdn_rule ({iters} ops): {elapsed_ms:.2f} ms ({(elapsed_ms / iters) * 1000:.2f} us/op)")


if __name__ == "__main__":
    unittest.main()
