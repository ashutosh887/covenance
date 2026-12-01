import { Mono } from "@/components/blocks"
import { Page } from "@/components/page"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { siteName } from "@/links"

const wrap = "whitespace-normal"

const parts = [
  { part: "Walker", decides: "Which files import which packages, and each package's licence and linkage. It reads licence text and metadata, and marks a package unverified when they disagree. No model is involved." },
  { part: "Cedar in Verified Permissions", decides: "ALLOW or DENY for every edge, with the id of the rule that decided. It is the only place a licence is allowed or denied." },
  { part: "Model", decides: "Nothing about licences. It passes a scan id and edge ids to one tool and repeats what comes back." },
  { part: "Completeness gate", decides: "Which edges the agent skipped. It sends them to Cedar before the memo is built." },
  { part: "Prompt-attack screen", decides: "Nothing. It reports repository files that look like injections, and the memo lists them." },
  { part: "Memo builder", decides: "How Cedar's decisions are written up. No model text goes into the memo." },
  { part: "Attorney", decides: "Whether to sign. She reads the memo and types CONFIRM and her name, and only then is it written to the Object Lock bucket." },
]

const services = [
  { name: "Amazon Bedrock AgentCore harness", use: "The managed agent loop, with one allowed tool." },
  { name: "AgentCore Identity", use: "Holds the model key so it is not in the repository or the harness config." },
  { name: "AgentCore Gateway", use: "Exposes the edge-checking Lambda to the agent as one tool." },
  { name: "AWS Lambda", use: "Two functions: check_edge asks Cedar, and finalize runs the gate, the screen and the memo." },
  { name: "Amazon Verified Permissions", use: "Stores the Cedar policy and returns each decision." },
  { name: "Amazon Bedrock Guardrails", use: "The prompt-attack screen, in report-only mode." },
  { name: "Amazon S3 with Object Lock", use: "Scan records in one bucket and confirmed memos in a governance-mode bucket." },
  { name: "AWS IAM", use: "One role per component, and the only identity that can write a memo." },
  { name: "Amazon CloudWatch Logs", use: "Traces of each runtime session." },
]

export function HowItWorks() {
  return (
    <Page
      title="How it works"
      lede={`${siteName} splits the job so that code does everything a lawyer must be able to audit, and the model does only the part that needs language.`}
      sections={[
        {
          id: "architecture",
          title: "Architecture",
          body: (
            <figure className="space-y-2 overflow-x-auto">
              <img
                src="/diagrams/architecture.svg"
                alt="Architecture: the runner uploads the repository's edges to S3, the AgentCore agent calls one gateway tool, a Lambda asks Verified Permissions for each decision, and the finalize Lambda builds the memo from the stored decisions"
                width={1200}
                height={900}
                className="h-auto w-full min-w-[44rem] rounded-md border bg-surface lg:min-w-0"
              />
              <figcaption className="text-sm text-muted-foreground">
                The agent can reach one tool. The memo is built from stored decisions, outside the
                agent's reach.
              </figcaption>
            </figure>
          ),
        },
        {
          id: "sequence",
          title: "One scan, step by step",
          body: (
            <figure className="space-y-2 overflow-x-auto">
              <img
                src="/diagrams/scan-sequence.svg"
                alt="Scan sequence: the walker emits edges, the agent submits edge ids, Cedar returns decisions, the gate re-checks skipped edges, the memo is built, and the attorney confirms before the memo is written to S3 with Object Lock"
                width={1200}
                height={1010}
                className="h-auto w-full min-w-[44rem] rounded-md border bg-surface lg:min-w-0"
              />
            </figure>
          ),
        },
        {
          id: "decides",
          title: "What each part decides",
          body: (
            <Table>
              <TableHeader>
                <TableRow className="hover:bg-transparent">
                  <TableHead>Part</TableHead>
                  <TableHead>What it decides</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {parts.map((row) => (
                  <TableRow key={row.part} className="hover:bg-transparent">
                    <TableCell className={`${wrap} font-semibold`}>{row.part}</TableCell>
                    <TableCell className={`${wrap} max-w-[60ch]`}>{row.decides}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ),
        },
        {
          id: "services",
          title: "AWS services in use",
          body: (
            <>
              <Table>
                <TableHeader>
                  <TableRow className="hover:bg-transparent">
                    <TableHead>Service</TableHead>
                    <TableHead>Role here</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {services.map((row) => (
                    <TableRow key={row.name} className="hover:bg-transparent">
                      <TableCell className={`${wrap} font-semibold`}>{row.name}</TableCell>
                      <TableCell className={wrap}>{row.use}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <p className="max-w-[68ch] text-sm text-muted-foreground">
                The model is <Mono>openai.gpt-oss-120b</Mono> through the Bedrock OpenAI-compatible
                endpoint. Because code decides every edge, swapping the model changes the prose and
                nothing else.
              </p>
            </>
          ),
        },
      ]}
    />
  )
}
