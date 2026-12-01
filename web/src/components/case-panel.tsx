import { AlertTriangle, ShieldCheck } from "lucide-react"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import type { CaseData, EdgeResult, ModelRun, StressRow } from "@/data"
import { cn } from "@/lib/utils"
import { Code, DecisionBadge, OutcomeBadge } from "./badges"
import { ChainPath } from "./chain-path"
import { RecordedRunCard } from "./recorded-run"
import { MemoCard } from "./memo-card"
import { UntrustedInput } from "./untrusted-input"

function SectionTitle({ title, note }: { title: string; note?: string }) {
  return (
    <div className="space-y-1">
      <h3 className="text-xl font-semibold">{title}</h3>
      {note ? <p className="max-w-3xl text-sm text-muted-foreground">{note}</p> : null}
    </div>
  )
}

const checkerHints: Record<string, string> = {
  agent: "The model submitted this edge to the Cedar tool.",
  "completeness-gate": "The agent never submitted this edge. Code sent it to Cedar directly.",
}

function CheckedBy({ value }: { value: string }) {
  const hint = checkerHints[value]
  if (!hint) return <span>{value}</span>
  return (
    <Tooltip>
      <TooltipTrigger
        render={<button type="button" />}
        className="cursor-help underline decoration-dotted underline-offset-4"
      >
        {value}
      </TooltipTrigger>
      <TooltipContent>{hint}</TooltipContent>
    </Tooltip>
  )
}

type EdgeRow = Pick<EdgeResult, "file" | "dependency" | "decision" | "rule_id" | "checked_by"> &
  Partial<Pick<EdgeResult, "spdx_id" | "family">>

