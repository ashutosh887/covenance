import { Braces, Cpu, FileCheck2, History, Scale } from "lucide-react"

const steps = [
  { icon: Braces, title: "Code lists imports", text: "A walker emits every file-to-dependency edge." },
  { icon: Scale, title: "Policy rules on each edge", text: "Cedar in Amazon Verified Permissions returns ALLOW or DENY with a rule id." },
  { icon: FileCheck2, title: "Attorney confirms", text: "The memo stays a draft until a person confirms it." },
]

export function Header({ model }: { model: string }) {
  return (
    <header className="bg-primary text-primary-foreground">
      <div className="border-b border-primary-foreground/25 bg-primary-foreground/10">
        <p
          role="note"
          className="mx-auto flex max-w-6xl items-start gap-2 px-5 py-2.5 text-sm sm:px-8"
        >
          <History className="mt-0.5 size-4 shrink-0" aria-hidden />
          <span>
            <span className="font-semibold">Replay of recorded runs, not live.</span> This page replays
            runs of a deployed agent that were recorded on the dates shown for each case. Nothing on
            this page calls AWS.
          </span>
        </p>
      </div>
      <div className="mx-auto max-w-6xl px-5 py-9 sm:px-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <h1 className="text-4xl font-semibold sm:text-5xl">TaintTrace</h1>
          <p className="flex items-center gap-2 rounded-sm border border-primary-foreground/30 px-3 py-1.5 text-sm">
            <Cpu className="size-4" aria-hidden />
            <span>
              Model: <span className="font-mono">{model}</span>
            </span>
          </p>
        </div>
        <p className="mt-4 max-w-3xl text-lg leading-relaxed text-primary-foreground/85">
          Counsel is reviewing a target company's source repository before signing. Code lists
          every import. A policy engine rules on each one. The model only runs the tools and
          writes the prose. The repository is treated as hostile text.
        </p>
        <ol className="mt-8 grid gap-4 border-t border-primary-foreground/20 pt-6 sm:grid-cols-3">
          {steps.map(({ icon: Icon, title, text }) => (
            <li key={title} className="flex gap-3">
              <Icon className="mt-0.5 size-5 shrink-0 text-primary-foreground/70" aria-hidden />
              <div>
                <p className="font-medium">{title}</p>
                <p className="text-sm text-primary-foreground/75">{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </header>
  )
}
