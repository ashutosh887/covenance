import { Details, Facts, Mono, Pre } from "@/components/blocks"
import { Page } from "@/components/page"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { extraSection, field } from "@/data"
import { site } from "@/site"

const wrap = "whitespace-normal"

const meanings: Record<string, string> = {
  agent_role_assume_denied: "A user tries to assume the agent's role.",
  agent_write_denied: "A memo write with the agent's permission set.",
  mantle_model_call: "Model calls through the scoped key. The permitted model answers and other models are refused.",
  mantle_model_simulation: "Policy simulation. The permitted model is allowed and other models are denied.",
  mantle_policy_change: "Setup of the user policy that limits the key to one model.",
  memo_identity: "Setup of the memo-writer role.",
  memo_write_denial: "Policy simulation of memo writes by the other identities.",
  memo_writer_test_write: "The memo-writer role writes a test object.",
  object_lock_delete_marker: "Deleting without a version id.",
  object_lock_delete_refusal: "Deleting a locked version.",
  object_lock_retention_shortening_refusal: "Shortening the retention of a locked version.",
  object_lock_setup: "Setup of Object Lock on the memo bucket.",
  object_lock_state_after: "Reading versions and retention after the attempts.",
  "gateway tool probe": "Extra arguments sent straight to the gateway tool.",
}

export function Proofs() {
  const section = extraSection(site, "proofs")
  return (
    <Page
      title="What the agent cannot do"
      lede="Prompts are not controls. These are the attempts that AWS itself refused or ignored, with the request ids and time windows from the recorded runs."
      sections={[
        {
          id: "proofs",
          title: "Attempts and outcomes",
          body: (
            <>
              <Facts items={section.stats} />
              <Table>
                <TableHeader>
                  <TableRow className="hover:bg-transparent">
                    <TableHead>Attempt</TableHead>
                    <TableHead>Outcome</TableHead>
                    <TableHead>Window (UTC)</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {section.rows.map((row) => (
                    <TableRow key={field(row, "proof")} className="hover:bg-transparent">
                      <TableCell className={wrap}>
                        <Mono>{field(row, "proof")}</Mono>
                        <br />
                        <span className="text-muted-foreground">{meanings[field(row, "proof")] ?? ""}</span>
                      </TableCell>
                      <TableCell className={wrap}>{field(row, "verdict")}</TableCell>
                      <TableCell className={wrap}><Mono>{field(row, "window_utc")}</Mono></TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </>
          ),
        },
        {
          id: "events",
          title: "Recorded events",
          body: (
            <div className="space-y-2">
              {section.rows.map((row) => (
                <Details key={field(row, "proof")} summary={field(row, "proof")}>
                  <Pre label={`Events for ${field(row, "proof")}`}>{field(row, "events")}</Pre>
                </Details>
              ))}
            </div>
          ),
        },
      ]}
    />
  )
}
