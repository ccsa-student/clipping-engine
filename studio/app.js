import { h, put, state, keep } from "./kit.js"
import plan from "./plan.js"
import clips from "./clips.js"
import publish from "./publish.js"
import payment from "./payment.js"

const areas = [
  ["plan", "Plan", plan], ["clips", "Clip", clips], ["publish", "Publish", publish], ["payment", "Payment", payment],
]
const page = document.getElementById("page"), bars = document.getElementById("bars")
let leave

function show() {
  const [name, detail] = location.hash.slice(2).split("/").map(decodeURIComponent)
  const [id, title, open] = areas.find(([id]) => id === name) ?? areas.find(([id]) => id === state.area) ?? areas[1]
  leave?.()
  state.area = id
  keep()
  document.title = `${title} | Studio`
  document.body.dataset.area = id
  bars.replaceChildren(...areas.map(([to, label]) => h("a", { href: `#/${to}`, ariaCurrent: to === id ? "page" : null }, label)))
  bars.querySelector("[aria-current]").scrollIntoView({ block: "nearest", inline: "center" })
  page.replaceChildren()
  leave = open(page, detail)
  scrollTo(0, 0)
}

addEventListener("hashchange", show)
show()
