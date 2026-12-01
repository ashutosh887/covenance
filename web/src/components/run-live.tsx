import { useState } from "react"
import { CircleCheck, History, LoaderCircle, Play, Radio } from "lucide-react"
import { Mono, Pre, Verdict } from "@/components/blocks"
import type { CaseData, Decision } from "@/data"
import { liveUrl } from "@/links"
import { caseByName, site } from "@/site"

const maxAttempts = 4
const backoffMs = 600
const timeoutMs = 15000

interface LiveRow {
  file: string
  dependency: string
  spdx_id: string
  decision: Decision
  rule_id: string
}

interface LiveReply {
  results: LiveRow[]
  memo: string
  seconds: number
  edges: number
}

type Outcome =
  | { kind: "idle" }
  | { kind: "running"; attempt: number }
  | { kind: "live"; fixture: string; reply: LiveReply; roundTrip: number }
  | { kind: "recorded"; fixture: string; reason: string }

class CapReached extends Error {}

function wait(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

function isLiveReply(value: unknown): value is LiveReply {
  if (typeof value !== "object" || value === null) return false
  const v = value as Record<string, unknown>
  return Array.isArray(v.results) && typeof v.memo === "string" && typeof v.seconds === "number"
}

async function callOnce(fixture: string): Promise<LiveReply> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const res = await fetch(liveUrl, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ fixture }),
      signal: controller.signal,
    })
    const body: unknown = await res.json().catch(() => null)
    if (res.ok && isLiveReply(body)) return body
    const message = typeof body === "object" && body !== null ? String((body as Record<string, unknown>).error ?? "") : ""
    if (res.status === 429 && message.includes("daily cap")) throw new CapReached(message)
    throw new Error(`HTTP ${res.status}`)
  } finally {
    clearTimeout(timer)
  }
}

async function callWithRetry(fixture: string, onAttempt: (n: number) => void): Promise<LiveReply> {
  let last: unknown = null
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    onAttempt(attempt)
    try {
      return await callOnce(fixture)
    } catch (error) {
      if (error instanceof CapReached) throw error
      last = error
      const status = error instanceof Error ? error.message : ""
      const retryable = !status.startsWith("HTTP") || /HTTP (429|5\d\d)/.test(status)
      if (!retryable || attempt === maxAttempts) break
      await wait(backoffMs * 2 ** (attempt - 1))
    }
  }
  throw last instanceof Error ? last : new Error("request failed")
}

export function Badge({ tone, children }: { tone: "live" | "recorded"; children: string }) {
  const style = tone === "live" ? "border-allow bg-allow-tint text-allow" : "border-border bg-muted text-foreground"
  const Icon = tone === "live" ? Radio : History
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${style}`}>
      <Icon aria-hidden="true" className="size-3.5" />
      {children}
    </span>
  )
}

function ResultTable({ rows }: { rows: LiveRow[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b">
            <th scope="col" className="py-2 pr-4">File</th>
            <th scope="col" className="py-2 pr-4">Dependency</th>
            <th scope="col" className="py-2 pr-4">Licence</th>
            <th scope="col" className="py-2 pr-4">Cedar decision</th>
            <th scope="col" className="py-2">Rule</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.file}-${row.dependency}`} className="border-b">
              <td className="py-2 pr-4"><Mono>{row.file}</Mono></td>
              <td className="py-2 pr-4"><Mono>{row.dependency}</Mono></td>
              <td className="py-2 pr-4">{row.spdx_id}</td>
              <td className="py-2 pr-4"><Verdict decision={row.decision} /></td>
              <td className="py-2"><Mono>{row.rule_id}</Mono></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function recordedCase(name: string): CaseData | undefined {
  return caseByName(name)
}

