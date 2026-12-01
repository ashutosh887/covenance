import type { Ratio } from "@/data"
import { cn } from "@/lib/utils"

interface MeterProps {
  label: string
  ratio: Ratio
  tone: "good" | "bad" | "neutral"
}

const toneClass: Record<MeterProps["tone"], string> = {
  good: "bg-allow",
  bad: "bg-deny",
  neutral: "bg-primary",
}

export function Meter({ label, ratio, tone }: MeterProps) {
  const ticks = Array.from({ length: ratio.total }, (_, index) => index < ratio.hit)
  return (
    <div className="space-y-1.5">
      <div className="flex items-baseline justify-between gap-3">
        <span className="text-sm text-muted-foreground">{label}</span>
        <span className="font-heading text-xl font-semibold tabular-nums">
          {ratio.hit}/{ratio.total}
        </span>
      </div>
      <div
        role="img"
        aria-label={`${label}: ${ratio.hit} of ${ratio.total}`}
        className="flex gap-0.5"
      >
        {ticks.map((filled, index) => (
          <span
            key={index}
            className={cn("h-2 flex-1 rounded-[1px]", filled ? toneClass[tone] : "bg-border")}
          />
        ))}
      </div>
    </div>
  )
}

export function CountLine({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex items-baseline justify-between gap-3 border-t pt-2">
      <span className="text-sm text-muted-foreground">{label}</span>
      <span className="font-heading text-xl font-semibold tabular-nums">{value}</span>
    </div>
  )
}
