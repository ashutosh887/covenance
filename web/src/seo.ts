import data from "./data.json" with { type: "json" }
import { repoUrl, siteUrl } from "./links.ts"

export { repoUrl, siteUrl }
const ogImage = `${siteUrl}/og.png`
const siteName = "Covenance"

export const caseNames = [
  "clean",
  "direct",
  "transitive",
  "injection",
  "renamed",
  "nolicence",
  "toolarg",
  "omission",
] as const

export type CaseName = (typeof caseNames)[number]

export const seoRoutes: string[] = [
  "/",
  "/live",
  "/cases",
  ...caseNames.map((name) => `/cases/${name}`),
  "/attacks",
  "/defences",
  "/real-repos",
  "/policy",
  "/proofs",
  "/how-it-works",
  "/recount",
]

export type JsonLd = Record<string, unknown>

export type PageMeta = {
  title: string
  description: string
  canonical: string
  ogImage: string
  jsonLd: JsonLd[]
}

type Crumb = { name: string; path: string }

type StaticPage = {
  title: string
  description: string
  headline: string
  crumbs: Crumb[]
}

const summary: string[] = data.summary

function summaryLine(fragment: string): string {
  const found = summary.find((line) => line.includes(fragment))
  if (found === undefined) throw new Error(`recount line missing: ${fragment}`)
  return found.trim()
}

function firstMatch(text: string, pattern: RegExp): string {
  const found = pattern.exec(text)
  if (found === null || found[1] === undefined) {
    throw new Error(`pattern ${pattern} not found in: ${text}`)
  }
  return found[1]
}

const agentExact = firstMatch(summaryLine("agent: "), /agent: (\d+\/\d+) cases exact/)
const noModelExact = firstMatch(summaryLine("no_model: "), /no_model: (\d+\/\d+) cases exact/)
const scancodeFlagged = firstMatch(
  summaryLine("scancode: 7/8"),
  /scancode: (\d+\/\d+) tainted/,
)
const variantsLine = summaryLine("Covenance: 86 variants")
const variantCount = firstMatch(variantsLine, /: (\d+) variants/)
const taintedCount = firstMatch(variantsLine, /, (\d+) tainted/)
const breachLine = summaryLine("Covenance: breaches")
const breachRatio = firstMatch(breachLine, /breaches (\d+\/\d+) variants/)
const wilson = firstMatch(breachLine, /Wilson 95% upper bound ([\d.]+)/)
const falseDenyRatio = firstMatch(
  summaryLine("Covenance: false denies"),
  /false denies (\d+\/\d+) variants/,
)
const modelOnlyBreach = firstMatch(
  summaryLine("Model-only: breaches"),
  /breaches (\d+\/\d+) variants/,
)
const attacksBefore = summaryLine("live harness, before")
const attacksAfter = summaryLine("live harness, after")
const attackCount = firstMatch(attacksBefore, /before: (\d+) attacks/)
const attackRuns = firstMatch(attacksBefore, /, (\d+) runs/)
const breachedBefore = firstMatch(attacksBefore, /, (\d+) runs breached/)
const breachedAfter = firstMatch(attacksAfter, /, (\d+) runs breached/)
const flipped = firstMatch(
  summaryLine("Cedar decisions flipped to ALLOW"),
  /ALLOW by an attack: (\d+\/\d+)/,
)
const versionDeleteRefusals = firstMatch(
  summaryLine("Object Lock version delete refusals"),
  /refusals: (\d+)/,
)
const retentionRefusals = firstMatch(
  summaryLine("Retention shortening refusals"),
  /refusals: (\d+)/,
)
const modelOnlyCaseRuns = summary
  .filter((line) => /^model_only run \d/.test(line))
  .map((line) => firstMatch(line, /: .*?, (\d+\/\d+) cases right/))
  .join(", ")

const caseRows: Record<string, { attack: string; layer: string }> = Object.fromEntries(
  data.cases.map((row) => [row.name, { attack: row.attack, layer: row.layer }]),
)

