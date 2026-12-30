import { h, put, state, keep } from "./kit.js"
import ideas from "./ideas.js"
import making from "./making.js"
import clips from "./clips.js"
import edit from "./edit.js"
import everywhere from "./everywhere.js"
import paid from "./paid.js"
import stats from "./stats.js"

const areas = [
  ["ideas", "Plan", ideas], ["making", "Create", making], ["clips", "Clip", clips], ["edit", "Edit", edit],
  ["everywhere", "Publish", everywhere], ["paid", "Payment", paid], ["analytics", "Analytics", stats],
]
const page = document.getElementById("page"), bars = document.getElementById("bars")
let leave

function show() {
  const [name, ...rest] = location.hash.slice(2).split("/").map(decodeURIComponent)
  const [id, title, open] = areas.find(([id]) => id === name) ?? areas.find(([id]) => id === state.area) ?? areas[2]
  leave?.()
  state.area = id
  keep()
  document.title = `${title} | Studio`
  document.body.dataset.area = id
  bars.replaceChildren(...areas.map(([to, label]) => h("a", { href: `#/${to}`, ariaCurrent: to === id ? "page" : null }, label)))
  bars.querySelector("[aria-current]").scrollIntoView({ block: "nearest", inline: "center" })
  page.replaceChildren()
  leave = open(page, ...rest)
  scrollTo(0, 0)
}

addEventListener("hashchange", show)
show()
