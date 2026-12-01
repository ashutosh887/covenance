@id("R1-permissive-allow")
permit (
  principal,
  action == TaintTrace::Action::"distribute",
  resource
)
when { resource.family == "permissive" };
