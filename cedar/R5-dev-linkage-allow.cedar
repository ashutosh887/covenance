@id("R5-dev-linkage-allow")
@memo_note("dev or test linkage, not shipped in the product")
permit (
  principal,
  action == TaintTrace::Action::"distribute",
  resource
)
when { context.linkage == "dev" };
