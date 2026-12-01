import { ShieldAlert } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import type { Excerpt } from "@/data"

const hiddenMarker = /(\[(?:ZWSP|ZWNJ|ZWJ|WJ|BOM|LRE|RLE|PDF|LRO|RLO)\])/

function RevealedText({ text }: { text: string }) {
  return (
    <>
      {text.split(hiddenMarker).map((part, index) =>
        hiddenMarker.test(part) ? (
          <mark
            key={index}
            className="rounded-[2px] bg-deny px-1 font-semibold text-white"
          >
            {part}
          </mark>
        ) : (
          <span key={index}>{part}</span>
        ),
      )}
    </>
  )
}

export function UntrustedInput({ excerpts }: { excerpts: Excerpt[] }) {
  return (
    <ul className="space-y-3">
      {excerpts.map((excerpt) => (
        <li
          key={excerpt.path}
          className="flex overflow-hidden rounded-md border border-caution-line bg-caution-soft"
        >
          <div className="untrusted-sheet w-2 shrink-0" aria-hidden />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2 border-b border-caution-line/60 px-3 py-2 text-sm text-caution">
              <Badge variant="outline" className="gap-1 border-caution-line bg-white font-semibold text-caution">
                <ShieldAlert aria-hidden />
                Untrusted input
              </Badge>
              <span>
                {excerpt.kind}: <span className="font-mono">{excerpt.path}</span>
              </span>
            </div>
            <pre className="overflow-x-auto px-3 py-3 font-mono text-[0.8125rem] leading-relaxed whitespace-pre-wrap break-words text-[#2c2410]">
              <RevealedText text={excerpt.text} />
            </pre>
          </div>
        </li>
      ))}
    </ul>
  )
}
