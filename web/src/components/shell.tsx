import type { ReactNode } from "react"
import {
  ArrowRight,
  BookOpen,
  Calculator,
  FileLock2,
  FileText,
  FlaskConical,
  Layers,
  Menu,
  Network,
  Play,
  ScanSearch,
  Scale,
  Swords,
  Video,
  type LucideIcon,
} from "lucide-react"
import { articleUrl, projectUrl, repoUrl, siteName, tagline, videoUrl } from "@/links"
import { cn } from "@/lib/utils"

interface NavItem {
  href: string
  label: string
  icon: LucideIcon
}

const evidenceNav: NavItem[] = [
  { href: "/cases", label: "Cases", icon: BookOpen },
  { href: "/attacks", label: "Attacks", icon: Swords },
  { href: "/defences", label: "Defences", icon: Layers },
  { href: "/real-repos", label: "Real repos", icon: ScanSearch },
]

const systemNav: NavItem[] = [
  { href: "/policy", label: "Policy", icon: Scale },
  { href: "/proofs", label: "Proofs", icon: FileLock2 },
  { href: "/how-it-works", label: "How it works", icon: Network },
  { href: "/recount", label: "Recount", icon: Calculator },
]

const navItems = [...evidenceNav, ...systemNav]

const services = [
  "Amazon Bedrock AgentCore",
  "Amazon Verified Permissions",
  "Amazon Bedrock Guardrails",
  "AWS Lambda",
  "Amazon S3 Object Lock",
  "AWS IAM",
]

function isCurrent(path: string, href: string): boolean {
  return path === href || path.startsWith(`${href}/`)
}

export function GitHubMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 16 16" aria-hidden="true" className={className} fill="currentColor">
      <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z" />
    </svg>
  )
}

export function BrandMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" aria-hidden="true" className={className}>
      <rect width="64" height="64" rx="12" fill="#172033" />
      <path d="M10 32h30" stroke="#F6F8FB" strokeWidth="5" strokeLinecap="round" />
      <circle cx="12" cy="32" r="4" fill="#F6F8FB" />
      <rect x="40" y="20" width="16" height="24" rx="3" fill="#B42318" />
    </svg>
  )
}

function NavLink({ item, path, withIcon }: { item: NavItem; path: string; withIcon?: boolean }) {
  const current = isCurrent(path, item.href)
  const Icon = item.icon
  return (
    <a
      href={item.href}
      aria-current={current ? "page" : undefined}
      className={cn(
        "flex items-center gap-2 rounded-md px-2.5 py-1.5 no-underline transition-colors",
        current ? "bg-muted font-semibold text-foreground" : "text-muted-foreground hover:bg-muted hover:text-foreground",
      )}
    >
      {withIcon ? <Icon aria-hidden="true" className="size-4 shrink-0" /> : null}
      {item.label}
    </a>
  )
}

function FooterColumn({ title, items }: { title: string; items: NavItem[] }) {
  return (
    <div>
      <p className="text-xs font-semibold tracking-wider text-surface/60 uppercase">{title}</p>
      <ul className="mt-3 space-y-2">
        {items.map((item) => {
          const Icon = item.icon
          return (
            <li key={item.href}>
              <a href={item.href} className="inline-flex items-center gap-2 text-surface/85 no-underline hover:text-surface">
                <Icon aria-hidden="true" className="size-4 text-surface/50" />
                {item.label}
              </a>
            </li>
          )
        })}
      </ul>
    </div>
  )
}