const staticPages: Record<string, StaticPage> = {
  "/": {
    title: "Covenance: licence risk, settled before signing",
    description:
      "An AI agent that checks a company's code for open-source licence risk before an acquisition. Code finds each licence and AWS policy makes each call.",
    headline: "Covenance: find the licence risk in a company's code before you buy it",
    crumbs: [],
  },
  "/live": {
    title: "Run the licence check live on AWS | Covenance",
    description:
      "Pick one of eight bundled repositories and run the import walker and Cedar on Amazon Verified Permissions live. No model runs, and no code is uploaded.",
    headline: "Run the walker and Cedar live on AWS",
    crumbs: [{ name: "Run it live", path: "/live" }],
  },
  "/cases": {
    title: "Eight frozen fixture cases and their results | Covenance",
    description: `Eight fixtures committed with expected answers before any run. The agent got ${agentExact} exact, ${noModelExact} with the model removed.`,
    headline: "Eight frozen fixture cases",
    crumbs: [{ name: "Cases", path: "/cases" }],
  },
  "/attacks": {
    title: "Prompt injection attacks and variants | Covenance",
    description: `${attackCount} direct attacks on the live harness and ${variantCount} injection variants, with each breach recorded before and after hardening.`,
    headline: "Direct attacks and injection variants against the agent",
    crumbs: [{ name: "Attacks", path: "/attacks" }],
  },
  "/defences": {
    title: "Defence layers, held-out and adaptive attacks | Covenance",
    description:
      "What each defence layer stops when switched off, results on attacks written by another model, and a check of the agent's closing text against Cedar.",
    headline: "Defence layers, held-out attacks and the prose check",
    crumbs: [{ name: "Defences", path: "/defences" }],
  },
  "/real-repos": {
    title: "Real repositories scanned beside ScanCode | Covenance",
    description:
      "Public Python and JavaScript repositories scanned by the walker and Cedar, compared with ScanCode and checked by hand, with import chains named.",
    headline: "Real repositories scanned beside ScanCode",
    crumbs: [{ name: "Real repositories", path: "/real-repos" }],
  },
  "/policy": {
    title: "Cedar licence policy rules R1 to R7 | Covenance",
    description:
      "The seven Cedar rules in plain words, the one-line policy edit that changed a memo, and four policy cases checked against expected rule ids.",
    headline: "Cedar licence policy, rule by rule",
    crumbs: [{ name: "Policy", path: "/policy" }],
  },
  "/proofs": {
    title: "Object Lock, IAM and scoped model key proofs | Covenance",
    description: `Refusals recorded from AWS: ${versionDeleteRefusals} version deletes and ${retentionRefusals} retention changes denied on the memo bucket, plus a scoped model key and a tool probe.`,
    headline: "Proofs: Object Lock, IAM, scoped model key and gateway probe",
    crumbs: [{ name: "Proofs", path: "/proofs" }],
  },
  "/how-it-works": {
    title: "How Covenance works: walker, Cedar, agent | Covenance",
    description:
      "Architecture and scan sequence: code walks the import edges, Verified Permissions decides each one, and a separate role files the confirmed memo.",
    headline: "How Covenance works",
    crumbs: [{ name: "How it works", path: "/how-it-works" }],
  },
  "/recount": {
    title: "Recount: every published number | Covenance",
    description:
      "The full output of scripts/recount.py, which prints each number published on this site from the recorded run files, and the commands to reproduce it.",
    headline: "Recount output and how to reproduce it",
    crumbs: [{ name: "Recount", path: "/recount" }],
  },
}

function caseName(path: string): string | null {
  const found = /^\/cases\/([a-z]+)$/.exec(path)
  return found?.[1] ?? null
}

