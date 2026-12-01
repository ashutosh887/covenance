import { Shell } from "@/components/shell"
import { caseNames } from "@/seo"
import { caseByName } from "@/site"
import { Attacks } from "@/pages/attacks"
import { CasePage } from "@/pages/case"
import { Defences } from "@/pages/defences"
import { Cases } from "@/pages/cases"
import { Home } from "@/pages/home"
import { HowItWorks } from "@/pages/how-it-works"
import { Live } from "@/pages/live"
import { NotFound } from "@/pages/not-found"
import { Policy } from "@/pages/policy"
import { Proofs } from "@/pages/proofs"
import { Recount } from "@/pages/recount"
import { RealRepos } from "@/pages/real-repos"

function normalise(url: string): string {
  const path = url.split(/[?#]/)[0] ?? "/"
  return path.length > 1 ? path.replace(/\/+$/, "") : "/"
}

function Route({ path }: { path: string }) {
  const caseName = caseNames.find((name) => path === `/cases/${name}`)
  const item = caseName ? caseByName(caseName) : undefined
  if (item) return <CasePage item={item} />
  switch (path) {
    case "/":
      return <Home />
    case "/live":
      return <Live />
    case "/cases":
      return <Cases />
    case "/attacks":
      return <Attacks />
    case "/real-repos":
      return <RealRepos />
    case "/defences":
      return <Defences />
    case "/policy":
      return <Policy />
    case "/proofs":
      return <Proofs />
    case "/how-it-works":
      return <HowItWorks />
    case "/recount":
      return <Recount />
    default:
      return <NotFound />
  }
}

export function App({ url }: { url: string }) {
  const path = normalise(url)
  return (
    <Shell path={path}>
      <Route path={path} />
    </Shell>
  )
}
