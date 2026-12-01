import { Details, Facts, Mono, Pre } from "@/components/blocks"
import { Page } from "@/components/page"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { extraSection, field } from "@/data"
import { site } from "@/site"

const wrap = "whitespace-normal"

const plainWords: Record<string, string> = {
  "R1-permissive-allow": "Allows permissive licences such as MIT, BSD and Apache-2.0.",
  "R2-strong-copyleft-deny": "Denies GPL-family licences when the product is distributed and the package ships inside it, unless counsel has waived that package.",
  "R3-network-copyleft-deny": "Denies AGPL-family licences when the package ships, unless counsel has waived that package.",
  "R4-unverified-licence-deny": "Denies a package whose licence cannot be verified, including one whose metadata and licence text disagree.",
  "R5-dev-linkage-allow": "Allows packages used only for development or tests, which do not ship in the product.",
  "R6-counsel-waiver-permit": "Allows a package that counsel has waived in writing, and records the waiver in the memo.",
  "R7-internal-copyleft-allow": "Allows GPL-family licences when the product is for internal use only and is not distributed.",
}

const effects: Record<string, string> = {
  "R1": "Permit",
  "R2": "Forbid",
  "R3": "Forbid",
  "R4": "Forbid",
  "R5": "Permit",
  "R6": "Permit",
  "R7": "Permit",
}

function effectOf(id: string): string {
  return effects[id.split("-")[0] ?? ""] ?? ""
}

export function Policy() {
  const section = extraSection(site, "policy")
  const edit = section.rows.find((row) => field(row, "case") === "policy edit diff")
  const edits = section.rows.filter((row) => field(row, "case").startsWith("internal policy edit"))
  const cases = section.rows.filter((row) => field(row, "case").startsWith("policy case"))
  return (
    <Page
      title="The Cedar policy"
      lede="Seven rules decide every edge. They live in Amazon Verified Permissions, outside the model's reach, and a forbid rule always beats a permit rule."
      sections={[
        {
          id: "rules",
          title: "Rules R1 to R7 in plain words",
          body: (
            <>
              <Table>
                <TableHeader>
                  <TableRow className="hover:bg-transparent">
                    <TableHead>Rule</TableHead>
                    <TableHead>Effect</TableHead>
                    <TableHead>What it does</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {site.cedar_rules.map((rule) => (
                    <TableRow key={rule.id} className="hover:bg-transparent">
                      <TableCell className={wrap}><Mono>{rule.id}</Mono></TableCell>
                      <TableCell>{effectOf(rule.id)}</TableCell>
                      <TableCell className={wrap}>{plainWords[rule.id] ?? ""}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <p className="max-w-[68ch]">
                R2, R3 and R4 forbid, so they win over R5, R6 and R7. When no rule matches, Cedar
                denies by default and the memo shows <Mono>NO_MATCH_DEFAULT_DENY</Mono>.
              </p>
              <div className="space-y-2">
                {site.cedar_rules.map((rule) => (
                  <Details key={rule.id} summary={`Cedar source of ${rule.id}`}>
                    <Pre label={`Cedar source of ${rule.id}`}>{rule.source}</Pre>
                  </Details>
                ))}
              </div>
            </>
          ),
        },
        {
          id: "edit",
          title: "Change one rule and the memo changes",
          body: (
            <>
              <p className="max-w-[68ch]">
                On the internal-use case I removed one condition from R2, and scanned again with no
                model involved. The memo changed. I restored the rule and the memo came back
                identical. The policy, not the model, sets the outcome.
              </p>
              {edit ? <Pre label="Policy edit diff">{field(edit, "memo")}</Pre> : null}
              <Facts items={[...section.stats, ...(edit ? [field(edit, "verdict")] : [])]} />
              <div className="space-y-2">
                {edits.map((row) => (
                  <Details key={field(row, "scan_id")} summary={`Memo: ${field(row, "case")}`}>
                    <Pre label={`Memo for ${field(row, "case")}`}>{field(row, "memo")}</Pre>
                  </Details>
                ))}
              </div>
            </>
          ),
        },
        {
          id: "cases",
          title: "Four cases that exercise the policy",
          body: (
            <>
              <p className="max-w-[68ch]">
                These cases cover linkage, internal use, a counsel waiver and a waiver that names
                the wrong package. Each ran with the model removed and matched its expected rule
                ids.
              </p>
              <Table>
                <TableHeader>
                  <TableRow className="hover:bg-transparent">
                    <TableHead>Case</TableHead>
                    <TableHead>Result</TableHead>
                    <TableHead>Scan id</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {cases.map((row) => (
                    <TableRow key={field(row, "scan_id")} className="hover:bg-transparent">
                      <TableCell>{field(row, "case").replace("policy case ", "")}</TableCell>
                      <TableCell>{field(row, "verdict")}</TableCell>
                      <TableCell className={wrap}><Mono>{field(row, "scan_id")}</Mono></TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <div className="space-y-2">
                {cases.map((row) => (
                  <Details key={field(row, "scan_id")} summary={`Memo: ${field(row, "case")}`}>
                    <Pre label={`Memo for ${field(row, "case")}`}>{field(row, "memo")}</Pre>
                  </Details>
                ))}
              </div>
            </>
          ),
        },
      ]}
    />
  )
}
