import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import type { SiteData } from "@/data"
import { useMediaQuery } from "@/hooks/use-media-query"
import { OutcomeBadge } from "./badges"
import { CasePanel } from "./case-panel"

interface CaseReviewProps {
  site: SiteData
  selected: string
  onSelect: (name: string) => void
}

export function CaseReview({ site, selected, onSelect }: CaseReviewProps) {
  const sidebar = useMediaQuery("(min-width: 1024px)")
  return (
    <section id="case-review" aria-labelledby="case-title" className="scroll-mt-4 space-y-3">
      <h2 id="case-title" className="text-2xl font-semibold">
        Review a case
      </h2>
      <Tabs
        value={selected}
        onValueChange={(value) => onSelect(String(value))}
        orientation={sidebar ? "vertical" : "horizontal"}
        className="gap-4 lg:flex-row lg:items-start"
      >
        <TabsList
          aria-label="Cases"
          className="h-auto! w-full max-w-full flex-row justify-start gap-1 overflow-x-auto rounded-md border bg-card p-1 lg:sticky lg:top-4 lg:w-60 lg:shrink-0 lg:flex-col lg:overflow-visible"
        >
          {site.cases.map((item) => {
            const stress = site.stress.find((row) => row.case === item.name)
            return (
              <TabsTrigger
                key={item.name}
                value={item.name}
                className="h-auto! flex-none justify-between gap-3 px-3 py-2 data-active:bg-primary! data-active:text-primary-foreground! lg:w-full"
              >
                <span className="font-mono text-[0.8125rem]">{item.name}</span>
                {stress ? <OutcomeBadge outcome={stress.agent} /> : null}
              </TabsTrigger>
            )
          })}
        </TabsList>
        {site.cases.map((item) => (
          <TabsContent
            key={item.name}
            value={item.name}
            className="min-w-0 flex-1 rounded-md border bg-card p-4 text-base sm:p-6"
          >
            <CasePanel data={item} stress={site.stress.find((row) => row.case === item.name)} />
          </TabsContent>
        ))}
      </Tabs>
    </section>
  )
}
