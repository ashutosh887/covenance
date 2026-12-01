import type { CSSProperties, ReactNode } from "react"
import type { Hop } from "@/data"
import { splitChain } from "@/data"
import { cn } from "@/lib/utils"

const stepSeconds = 0.28

function delay(step: number, offset = 0): CSSProperties {
  return { animationDelay: `${Math.max(0, step * stepSeconds + offset)}s` }
}

interface ChainTraceProps {
  chain: string
  hops: (Hop | null)[]
  stamp?: ReactNode
}

export function ChainTrace({ chain, hops, stamp }: ChainTraceProps) {
  const nodes = splitChain(chain)
  return (
    <ol className="trace" aria-label={`Import chain ${nodes.join(" to ")}`}>
      {nodes.map((node, index) => {
        const hop = hops[index]
        const last = index === nodes.length - 1
        return (
          <li key={`${node}-${index}`} className="contents">
            <span className="trace-node" style={delay(index * 2)}>
              {node}
            </span>
            {last ? (
              stamp
            ) : (
              <span className="trace-link">
                <span className="trace-link-line" style={delay(index * 2 + 1, -0.14)} />
                {hop ? (
                  <span
                    className={cn(
                      "trace-link-label",
                      hop.decision === "DENY" ? "text-deny" : "text-allow",
                    )}
                    style={delay(index * 2 + 1)}
                  >
                    {hop.decision} {hop.rule_id.split("-")[0]}
                  </span>
                ) : null}
              </span>
            )}
          </li>
        )
      })}
    </ol>
  )
}

export function DenyStamp({ rule, step }: { rule: string; step: number }) {
  return (
    <span className="trace-stamp" style={delay(step, 0.1)}>
      <span className="text-lg leading-none">DENY</span>
      <span className="mono text-xs">{rule}</span>
    </span>
  )
}
