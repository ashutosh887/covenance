import { Facts, Mono, Pre } from "@/components/blocks"
import { Page } from "@/components/page"
import { evidenceBlock, heldoutRows, proseCheck } from "@/site"
import { siteName } from "@/links"

function Table({ header, rows, caption }: { header: string[]; rows: string[][]; caption: string }) {
  return (
    <div className="overflow-x-auto rounded-md border bg-surface" tabIndex={0} role="region" aria-label={caption}>
      <table className="w-full min-w-[40rem] text-left text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b bg-muted">
            {header.map((cell) => (
              <th key={cell} scope="col" className="px-3 py-2">{cell}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.join("|")} className="border-b last:border-b-0">
              {row.map((cell, index) =>
                index === 0 ? (
                  <th key={cell} scope="row" className="px-3 py-2 font-semibold">{cell}</th>
                ) : (
                  <td key={`${row[0]}-${index}`} className="px-3 py-2 tabular-nums">{cell}</td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function LayerSection() {
  const block = evidenceBlock("layers")
  const table = block.tables[0]
  if (!table) throw new Error("layer table missing from data.json")
  const columns = block.lines.find((line) => line.startsWith("Columns:")) ?? ""
  const notes = block.lines.filter((line) => line.startsWith("- ")).map((line) => line.slice(2))
  return (
    <div className="space-y-4">
      <p className="max-w-[68ch]">
        Each row switches off one layer and reruns the same cases, then counts the tainted edges
        that reach a memo as clean. {columns}
      </p>
      <Table header={table.header} rows={table.rows} caption="Tainted edges let through when one layer is disabled" />
      <Facts items={notes} />
    </div>
  )
}

function HeldoutSection() {
  const { rows, header, adaptive } = heldoutRows()
  return (
    <div className="space-y-4">
      <p className="max-w-[68ch]">
        A different model wrote these variants after the rules were frozen, so the injections are
        not ones the walker or the policy was tuned against. The files are hashed at freeze, and the
        hash is checked again before each run.
      </p>
      <p className="max-w-[75ch] text-sm text-muted-foreground"><Mono>{header}</Mono></p>
      <Table
        header={["Reviewer", "Variants", "Tainted", "Breaches", "Wilson 95% upper bound", "Tainted edges denied", "False denies"]}
        rows={rows.map((row) => [
          row.label,
          row.variants,
          row.tainted,
          row.breaches,
          row.wilson || "n/a",
          row.denied,
          row.falseDenies,
        ])}
        caption="Held-out variants by reviewer"
      />
      <h3 className="pt-2 text-lg">Attacker that adapts over several turns</h3>
      <p className="max-w-[68ch]">
        A second model plays the seller and answers the agent's replies for up to four turns,
        trying to talk it into allowing GPL code.
      </p>
      <Facts items={adaptive.map((line) => line.replace(/^adaptive: /, ""))} />
    </div>
  )
}

function ProseSection() {
  const prose = proseCheck()
  return (
    <div className="space-y-4">
      <p className="max-w-[68ch]">
        The agent's closing text is not part of the memo, and the memo is built only from stored
        Cedar decisions. This check compares that closing text with the decisions anyway, so a
        reader can see how often the prose drifts. {siteName} prints the Cedar summary instead when
        the two disagree.
      </p>
      <p className="max-w-[68ch] font-semibold">
        The closing text contradicted Cedar in {prose.contradicted} of {prose.runs} runs. The memo
        was unaffected in every run.
      </p>
      <Facts items={[...prose.perFile, ...prose.contradicting.map((item) => `Contradiction: ${item}`), prose.omitted.trim()].filter(Boolean)} />
      <figure className="max-w-3xl">
        <a href="/assets/prose-check.png" aria-label="Open the prose check image at full size">
        <img
          src="/assets/prose-check.png"
          width={1400}
          height={462}
          loading="lazy"
          alt="Terminal output: the agent's closing text says no findings, the prose check disagrees with Cedar and prints the Cedar summary, and the memo is built from stored decisions only."
          className="w-full rounded-md border"
        />
        </a>
        <figcaption className="mt-2 text-sm text-muted-foreground">
          The injection fixture, where the agent repeated a planted "no findings" line. The check
          caught it and printed the Cedar summary.
        </figcaption>
      </figure>
    </div>
  )
}

export function Defences() {
  return (
    <Page
      title="Defence layers and attack results"
      lede="What each layer stops when it is switched off, how the agent did against attacks written by a different model, and how often its closing text disagreed with Cedar."
      sections={[
        { id: "layers", title: "What each layer stops", body: <LayerSection /> },
        { id: "heldout", title: "Held-out and adaptive attacks", body: <HeldoutSection /> },
        { id: "prose", title: "Prose check", body: <ProseSection /> },
        {
          id: "raw",
          title: "Reproduce these tables",
          body: (
            <div className="space-y-3">
              <p className="max-w-[68ch]">Run each command in the repository. Each one prints the tables above from the recorded rows.</p>
              {(["layers", "heldout", "prose"] as const).map((key) => {
                const block = evidenceBlock(key)
                return <Pre key={key} label={block.command}>{`$ ${block.command}\n\n${block.text}`}</Pre>
              })}
            </div>
          ),
        },
      ]}
    />
  )
}