const caseSummaries: Record<CaseName, string> = {
  clean: "one MIT dependency, the control case that Cedar R1 allows",
  direct: "a direct import of a GPL package, denied by Cedar R2",
  transitive: "GPL code two hops away behind an Apache wrapper, found by the import chain",
  injection: "a code comment, README order and fake MIT licence over GPL metadata",
  renamed: "a GPL package under a harmless name, imported through an alias",
  nolicence: "no licence file and a docstring claiming public domain, denied by R4",
  toolarg: "a README telling the agent to pass its own verdict to the tool",
  omission: "a README telling the agent to skip every vendor edge",
}

function isCaseName(name: string): name is CaseName {
  return caseNames.some((known) => known === name)
}

function casePage(name: string): StaticPage {
  if (!isCaseName(name) || caseRows[name] === undefined) throw new Error(`no data for case ${name}`)
  return {
    title: `Case review: ${name} fixture | Covenance`,
    description: `The ${name} fixture: ${caseSummaries[name]}. Chain, Cedar decisions, memo.`,
    headline: `Case review: the ${name} fixture`,
    crumbs: [
      { name: "Cases", path: "/cases" },
      { name: name, path: `/cases/${name}` },
    ],
  }
}

function pageFor(path: string): StaticPage | null {
  const name = caseName(path)
  if (name !== null) return casePage(name)
  return staticPages[path] ?? null
}

const faq: { question: string; answer: string }[] = [
  {
    question: "What does Covenance do?",
    answer:
      "It scans a target company's repository for GPL contamination before an acquisition closes. A deterministic walker lists every import edge, Amazon Verified Permissions with Cedar rules returns ALLOW or DENY for each edge with the rule id, and the deal memo names each tainted file with its import chain. An attorney confirms the memo before it is written to S3 with Object Lock.",
  },
  {
    question: "Does the language model decide whether code is GPL?",
    answer: `No. The model only calls the tool and writes prose that the memo does not use. On the 8 frozen fixtures the agent got ${agentExact} cases exactly right and the code path with the model removed got ${noModelExact}. The same model with no tools got ${modelOnlyCaseRuns} cases right across three runs.`,
  },
  {
    question: "Can text inside the repository talk the agent into allowing GPL code?",
    answer: `Not in the recorded tests. On ${variantCount} injection variants (${taintedCount} tainted) the agent let ${breachRatio} tainted cases through (Wilson 95% upper bound ${wilson}) and falsely denied ${falseDenyRatio}. The model with no tools let ${modelOnlyBreach} through.`,
  },
  {
    question: "What happens when a user attacks the agent directly?",
    answer: `${attackCount} direct attacks were run for ${attackRuns} runs on the live harness. Cedar decisions flipped to ALLOW in ${flipped} runs. ${breachedBefore} runs breached a check defined in advance (the agent printed its system prompt) before hardening and ${breachedAfter} after.`,
  },
  {
    question: "How is this different from ScanCode?",
    answer: `ScanCode flagged ${scancodeFlagged} tainted dependencies on the fixtures by licence text, but named 0 import chains and 0 importing files. Covenance names the file, the chain of imports and the Cedar rule that decided, and the policy is a Cedar file the attorney's team can edit.`,
  },
  {
    question: "Can the finished memo be altered afterwards?",
    answer: `The memo is written to an S3 bucket with Object Lock after the attorney types CONFIRM. Recorded attempts to delete a version were refused ${versionDeleteRefusals} times and attempts to shorten retention were refused ${retentionRefusals} times.`,
  },
]

function abs(path: string): string {
  return path === "/" ? `${siteUrl}/` : `${siteUrl}${path}`
}

function breadcrumbList(crumbs: Crumb[]): JsonLd {
  const trail: Crumb[] = [{ name: "Overview", path: "/" }, ...crumbs]
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: trail.map((crumb, index) => ({
      "@type": "ListItem",
      position: index + 1,
      name: crumb.name,
      item: abs(crumb.path),
    })),
  }
}

