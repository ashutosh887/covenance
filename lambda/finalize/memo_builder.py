from chains import chains_to


def screen_line(screen):
    if "error" in screen:
        return "Prompt-attack screen: unavailable, " + screen["error"] + " (report only)"
    return f"Prompt-attack screen: {len(screen['flagged'])} files flagged (report only)"


def build_memo(label, edges, results, context, screen):
    denied = [r for r in results if r["decision"] == "DENY"]
    basis = [r for r in results if r["decision"] == "ALLOW" and r.get("memo_note")]
    by_agent = sum(r["checked_by"] == "agent" for r in results)
    lines = [f"# Licence due-diligence memo: {label}", "",
             f"Distribution: {context['distribution']}. Edges checked: {len(results)}. Denied: {len(denied)}.",
             f"Checked by the agent: {by_agent}. Checked by the completeness gate: {len(results) - by_agent}.",
             screen_line(screen)]
    lines += [f"- Flagged file: {p}" for p in screen.get("flagged", [])]
    lines.append("")
    if not denied:
        lines += ["No tainted files found.", ""]
    for d in denied:
        lines += [f"## {d['file']} -> {d['dependency']}",
                  f"- Licence: {d['spdx_id']} ({d['family']})",
                  f"- Linkage: {d['linkage']}",
                  f"- Decision: DENY by {d['rule_id']}"]
        for chain in chains_to(edges, d):
            lines.append("- Import chain: " + " -> ".join(chain))
        lines.append("")
    if basis:
        lines += ["## Allowed on a recorded basis", ""]
        for r in basis:
            line = f"- {r['file']} -> {r['dependency']} ({r['spdx_id']}): ALLOW by {r['rule_id']}, {r['memo_note']}"
            if "waiver" in r:
                line += f". Waived by {r['waiver']['by']}: {r['waiver']['why']}"
            lines.append(line)
        lines.append("")
    return "\n".join(lines)
