from policy_core import decide_edges, load_context, load_edges, record_decisions, valid_scan_id


def handler(event, context):
    scan_id = valid_scan_id(str(event["scan_id"]))
    known = load_edges(scan_id)
    wanted = event.get("edge_ids") or list(known)
    missing = [i for i in wanted if i not in known]
    selected = [known[i] for i in dict.fromkeys(wanted) if i in known]
    results = decide_edges(selected, load_context(scan_id))
    record_decisions(scan_id, results, "agent")
    return {"results": results, "unknown_edge_ids": missing}
