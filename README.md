# CDN Multi-Vendor Strategy and Failover

Multi-vendor CDN failover rule validation across `cdn-primary`, `cdn-secondary`, and `cdn-tertiary`, routing mode (`ACTIVE_PRIMARY`, `WARM_STANDBY`, `FAILOVER_ACTIVE`), steering strategy (`WEIGHTED_DNS`, `ANYCAST_BGP`, `EDGE_WORKER_SPLIT`, `HEALTH_CIRCUIT`), weight (`0..100`) and health threshold (`1..10`) validation, posture tag evaluation, Rego policy rules, Terraform module skeletons, SHA-256 audit chaining, deterministic JSON and CSV compilation, and implementations/scripts across 6 programming languages (Python, Go, Rust, TypeScript, PowerShell, and Bash).

Built and tested on Python 3.11+ (3.12 in container).

## 1. Executive summary

Relying on a single CDN provider creates single-provider outage and capacity risk during traffic surges or edge degradations. This repository defines normalized CDN failover profiles in `failover-profiles/*.yaml`, validates provider, mode, strategy, weight, health threshold, and boolean flags via `cdnctl`, and compiles provider-scoped JSON files plus `generated/unified-reports/cdn-failover-matrix.csv`.

It separates CDN failover rule validation, posture evaluation, and artifact compilation from live CDN control-plane APIs so engineers can test and review failover changes locally without cloud credentials.

## 2. Business context

| Item | Statement |
| --- | --- |
| Problem | Single-CDN outage risk and inconsistent failover weights, health thresholds, and routing modes across providers |
| Stakeholders | Edge network and platform engineers, SRE/reliability teams, cloud architects, security and operations teams |
| Drivers | Consistent multi-vendor CDN failover validation, clear posture tags, reproducible JSON and CSV matrix exports |
| Constraints | Local validation and unit tests run without cloud accounts or live CDN APIs; Go, Rust, TypeScript, Terraform, and OPA are optional when not running those specific tools |
| Validation scope | CDN rule validation, posture evaluation, negative tests, JSON/CSV compilation, doctor checks, and unit tests run directly in this repo |

## 3. Architecture at a glance

### Multi-Vendor CDN Failover Topology

```mermaid
flowchart TB
    subgraph SteeringLayer["Client & DNS Traffic Steering"]
        Clients["Global Users"] --> GeoDNS["Weighted Geo-Steering"]
        GeoDNS --> P1["cdn-primary"]
        GeoDNS --> P2["cdn-secondary"]
        GeoDNS --> P3["cdn-tertiary"]
    end

    subgraph OriginLayer["Protected Origin Tier"]
        P1 --> Shield["Origin Shield & Health Gate"]
        P2 --> Shield
        P3 --> Shield
        Shield --> Origin["Application Origin Pool"]
    end
```

### Failover Probe and Reweighting Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Probe as Edge Health Probe
    participant Circuit as Failover Controller
    participant DNS as Steering & Route Compiler
    participant Ledger as CdnAuditLedger

    Probe->>Circuit: report degraded edge PoP latency
    alt auto_failover enabled & threshold crossed
        Circuit->>DNS: reweight primary/secondary/tertiary routes
        DNS->>Ledger: append(compiled_cdn_rule)
        Ledger-->>DNS: chained sha256 digest
    else manual_failover or healthy probe
        Circuit-->>Probe: hold configured route weights
    end
```

### CDN Failover State Machine

```mermaid
stateDiagram-v2
    [*] --> ACTIVE_PRIMARY
    ACTIVE_PRIMARY --> FAILOVER_ACTIVE: health_threshold breached & auto_failover
    WARM_STANDBY --> FAILOVER_ACTIVE: traffic weight promoted
    FAILOVER_ACTIVE --> WARM_STANDBY: primary PoP recovered
    FAILOVER_ACTIVE --> ACTIVE_PRIMARY: full cutback verified
```

### CDN Rule Compilation Flow

```mermaid
flowchart LR
    Profiles["failover-profiles/*.yaml"] --> Parser["parse_cdn_yaml"]
    Parser --> Validator["validate_cdn_rule"]
    Validator --> Posture["evaluate_failover_posture"]
    Posture --> Compiler["compile_cdn_rules"]
    Compiler --> ProvOut["generated/<provider>/*.json"]
    Compiler --> Matrix["generated/unified-reports/cdn-failover-matrix.csv"]
    Compiler --> Chain["CdnAuditLedger"]
