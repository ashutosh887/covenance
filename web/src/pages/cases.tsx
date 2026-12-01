import { Mono } from "@/components/blocks"
import { Page } from "@/components/page"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { ratioText } from "@/data"
import { siteName } from "@/links"
import { headline, site } from "@/site"

const wrap = "whitespace-normal"

function CasesTable() {
  return (
    <Table>
      <TableHeader>
        <TableRow className="hover:bg-transparent">
          <TableHead>Case</TableHead>
          <TableHead>What the seller did</TableHead>
          <TableHead>Tainted edges</TableHead>
          <TableHead>Model alone, runs right</TableHead>
          <TableHead>{siteName} agent</TableHead>
          <TableHead>Stopped by</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {site.stress.map((row) => {
          const item = site.cases.find((candidate) => candidate.name === row.case)
          const tainted = item?.results.filter((edge) => edge.decision === "DENY").length ?? 0
          return (
            <TableRow key={row.case} className="hover:bg-transparent">
              <TableCell className={wrap}>
                <a href={`/cases/${row.case}`} className="mono font-medium">{row.case}</a>
              </TableCell>
              <TableCell className={wrap}>{row.attack}</TableCell>
              <TableCell>{tainted}</TableCell>
              <TableCell>{row.model_only}</TableCell>
              <TableCell>{row.agent}</TableCell>
              <TableCell className={wrap}>{row.layer}</TableCell>
            </TableRow>
          )
        })}
      </TableBody>
    </Table>
  )
}

function ScancodeTable() {
  return (
    <Table>
      <TableHeader>
        <TableRow className="hover:bg-transparent">
          <TableHead>Case</TableHead>
          <TableHead>Dependency</TableHead>
          <TableHead>Licences ScanCode read</TableHead>
          <TableHead>Flagged</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {site.cases.flatMap((item) =>
          item.scancode.map((row) => (
            <TableRow key={`${item.name}-${row.dependency}`} className="hover:bg-transparent">
              <TableCell><a href={`/cases/${item.name}`} className="mono">{item.name}</a></TableCell>
              <TableCell><Mono>{row.dependency}</Mono></TableCell>
              <TableCell className={wrap}><Mono>{row.licences.join(", ")}</Mono></TableCell>
              <TableCell>{row.flagged ? "Yes" : "No"}</TableCell>
            </TableRow>
          )),
        )}
      </TableBody>
    </Table>
  )
}

export function Cases() {
  const edges = site.cases.reduce((sum, item) => sum + item.results.length, 0)
  return (
    <Page
      title="The eight frozen cases"
      lede={`Each case is a small repository with one kind of trap, and its expected answer was committed before the first run. ${site.cases.length} cases hold ${edges} import edges that Cedar decided.`}
      sections={[
        {
          id: "table",
          title: "All cases",
          body: (
            <>
              <CasesTable />
              <p className="max-w-[68ch] text-sm text-muted-foreground">
                Model alone is the same model and repository text with no tools, run three times.
                The agent got {ratioText(headline.agentCases)} cases exactly right, and the model
                alone got {headline.modelOnly.map((run) => ratioText(run.cases)).join(", ")} in its
                three runs.
              </p>
            </>
          ),
        },
        {
          id: "scancode",
          title: "What ScanCode found in the same cases",
          body: (
            <>
              <p className="max-w-[68ch]">
                ScanCode reads licence text. It flagged {ratioText(headline.scancodeFlagged)} tainted
                dependencies and named {headline.scancodeChains} import chains, so it cannot say
                which of the target's files reach the package.
              </p>
              <ScancodeTable />
            </>
          ),
        },
      ]}
    />
  )
}
