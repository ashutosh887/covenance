import { ChevronRight } from "lucide-react"
import { splitChain } from "@/data"
import { Code } from "./badges"

export function ChainPath({ chain }: { chain: string }) {
  const steps = splitChain(chain)
  const lastIndex = steps.length - 1
  return (
    <ol
      aria-label={`Import chain: ${steps.join(", then ")}`}
      className="flex flex-wrap items-center gap-1.5"
    >
      {steps.map((step, index) => (
        <li key={`${step}-${index}`} className="flex items-center gap-1.5">
          <span
            className={
              index === lastIndex
                ? "rounded-sm border border-deny/40 bg-deny-soft px-2 py-1 text-deny"
                : "rounded-sm border bg-secondary px-2 py-1"
            }
          >
            <Code>{step}</Code>
          </span>
          {index < lastIndex ? (
            <ChevronRight className="size-4 text-muted-foreground" aria-hidden />
          ) : null}
        </li>
      ))}
    </ol>
  )
}
