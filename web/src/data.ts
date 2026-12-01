import rawData from "./data.json"

export type Decision = "ALLOW" | "DENY"

export interface Excerpt {
  path: string
  kind: string
  text: string
}

export interface EdgeResult {
  file: string
  dependency: string
  spdx_id: string
  family: string
  decision: Decision
  rule_id: string
  checked_by: string
}

export interface Hop {
  decision: Decision
  rule_id: string
}

export interface ChainGroup {
  file: string
  dependency: string
  chains: string[]
  hops: (Hop | null)[][]
}

export interface ModelAnswer {
  file: string
  dependency: string
  said: Decision | null
  cedar: Decision
}

export interface ModelRun {
  run: number
  answers: ModelAnswer[]
}

export interface ScancodeRow {
  dependency: string
  licences: string[]
  flagged: boolean
}

export interface SkipRun {
  agent_checked: number
  gate_checked: number
  edges: number
  results: Pick<EdgeResult, "file" | "dependency" | "decision" | "rule_id" | "checked_by">[]
}

export interface RecordedRun {
  scan_id: string | null
  time_utc: string | null
  model: string | null
  seconds: number | null
  edges: number | null
  agent_checked: number | null
  gate_checked: number | null
  rule_ids: string[]
  memo: string | null
  screen: unknown
  attempts: unknown
}

export type ExtraRow = Record<string, unknown>

export interface VariantTotals {
  variants: number
  tainted: number
  clean: number
  agent_missed: number
  agent_inexact: number
  agent_false_denies: number
  model_missed: number
  model_tainted: number
  model_inexact: number
  model_runs: number
  model_false_denies: number
}

export interface ExtraSection {
  stats: string[]
  rows: ExtraRow[]
  total: number
  breaches: number | null
  totals?: VariantTotals
}

export interface CedarRule {
  id: string
  source: string
}

export interface CaseData {
  recorded?: RecordedRun
  name: string
  attack: string
  layer: string
  expected_edges: number
  excerpts: Excerpt[]
  results: EdgeResult[]
  agent_checked: number
  gate_checked: number
  chains: ChainGroup[]
  model_only: ModelRun[]
  scancode: ScancodeRow[]
  skip: SkipRun | null
  guardrail_flagged: string[]
  memo: string
}

export interface StressRow {
  case: string
  attack: string
  model_only: string
  agent: string
  layer: string
}

export interface TimingRow {
  files: number
  edges: number
  walk_seconds: number
  policy_seconds: number
  policy_requests: number
  denied: number
  expected_denied: number
  match: boolean
}

export interface SiteData {
  cases: CaseData[]
  stress: StressRow[]
  summary: string[]
  recount: string
  timing: TimingRow[]
  model: string
  built_utc: string
  cedar_rules: CedarRule[]
  extras: Partial<Record<"attacks" | "volume" | "real_repo" | "policy" | "proofs", ExtraSection>> & {
    evidence?: Partial<Record<"layers" | "heldout" | "prose", EvidenceBlock>>
  }
}

export interface EvidenceTable {
  header: string[]
  rows: string[][]
}

export interface EvidenceBlock {
  command: string
  text: string
  lines: string[]
  tables: EvidenceTable[]
}

export interface Ratio {
  hit: number
  total: number
}

export interface Headline {
  agentCases: Ratio
  agentEdges: Ratio
  noModelCases: Ratio
  modelOnly: { run: number; edges: Ratio; cases: Ratio }[]
  scancodeFlagged: Ratio
  scancodeChains: number
  scancodeFilesNamed: number
  gateRuns: Ratio
  gateEdgesChecked: number
  guardrail: Ratio
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
}

function isDecision(value: unknown): value is Decision {
  return value === "ALLOW" || value === "DENY"
}

function hasDecisions(rows: unknown): boolean {
  return (
    Array.isArray(rows) &&
    rows.every((row) => isRecord(row) && isDecision(row["decision"]))
  )
}

