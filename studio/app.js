import { h, put, state, keep } from "./kit.js"
import ideas from "./ideas.js"
import making from "./making.js"
import clips from "./clips.js"
import edit from "./edit.js"
import everywhere from "./everywhere.js"
import paid from "./paid.js"
import stats from "./stats.js"

const areas = [
  ["ideas", "What to make", ideas], ["making", "Making it", making], ["clips", "Clip it", clips], ["edit", "Finishing edits", edit],
  ["everywhere", "Use it everywhere", everywhere], ["paid", "Paid work", paid], ["analytics", "Analytics", stats],
]
const page = document.getElementById("page"), bars = document.getElementById("bars")
let leave

function show() {
  const [name, detail] = location.hash.slice(2).split("/").map(decodeURIComponent)
  const [id, title, open] = areas.find(([id]) => id === name) ?? areas.find(([id]) => id === state.area) ?? areas[2]
  leave?.()
  state.area = id
  keep()
  document.title = `${title} | Studio`
  document.body.dataset.area = id
  bars.replaceChildren(...areas.map(([to, label]) => h("a", { href: `#/${to}`, className: `to-${to}`, ariaCurrent: to === id ? "page" : null }, label)))
  bars.querySelector("[aria-current]").scrollIntoView({ block: "nearest", inline: "center" })
  page.replaceChildren()
  leave = open(page, detail)
  scrollTo(0, 0)
}

addEventListener("hashchange", show)
show()
