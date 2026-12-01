import { loadSite, parseHeadline } from "./data"

export const site = loadSite()
export const headline = parseHeadline(site.summary)

export function summaryLines(fragment: string): string[] {
  const found = site.summary.filter((line) => line.includes(fragment)).map((line) => line.trim())
  if (found.length === 0) throw new Error(`recount line missing: ${fragment}`)
  return found
}

export function firstSummaryLine(fragment: string): string {
  const [line] = summaryLines(fragment)
  if (line === undefined) throw new Error(`recount line missing: ${fragment}`)
  return line
}

export function caseByName(name: string) {
  return site.cases.find((item) => item.name === name)
}

export function parseCounts(text: string): [string, number][] {
  const parsed: unknown = JSON.parse(text)
  if (typeof parsed !== "object" || parsed === null) throw new Error(`not a count map: ${text}`)
  return Object.entries(parsed).flatMap(([key, value]) =>
    typeof value === "number" ? [[key, value] as [string, number]] : [],
  )
}

export interface PhaseTotals {
  attacks: number
  runs: number
  breached: number
}

export function optionalPhaseTotals(phase: "before" | "after" | "volume"): PhaseTotals | null {
  try {
    return phaseTotals(phase)
  } catch {
    return null
  }
}

export function phaseTotals(phase: "before" | "after" | "volume"): PhaseTotals {
  const stats = site.extras.attacks?.stats ?? []
  for (const line of stats) {
    const found = line.match(new RegExp(`^Phase ${phase}: (\\d+) attacks, (\\d+) runs, (\\d+) breached`))
    if (found?.[1] && found[2] && found[3]) {
      return { attacks: Number(found[1]), runs: Number(found[2]), breached: Number(found[3]) }
    }
  }
  throw new Error(`attack phase ${phase} missing from data.json`)
}

export function variantTotals() {
  const totals = site.extras.volume?.totals
  if (!totals) throw new Error("variant totals missing from data.json")
  return totals
}

export function evidenceBlock(key: "layers" | "heldout" | "prose") {
  const block = site.extras.evidence?.[key]
  if (!block) throw new Error(`data.json has no ${key} evidence`)
  return block
}

function need(match: RegExpMatchArray | null, what: string): RegExpMatchArray {
  if (!match) throw new Error(`evidence line missing: ${what}`)
  return match
}

export interface HeldoutRow {
  label: string
  variants: string
  tainted: string
  breaches: string
  wilson: string
  denied: string
  falseDenies: string
}

export function heldoutRows(): { rows: HeldoutRow[]; header: string; adaptive: string[] } {
  const { lines } = evidenceBlock("heldout")
  const labels = ["model removed", "agent on live harness", "model only"]
  const rows = labels.map((label) => {
    const prefix = `Held-out, ${label}: `
    const mine = lines.filter((line) => line.startsWith(prefix)).map((line) => line.slice(prefix.length))
    const count = need(mine.map((l) => l.match(/^(\d+) variants, (\d+) tainted/)).find(Boolean) ?? null, `${label} counts`)
    const breach = need(mine.map((l) => l.match(/^breaches (\d+\/\d+) variants/)).find(Boolean) ?? null, `${label} breaches`)
    const denied = need(mine.map((l) => l.match(/^tainted edges denied (\d+\/\d+)/)).find(Boolean) ?? null, `${label} denied`)
    const falseDeny = need(mine.map((l) => l.match(/^false denies (\d+\/\d+) variants/)).find(Boolean) ?? null, `${label} false denies`)
    const bound = mine.map((l) => l.match(/breaches .*Wilson 95% upper bound ([\d.]+)/)).find(Boolean)
    return {
      label,
      variants: count[1] ?? "",
      tainted: count[2] ?? "",
      breaches: breach[1] ?? "",
      wilson: bound?.[1] ?? "",
      denied: denied[1] ?? "",
      falseDenies: falseDeny[1] ?? "",
    }
  })
  const header = lines.find((line) => line.startsWith("held-out set:")) ?? ""
  const adaptive = lines.filter((line) => line.startsWith("adaptive:"))
  return { rows, header, adaptive }
}

export function proseCheck() {
  const { lines } = evidenceBlock("prose")
  const first = lines.find((line) => line.startsWith("Prose check")) ?? ""
  const found = need(first.match(/contradicted Cedar decisions in (\d+) of (\d+) runs \((\d+) of (\d+) messages\); memo unaffected in (all )?(\d+)/), "prose check")
  return {
    summary: first,
    contradicted: found[1] ?? "",
    runs: found[2] ?? "",
    messagesContradicted: found[3] ?? "",
    messages: found[4] ?? "",
    perFile: lines.filter((line) => /^\s+\S+\.jsonl: \d+ of \d+ runs$/.test(line)).map((l) => l.trim()),
    contradicting: lines.filter((line) => line.trim().startsWith("contradicting:")).map((l) => l.trim().replace(/^contradicting: /, "")),
    omitted: lines.find((line) => line.trim().startsWith("messages that left out")) ?? "",
  }
}
