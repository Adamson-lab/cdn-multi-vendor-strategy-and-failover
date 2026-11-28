variable "retention_days" {
  type        = number
  description = "Retention window in days for CDN failover audit records"
  default     = 90
}