```

### Polyglot and Terraform Map

```mermaid
flowchart TB
    subgraph PolyglotPlane["6-Language System & Scripts"]
        Py["Python (cdnctl, doctor, ledger, tests)"]
        Go["Go (src/go_steer/steer.go)"]
        Rs["Rust (src/rust_probe/probe.rs)"]
        Ts["TypeScript (src/ts_telemetry/telemetry.ts)"]
        Ps["PowerShell (scripts/verify_cdn_windows.ps1)"]
        Sh["Bash (scripts/run_polyglot_checks.sh)"]
    end

    subgraph IaCPlane["Terraform Modules & Stack"]
        TfMod["infra/modules/*"]
        TfStack["infra/stacks/multi-vendor-cdn-failover"]
        TfMod --> TfStack
    end

    Sh --> Py
    Sh -.-> Go
    Sh -.-> Rs
    Sh -.-> Ts
```

All 40 Mermaid diagram sources (5 core diagrams plus 35 additional diagrams) are stored under `diagrams/` (`diagrams/failover-topologies/`, `diagrams/traffic-steering/`, `diagrams/edge-health-and-quorum/`, and `diagrams/telemetry-and-audit/`).

## 4. Key design decisions

| Decision | Choice | Rejected alternative |
| --- | --- | --- |
| Failover rule source | Normalized YAML profiles under `failover-profiles/*.yaml` | Provider-specific JSON or console-only failover settings |
| Posture tagging | Derive `auto_failover`/`manual_failover`, `origin_shield`, and `majority_weight` (`>= 50`) | Manual tag maintenance per route |
| Dual output format | Write per-provider `.json` files plus `generated/unified-reports/cdn-failover-matrix.csv` | JSON-only or CSV-only output |
| Integrity tracking | Append SHA-256 chained entries via `CdnAuditLedger` | Unchained compilation without tamper checks |

## 5. Scope

- In scope: YAML CDN failover profile parsing, schema/provider/mode/strategy/weight/health-threshold/boolean validation, posture tag evaluation, negative tests, provider JSON and `cdn-failover-matrix.csv` compilation, SHA-256 audit ledger verification, provider adapter metadata under `providers/`, route template under `routing-templates/`, Rego policy file, Terraform module/stack skeletons, 6 programming languages (Python, Go, Rust, TypeScript, PowerShell, Bash), 40 Mermaid diagram files under `diagrams/`, and 48 Markdown files under `docs/`.
- Out of scope: live CDN API calls, live DNS/BGP changes, or automated production Terraform apply.
- Assumptions: `failover-profiles/*.yaml` files use flat `key: value` lines and conform to `schema/cdn_failover_rule.schema.json`.

## 6. Technology stack and why (6 programming languages)

| Language / Component | Role in Repository | Why |
| --- | --- | --- |
| Python 3.11+ (`cdnctl`, `doctor`, `ledger`, `tests`) | Validator, posture evaluator, JSON/CSV compiler, SHA-256 ledger, and unit tests | Standard library (`csv`, `json`, `hashlib`, `unittest`) with zero required third-party packages |
| Go (`src/go_steer/steer.go`) | Traffic steering decision evaluator | Demonstrates Go failover decision logic for weight and health thresholds |
| Rust (`src/rust_probe/probe.rs`) | Edge latency and probe threshold scorer | Demonstrates strict typed latency-to-health state scoring |
| TypeScript (`src/ts_telemetry/telemetry.ts`) | Failover telemetry snapshot formatter | Demonstrates typed telemetry formatting for multi-vendor routes |
| PowerShell (`scripts/verify_cdn_windows.ps1`) | Windows validation, compilation, doctor, and test runner | Automates Windows environment execution and test verification |
| Bash (`scripts/run_polyglot_checks.sh`) | POSIX verification script across core and optional runtimes | Automates validation, compilation, doctor, tests, and optional Go/Rust/TS checks |

## 7. Quick start (no cloud accounts or live CDN APIs needed)

```bash
git clone https://github.com/Adamson-lab/cdn-multi-vendor-strategy-and-failover && cd cdn-multi-vendor-strategy-and-failover
PYTHONPATH=src python3 -m cdnctl.cli validate
PYTHONPATH=src python3 -m cdnctl.cli compile
python3 scripts/doctor.py
python3 -m unittest discover -s tests -p "test_*.py" -v
```

Optional tooling: `go`, `rustc`, `npx`/`node`, `terraform`/`tofu`, and `opa` are not required to run the commands above.

## 8. Repository map

| Path | Content |
| --- | --- |
| `failover-profiles/` | Normalized multi-vendor CDN failover profiles (`*.yaml`) |
| `providers/`, `routing-templates/` | Adapter metadata (`cdn-primary`, `cdn-secondary`, `cdn-tertiary`) and route binding template |
| `schema/`, `config/` | CDN failover JSON Schema and defaults (`cdn_failover_defaults.json`) |
| `src/cdnctl/` | Python YAML parser, rule validator, posture evaluator, and JSON/CSV compiler |
| `src/go_steer/`, `src/rust_probe/`, `src/ts_telemetry/` | Go, Rust, and TypeScript steering, probe, and telemetry implementations |
| `ledger/` | SHA-256 hash-chained audit log (`CdnAuditLedger`) |
| `generated/` | Compiled `.json` rules by provider and `unified-reports/cdn-failover-matrix.csv` |
| `infra/modules/`, `infra/stacks/` | Terraform modules for primary, secondary, tertiary CDN routing, telemetry lake, and stack |
| `policies/` | Rego policy rules (`policies/cdn_failover.rego`) |
| `scripts/` | Doctor check (`scripts/doctor.py`), evidence collector (`scripts/collect_evidence.py`), Bash & PowerShell runners |
| `diagrams/`, `docs/` | 40 Mermaid `.mmd` diagrams across 4 subdirs and 48 docs across 8 subdirs |
| `tests/`, `benchmarks/` | Unit, negative validation, ledger tamper, determinism, and benchmark tests |

## 9. Non-functional targets

| Quality | Target | Evidence |
| --- | --- | --- |
| Schema and bounds safety | Reject invalid providers, modes, strategies, out-of-range weights/health thresholds, or non-boolean flags | `test_validate_and_reject_invalid_rules` |
| Posture evaluation | Derive `auto_failover`/`manual_failover`, `origin_shield`, and `majority_weight` consistently | `test_validate_and_reject_invalid_rules` and `test_compile_and_cdn_ledger` |
| Tamper detection | Mutating a chained entry fails `verify()` | `test_yaml_parser_and_ledger_tamper_detection` |
| Zero cloud dependency at test time | Full test suite runs locally without cloud accounts or live CDN APIs | `python3 -m unittest discover -s tests -p "test_*.py" -v` |

## 10. Cost, security, operations, testing

- Architecture docs: `docs/01-architecture/`
- Architecture decision records: `docs/02-adr/`
- Operations runbooks: `docs/03-operations/`
- Security and threat model docs: `docs/04-security/`
- Multi-vendor CDN adapters docs: `docs/05-multi-vendor-cdn-adapters/`
- Failover routing and steering docs: `docs/06-failover-routing-and-steering/`
- Health probes and circuit breakers docs: `docs/07-health-probes-and-circuit-breakers/`
- Polyglot runtime and testing docs: `docs/08-polyglot-runtime-and-testing/`

## 11. Validation status (read this)

| Check | Status | Notes |
| --- | --- | --- |
| CDN rule validation, posture evaluation, and negative cases | Tested | Verified via `PYTHONPATH=src python3 -m cdnctl.cli validate` and `tests/test_cdnctl.py` |
| Provider JSON and `cdn-failover-matrix.csv` compilation | Tested | Verified via `PYTHONPATH=src python3 -m cdnctl.cli compile` |
| Hash ledger tamper detection | Tested | Verified via `tests/test_cdnctl.py` |
| Live `terraform validate` / `tofu validate` with providers | Not run here | Requires `terraform` or `tofu` binary and provider plugins |
| Live `opa eval` | Not run here | Requires `opa` binary in PATH |
| Live multi-vendor CDN API failover | Not done | Out of scope for local validation harness |

## 12. Trade-offs and known limitations

- `parse_cdn_yaml` parses flat `key: value` lines and does not parse nested YAML lists or multi-line blocks.
- `CdnAuditLedger` validates entries in memory during compilation and does not persist chain state to an external store.
- `src/go_steer/steer.go`, `src/rust_probe/probe.rs`, `src/ts_telemetry/telemetry.ts`, `infra/modules/*`, and `routing-templates/*` provide focused reference implementations and skeletons alongside the Python `cdnctl` pipeline.
- `policies/cdn_failover.rego` defines Rego rules alongside the Python validator rather than invoking an external OPA binary in unit tests.

## 13. Roadmap

- Add optional `terraform` / `tofu` and `opa` checks when those binaries are installed.
- Add total traffic weight sum checks across active profiles.

## 14. Contributing and contact

- See `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, and `SECURITY.md`.
- Contact: `favouradamson803@gmail.com`.

## 15. License

MIT.
