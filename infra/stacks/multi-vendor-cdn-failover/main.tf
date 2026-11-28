terraform {
  required_version = ">= 1.6.0"
}

module "primary_cdn" {
  source           = "../../modules/cdn-primary-routing"
  primary_pop_group = "global-primary-01"
}

module "secondary_cdn" {
  source             = "../../modules/cdn-secondary-routing"
  secondary_pop_group = "global-secondary-02"
}

module "tertiary_cdn" {
  source            = "../../modules/cdn-tertiary-routing"
  tertiary_pop_group = "global-tertiary-03"
}

module "telemetry_lake" {
  source = "../../modules/failover-telemetry-lake"
}

output "multi_vendor_cdn_failover_summary" {
  value = "${module.primary_cdn.cdn_primary_routing_binding} | ${module.secondary_cdn.cdn_secondary_routing_binding} | ${module.tertiary_cdn.cdn_tertiary_routing_binding} | ${module.telemetry_lake.failover_telemetry_lake_binding}"
}
