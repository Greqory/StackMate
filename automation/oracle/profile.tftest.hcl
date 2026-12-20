mock_provider "oci" {
  mock_data "oci_core_images" {
    defaults = {
      images = [{
        id                       = "ocid1.image.example"
        display_name             = "Canonical-Ubuntu-24.04-aarch64-example"
        state                    = "AVAILABLE"
        operating_system         = "Canonical Ubuntu"
        operating_system_version = "24.04"
        agent_features           = []
        base_image_id            = null
        billable_size_in_gbs     = null
        compartment_id           = null
        create_image_allowed     = null
        defined_tags             = {}
        freeform_tags            = {}
        image_source_details     = []
        instance_id              = null
        launch_mode              = null
        launch_options           = []
        listing_type             = null
        size_in_mbs              = null
        time_created             = null
      }]
    }
  }
}

run "fixed_a1" {
  command = plan
  variables {
    compartment_id      = "ocid1.compartment.example"
    region              = "eu-frankfurt-1"
    availability_domain = "EXAMPLE-AD-1"
    subnet_id           = "ocid1.subnet.example"
    ssh_public_key      = "ssh-ed25519 Zml4dHVyZQ=="
  }
  assert {
    condition     = oci_core_instance.stackmate.shape_config[0].ocpus == 2 && oci_core_instance.stackmate.shape_config[0].memory_in_gbs == 12 && oci_core_instance.stackmate.instance_options[0].are_legacy_imds_endpoints_disabled
    error_message = "Unexpected VM defaults"
  }
}
