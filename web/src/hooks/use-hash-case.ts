import { useCallback, useEffect, useState } from "react"

function readHash(names: string[]): string {
  const wanted = window.location.hash.slice(1)
  return names.find((name) => name === wanted) ?? names[0] ?? ""
}

export function useHashCase(names: string[]): [string, (name: string) => void] {
  const [selected, setSelected] = useState(() => readHash(names))

  useEffect(() => {
    const onHashChange = () => setSelected(readHash(names))
    window.addEventListener("hashchange", onHashChange)
    return () => window.removeEventListener("hashchange", onHashChange)
  }, [names])

  const select = useCallback((name: string) => {
    window.history.replaceState(null, "", `#${name}`)
    setSelected(name)
  }, [])

  return [selected, select]
}
