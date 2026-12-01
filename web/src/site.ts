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

export function phaseTotals(phase: "before" | "after"): PhaseTotals {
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
