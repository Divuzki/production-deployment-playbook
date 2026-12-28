# Infrastructure as code for the service. One container service behind a
# load balancer, health-checked on /health, readiness on /ready.
# Written provider-light on purpose: the shape (image, env config, health
# checks, rollback by image tag) is what transfers between clouds.

terraform {
  required_version = ">= 1.5"
}

variable "image" {
  description = "Container image with an immutable tag (git SHA), never :latest"
  type        = string
}

variable "environment" {
  description = "staging or production"
  type        = string
  default     = "staging"
}

variable "replicas" {
  type    = number
  default = 2
}

locals {
  service_name = "deployment-playbook-${var.environment}"
  env = {
    ENVIRONMENT = var.environment
    APP_VERSION = var.image
    LOG_LEVEL   = "INFO"
    PORT        = "8000"
  }
  health_check = {
    path                = "/health"
    interval_seconds    = 15
    timeout_seconds     = 3
    unhealthy_threshold = 3
  }
  readiness_check = {
    path = "/ready"
  }
}

output "service" {
  value = {
    name        = local.service_name
    image       = var.image
    replicas    = var.replicas
    environment = local.env
    health      = local.health_check
    readiness   = local.readiness_check
  }
}
