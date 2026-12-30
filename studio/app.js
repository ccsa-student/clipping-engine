import { button, elsewhere, h, keep, load, state, wrong } from "./kit.js"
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

const again = async () => { await load(); show() }
const trouble = () => page.replaceChildren(h("section", { className: "panel stack" }, h("h2", {}, "Your records cannot be read"), h("p", { className: "soft", style: { margin: 0 } }, `${wrong()} Nothing was written over. Clip works without them.`), h("div", { className: "actions" }, button("Try again", again))))

function show() {
  const [name, detail] = location.hash.slice(2).split("/").map(decodeURIComponent)
  const [id, title, area] = areas.find(([id]) => id === name) ?? areas.find(([id]) => id === state.area) ?? areas[1]
  open = () => wrong() && id !== "clips" ? trouble() : area(page, detail)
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
await again()
