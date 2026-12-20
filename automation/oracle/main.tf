terraform {
  required_version = ">= 1.8, < 2.0"
  required_providers {
    oci = {
      source  = "oracle/oci"
      version = "10.0.0"
    }
  }
}

provider "oci" {
  auth                = "SecurityToken"
  config_file_profile = "STACKMATE"
  region              = var.region
}

variable "region" {
  type = string
  validation {
    condition     = can(regex("^[a-z]{2}-[a-z0-9-]+-[0-9]+$", var.region))
    error_message = "Use the verified home region."
  }
}
variable "compartment_id" {
  type = string
  validation {
    condition     = can(regex("^ocid1[.](compartment|tenancy)[.]", var.compartment_id))
    error_message = "Provide the approved compartment OCID."
  }
}
variable "availability_domain" {
  type = string
}
variable "subnet_id" {
  type = string
  validation {
    condition     = startswith(var.subnet_id, "ocid1.subnet.")
    error_message = "Use a dedicated subnet with reviewed SSH ingress."
  }
}
variable "ssh_public_key" {
  type      = string
  sensitive = true
  validation {
    condition     = can(regex("^ssh-ed25519 [A-Za-z0-9+/=]+( [^\\r\\n]*)?$", trimspace(var.ssh_public_key)))
    error_message = "Only a single OpenSSH Ed25519 public key is supported."
  }
}

data "oci_core_images" "ubuntu" {
  compartment_id           = var.compartment_id
  operating_system         = "Canonical Ubuntu"
  operating_system_version = "24.04"
  shape                    = "VM.Standard.A1.Flex"
  state                    = "AVAILABLE"
  sort_by                  = "TIMECREATED"
  sort_order               = "DESC"
  filter {
    name   = "display_name"
    values = ["^Canonical-Ubuntu-24[.]04-aarch64-.*"]
    regex  = true
  }
}

resource "oci_core_instance" "stackmate" {
  compartment_id      = var.compartment_id
  availability_domain = var.availability_domain
  display_name        = "stackmate"
  shape               = "VM.Standard.A1.Flex"
  shape_config {
    ocpus         = 2
    memory_in_gbs = 12
  }
  create_vnic_details {
    subnet_id        = var.subnet_id
    assign_public_ip = true
  }
  source_details {
    source_type             = "image"
    source_id               = data.oci_core_images.ubuntu.images[0].id
    boot_volume_size_in_gbs = 50
  }
  metadata = { ssh_authorized_keys = trimspace(var.ssh_public_key) }
  instance_options {
    are_legacy_imds_endpoints_disabled = true
  }
  lifecycle {
    prevent_destroy = true
    ignore_changes  = [source_details[0].source_id]
  }
}