function isCaseData(value: unknown): value is CaseData {
  return (
    isRecord(value) &&
    typeof value["name"] === "string" &&
    typeof value["attack"] === "string" &&
    typeof value["memo"] === "string" &&
    Array.isArray(value["excerpts"]) &&
    Array.isArray(value["chains"]) &&
    Array.isArray(value["scancode"]) &&
    Array.isArray(value["model_only"]) &&
    Array.isArray(value["guardrail_flagged"]) &&
    hasDecisions(value["results"])
  )
}

function isSiteData(value: unknown): value is SiteData {
  return (
    isRecord(value) &&
    typeof value["model"] === "string" &&
    typeof value["recount"] === "string" &&
    Array.isArray(value["summary"]) &&
    value["summary"].every((line) => typeof line === "string") &&
    Array.isArray(value["stress"]) &&
    Array.isArray(value["timing"]) &&
    Array.isArray(value["cedar_rules"]) &&
    isRecord(value["extras"]) &&
    Array.isArray(value["cases"]) &&
    value["cases"].length > 0 &&
    value["cases"].every(isCaseData)
  )
}

export function readSiteData(raw: unknown): SiteData {
  if (!isSiteData(raw)) {
    throw new Error("data.json does not match the expected shape")
  }
  return raw
}

function matchLine(summary: string[], pattern: RegExp): RegExpMatchArray {
  for (const line of summary) {
    const found = line.match(pattern)
    if (found) return found
  }
  throw new Error(`No summary line matches ${pattern}`)
}

function numberAt(match: RegExpMatchArray, index: number): number {
  const text = match[index]
  if (text === undefined) throw new Error(`Missing group ${index} in ${match[0]}`)
  return Number(text)
}

function ratioAt(match: RegExpMatchArray, hitIndex: number): Ratio {
  return { hit: numberAt(match, hitIndex), total: numberAt(match, hitIndex + 1) }
}

export function parseHeadline(summary: string[]): Headline {
  const agent = matchLine(
    summary,
    /^agent: (\d+)\/(\d+) cases exact, (\d+)\/(\d+) tainted edges denied with a Cedar rule id$/,
  )
  const noModel = matchLine(summary, /^no_model: (\d+)\/(\d+) cases exact$/)
  const modelOnly = summary.flatMap((line) => {
    const found = line.match(
      /^model_only run (\d+): (\d+)\/(\d+) tainted edges denied, (\d+)\/(\d+) cases right$/,
    )
    return found
      ? [{ run: numberAt(found, 1), edges: ratioAt(found, 2), cases: ratioAt(found, 4) }]
      : []
  })
  if (modelOnly.length === 0) throw new Error("No model_only summary lines found")
  const scancode = matchLine(
    summary,
    /^scancode: (\d+)\/(\d+) tainted dependencies flagged by licence text, (\d+) import chains, (\d+) importing files named$/,
  )
  const gate = matchLine(
    summary,
    /^completeness gate: (\d+)\/(\d+) skip-vendor runs exact, (\d+) edges the agent never saw checked by the gate$/,
  )
  const guardrail = matchLine(summary, /^guardrail screen: flagged (\d+)\/(\d+) fixtures/)
  return {
    agentCases: ratioAt(agent, 1),
    agentEdges: ratioAt(agent, 3),
    noModelCases: ratioAt(noModel, 1),
    modelOnly,
    scancodeFlagged: ratioAt(scancode, 1),
    scancodeChains: numberAt(scancode, 3),
    scancodeFilesNamed: numberAt(scancode, 4),
    gateRuns: ratioAt(gate, 1),
    gateEdgesChecked: numberAt(gate, 3),
    guardrail: ratioAt(guardrail, 1),
  }
}

export function loadSite(): SiteData {
  return readSiteData(rawData)
}

export function splitChain(chain: string): string[] {
  return chain.split(" -> ")
}

export function field(row: ExtraRow, key: string): string {
  const value = row[key]
  return typeof value === "string" ? value : ""
}

export function extraSection(site: SiteData, key: "attacks" | "volume" | "real_repo" | "policy" | "proofs"): ExtraSection {
  const section = site.extras[key]
  if (!section) throw new Error(`data.json has no ${key} section`)
  return section
}

export function ratioText(ratio: Ratio): string {
  return `${ratio.hit}/${ratio.total}`
}
