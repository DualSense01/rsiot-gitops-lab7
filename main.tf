terraform {
  required_version = ">= 1.5.0"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.30"
    }
  }
}

provider "kubernetes" {
  config_path    = "~/.kube/config"
  config_context = "kind-gitops-lab"
}

variable "namespace" {
  type    = string
  default = "gitops35"
}

variable "app" {
  type    = string
  default = "rules"
}

variable "port" {
  type    = number
  default = 8115
}

variable "replicas" {
  type    = number
  default = 3
}

variable "variant" {
  type    = number
  default = 35
}

variable "slug" {
  type    = string
  default = "230240-v35"
}

locals {
  labels = {
    "org.bstu.course"     = "RSIOT"
    "org.bstu.variant"    = tostring(var.variant)
    "org.bstu.student.id" = "230240"
    "org.bstu.slug"       = var.slug
  }
}

resource "kubernetes_namespace" "stand" {
  metadata {
    name   = var.namespace
    labels = local.labels
  }
}

resource "kubernetes_config_map" "variant" {
  metadata {
    name      = "${var.app}-variant"
    namespace = kubernetes_namespace.stand.metadata[0].name
    labels    = local.labels
  }

  data = {
    VARIANT  = tostring(var.variant)
    TOOL     = "terraform"
    APP      = var.app
    NS       = var.namespace
    PORT     = tostring(var.port)
    REPLICAS = tostring(var.replicas)
  }
}

output "namespace" {
  value = kubernetes_namespace.stand.metadata[0].name
}

output "configmap" {
  value = kubernetes_config_map.variant.metadata[0].name
}
