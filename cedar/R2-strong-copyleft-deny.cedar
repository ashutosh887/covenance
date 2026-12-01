@id("R2-strong-copyleft-deny")
forbid (
  principal,
  action == TaintTrace::Action::"distribute",
  resource
)
when { resource.family == "strong-copyleft" && context.distribution == "distributed" };
