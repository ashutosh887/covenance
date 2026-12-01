@id("R3-network-copyleft-deny")
forbid (
  principal,
  action == TaintTrace::Action::"distribute",
  resource
)
when { resource.family == "network-copyleft" && context.linkage == "shipped" }
unless { principal.waivers.contains(context.package_key) };
