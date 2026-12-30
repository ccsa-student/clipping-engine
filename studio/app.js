import { elsewhere, h, keep, state } from "./kit.js"
import plan from "./plan.js"
import clips from "./clips.js"
import publish from "./publish.js"
import payment from "./payment.js"

const areas = [
  ["plan", "Plan", plan], ["clips", "Clip", clips], ["publish", "Publish", publish], ["payment", "Payment", payment],
]
const page = document.getElementById("page"), bars = document.getElementById("bars")
let leave, open

function draw() {
  leave?.()
  page.replaceChildren()
  leave = open()
}

function show() {
  const [name, detail] = location.hash.slice(2).split("/").map(decodeURIComponent)
  const [id, title, area] = areas.find(([id]) => id === name) ?? areas.find(([id]) => id === state.area) ?? areas[1]
  open = () => area(page, detail)
  state.area = id
  keep()
  document.title = `${title} | Studio`
  document.body.dataset.area = id
  bars.replaceChildren(...areas.map(([to, label]) => h("a", { href: `#/${to}`, ariaCurrent: to === id ? "page" : null }, label)))
  bars.querySelector("[aria-current]").scrollIntoView({ block: "nearest", inline: "center" })
  draw()
  scrollTo(0, 0)
}

const typing = () => document.querySelector("dialog[open]") || [...page.querySelectorAll("form input")].some(i => i.type !== "date" && i.value)
elsewhere(() => {
  if (state.area === "clips" || typing()) return
  const { scrollY } = window
  draw()
  scrollTo(0, scrollY)
})

addEventListener("hashchange", show)
show()