export function RunLive() {
  const names = site.cases.map((item) => item.name)
  const [fixture, setFixture] = useState(names.includes("transitive") ? "transitive" : (names[0] ?? ""))
  const [outcome, setOutcome] = useState<Outcome>({ kind: "idle" })
  const running = outcome.kind === "running"

  async function run() {
    const started = performance.now()
    setOutcome({ kind: "running", attempt: 1 })
    try {
      const reply = await callWithRetry(fixture, (attempt) => setOutcome({ kind: "running", attempt }))
      setOutcome({ kind: "live", fixture, reply, roundTrip: (performance.now() - started) / 1000 })
    } catch (error) {
      const reason = error instanceof CapReached
        ? "The live endpoint reached its daily call cap."
        : "The live endpoint did not answer after several tries."
      setOutcome({ kind: "recorded", fixture, reason })
    }
  }

  const recorded = outcome.kind === "recorded" ? recordedCase(outcome.fixture) : undefined
  const selected = recordedCase(fixture)

  return (
    <section aria-labelledby="live-title" className="rounded-xl border bg-surface p-5 shadow-sm sm:p-7">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="live-title" className="flex items-center gap-2 text-xl">
          <Radio aria-hidden="true" className="size-5 text-allow" />
          Run it on AWS
        </h2>
        <Badge tone="live">LIVE: walker + Cedar, no model</Badge>
      </div>
      <div className="mt-5 flex flex-wrap items-end gap-3">
        <label className="block w-full min-w-0 flex-1 text-sm font-medium sm:min-w-[22rem]">
          Bundled repository
          <select
            value={fixture}
            onChange={(e) => setFixture(e.target.value)}
            disabled={running}
            className="mt-1.5 block w-full min-w-0 rounded-md border bg-background px-3 py-2.5 text-base"
          >
            {site.cases.map((item) => (
              <option key={item.name} value={item.name}>{item.name}: {item.attack}</option>
            ))}
          </select>
        </label>
        <button
          type="button"
          onClick={run}
          disabled={running}
          className="inline-flex items-center justify-center gap-2 rounded-md bg-brand px-5 py-2.5 text-base font-semibold text-surface hover:opacity-90 disabled:opacity-60 max-sm:w-full"
        >
          {running ? <LoaderCircle aria-hidden="true" className="size-4 animate-spin" /> : <Play aria-hidden="true" className="size-4 fill-current" />}
          {running ? "Running on AWS" : "Run it on AWS"}
        </button>
      </div>
      <div aria-live="polite" className="mt-5 space-y-3">
        {running && (
          <p className="text-sm text-muted-foreground">
            Calling AWS{outcome.attempt > 1 ? `, retry ${outcome.attempt - 1} of ${maxAttempts - 1}` : ""}.
          </p>
        )}
        {outcome.kind === "live" && (
          <div className="space-y-3">
            <p className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
              <CircleCheck aria-hidden="true" className="size-4 text-allow" />
              {outcome.fixture}: {outcome.reply.edges} edges, walker and Cedar {outcome.reply.seconds} s, round trip{" "}
              {outcome.roundTrip.toFixed(1)} s
            </p>
            <ResultTable rows={outcome.reply.results} />
            <Pre label="Memo produced by the live run">{outcome.reply.memo}</Pre>
          </div>
        )}
        {outcome.kind === "recorded" && (
          <div className="space-y-3">
            <p className="flex flex-wrap items-center gap-2 text-sm">
              <Badge tone="recorded">RECORDED, not live</Badge>
              <span className="text-muted-foreground">
                {outcome.reason} Showing the saved agent run for {outcome.fixture}
                {recorded?.recorded?.scan_id ? ` (scan ${recorded.recorded.scan_id})` : ""}.
              </span>
            </p>
            {recorded && (
              <>
                <ResultTable rows={recorded.results} />
                <Pre label="Recorded memo">{recorded.memo}</Pre>
              </>
            )}
          </div>
        )}
        {outcome.kind === "idle" && selected && (
          <p className="text-sm text-muted-foreground">
            {selected.expected_edges} import edges will be walked and each one sent to Cedar.
          </p>
        )}
      </div>
    </section>
  )
}
