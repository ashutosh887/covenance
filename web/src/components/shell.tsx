import type { ReactNode } from "react"
import { repoUrl, siteName, tagline, videoUrl } from "@/links"
import { cn } from "@/lib/utils"

const navItems = [
  { href: "/cases", label: "Cases" },
  { href: "/attacks", label: "Attacks" },
  { href: "/defences", label: "Defences" },
  { href: "/real-repos", label: "Real repositories" },
  { href: "/policy", label: "Policy" },
  { href: "/proofs", label: "Proofs" },
  { href: "/how-it-works", label: "How it works" },
  { href: "/recount", label: "Recount" },
]

function isCurrent(path: string, href: string): boolean {
  return path === href || path.startsWith(`${href}/`)
}

export function Shell({ path, children }: { path: string; children: ReactNode }) {
  return (
    <>
      <a
        href="#content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-10 focus:rounded-md focus:bg-surface focus:px-4 focus:py-2"
      >
        Skip to content
      </a>
      <header className="border-b bg-surface">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-8 gap-y-2 px-5 py-3">
          <a href="/" className="text-lg font-bold text-foreground no-underline" aria-label={`${siteName} home`}>
            {siteName}
          </a>
          <nav aria-label="Pages" className="order-last w-full lg:order-none lg:w-auto lg:flex-1">
            <ul className="-mx-2 flex flex-wrap gap-x-1 text-sm">
              {navItems.map((item) => {
                const current = isCurrent(path, item.href)
                return (
                  <li key={item.href}>
                    <a
                      href={item.href}
                      aria-current={current ? "page" : undefined}
                      className={cn(
                        "block rounded-md px-2 py-1.5 no-underline hover:bg-muted",
                        current ? "font-semibold text-foreground underline decoration-2 underline-offset-8" : "text-muted-foreground",
                      )}
                    >
                      {item.label}
                    </a>
                  </li>
                )
              })}
            </ul>
          </nav>
          <div className="ml-auto flex gap-5 text-sm font-medium lg:ml-0">
            {videoUrl ? <a href={videoUrl}>Video</a> : null}
            <a href={repoUrl}>Code on GitHub</a>
          </div>
        </div>
      </header>
      <main id="content">{children}</main>
      <footer className="mt-20 border-t bg-surface">
        <div className="mx-auto flex max-w-6xl flex-wrap gap-x-10 gap-y-3 px-5 py-8 text-sm text-muted-foreground">
          <p className="max-w-[60ch]">
            {siteName}. {tagline} Every figure on this site comes from recorded runs in the
            repository and is rebuilt by one script.
          </p>
          <ul className="flex flex-wrap gap-x-5 gap-y-1">
            <li>
              <a href="/recount">Reproduce the numbers</a>
            </li>
            <li>
              <a href={repoUrl}>Source on GitHub</a>
            </li>
            <li>
              <a href="/llms.txt">llms.txt</a>
            </li>
          </ul>
        </div>
      </footer>
    </>
  )
}
