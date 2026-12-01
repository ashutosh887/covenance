import { Check, X } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import type { Decision } from "@/data"
import { cn } from "@/lib/utils"

export function DecisionBadge({ decision }: { decision: Decision | null }) {
  if (decision === null) {
    return (
      <Badge variant="outline" className="border-caution-line bg-caution-soft text-caution">
        No answer
      </Badge>
    )
  }
  const isDeny = decision === "DENY"
  return (
    <Badge
      variant="outline"
      className={cn(
        "gap-1 font-semibold",
        isDeny
          ? "border-deny/30 bg-deny-soft text-deny"
          : "border-allow/30 bg-allow-soft text-allow",
      )}
    >
      {isDeny ? <X aria-hidden /> : <Check aria-hidden />}
      {decision}
    </Badge>
  )
}

export function OutcomeBadge({ outcome }: { outcome: string }) {
  const isRight = outcome === "right"
  return (
    <Badge
      variant="outline"
      className={cn(
        "font-semibold",
        isRight
          ? "border-allow/30 bg-allow-soft text-allow"
          : "border-deny/30 bg-deny-soft text-deny",
      )}
    >
      {outcome}
    </Badge>
  )
}

export function Code({ children, className }: { children: string; className?: string }) {
  return (
    <code className={cn("font-mono text-[0.8125rem] break-words", className)}>{children}</code>
  )
}
