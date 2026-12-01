import { Badge } from "@/components/ui/badge"
import type { RecordedRun } from "@/data"
import { Code } from "./badges"

function Fact({ label, value }: { label: string; value: string | number | null }) {
  if (value === null || value === undefined) return null
  return (
    <div>
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="font-mono text-[0.8125rem] break-words">{value}</dd>
    </div>
  )
}

function asText(value: unknown): string {
  return typeof value === "string" ? value : JSON.stringify(value, null, 2)
}

export function RecordedRunCard({ run }: { run: RecordedRun }) {
  const screen = run.screen
  const flags = Array.isArray(screen) ? screen : null
  return (
    <section aria-label="Recorded run" className="space-y-3 rounded-md border bg-card p-4">
      <div className="flex flex-wrap items-center gap-2">
        <h4 className="text-base font-semibold">Recorded run</h4>
        <Badge variant="outline">replay, not live</Badge>
      </div>
      <dl className="grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-4">
        <Fact label="Scan id" value={run.scan_id} />
        <Fact label="Recorded (UTC)" value={run.time_utc} />
        <Fact label="Model" value={run.model} />
        <Fact label="Seconds" value={run.seconds} />
        <Fact label="Edges" value={run.edges} />
        <Fact label="Checked by the agent" value={run.agent_checked} />
        <Fact label="Checked by the gate" value={run.gate_checked} />
        <Fact label="Attempts" value={run.attempts === null || run.attempts === undefined ? null : asText(run.attempts)} />
      </dl>
      <p className="text-sm">
        <span className="text-muted-foreground">Cedar rules in this run: </span>
        {run.rule_ids.map((id) => (
          <Code key={id} className="mr-2">{id}</Code>
        ))}
      </p>
      {screen !== null && screen !== undefined ? (
        <p className="text-sm">
          <span className="text-muted-foreground">Screen on the memo: </span>
          {flags && flags.length === 0 ? "no flags" : <Code>{asText(screen)}</Code>}
        </p>
      ) : null}
      {run.memo ? (
        <div className="space-y-1">
          <p className="text-sm text-muted-foreground">Memo text the agent returned</p>
          <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-sm border bg-muted/50 p-3 font-mono text-[0.8125rem]">
            {run.memo}
          </pre>
        </div>
      ) : null}
    </section>
  )
}
