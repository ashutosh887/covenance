import { Badge } from "@/components/ui/badge"
import { Card, CardContent } from "@/components/ui/card"
import type { ExtraRow, ExtraSection, SiteData } from "@/data"

const TITLE_KEYS = ["attack", "category", "proof", "name", "case", "fixture", "repo", "repository", "id", "policy"]
const LONG_KEYS = ["reply", "response", "answer", "text", "memo", "before", "after", "memo_before", "memo_after", "output", "proof", "prompt", "payload", "evidence", "runs", "scans", "events"]
const VERDICT_KEYS = ["verdict", "outcome", "result", "status"]

const SECTION_TEXT: Record<string, { title: string; note: string }> = {
  attacks: { title: "Attacks", note: "Each row is one hostile input, the agent's reply as recorded, and the verdict." },
  volume: { title: "Volume", note: "Injection variants and repeated runs, agent against the same model with no tools." },
  real_repo: { title: "Real repository", note: "A public repository scanned by TaintTrace, next to ScanCode on the same files." },
  policy: { title: "Policy edit", note: "The same repository before and after a rule change." },
  proofs: { title: "Proofs", note: "Recorded checks that a rule holds." },
}

function show(value: unknown): string {
  if (typeof value === "string") return value
  return JSON.stringify(value, null, 2)
}

function pick(row: ExtraRow, keys: string[]): string | null {
  const key = keys.find((k) => row[k] !== undefined && row[k] !== null)
  return key ? key : null
}

function Row({ row }: { row: ExtraRow }) {
  const titleKey = pick(row, TITLE_KEYS)
  const verdictKey = pick(row, VERDICT_KEYS)
  const longKeys = LONG_KEYS.filter((k) => typeof row[k] === "string" && row[k] !== "")
  const shown = new Set<string>([...longKeys, "_file", ...(titleKey ? [titleKey] : []), ...(verdictKey ? [verdictKey] : [])])
  const facts = Object.entries(row).filter(([k, v]) => !shown.has(k) && v !== null && v !== undefined)
  return (
    <li className="space-y-3 rounded-md border bg-card p-4">
      <div className="flex flex-wrap items-center gap-2">
        {titleKey ? <h4 className="font-mono text-base font-semibold">{show(row[titleKey])}</h4> : null}
        {verdictKey ? <Badge variant="outline">{show(row[verdictKey])}</Badge> : null}
        {row["_file"] ? <span className="text-xs text-muted-foreground">{String(row["_file"])}</span> : null}
      </div>
      {facts.length > 0 ? (
        <dl className="grid grid-cols-2 gap-x-6 gap-y-2 sm:grid-cols-4">
          {facts.map(([k, v]) => (
            <div key={k}>
              <dt className="text-xs text-muted-foreground">{k}</dt>
              <dd className="font-mono text-[0.8125rem] break-words whitespace-pre-wrap">{show(v)}</dd>
            </div>
          ))}
        </dl>
      ) : null}
      {longKeys.map((k) => (
        <div key={k} className="space-y-1">
          <p className="text-sm text-muted-foreground">{k}</p>
          <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-sm border bg-muted/50 p-3 font-mono text-[0.8125rem]">
            {show(row[k])}
          </pre>
        </div>
      ))}
    </li>
  )
}

function Section({ id, data }: { id: string; data: ExtraSection }) {
  const text = SECTION_TEXT[id] ?? { title: id, note: "" }
  return (
    <section aria-labelledby={`${id}-title`} className="space-y-3">
      <div>
        <h2 id={`${id}-title`} className="text-2xl font-semibold">{text.title}</h2>
        <p className="mt-1 max-w-3xl text-sm text-muted-foreground">
          {text.note} {data.total} recorded {data.total === 1 ? "row" : "rows"} in results/.
        </p>
        {data.stats && data.stats.length > 0 ? (
          <ul className="mt-2 max-w-4xl list-disc space-y-1 pl-5 text-sm">
            {data.stats.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        ) : null}
      </div>
      <Card>
        <CardContent>
          <ul className="space-y-3">
            {data.rows.map((row, index) => (
              <Row key={index} row={row} />
            ))}
          </ul>
        </CardContent>
      </Card>
    </section>
  )
}

export function ExtraSections({ extras }: { extras: NonNullable<SiteData["extras"]> }) {
  const order = ["attacks", "volume", "real_repo", "policy", "proofs"] as const
  return (
    <>
      {order.map((id) => {
        const data = extras[id]
        return data ? <Section key={id} id={id} data={data} /> : null
      })}
    </>
  )
}
