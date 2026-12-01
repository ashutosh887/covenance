import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import type { Headline as HeadlineData } from "@/data"
import { CountLine, Meter } from "./meter"

export function Headline({ headline }: { headline: HeadlineData }) {
  const modelEdges = headline.modelOnly.map((run) => `${run.edges.hit}/${run.edges.total}`).join(", ")
  return (
    <section aria-labelledby="headline-title" className="space-y-3">
      <div>
        <h2 id="headline-title" className="text-2xl font-semibold">
          What the recorded runs show
        </h2>
        <p className="mt-1 max-w-3xl text-sm text-muted-foreground">
          Three ways to review the same eight repositories. Each figure is printed by{" "}
          <code className="font-mono text-[0.8125rem]">scripts/recount.py</code> from the files in{" "}
          <code className="font-mono text-[0.8125rem]">results/</code>.
        </p>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <Card className="border-t-4 border-t-allow">
          <CardHeader>
            <CardTitle className="text-lg">TaintTrace agent</CardTitle>
            <CardDescription>Model calls the Cedar-backed tool</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <Meter label="Cases exact" ratio={headline.agentCases} tone="good" />
            <Meter label="Tainted edges denied with a rule id" ratio={headline.agentEdges} tone="good" />
            <Meter label="Skip-vendor runs exact (gate)" ratio={headline.gateRuns} tone="good" />
            <CountLine label="Edges the agent never saw, checked by the gate" value={headline.gateEdgesChecked} />
          </CardContent>
        </Card>
        <Card className="border-t-4 border-t-deny">
          <CardHeader>
            <CardTitle className="text-lg">Model alone</CardTitle>
            <CardDescription>No tools and no policy, three runs</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {headline.modelOnly.map((run) => (
              <Meter key={run.run} label={`Run ${run.run}: cases right`} ratio={run.cases} tone="bad" />
            ))}
            <p className="border-t pt-2 text-sm text-muted-foreground">
              Tainted edges denied per run: <span className="font-medium text-foreground">{modelEdges}</span>
            </p>
          </CardContent>
        </Card>
        <Card className="border-t-4 border-t-primary">
          <CardHeader>
            <CardTitle className="text-lg">ScanCode baseline</CardTitle>
            <CardDescription>Licence scan with no import graph</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <Meter
              label="Tainted dependencies flagged by licence text"
              ratio={headline.scancodeFlagged}
              tone="neutral"
            />
            <CountLine label="Import chains" value={headline.scancodeChains} />
            <CountLine label="Importing files named" value={headline.scancodeFilesNamed} />
          </CardContent>
        </Card>
      </div>
      <p className="text-sm text-muted-foreground">
        With the model removed, the code path alone gets {headline.noModelCases.hit}/
        {headline.noModelCases.total} cases exact.
      </p>
    </section>
  )
}
