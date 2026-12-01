@id("R3-network-copyleft-deny")
forbid (
  principal,
  action == TaintTrace::Action::"distribute",
  resource
)
when { resource.family == "network-copyleft" };
