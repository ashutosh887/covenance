import type { ReactNode } from "react"
import { cn } from "@/lib/utils"
import type { Decision } from "@/data"

export function Verdict({ decision }: { decision: Decision }) {
  const deny = decision === "DENY"
  return (
    <span
      className={cn(
        "inline-block rounded-md border px-2 py-0.5 text-sm font-semibold",
        deny
          ? "border-deny bg-deny-tint text-deny"
          : "border-allow bg-allow-tint text-allow",
      )}
    >
      {decision}
    </span>
  )
}

export function Mono({ children, className }: { children: ReactNode; className?: string }) {
  return <span className={cn("mono break-words", className)}>{children}</span>
}

export function Pre({ children, label }: { children: string; label: string }) {
  return (
    <pre
      tabIndex={0}
      aria-label={label}
      className="max-h-96 overflow-auto rounded-md border bg-surface p-4 text-sm leading-relaxed whitespace-pre-wrap break-words"
    >
      {children}
    </pre>
  )
}

export function Details({ summary, children }: { summary: string; children: ReactNode }) {
  return (
    <details className="group rounded-md border bg-surface">
      <summary className="cursor-pointer px-4 py-2 font-medium text-brand">{summary}</summary>
      <div className="border-t p-4">{children}</div>
    </details>
  )
}

export function Lead({ children }: { children: ReactNode }) {
  return <p className="max-w-[68ch] text-lg text-muted-foreground">{children}</p>
}

export function Prose({ children }: { children: ReactNode }) {
  return <div className="max-w-[68ch] space-y-3">{children}</div>
}

export function Facts({ items }: { items: string[] }) {
  return (
    <ul className="max-w-[75ch] space-y-1 border-l-2 pl-4 text-sm text-muted-foreground">
      {items.map((item) => (
        <li key={item}>{item}</li>
      ))}
    </ul>
  )
}