export function Shell({ path, children }: { path: string; children: ReactNode }) {
  return (
    <>
      <a
        href="#content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:rounded-md focus:bg-surface focus:px-4 focus:py-2"
      >
        Skip to content
      </a>
      <header className="sticky top-0 z-40 border-b bg-surface/90 backdrop-blur supports-[backdrop-filter]:bg-surface/75">
        <div className="relative mx-auto flex h-16 max-w-6xl items-center gap-6 px-5">
          <a href="/" className="flex shrink-0 items-center gap-2.5 text-foreground no-underline" aria-label={`${siteName} home`}>
            <BrandMark className="size-8" />
            <span className="flex flex-col leading-tight">
              <span className="text-lg font-bold">{siteName}</span>
              <span className="hidden text-xs text-muted-foreground sm:block">{tagline}</span>
            </span>
          </a>
          <nav aria-label="Pages" className="hidden flex-1 justify-center xl:flex">
            <ul className="flex items-center gap-0.5 text-sm">
              {navItems.map((item) => (
                <li key={item.href}>
                  <NavLink item={item} path={path} />
                </li>
              ))}
            </ul>
          </nav>
          <div className="ml-auto flex items-center gap-2 xl:ml-0">
            {videoUrl ? (
              <a
                href={videoUrl}
                className="hidden items-center gap-1.5 rounded-md px-2.5 py-1.5 text-sm font-medium text-muted-foreground no-underline hover:bg-muted hover:text-foreground md:inline-flex"
              >
                <Video aria-hidden="true" className="size-4" />
                Video
              </a>
            ) : null}
            <a
              href={repoUrl}
              aria-label="Code on GitHub"
              className="inline-flex size-9 items-center justify-center rounded-md border bg-surface text-foreground no-underline hover:bg-muted"
            >
              <GitHubMark className="size-[18px]" />
            </a>
            <a
              href="/live"
              className="hidden items-center gap-1.5 rounded-md bg-brand px-3.5 py-2 text-sm font-semibold text-surface no-underline hover:opacity-90 sm:inline-flex"
            >
              <Play aria-hidden="true" className="size-4 fill-current" />
              Run it live
            </a>
            <details className="group xl:hidden">
              <summary
                aria-label="Open the page menu"
                className="flex size-9 cursor-pointer list-none items-center justify-center rounded-md border bg-surface hover:bg-muted [&::-webkit-details-marker]:hidden"
              >
                <Menu aria-hidden="true" className="size-5" />
              </summary>
              <nav
                aria-label="Pages"
                className="absolute inset-x-0 top-full border-b bg-surface px-5 pt-3 pb-5 shadow-lg"
              >
                <div className="mx-auto grid max-w-6xl gap-x-6 gap-y-4 sm:grid-cols-2">
                  {[
                    { title: "Evidence", items: evidenceNav },
                    { title: "System", items: systemNav },
                  ].map((group) => (
                    <div key={group.title}>
                      <p className="px-2.5 pb-1 text-xs font-semibold tracking-wider text-muted-foreground uppercase">{group.title}</p>
                      <ul className="grid grid-cols-2 gap-1 text-sm">
                        {group.items.map((item) => (
                          <li key={item.href}>
                            <NavLink item={item} path={path} withIcon />
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                  <a
                    href="/live"
                    className="inline-flex items-center justify-center gap-2 rounded-md bg-brand px-4 py-2.5 font-semibold text-surface no-underline sm:hidden"
                  >
                    <Play aria-hidden="true" className="size-4 fill-current" />
                    Run it live on AWS
                  </a>
                </div>
              </nav>
            </details>
          </div>
        </div>
      </header>
      <main id="content">{children}</main>
      <footer className="mt-24 bg-foreground text-surface">
        <div className="mx-auto max-w-6xl px-5 py-12">
          <div className="grid gap-10 md:grid-cols-[minmax(0,1.4fr)_repeat(3,minmax(0,1fr))]">
            <div className="max-w-sm">
              <a href="/" className="flex items-center gap-2.5 text-surface no-underline">
                <BrandMark className="size-8" />
                <span className="text-lg font-bold">{siteName}</span>
              </a>
              <p className="mt-3 text-sm text-surface/75">
                {tagline} An agent that finds GPL code in a deal target's repository. Code walks the
                imports, Cedar decides each one, and an attorney confirms the memo.
              </p>
              <a
                href="/live"
                className="mt-5 inline-flex items-center gap-2 rounded-md bg-surface px-3.5 py-2 text-sm font-semibold text-foreground no-underline hover:bg-surface/90"
              >
                <Play aria-hidden="true" className="size-4 fill-current" />
                Run it live on AWS
              </a>
            </div>
            <FooterColumn title="Evidence" items={evidenceNav} />
            <FooterColumn title="System" items={systemNav} />
            <div>
              <p className="text-xs font-semibold tracking-wider text-surface/60 uppercase">Source</p>
              <ul className="mt-3 space-y-2">
                <li>
                  <a href={repoUrl} className="inline-flex items-center gap-2 text-surface/85 no-underline hover:text-surface">
                    <GitHubMark className="size-4 text-surface/50" />
                    Code on GitHub
                  </a>
                </li>
                {videoUrl ? (
                  <li>
                    <a href={videoUrl} className="inline-flex items-center gap-2 text-surface/85 no-underline hover:text-surface">
                      <Video aria-hidden="true" className="size-4 text-surface/50" />
                      Video walkthrough
                    </a>
                  </li>
                ) : null}
                <li>
                  <a href={projectUrl} className="inline-flex items-center gap-2 text-surface/85 no-underline hover:text-surface">
                    <BookOpen aria-hidden="true" className="size-4 text-surface/50" />
                    Project post
                  </a>
                </li>
                <li>
                  <a href={articleUrl} className="inline-flex items-center gap-2 text-surface/85 no-underline hover:text-surface">
                    <FileText aria-hidden="true" className="size-4 text-surface/50" />
                    How it was built
                  </a>
                </li>
                <li>
                  <a href="/recount" className="inline-flex items-center gap-2 text-surface/85 no-underline hover:text-surface">
                    <FlaskConical aria-hidden="true" className="size-4 text-surface/50" />
                    Reproduce the numbers
                  </a>
                </li>
                <li>
                  <a href="/llms.txt" className="inline-flex items-center gap-2 text-surface/85 no-underline hover:text-surface">
                    <FileText aria-hidden="true" className="size-4 text-surface/50" />
                    llms.txt
                  </a>
                </li>
              </ul>
            </div>
          </div>
          <div className="mt-10 border-t border-surface/15 pt-6">
            <p className="text-xs font-semibold tracking-wider text-surface/60 uppercase">Built on</p>
            <ul className="mt-3 flex flex-wrap gap-2 text-xs">
              {services.map((service) => (
                <li key={service} className="rounded-full border border-surface/20 px-3 py-1 text-surface/80">
                  {service}
                </li>
              ))}
            </ul>
            <p className="mt-6 flex flex-wrap items-center gap-x-2 text-xs text-surface/60">
              Every figure on this site comes from recorded runs in the repository and is rebuilt by one script.
              <a href="/recount" className="inline-flex items-center gap-1 text-surface/80 hover:text-surface">
                See how <ArrowRight aria-hidden="true" className="size-3" />
              </a>
            </p>
          </div>
        </div>
      </footer>
    </>
  )
}
