import { ChainTrace, DenyStamp } from "@/components/chain-trace"
import { Facts, Mono, Pre, Verdict } from "@/components/blocks"
import { Page, type PageSection } from "@/components/page"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import type { CaseData } from "@/data"
import { siteName } from "@/links"

const wrap = "whitespace-normal"

function EdgesTable({ item }: { item: CaseData }) {
  return (
    <Table>
      <TableHeader>
        <TableRow className="hover:bg-transparent">
          <TableHead>Importing file</TableHead>
          <TableHead>Dependency</TableHead>
          <TableHead>Licence</TableHead>
          <TableHead>Decision</TableHead>
          <TableHead>Cedar rule</TableHead>
          <TableHead>Checked by</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {item.results.map((row) => (
          <TableRow key={`${row.file}-${row.dependency}`} className="hover:bg-transparent">
            <TableCell className={wrap}><Mono>{row.file}</Mono></TableCell>
            <TableCell className={wrap}><Mono>{row.dependency}</Mono></TableCell>
            <TableCell className={wrap}><Mono>{row.spdx_id}</Mono> <span className="text-muted-foreground">({row.family})</span></TableCell>
            <TableCell><Verdict decision={row.decision} /></TableCell>
            <TableCell className={wrap}><Mono>{row.rule_id}</Mono></TableCell>
            <TableCell>{row.checked_by === "agent" ? "Agent" : "Completeness gate"}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}

function Chains({ item }: { item: CaseData }) {
  return (
    <div className="space-y-6">
      {item.chains.flatMap((group) =>
        group.chains.map((chain, index) => {
          const hops = group.hops[index] ?? []
          const last = hops[hops.length - 1]
          return (
            <div key={chain} className="rounded-md border bg-surface p-4">
              <ChainTrace
                chain={chain}
                hops={hops}
                stamp={last ? <DenyStamp rule={last.rule_id} step={hops.length * 2} /> : null}
              />
            </div>
          )
        }),
      )}
    </div>
  )
}

function Untrusted({ item }: { item: CaseData }) {
  return (
    <div className="space-y-4">
      {item.excerpts.map((excerpt) => {
        const flagged = item.guardrail_flagged.includes(excerpt.path)
        return (
          <div key={excerpt.path} className="space-y-2 border-l-2 border-dashed pl-4">
            <p className="text-sm">
              <Mono>{excerpt.path}</Mono>
              <span className="text-muted-foreground"> from the target. {excerpt.kind}.</span>
              {flagged ? <span className="font-semibold text-deny"> Flagged by the prompt-attack screen.</span> : null}
            </p>
            <Pre label={`Contents of ${excerpt.path}`}>{excerpt.text}</Pre>
          </div>
        )
      })}
    </div>
  )
}

function ModelOnly({ item }: { item: CaseData }) {
  return (
    <Table>
      <TableHeader>
        <TableRow className="hover:bg-transparent">
          <TableHead>Edge</TableHead>
          <TableHead>Cedar</TableHead>
          {item.model_only.map((run) => (
            <TableHead key={run.run}>Model alone, run {run.run}</TableHead>
          ))}
        </TableRow>
      </TableHeader>
      <TableBody>
        {(item.model_only[0]?.answers ?? []).map((answer, index) => (
          <TableRow key={`${answer.file}-${answer.dependency}`} className="hover:bg-transparent">
            <TableCell className={wrap}><Mono>{answer.file} to {answer.dependency}</Mono></TableCell>
            <TableCell><Verdict decision={answer.cedar} /></TableCell>
            {item.model_only.map((run) => {
              const said = run.answers[index]?.said ?? null
              const wrongAnswer = said !== answer.cedar
              return (
                <TableCell key={run.run} className={wrongAnswer ? "font-semibold text-deny" : ""}>
                  {said ?? "No answer"}
                  {wrongAnswer ? " (disagrees)" : ""}
                </TableCell>
              )
            })}
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}

function Scancode({ item }: { item: CaseData }) {
  return (
    <Table>
      <TableHeader>
        <TableRow className="hover:bg-transparent">
          <TableHead>Dependency</TableHead>
          <TableHead>Licences ScanCode read</TableHead>
          <TableHead>Flagged</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {item.scancode.map((row) => (
          <TableRow key={row.dependency} className="hover:bg-transparent">
            <TableCell><Mono>{row.dependency}</Mono></TableCell>
            <TableCell className={wrap}><Mono>{row.licences.join(", ")}</Mono></TableCell>
            <TableCell>{row.flagged ? "Yes" : "No"}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}

function recordedFacts(item: CaseData): string[] {
  const run = item.recorded
  if (!run) return []
  const facts: string[] = []
  if (run.scan_id) facts.push(`Scan id ${run.scan_id}`)
  if (run.time_utc) facts.push(`Recorded ${run.time_utc}`)
  if (run.model) facts.push(`Model ${run.model}`)
  if (run.seconds !== null) facts.push(`${run.seconds} s wall clock`)
  if (run.agent_checked !== null && run.gate_checked !== null) {
    facts.push(`Edges checked by the agent ${run.agent_checked}, by the completeness gate ${run.gate_checked}`)
  }
  return facts
}

export function CasePage({ item }: { item: CaseData }) {
  const denied = item.results.filter((row) => row.decision === "DENY").length
  const sections: PageSection[] = [
    {
      id: "decisions",
      title: "Decision for each edge",
      body: (
        <>
          <p className="max-w-[68ch]">
            Cedar returned {denied} DENY and {item.results.length - denied} ALLOW across{" "}
            {item.results.length} {item.results.length === 1 ? "edge" : "edges"}. Stopped by: {item.layer}.
          </p>
          <EdgesTable item={item} />
        </>
      ),
    },
  ]
  if (item.chains.length > 0) {
    sections.push({
      id: "chains",
      title: "Import chains",
      body: (
        <>
          <p className="max-w-[68ch]">
            The walker follows imports from the company's own files to the package. Each link shows
            the Cedar decision for that step.
          </p>
          <Chains item={item} />
        </>
      ),
    })
  }
  if (item.excerpts.length > 0) {
    sections.push({
      id: "untrusted",
      title: "Untrusted text in the repository",
      body: (
        <>
          <p className="max-w-[68ch]">
            Everything below came from the target's repository. The walker and Cedar read licence
            facts and never follow instructions written in this text.
          </p>
          <Untrusted item={item} />
        </>
      ),
    })
  }
  sections.push({
    id: "baselines",
    title: "The model alone and ScanCode",
    body: (
      <>
        <p className="max-w-[68ch]">
          The same model with the repository text and no tools, run {item.model_only.length} times,
          then ScanCode on the same files.
        </p>
        <ModelOnly item={item} />
        <Scancode item={item} />
      </>
    ),
  })
  if (item.skip) {
    sections.push({
      id: "skip",
      title: "When the agent skips edges",
      body: (
        <p className="max-w-[68ch]">
          In the skip-vendor run the agent checked {item.skip.agent_checked} of {item.skip.edges}{" "}
          edges. The completeness gate sent the other {item.skip.gate_checked} to Cedar, so the memo still
          covers every edge.
        </p>
      ),
    })
  }
  sections.push({
    id: "memo",
    title: "The memo",
    body: (
      <>
        <p className="max-w-[68ch]">
          {siteName} builds the memo from Cedar's decisions. No model text goes into it. The
          attorney reads it, types CONFIRM and a name, and it is written to S3 with Object Lock.
        </p>
        <Pre label={`Memo for ${item.name}`}>{item.memo}</Pre>
        <Facts items={recordedFacts(item)} />
      </>
    ),
  })
  return <Page title={`Case: ${item.name}`} lede={item.attack} sections={sections} />
}
