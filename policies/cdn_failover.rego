package cdn.failover

import rego.v1

default allow_route := false

allow_route if {
	input.provider in {"cdn-primary", "cdn-secondary", "cdn-tertiary"}
	input.mode in {"ACTIVE_PRIMARY", "WARM_STANDBY", "FAILOVER_ACTIVE"}
	input.strategy in {"WEIGHTED_DNS", "ANYCAST_BGP", "EDGE_WORKER_SPLIT", "HEALTH_CIRCUIT"}
	input.weight >= 0
	input.weight <= 100
	input.health_threshold >= 1
	input.health_threshold <= 10
	is_boolean(input.origin_shield)
	is_boolean(input.auto_failover)
}
