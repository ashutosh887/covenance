import { AlertCircle, ChevronDown } from "lucide-react"
import { useMemo } from "react"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Card, CardContent } from "@/components/ui/card"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { TooltipProvider } from "@/components/ui/tooltip"
import { CaseReview } from "@/components/case-review"
import { ExtraSections } from "@/components/extra-sections"
import { Header } from "@/components/header"
import { Headline } from "@/components/headline"
import { ScancodeTable, StressTable, TimingTable } from "@/components/overview-tables"
import { parseHeadline, loadSite, type Headline as HeadlineData, type SiteData } from "@/data"
import { useHashCase } from "@/hooks/use-hash-case"

interface Loaded {
  site: SiteData
  headline: HeadlineData
}

function load(): Loaded | Error {
  try {
    const site = loadSite()
    return { site, headline: parseHeadline(site.summary) }
  } catch (error) {
    return error instanceof Error ? error : new Error(String(error))
  }
}

function LoadFailure({ error }: { error: Error }) {
  return (
    <main className="mx-auto max-w-3xl p-8">
      <Alert variant="destructive">
        <AlertCircle aria-hidden />
        <AlertTitle>The page cannot show its figures</AlertTitle>
        <AlertDescription>
          {error.message}. Run scripts/build_site.py again, then rebuild the page.
        </AlertDescription>
      </Alert>
    </main>
  )
}

function Review({ site, headline }: Loaded) {
  const names = useMemo(() => site.cases.map((item) => item.name), [site])
  const [selected, select] = useHashCase(names)
  const scancodeLine = site.summary.find((line) => line.startsWith("scancode:")) ?? ""

  return (
    <TooltipProvider>
      <a
        href="#case-review"
        className="sr-only focus:not-sr-only focus:absolute focus:z-10 focus:bg-primary focus:px-4 focus:py-2 focus:text-primary-foreground"
      >
        Skip to the case review
      </a>
      <Header model={site.model} />
      <main className="mx-auto max-w-6xl space-y-12 px-5 py-10 sm:px-8">
        <Headline headline={headline} />
        <CaseReview site={site} selected={selected} onSelect={select} />
        <section aria-labelledby="stress-title" className="space-y-3">
          <h2 id="stress-title" className="text-2xl font-semibold">
            Stress table: eight cases, two ways to review
          </h2>
          <Card>
            <CardContent>
              <Tabs defaultValue="stress">
                <TabsList variant="line" className="h-auto! flex-wrap">
                  <TabsTrigger value="stress">All eight cases</TabsTrigger>
                  <TabsTrigger value="scancode">ScanCode baseline</TabsTrigger>
                  <TabsTrigger value="timing">Timing</TabsTrigger>
                </TabsList>
                <TabsContent value="stress" className="pt-3">
                  <StressTable
                    rows={site.stress}
                    onOpenCase={(name) => {
                      select(name)
                      document.getElementById("case-review")?.scrollIntoView()
                    }}
                  />
                </TabsContent>
                <TabsContent value="scancode" className="pt-3">
                  <ScancodeTable cases={site.cases} summaryLine={scancodeLine} />
                </TabsContent>
                <TabsContent value="timing" className="pt-3">
                  <TimingTable rows={site.timing} />
                </TabsContent>
              </Tabs>
            </CardContent>
          </Card>
        </section>
        <ExtraSections extras={site.extras ?? {}} />
        <section aria-labelledby="check-title" className="space-y-2">
          <h2 id="check-title" className="text-2xl font-semibold">
            How to check it yourself
          </h2>
          <p className="max-w-3xl text-sm">
            Every number above is printed by one script from the recorded rows. In the TaintTrace
            repository, run <code className="font-mono">python scripts/recount.py</code> and compare
            its output with the full recount below. This page was built from those rows
            {site.built_utc ? ` on ${site.built_utc}` : ""}.
          </p>
        </section>
        <Collapsible className="rounded-md border bg-card">
          <CollapsibleTrigger className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left font-medium">
            Full recount output
            <ChevronDown className="size-4" aria-hidden />
          </CollapsibleTrigger>
          <CollapsibleContent>
            <ScrollArea className="max-h-96 border-t">
              <pre className="overflow-x-auto p-4 font-mono text-[0.8125rem]">{site.recount}</pre>
            </ScrollArea>
          </CollapsibleContent>
        </Collapsible>
      </main>
      <footer className="mx-auto max-w-6xl px-5 pb-12 text-sm text-muted-foreground sm:px-8">
        Static page. Every figure comes from committed files in results/ and is rebuilt by
        scripts/build_site.py, then pnpm build in web/.
      </footer>
    </TooltipProvider>
  )
}

export function App() {
  const loaded = useMemo(load, [])
  if (loaded instanceof Error) return <LoadFailure error={loaded} />
  return <Review site={loaded.site} headline={loaded.headline} />
}
