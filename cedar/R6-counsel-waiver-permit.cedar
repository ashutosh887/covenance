@id("R6-counsel-waiver-permit")
@memo_note("counsel waiver on file for this package and licence")
@records_waiver("true")
permit (
  principal,
  action == TaintTrace::Action::"distribute",
  resource
)
when { principal.waivers.contains(context.package_key) };