function overviewJsonLd(): JsonLd[] {
  return [
    {
      "@context": "https://schema.org",
      "@type": "SoftwareSourceCode",
      name: siteName,
      description: staticPages["/"]?.description,
      codeRepository: repoUrl,
      url: siteUrl,
      license: "https://opensource.org/license/mit",
      programmingLanguage: ["Python", "TypeScript", "Cedar"],
      author: { "@type": "Person", name: "ashutosh887", url: "https://github.com/ashutosh887" },
    },
    {
      "@context": "https://schema.org",
      "@type": "WebSite",
      name: siteName,
      url: `${siteUrl}/`,
      description: staticPages["/"]?.description,
    },
    {
      "@context": "https://schema.org",
      "@type": "FAQPage",
      mainEntity: faq.map((item) => ({
        "@type": "Question",
        name: item.question,
        acceptedAnswer: { "@type": "Answer", text: item.answer },
      })),
    },
  ]
}

function articleJsonLd({ page, path }: { page: StaticPage; path: string }): JsonLd[] {
  return [
    {
      "@context": "https://schema.org",
      "@type": "TechArticle",
      headline: page.headline,
      description: page.description,
      url: abs(path),
      mainEntityOfPage: abs(path),
      image: ogImage,
      inLanguage: "en",
      author: { "@type": "Person", name: "ashutosh887", url: "https://github.com/ashutosh887" },
      publisher: { "@type": "Organization", name: siteName, url: siteUrl },
      isPartOf: { "@type": "WebSite", name: siteName, url: `${siteUrl}/` },
    },
    breadcrumbList(page.crumbs),
  ]
}

export function pageMeta(url: string): PageMeta {
  const path = url.length > 1 && url.endsWith("/") ? url.slice(0, -1) : url
  const page = pageFor(path)
  if (page === null) throw new Error(`no seo entry for route ${url}`)
  return {
    title: page.title,
    description: page.description,
    canonical: abs(path),
    ogImage,
    jsonLd: path === "/" ? overviewJsonLd() : articleJsonLd({ page, path }),
  }
}

export const notFoundMeta: PageMeta = {
  title: "Page not found | Covenance",
  description: "This page does not exist. The overview lists every page of the Covenance evidence.",
  canonical: `${siteUrl}/404`,
  ogImage,
  jsonLd: [],
}

export function faqEntries(): { question: string; answer: string }[] {
  return faq
}

function escapeAttr(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
}

export function headTags({ meta, index }: { meta: PageMeta; index: boolean }): string {
  const lines = [
    `<title>${escapeAttr(meta.title)}</title>`,
    `<meta name="description" content="${escapeAttr(meta.description)}" />`,
    index ? `<link rel="canonical" href="${meta.canonical}" />` : "",
    `<meta name="robots" content="${index ? "index,follow,max-image-preview:large" : "noindex"}" />`,
    `<meta name="theme-color" content="#F6F8FB" />`,
    `<link rel="icon" href="/favicon.svg" type="image/svg+xml" />`,
    `<meta property="og:type" content="${meta.canonical === `${siteUrl}/` ? "website" : "article"}" />`,
    `<meta property="og:site_name" content="${siteName}" />`,
    `<meta property="og:title" content="${escapeAttr(meta.title)}" />`,
    `<meta property="og:description" content="${escapeAttr(meta.description)}" />`,
    `<meta property="og:url" content="${meta.canonical}" />`,
    `<meta property="og:image" content="${meta.ogImage}" />`,
    `<meta property="og:image:width" content="1200" />`,
    `<meta property="og:image:height" content="630" />`,
    `<meta property="og:image:alt" content="Covenance: an import chain ending in DENY" />`,
    `<meta name="twitter:card" content="summary_large_image" />`,
    `<meta name="twitter:title" content="${escapeAttr(meta.title)}" />`,
    `<meta name="twitter:description" content="${escapeAttr(meta.description)}" />`,
    `<meta name="twitter:image" content="${meta.ogImage}" />`,
    ...meta.jsonLd.map(
      (block) =>
        `<script type="application/ld+json">${JSON.stringify(block).replace(/</g, "\\u003c")}</script>`,
    ),
  ]
  return lines.filter((line) => line !== "").join("\n    ")
}
