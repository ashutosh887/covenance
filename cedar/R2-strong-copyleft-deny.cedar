@id("R2-strong-copyleft-deny")
forbid (
  principal,
  action == TaintTrace::Action::"distribute",
  resource
)
when {
  resource.family == "strong-copyleft" &&
  context.distribution == "distributed" &&
  context.linkage == "shipped"
}
unless { principal.waivers.contains(context.package_key) };
