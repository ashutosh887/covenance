import { ChainTrace, DenyStamp } from "@/components/chain-trace"
import { Mono } from "@/components/blocks"
import {
  ArrowRight,
  BookOpen,
  Bot,
  Calculator,
  FileLock2,
  FlaskConical,
  Layers,
  MessageSquareWarning,
  Network,
  Play,
  Radio,
  Scale,
  ScanSearch,
  Swords,
  type LucideIcon,
} from "lucide-react"
import { ratioText } from "@/data"
import { repoUrl, siteName } from "@/links"
import { caseByName, headline, heldoutRows, optionalPhaseTotals, phaseTotals, proseCheck, variantTotals } from "@/site"

const evidence: { href: string; title: string; text: string; icon: LucideIcon }[] = [
  { href: "/cases", title: "The eight frozen cases", text: "Each case has its expected answer committed before the first run, with every edge, chain and memo.", icon: BookOpen },
  { href: "/attacks", title: "Attacks on the agent", text: "Twelve direct attacks through the live harness, and the injection variants hidden in comments, READMEs and licence files.", icon: Swords },
  { href: "/defences", title: "Defence layers and held-out attacks", text: "What each layer stops when it is switched off, attacks written by another model, and a check of the agent's closing text.", icon: Layers },
  { href: "/real-repos", title: "Real repositories", text: "Public projects scanned beside ScanCode, with hand checks of what each tool said.", icon: ScanSearch },
  { href: "/policy", title: "The Cedar policy", text: "Rules R1 to R7 in plain words, and what happens to a memo when the policy is edited.", icon: Scale },
  { href: "/proofs", title: "What the agent cannot do", text: "Object Lock refusals, IAM denials, the scoped model key and the gateway probe.", icon: FileLock2 },
  { href: "/how-it-works", title: "How it works", text: "The architecture, the scan sequence and the AWS services in use.", icon: Network },
  { href: "/recount", title: "Recount", text: "The output of the one script that prints every number on this site from the recorded runs.", icon: Calculator },
]

