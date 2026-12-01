import { Pre, Mono } from "@/components/blocks"
import { Page } from "@/components/page"
import { siteName } from "@/links"
import { site } from "@/site"

export function Recount() {
  return (
    <Page
      title="Recount"
      lede="Every number on this site is printed by one script from the recorded rows. Run it yourself and compare."
      sections={[
        {
          id: "reproduce",
          title: "Reproduce the numbers",
          body: (
            <div className="space-y-3">
              <p className="max-w-[68ch]">
                In the {siteName} repository, run this command. It reads the files in{" "}
                <Mono>results/</Mono> and prints the output below.
              </p>
              <Pre label="Command">{"python scripts/recount.py"}</Pre>
              <p className="max-w-[68ch] text-sm text-muted-foreground">
                This page was built from those rows on {site.built_utc}.
              </p>
            </div>
          ),
        },
        {
          id: "output",
          title: "Full recount output",
          body: <Pre label="Full recount output">{site.recount}</Pre>,
        },
      ]}
    />
  )
}
