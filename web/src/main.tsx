import { hydrateRoot } from "react-dom/client"
import "./index.css"
import { App } from "./App"

const container = document.getElementById("root")
if (!container) throw new Error("Missing #root element")

hydrateRoot(container, <App url={window.location.pathname} />)
