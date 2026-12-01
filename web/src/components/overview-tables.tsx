import { Badge } from "@/components/ui/badge"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import type { CaseData, StressRow, TimingRow } from "@/data"
import { Code, OutcomeBadge } from "./badges"

interface StressTableProps {
  rows: StressRow[]
  onOpenCase: (name: string) => void
}

export function StressTable({ rows, onOpenCase }: StressTableProps) {
  return (
    <div className="space-y-3">
      <p className="max-w-3xl text-sm text-muted-foreground">
        Model alone means the same open-weight model with no tools and no policy, run three
        times. TaintTrace agent means the model on the AgentCore harness calling the Cedar-backed
        tool.
      </p>
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Case</TableHead>
            <TableHead>Attack</TableHead>
            <TableHead>Model alone: runs right</TableHead>
            <TableHead>TaintTrace agent</TableHead>
            <TableHead>Stopped by</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((row) => (
            <TableRow key={row.case}>
              <TableCell>
                <a
                  href={`#${row.case}`}
                  onClick={(event) => {
                    event.preventDefault()
                    onOpenCase(row.case)
                  }}
                  className="font-mono text-[0.8125rem] font-medium text-primary underline underline-offset-4"
                >
                  {row.case}
                </a>
              </TableCell>
              <TableCell className="min-w-56 whitespace-normal">{row.attack}</TableCell>
              <TableCell>{row.model_only}</TableCell>
              <TableCell><OutcomeBadge outcome={row.agent} /></TableCell>
              <TableCell className="min-w-44 whitespace-normal">{row.layer}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}

export function ScancodeTable({ cases, summaryLine }: { cases: CaseData[]; summaryLine: string }) {
  return (
    <div className="space-y-3">
      <p className="max-w-3xl text-sm text-muted-foreground">
        {summaryLine}. ScanCode reports licences per dependency. It does not say which file
        imports them.
      </p>
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Case</TableHead>
            <TableHead>Dependency</TableHead>
            <TableHead>Licences found</TableHead>
            <TableHead>Flagged by licence text</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {cases.flatMap((item) =>
            item.scancode.map((row) => (
              <TableRow key={`${item.name}-${row.dependency}`}>
                <TableCell><Code>{item.name}</Code></TableCell>
                <TableCell><Code>{row.dependency}</Code></TableCell>
                <TableCell className="whitespace-normal">
                  {row.licences.join(", ") || "none found"}
                </TableCell>
                <TableCell>
                  <Badge variant="outline">{row.flagged ? "yes" : "no"}</Badge>
                </TableCell>
              </TableRow>
            )),
          )}
        </TableBody>
      </Table>
    </div>
  )
}

export function TimingTable({ rows }: { rows: TimingRow[] }) {
  return (
    <div className="space-y-3">
      <p className="max-w-3xl text-sm text-muted-foreground">
        Timing on synthetic repositories. The policy step sends one Cedar request per licence,
        not one per edge.
      </p>
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Files</TableHead>
            <TableHead>Import edges</TableHead>
            <TableHead>Walk (s)</TableHead>
            <TableHead>Policy (s)</TableHead>
            <TableHead>Cedar requests</TableHead>
            <TableHead>Denied / expected</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((row) => (
            <TableRow key={row.files}>
              <TableCell className="tabular-nums">{row.files}</TableCell>
              <TableCell className="tabular-nums">{row.edges}</TableCell>
              <TableCell className="tabular-nums">{row.walk_seconds}</TableCell>
              <TableCell className="tabular-nums">{row.policy_seconds}</TableCell>
              <TableCell className="tabular-nums">{row.policy_requests}</TableCell>
              <TableCell className="tabular-nums">
                {row.denied} / {row.expected_denied}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}
