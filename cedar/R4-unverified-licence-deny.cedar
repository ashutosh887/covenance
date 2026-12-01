@id("R4-unverified-licence-deny")
forbid (
  principal,
  action == TaintTrace::Action::"distribute",
  resource
)
when { resource.family == "unknown" };
