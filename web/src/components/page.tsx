import type { ReactNode } from "react"
import { Lead } from "@/components/blocks"

export interface PageSection {
  id: string
  title: string
  body: ReactNode
}

interface PageProps {
  title: string
  lede: ReactNode
  sections: PageSection[]
}

export function Page({ title, lede, sections }: PageProps) {
  return (
    <div className="mx-auto max-w-6xl px-5 pt-10 lg:grid lg:grid-cols-[13rem_minmax(0,1fr)] lg:gap-12">
      <div className="min-w-0 lg:col-start-2 lg:row-start-1">
        <h1 className="text-3xl sm:text-4xl">{title}</h1>
        <div className="mt-4">
          <Lead>{lede}</Lead>
        </div>
        <div className="mt-10 space-y-14">
          {sections.map((section) => (
            <section key={section.id} id={section.id} aria-labelledby={`${section.id}-title`} className="space-y-4">
              <h2 id={`${section.id}-title`} className="text-2xl">
                {section.title}
              </h2>
              {section.body}
            </section>
          ))}
        </div>
      </div>
      {sections.length > 1 ? (
        <nav aria-label="On this page" className="hidden text-sm lg:sticky lg:top-6 lg:col-start-1 lg:row-start-1 lg:block lg:self-start lg:pt-20">
          <p className="mb-2 font-semibold">On this page</p>
          <ul className="space-y-1 border-l">
            {sections.map((section) => (
              <li key={section.id}>
                <a href={`#${section.id}`} className="-ml-px block border-l-2 border-transparent py-1 pl-3 text-muted-foreground no-underline hover:border-brand hover:text-foreground">
                  {section.title}
                </a>
              </li>
            ))}
          </ul>
        </nav>
      ) : null}
    </div>
  )
}
