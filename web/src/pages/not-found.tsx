import { Lead } from "@/components/blocks"

export function NotFound() {
  return (
    <div className="mx-auto max-w-6xl space-y-4 px-5 pt-14">
      <h1 className="text-3xl sm:text-4xl">Page not found</h1>
      <Lead>
        There is no page at this address. <a href="/">Start from the overview</a> or{" "}
        <a href="/cases">open the eight cases</a>.
      </Lead>
    </div>
  )
}