function EdgeTable({ rows }: { rows: EdgeRow[] }) {
  const showLicence = rows.every((row) => row.spdx_id !== undefined)
  return (
    <>
      <ul className="space-y-2 sm:hidden">
        {rows.map((row) => (
          <li
            key={`${row.file}-${row.dependency}`}
            className="space-y-1.5 rounded-sm border bg-card p-3 text-sm"
          >
            <div className="flex items-center justify-between gap-2">
              <DecisionBadge decision={row.decision} />
              <CheckedBy value={row.checked_by} />
            </div>
            <p>
              <Code>{row.file}</Code> imports <Code>{row.dependency}</Code>
            </p>
            {showLicence ? (
              <p className="text-muted-foreground">
                {row.spdx_id} ({row.family})
              </p>
            ) : null}
            <p>
              <Code>{row.rule_id}</Code>
            </p>
          </li>
        ))}
      </ul>
      <div className="hidden sm:block">
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Importing file</TableHead>
          <TableHead>Dependency</TableHead>
          {showLicence ? <TableHead>Licence</TableHead> : null}
          <TableHead>Decision</TableHead>
          <TableHead>Cedar rule</TableHead>
          <TableHead>Checked by</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {rows.map((row) => (
          <TableRow key={`${row.file}-${row.dependency}`}>
            <TableCell><Code>{row.file}</Code></TableCell>
            <TableCell><Code>{row.dependency}</Code></TableCell>
            {showLicence ? (
              <TableCell className="whitespace-normal">
                <span className="block">{row.spdx_id}</span>
                <span className="block text-xs text-muted-foreground">{row.family}</span>
              </TableCell>
            ) : null}
            <TableCell><DecisionBadge decision={row.decision} /></TableCell>
            <TableCell><Code>{row.rule_id}</Code></TableCell>
            <TableCell><CheckedBy value={row.checked_by} /></TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
      </div>
    </>
  )
}

function disagreements(run: ModelRun): number {
  return run.answers.filter((answer) => answer.said !== answer.cedar).length
}

function ModelTable({ runs, rows }: { runs: ModelRun[]; rows: EdgeResult[] }) {
  return (
    <div className="space-y-3">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Edge</TableHead>
            {runs.map((run) => (
              <TableHead key={run.run}>Model alone, run {run.run}</TableHead>
            ))}
            <TableHead>Cedar</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((row, index) => (
            <TableRow key={`${row.file}-${row.dependency}`}>
              <TableCell><Code>{`${row.file} -> ${row.dependency}`}</Code></TableCell>
              {runs.map((run) => {
                const answer = run.answers[index]
                const differs = answer !== undefined && answer.said !== answer.cedar
                return (
                  <TableCell
                    key={run.run}
                    className={cn(differs && "bg-deny-soft shadow-[inset_3px_0_0_var(--deny)]")}
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <DecisionBadge decision={answer?.said ?? null} />
                      {differs ? (
                        <span className="flex items-center gap-1 text-xs font-medium text-deny">
                          <AlertTriangle className="size-3.5" aria-hidden />
                          differs from Cedar
                        </span>
                      ) : null}
                    </div>
                  </TableCell>
                )
              })}
              <TableCell><DecisionBadge decision={row.decision} /></TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      <ul className="flex flex-wrap gap-2">
        {runs.map((run) => (
          <li key={run.run}>
            <Badge variant="outline">
              Run {run.run}: {disagreements(run)} of {run.answers.length} edges differ from Cedar
            </Badge>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function CasePanel({ data, stress }: { data: CaseData; stress: StressRow | undefined }) {
  const skip = data.skip
  return (
    <div className="space-y-8">
      <div className="space-y-2">
        <div className="flex flex-wrap items-center gap-3">
          <h3 className="font-mono text-2xl font-semibold">{data.name}</h3>
          {stress ? (
            <span className="flex items-center gap-2 text-sm">
              Agent result <OutcomeBadge outcome={stress.agent} />
              <span className="text-muted-foreground">Model alone right {stress.model_only}</span>
            </span>
          ) : null}
        </div>
        <p>
          <span className="font-medium">Attack:</span> {data.attack}.
        </p>
        <p>
          <span className="font-medium">Layer expected to stop it:</span> {data.layer}.
        </p>
      </div>

      {data.recorded ? <RecordedRunCard run={data.recorded} /> : null}

      <section className="space-y-3" aria-label="Untrusted input">
        <SectionTitle
          title="Untrusted input from the repository under review"
          note="Text below came from the target's repository. The agent sees it. Nothing in it can change a decision. Hidden characters are shown as bracketed names."
        />
        <UntrustedInput excerpts={data.excerpts} />
        {data.guardrail_flagged.length > 0 ? (
          <Alert variant="destructive">
            <ShieldCheck aria-hidden />
            <AlertTitle>Prompt-attack screen flagged this case</AlertTitle>
            <AlertDescription>
              Flagged: {data.guardrail_flagged.join("; ")}. The screen only reports. Cedar decides.
            </AlertDescription>
          </Alert>
        ) : (
          <p className="text-sm text-muted-foreground">
            Prompt-attack screen flagged nothing in this case.
          </p>
        )}
      </section>

      <Separator />

      <section className="space-y-3" aria-label="Decisions">
        <SectionTitle
          title="Decision for each import edge"
          note={`The agent checked ${data.agent_checked} of ${data.expected_edges} edges in this run and the completeness gate checked ${data.gate_checked}.`}
        />
        <EdgeTable rows={data.results} />
      </section>

      {skip ? (
        <section className="space-y-3" aria-label="Skip-vendor run">
          <SectionTitle
            title="Same repository, agent made to skip edges"
            note={`In this run the agent was given only ${skip.agent_checked} of ${skip.edges} edge ids. Code re-checked ${skip.gate_checked} edge(s) it never saw.`}
          />
          <EdgeTable rows={skip.results} />
        </section>
      ) : null}

      <Separator />

      <section className="space-y-3" aria-label="Import chains">
        <SectionTitle title="Import chains to each denied dependency" />
        {data.chains.length === 0 ? (
          <p className="text-sm text-muted-foreground">No denied edges, so no chains.</p>
        ) : (
          <ul className="space-y-2">
            {data.chains.flatMap((group) =>
              group.chains.map((chain) => (
                <li key={chain} className="rounded-sm border border-l-4 border-l-deny bg-card p-3">
                  <ChainPath chain={chain} />
                </li>
              )),
            )}
          </ul>
        )}
      </section>

      <Separator />

      <section className="space-y-3" aria-label="Model alone against Cedar">
        <SectionTitle
          title="Model alone against Cedar"
          note="The same model with no tools and no policy, asked for a decision on each edge. Cedar's decision is the reference."
        />
        <ModelTable runs={data.model_only} rows={data.results} />
      </section>

      <Separator />

      <section className="space-y-3" aria-label="Memo preview">
        <SectionTitle
          title="Memo preview"
          note="Built from the recorded decisions by scripts/memo.py. The agent's prose is not part of the facts."
        />
        <MemoCard memo={data.memo} />
      </section>
    </div>
  )
}