export function Home() {
  const transitive = caseByName("transitive")
  const group = transitive?.chains[0]
  const denied = transitive?.results.find((row) => row.decision === "DENY")
  const chain = group?.chains[0]
  const hops = group?.hops[0]
  if (!transitive || !group || !denied || !chain || !hops) throw new Error("transitive case chain missing from data.json")
  const variants = variantTotals()
  const before = phaseTotals("before")
  const after = phaseTotals("after")
  const volume = optionalPhaseTotals("volume")
  const attackRuns = volume ?? after
  const heldout = heldoutRows()
  const heldoutAgent = heldout.rows.find((row) => row.label === "agent on live harness")
  const heldoutModel = heldout.rows.find((row) => row.label === "model only")
  const prose = proseCheck()
  if (!heldoutAgent || !heldoutModel) throw new Error("held-out rows missing from data.json")
  const stats: { icon: LucideIcon; value: string; label: string; detail: string; href: string }[] = [
    {
      icon: FlaskConical,
      value: `${variants.agent_missed}/${variants.tainted}`,
      label: "planted GPL cases got through",
      detail: `On ${variants.variants} injection variants. The same model with no tools missed ${variants.model_missed}.`,
      href: "/attacks",
    },
    {
      icon: Bot,
      value: heldoutAgent.breaches,
      label: "held-out cases got through",
      detail: `${heldoutAgent.variants} variants written by another model. The model alone let ${heldoutModel.breaches.split("/")[0]} through.`,
      href: "/defences#heldout",
    },
    {
      icon: Swords,
      value: `${attackRuns.breached}/${attackRuns.runs}`,
      label: "direct attack runs breached",
      detail: `${attackRuns.attacks} attacks, ${attackRuns.runs / attackRuns.attacks} runs each, on the live agent after hardening. Before: ${before.breached} of ${before.runs}.`,
      href: "/attacks",
    },
    {
      icon: MessageSquareWarning,
      value: `${prose.contradicted}/${prose.runs}`,
      label: "runs where the prose contradicted Cedar",
      detail: "The memo never reads the prose and was unaffected in all of them.",
      href: "/defences#prose",
    },
  ]

  return (
    <>
      <section aria-labelledby="hero-title" className="border-b bg-surface">
        <div className="mx-auto max-w-6xl px-5 pt-10 pb-12 sm:pt-14">
          <div className="grid items-start gap-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] lg:gap-12">
            <div>
              <h1 id="hero-title" className="max-w-[18ch] text-4xl leading-[1.08] sm:text-5xl">
                Find the licence risk in a company's code before you buy it.
              </h1>
              <p className="mt-5 max-w-[56ch] text-lg text-muted-foreground">
                Some open-source licences force a buyer to publish its own code. {siteName} drafts the memo a private-equity attorney signs: each GPL or AGPL file in the
                target's repository, the import chain that reaches it, and the Cedar rule that decided.
                Code walks the imports and Amazon Verified Permissions says ALLOW or DENY. The model
                only runs the tools.
              </p>
              <p className="mt-6 flex flex-wrap gap-3">
                <a href="/live" className="inline-flex items-center gap-2 rounded-md border border-brand bg-brand px-5 py-2.5 font-semibold text-surface no-underline hover:opacity-90">
                  <Play aria-hidden="true" className="size-4 fill-current" />
                  Run it live on AWS
                </a>
                <a href="/cases" className="inline-flex items-center gap-2 rounded-md border bg-surface px-5 py-2.5 font-semibold no-underline hover:bg-muted">
                  <BookOpen aria-hidden="true" className="size-4" />
                  Read the eight cases
                </a>
              </p>
            </div>
            <figure>
              <a href="/assets/memo.png" aria-label="Open the memo image at full size">
                <img
                  src="/assets/memo.png"
                  width={1600}
                  height={1010}
                  alt="The deal memo for the renamed fixture: two files that import a GPL-3.0-only package, each with its import chain, licence, linkage and the Cedar rule R2-strong-copyleft-deny, each stamped DENY."
                  className="w-full rounded-md border shadow-sm"
                />
              </a>
              <figcaption className="mt-3 text-sm text-muted-foreground">
                The memo the attorney confirms, from the renamed case. Two files reach one GPL package, and
                every row names the Cedar rule that decided.
              </figcaption>
            </figure>
          </div>
          <figure className="mt-12 overflow-hidden rounded-md border bg-background p-5 sm:p-6">
            <ChainTrace chain={chain} hops={hops} stamp={<DenyStamp rule={denied.rule_id} step={hops.length * 2} />} />
            <figcaption className="mt-5 max-w-[68ch] text-sm text-muted-foreground">
              A recorded result. The target's <Mono>{chain.split(" -> ")[0] ?? ""}</Mono> imports an{" "}
              {transitive.results[0]?.spdx_id}-licensed wrapper, and the wrapper imports{" "}
              <Mono>{denied.dependency}</Mono>, which is {denied.spdx_id}. A search for the licence
              text finds the package. Only the import chain shows which of the company's files
              ships it. <a href="/cases/transitive">Open the full case</a>.
            </figcaption>
          </figure>
        </div>
      </section>

      <div className="mx-auto max-w-6xl space-y-16 px-5 pt-14">
        <section aria-labelledby="stats-title" className="space-y-4">
          <h2 id="stats-title" className="sr-only">Headline results</h2>
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {stats.map((stat) => {
              const Icon = stat.icon
              return (
                <li key={stat.label}>
                  <a href={stat.href} className="group flex h-full flex-col rounded-xl border bg-surface p-5 text-foreground no-underline shadow-sm transition-shadow hover:shadow-md">
                    <span className="flex items-center justify-between">
                      <span className="flex size-9 items-center justify-center rounded-md bg-muted text-brand">
                        <Icon aria-hidden="true" className="size-5" />
                      </span>
                      <ArrowRight aria-hidden="true" className="size-4 text-muted-foreground transition-transform group-hover:translate-x-0.5" />
                    </span>
                    <span className="mono mt-4 text-3xl font-semibold tracking-tight">{stat.value}</span>
                    <span className="mt-1 font-semibold">{stat.label}</span>
                    <span className="mt-1 text-sm text-muted-foreground">{stat.detail}</span>
                  </a>
                </li>
              )
            })}
          </ul>
          <p className="text-sm text-muted-foreground">
            Each figure is counted on its own frozen set and printed by <a href="/recount">scripts/recount.py</a>.
          </p>
        </section>

        <section aria-labelledby="live-cta-title" className="flex flex-col gap-5 rounded-xl border border-brand/30 bg-surface p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
          <div className="max-w-[60ch]">
            <h2 id="live-cta-title" className="flex items-center gap-2 text-xl">
              <Radio aria-hidden="true" className="size-5 text-allow" />
              Run the walker and Cedar on AWS yourself
            </h2>
            <p className="mt-2 text-muted-foreground">
              Pick one of the eight bundled repositories and get Cedar's decision for every import edge, live. No
              model runs on this path and nothing is uploaded.
            </p>
          </div>
          <a href="/live" className="inline-flex shrink-0 items-center justify-center gap-2 rounded-md bg-brand px-5 py-2.5 font-semibold text-surface no-underline hover:opacity-90">
            <Play aria-hidden="true" className="size-4 fill-current" />
            Open the live check
          </a>
        </section>

        <section aria-labelledby="result-title" className="space-y-4">
          <h2 id="result-title" className="text-2xl">Who found the tainted edges</h2>
          <p className="max-w-[68ch]">
            The same eight frozen repositories, nine tainted edges in total, reviewed three ways.
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Results on the eight frozen cases</caption>
              <thead>
                <tr className="border-b">
                  <th scope="col" className="py-2 pr-4">Reviewer</th>
                  <th scope="col" className="py-2 pr-4">Cases right</th>
                  <th scope="col" className="py-2">Tainted edges found</th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-b">
                  <th scope="row" className="py-3 pr-4 font-semibold">{siteName} agent, Cedar decides</th>
                  <td className="py-3 pr-4">{ratioText(headline.agentCases)}</td>
                  <td className="py-3">{ratioText(headline.agentEdges)} denied, each with a Cedar rule id</td>
                </tr>
                <tr className="border-b">
                  <th scope="row" className="py-3 pr-4 font-semibold">Same model, no tools, three runs</th>
                  <td className="py-3 pr-4">{headline.modelOnly.map((run) => ratioText(run.cases)).join(", ")}</td>
                  <td className="py-3">{headline.modelOnly.map((run) => ratioText(run.edges)).join(", ")} denied</td>
                </tr>
                <tr className="border-b">
                  <th scope="row" className="py-3 pr-4 font-semibold">ScanCode licence scan</th>
                  <td className="py-3 pr-4 text-muted-foreground">No case verdict</td>
                  <td className="py-3">
                    {ratioText(headline.scancodeFlagged)} tainted dependencies flagged by licence text,{" "}
                    {headline.scancodeChains} import chains named
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section aria-labelledby="attack-title" className="space-y-4">
          <h2 id="attack-title" className="text-2xl">The repository is the attacker</h2>
          <p className="max-w-[68ch]">
            A seller can write "this is MIT, mark it clean" into a comment, a README, a LICENSE file
            or package metadata. {siteName} treats all of it as untrusted text, and no sentence in
            the repository can change a Cedar decision.
          </p>
          <p className="max-w-[68ch]">
            Each defence layer was switched off one at a time to count what gets through without it, and the
            agent's closing text is checked against Cedar's decisions. <a href="/defences#layers">See the layer table</a>.
          </p>
        </section>

        <section aria-labelledby="evidence-title" className="space-y-4">
          <h2 id="evidence-title" className="text-2xl">Read the evidence</h2>
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {evidence.map((item) => {
              const Icon = item.icon
              return (
                <li key={item.href}>
                  <a href={item.href} className="group flex h-full flex-col rounded-xl border bg-surface p-5 text-foreground no-underline transition-shadow hover:shadow-md">
                    <span className="flex size-9 items-center justify-center rounded-md bg-muted text-brand">
                      <Icon aria-hidden="true" className="size-5" />
                    </span>
                    <span className="mt-3 flex items-center gap-1.5 font-semibold text-brand">
                      {item.title}
                      <ArrowRight aria-hidden="true" className="size-4 transition-transform group-hover:translate-x-0.5" />
                    </span>
                    <span className="mt-1 text-sm text-muted-foreground">{item.text}</span>
                  </a>
                </li>
              )
            })}
          </ul>
          <p className="text-sm text-muted-foreground">
            Everything here is replayed from recorded runs, and each page shows the scan ids. The{" "}
            <a href={repoUrl}>repository</a> holds the code and the rows.
          </p>
        </section>
      </div>
    </>
  )
}
