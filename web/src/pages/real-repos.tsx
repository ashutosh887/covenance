import { Facts, Mono } from "@/components/blocks"
import { Page } from "@/components/page"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { extraSection, field } from "@/data"
import { siteName } from "@/links"
import { parseCounts, site } from "@/site"

const wrap = "whitespace-normal"

export function RealRepos() {
  const section = extraSection(site, "real_repo")
  return (
    <Page
      title="Real repositories"
      lede={`The frozen cases are small on purpose. These are public projects that ${siteName} scanned with the same walker and the same Cedar policy, beside ScanCode on the same checkout.`}
      sections={[
        {
          id: "results",
          title: "What each tool said",
          body: (
            <>
              <Table>
                <TableHeader>
                  <TableRow className="hover:bg-transparent">
                    <TableHead>Repository</TableHead>
                    <TableHead>{siteName}</TableHead>
                    <TableHead>ScanCode</TableHead>
                    <TableHead>Hand check</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {section.rows.map((row) => (
                    <TableRow key={field(row, "scan_id")} className="hover:bg-transparent">
                      <TableCell className={wrap}>
                        <a href={field(row, "url")}>{field(row, "repo")}</a>
                        <br />
                        <Mono className="text-muted-foreground">commit {field(row, "sha")}</Mono>
                      </TableCell>
                      <TableCell className={wrap}>
                        {field(row, "verdict")}
                        <ul className="mt-1 text-muted-foreground">
                          {parseCounts(field(row, "rules")).map(([rule, count]) => (
                            <li key={rule}><Mono>{rule}</Mono> {count}</li>
                          ))}
                        </ul>
                      </TableCell>
                      <TableCell className={wrap}>{field(row, "scancode")}</TableCell>
                      <TableCell className={wrap}>{field(row, "hand_check")}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <Facts items={section.stats} />
            </>
          ),
        },
        {
          id: "reading",
          title: "How to read these results",
          body: (
            <div className="max-w-[68ch] space-y-3">
              <p>
                Most packages ship without licence data in a form the walker can verify. Cedar's
                rule R4 denies them, and the memo says why. That is the cautious answer for a deal
                memo, and it is why some repositories show nearly every edge denied.
              </p>
              <p>
                The JavaScript repository is scanned twice. From the lockfile alone nearly every edge
                is denied for missing licence data. After <Mono>npm ci</Mono> installs the packages,
                the walker reads each package's own metadata and the denials fall to the ones that
                matter.
              </p>
              <p>
                Hand checks list what a person verified against each result, including the denials
                the walker got wrong. The rows are in <Mono>results/</Mono> in the repository.
              </p>
            </div>
          ),
        },
      ]}
    />
  )
}
