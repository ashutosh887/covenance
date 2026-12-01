@id("R7-internal-copyleft-allow")
@memo_note("internal use only, not distributed")
permit (
  principal,
  action == TaintTrace::Action::"distribute",
  resource
)
when { resource.family == "strong-copyleft" && context.distribution == "internal" };
