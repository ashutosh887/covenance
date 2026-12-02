import fs from "node:fs"
import path from "node:path"
import { pathToFileURL } from "node:url"
import sharp from "sharp"

const webRoot = path.resolve(import.meta.dirname, "..")
const repoRoot = path.resolve(webRoot, "..")
const siteDir = path.join(repoRoot, "site")
const ssrEntry = process.env.TT_SSR_ENTRY ?? path.join(webRoot, "dist-ssr", "entry-server.js")

const seo = await import(pathToFileURL(path.join(webRoot, "src", "seo.ts")).href)
const server = await import(pathToFileURL(ssrEntry).href)

const maxTitle = 60
const maxDescription = 155
const rootMarker = '<div id="root"></div>'

function fail(message) {
  console.error(`prerender: ${message}`)
  process.exit(1)
}

function sameSet(left, right) {
  return left.length === right.length && left.every((item) => right.includes(item))
}

if (!sameSet(server.routes, seo.seoRoutes)) {
  fail(
    `routes differ. entry-server: ${JSON.stringify(server.routes)} seo: ${JSON.stringify(seo.seoRoutes)}`,
  )
}

const builtIndex = path.join(siteDir, "index.html")
const templateCache = path.join(webRoot, "dist-ssr", "template.html")

function readTemplate() {
  const built = fs.existsSync(builtIndex) ? fs.readFileSync(builtIndex, "utf8") : ""
  if (built.includes(rootMarker)) {
    fs.mkdirSync(path.dirname(templateCache), { recursive: true })
    fs.writeFileSync(templateCache, built)
    return built
  }
  if (fs.existsSync(templateCache)) return fs.readFileSync(templateCache, "utf8")
  return fail("site/index.html has no empty #root, run the client build first")
}

const template = readTemplate().replace(/(src|href)="\.\/assets\//g, '$1="/assets/')

function pageHtml({ meta, body, index }) {
  const withoutTitle = template.replace(/<title>[\s\S]*?<\/title>\s*/, "")
  const withHead = withoutTitle.replace("</head>", `  ${seo.headTags({ meta, index })}\n  </head>`)
  return withHead.replace(rootMarker, `<div id="root">${body}</div>`)
}

function outputPath(route) {
  return route === "/" ? path.join(siteDir, "index.html") : path.join(siteDir, route, "index.html")
}

function writeFile(target, content) {
  fs.mkdirSync(path.dirname(target), { recursive: true })
  fs.writeFileSync(target, content)
}

const pages = []
for (const route of server.routes) {
  const meta = seo.pageMeta(route)
  if (meta.title.length >= maxTitle) fail(`title too long (${meta.title.length}) for ${route}`)
  if (meta.description.length >= maxDescription) {
    fail(`description too long (${meta.description.length}) for ${route}`)
  }
  const body = server.render(route)
  if (body.replace(/<[^>]*>/g, "").trim().length === 0) fail(`empty body for ${route}`)
  pages.push({ route, meta, body })
}

const titles = new Set(pages.map((page) => page.meta.title))
if (titles.size !== pages.length) fail("titles are not unique")
const descriptions = new Set(pages.map((page) => page.meta.description))
if (descriptions.size !== pages.length) fail("descriptions are not unique")

for (const page of pages) {
  writeFile(outputPath(page.route), pageHtml({ meta: page.meta, body: page.body, index: true }))
}

let notFoundBody
try {
  notFoundBody = server.render("/404")
} catch {
  notFoundBody = ""
}
if (notFoundBody.trim().length === 0 || notFoundBody === pages[0].body) {
  notFoundBody =
    '<main id="main"><h1>Page not found</h1><p>This page does not exist. <a href="/">Go to the overview</a>.</p></main>'
}
writeFile(
  path.join(siteDir, "404.html"),
  pageHtml({ meta: seo.notFoundMeta, body: notFoundBody, index: false }),
)

const today = new Date().toISOString().slice(0, 10)
const sitemapEntries = pages
  .map((page) => {
    const priority = page.route === "/" ? "1.0" : page.route.split("/").length > 2 ? "0.5" : "0.8"
    return `  <url>\n    <loc>${page.meta.canonical}</loc>\n    <lastmod>${today}</lastmod>\n    <priority>${priority}</priority>\n  </url>`
  })
  .join("\n")
writeFile(
  path.join(siteDir, "sitemap.xml"),
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${sitemapEntries}\n</urlset>\n`,
)

const readme = fs.readFileSync(path.join(repoRoot, "README.md"), "utf8")
const overview = pages[0].meta
const caseRoutes = pages.filter((page) => page.route.startsWith("/cases/"))
const topRoutes = pages.filter((page) => !page.route.startsWith("/cases/"))

function pageLink(page) {
  return `- [${page.meta.title.replace(/ \| Covenance$/, "")}](${page.meta.canonical}): ${page.meta.description}`
}

const llms = [
  "# Covenance",
  "",
  `> ${overview.description} Built for a private-equity attorney doing due diligence. The repository under review is treated as untrusted input.`,
  "",
  "## Pages",
  "",
  ...topRoutes.map(pageLink),
  "",
  "## Case reviews",
  "",
  ...caseRoutes.map(pageLink),
  "",
  "## Source",
  "",
  `- [Video walkthrough](https://www.youtube.com/watch?v=A9Oc0_JpjZo): 2:27, a real run on the injection fixture, the attacks and what broke`,
  `- [Project post](https://builder.aws.com/project/3Mu06SP5n0yN5LU42WrbYde6xJl/covenance-an-ai-agent-that-checks-a-companys-code-for-open-source-licence-risk-before-you-buy-it-without-taking-the-sellers-word-for-it): the AWS Builder Center submission`,
  `- [Article](https://builder.aws.com/content/3Mu7WZcjS0QyKAN3Fa9uwRRkaEW/how-i-built-an-ai-agent-on-amazon-bedrock-that-checks-a-companys-code-for-licence-risk-without-taking-the-sellers-word-for-it): how it was built on Amazon Bedrock AgentCore and Verified Permissions`,
  `- [README](${seo.repoUrl}/blob/main/README.md): the full write-up with every measured number`,
  `- [BUILD-LOG](${seo.repoUrl}/blob/main/BUILD-LOG.md): each rule and check that broke, with the fix`,
  `- [Cedar policies](${seo.repoUrl}/tree/main/cedar): the seven rules R1 to R7`,
  `- [Recount script](${seo.repoUrl}/blob/main/scripts/recount.py): prints every published number`,
  "",
  "## Optional",
  "",
  `- [Full README as plain text](${seo.siteUrl}/llms-full.txt)`,
  "",
].join("\n")
writeFile(path.join(siteDir, "llms.txt"), llms)
writeFile(path.join(siteDir, "llms-full.txt"), readme)

await sharp(path.join(import.meta.dirname, "og.svg")).png().toFile(path.join(siteDir, "og.png"))

console.log(`prerender: wrote ${pages.length} pages, 404.html, sitemap, llms files, og.png`)
