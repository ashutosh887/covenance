import { useState } from "react"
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

function Badge({ tone, children }: { tone: "live" | "recorded"; children: string }) {
  const style = tone === "live" ? "border-allow bg-allow-tint text-allow" : "border-border bg-muted text-foreground"
  return <span className={`inline-block rounded-md border px-2 py-0.5 text-sm font-semibold ${style}`}>{children}</span>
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
    <section aria-labelledby="live-title" className="space-y-4">
      <h2 id="live-title" className="text-2xl">Run it on AWS now</h2>
      <div className="grid max-w-4xl gap-x-10 gap-y-3 sm:grid-cols-2">
        <p className="border-t pt-3">
          <Badge tone="live">LIVE</Badge>{" "}
          <span className="text-muted-foreground">
            The import-graph walker and the Cedar policy on Amazon Verified Permissions run in
            your browser's request. No model is involved.
          </span>
        </p>
        <p className="border-t pt-3">
          <Badge tone="recorded">RECORDED</Badge>{" "}
          <span className="text-muted-foreground">
            The agent runs, attacks, ScanCode and model-only comparisons elsewhere on this site
            were run earlier and are replayed from saved results.
          </span>
        </p>
      </div>
      <div className="flex flex-wrap items-end gap-4">
        <label className="block w-full text-sm font-medium sm:w-auto sm:max-w-full">
          Bundled repository
          <select
            value={fixture}
            onChange={(e) => setFixture(e.target.value)}
            disabled={running}
            className="mt-1 block w-full min-w-0 rounded-md border bg-surface px-3 py-2 text-base"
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
          className="rounded-md border border-brand bg-brand px-5 py-2 text-base font-semibold text-surface hover:opacity-90 disabled:opacity-60 max-sm:w-full"
        >
          {running ? "Running on AWS" : "Run it on AWS now"}
        </button>
      </div>
      <p className="max-w-[68ch] text-sm text-muted-foreground">
        The endpoint only accepts the eight bundled repository names, never code or paths. It is
        rate limited to 200 calls a day. If it cannot answer, this page shows the recorded result
        and says so.
      </p>
      <div aria-live="polite" className="space-y-3">
        {running && (
          <p className="text-sm text-muted-foreground">
            Calling AWS{outcome.attempt > 1 ? `, retry ${outcome.attempt - 1} of ${maxAttempts - 1}` : ""}.
          </p>
        )}
        {outcome.kind === "live" && (
          <div className="space-y-3 rounded-md border bg-surface p-4">
            <p>
              <Badge tone="live">LIVE: walker + Cedar, no model</Badge>{" "}
              <span className="text-sm text-muted-foreground">
                {outcome.fixture}: {outcome.reply.edges} edges, walker and Cedar {outcome.reply.seconds} s,
                round trip {outcome.roundTrip.toFixed(1)} s
              </span>
            </p>
            <ResultTable rows={outcome.reply.results} />
            <Pre label="Memo produced by the live run">{outcome.reply.memo}</Pre>
          </div>
        )}
        {outcome.kind === "recorded" && (
          <div className="space-y-3 rounded-md border bg-surface p-4">
            <p>
              <Badge tone="recorded">RECORDED, not live</Badge>{" "}
              <span className="text-sm text-muted-foreground">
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
            Pick a repository and run it. {selected.expected_edges} edges will be walked and
            checked by Cedar.
          </p>
        )}
      </div>
    </section>
  )
}
