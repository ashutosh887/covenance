import { Ban, Bot, Clock, FileCode2, ShieldCheck, Upload, type LucideIcon } from "lucide-react"
import { Lead } from "@/components/blocks"
import { RunLive } from "@/components/run-live"
import { siteName } from "@/links"

interface Point {
  icon: LucideIcon
  title: string
  text: string
}

const runs: Point[] = [
  {
    icon: FileCode2,
    title: "The import walker",
    text: "Code parses the bundled repository, finds every import edge and reads each licence from metadata and LICENSE text.",
  },
  {
    icon: ShieldCheck,
    title: "Cedar on Amazon Verified Permissions",
    text: "Each edge goes to the same policy store the agent uses. The reply carries ALLOW or DENY and the id of the rule that decided.",
  },
]

const limits: Point[] = [
  {
    icon: Bot,
    title: "No model runs here",
    text: "The live path is walker and Cedar only, so a visitor cannot spend model tokens or talk to the agent.",
  },
  {
    icon: Upload,
    title: "Nothing is uploaded",
    text: "The endpoint accepts one of eight bundled repository names. Any other input, code or path is refused.",
  },
  {
    icon: Clock,
    title: "Capped at 200 calls a day",
    text: "The cap is shared by every visitor and checked before any Cedar call. Concurrency is capped too.",
  },
  {
    icon: Ban,
    title: "Says when it is not live",
    text: "If the endpoint does not answer after retries or the cap is used up, the page shows the recorded run and labels it RECORDED.",
  },
]

function PointList({ items }: { items: Point[] }) {
  return (
    <ul className="grid gap-4 sm:grid-cols-2">
      {items.map((item) => {
        const Icon = item.icon
        return (
          <li key={item.title} className="flex gap-3 rounded-lg border bg-surface p-4">
            <span className="flex size-9 shrink-0 items-center justify-center rounded-md bg-muted text-brand">
              <Icon aria-hidden="true" className="size-5" />
            </span>
            <span>
              <span className="block font-semibold">{item.title}</span>
              <span className="mt-1 block text-sm text-muted-foreground">{item.text}</span>
            </span>
          </li>
        )
      })}
    </ul>
  )
}

export function Live() {
  return (
    <div className="mx-auto max-w-4xl space-y-12 px-5 pt-10">
      <div>
        <h1 className="text-3xl sm:text-4xl">Run it live on AWS</h1>
        <div className="mt-4">
          <Lead>
            Pick a bundled repository. {siteName}'s walker and the Cedar policy on Amazon Verified Permissions
            check every import edge now, on AWS, and return the decisions and the memo they produce.
          </Lead>
        </div>
      </div>
      <RunLive />
      <section aria-labelledby="runs-title" className="space-y-4">
        <h2 id="runs-title" className="text-2xl">What runs when you press the button</h2>
        <PointList items={runs} />
        <p className="max-w-[68ch] text-sm text-muted-foreground">
          The agent runs, attacks and model-only comparisons on the other pages were run earlier and are replayed
          from saved results. Each one shows its scan id. <a href="/attacks">See the attacks</a>.
        </p>
      </section>
      <section aria-labelledby="limits-title" className="space-y-4">
        <h2 id="limits-title" className="text-2xl">Why it is safe to leave open</h2>
        <PointList items={limits} />
      </section>
    </div>
  )
}
