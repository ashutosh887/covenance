import { FileText, Lock } from "lucide-react"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"

type MemoBlock =
  | { kind: "title"; text: string }
  | { kind: "heading"; text: string }
  | { kind: "item"; text: string }
  | { kind: "paragraph"; text: string }

function toBlocks(memo: string): MemoBlock[] {
  return memo
    .split("\n")
    .filter((line) => line.trim() !== "")
    .map((line): MemoBlock => {
      if (line.startsWith("## ")) return { kind: "heading", text: line.slice(3) }
      if (line.startsWith("# ")) return { kind: "title", text: line.slice(2) }
      if (line.startsWith("- ")) return { kind: "item", text: line.slice(2) }
      return { kind: "paragraph", text: line }
    })
}

function renderBlock(block: MemoBlock, index: number) {
  switch (block.kind) {
    case "title":
      return (
        <h4 key={index} className="font-heading text-xl font-semibold">
          {block.text}
        </h4>
      )
    case "heading":
      return (
        <h5 key={index} className="mt-5 border-b pb-1 font-heading text-base font-semibold">
          <span className="font-mono text-[0.9rem]">{block.text}</span>
        </h5>
      )
    case "item":
      return (
        <p key={index} className="pl-4 -indent-4 before:mr-2 before:content-['\2022']">
          {block.text}
        </p>
      )
    case "paragraph":
      return <p key={index}>{block.text}</p>
    default: {
      const _exhaustive: never = block
      return _exhaustive
    }
  }
}

export function MemoCard({ memo }: { memo: string }) {
  return (
    <div className="space-y-4">
      <article
        aria-label="Memo preview"
        className="memo-paper mx-auto max-w-2xl space-y-2 rounded-sm border px-6 py-7 font-serif text-[0.98rem] leading-relaxed sm:px-10"
      >
        <p className="flex items-center gap-2 font-sans text-xs text-muted-foreground">
          <FileText className="size-4" aria-hidden />
          Draft, not yet confirmed
        </p>
        {toBlocks(memo).map(renderBlock)}
      </article>
      <Alert className="border-dashed border-muted-foreground/60 bg-muted/60">
        <Lock aria-hidden />
        <AlertTitle>Attorney confirmation required</AlertTitle>
        <AlertDescription>
          <p>
            This page cannot confirm or file a memo. Confirmation happens in{" "}
            <code className="font-mono text-[0.8125rem]">scripts/confirm_and_store.py</code>: the
            attorney reads the memo, types CONFIRM and a name, and the script writes it to an S3
            bucket with Object Lock. Until then the memo is a draft.
          </p>
          <Button className="mt-3" variant="secondary" disabled>
            <Lock data-icon="inline-start" aria-hidden />
            Attorney confirmation required
          </Button>
        </AlertDescription>
      </Alert>
    </div>
  )
}
