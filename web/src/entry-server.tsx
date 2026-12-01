import { renderToString } from "react-dom/server"
import { App } from "./App"
import { seoRoutes } from "./seo"

export const routes: string[] = seoRoutes

export function render(url: string): string {
  return renderToString(<App url={url} />)
}
