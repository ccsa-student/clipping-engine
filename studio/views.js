import { button, day, field, h, keep, notice, select, sheet, state, tabs } from "./kit.js"
import { FLOW, changed, iso, missing, next, restore } from "./records.js"

const NAMES = { title: "Title", hook: "First sentence", thumb: "Thumbnail words", back: "Thumbnail", rows: "Script", series: "Series", date: "Date", hours: "Hours", text: "Text", summary: "Search summary", video: "Video" }
const stamp = at => new Date(at).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })
const plain = v => Array.isArray(v) ? v.map(r => r.say ?? r).join("\n\n") : String(v ?? "")

export const look = page => (state.views ??= {})[page] ??= { find: "", sort: "Edited", back: true }
export const pill = status => h("span", { className: `pill ${["Ready", "Published", "Invoiced", "Paid"].includes(status) ? "on" : ""}` }, status)
export const back = (to, label) => h("a", { className: "back", href: `#/${to}` }, label)
export const pickDay = (value, done, label) => h("input", { type: "date", value, ariaLabel: label, onchange: e => done(e.target.value) })
export const found = (view, ...texts) => texts.join(" ").toLowerCase().includes(view.find.trim().toLowerCase())

export function bar(view, draw, filters, word, ways) {
  const set = (key, value) => { view[key] = value; keep(); draw() }
  return h("div", { className: "bar" }, h("input", { type: "search", value: view.find, placeholder: `Search ${word}`, ariaLabel: `Search ${word}`, oninput: e => set("find", e.target.value) }),
    filters.map(([key, all, options]) => select([["", all], ...options], view[key] ?? "", v => set(key, v), { ariaLabel: all })), ways && switcher(view, draw, ways))
}
export const way = (view, ways) => ways.includes(view.way) ? view.way : ways[0]
function switcher(view, draw, ways) {
  const box = h("div", { className: "ways" }, tabs(ways.map(w => [w, w]), way(view, ways), w => { view.way = w; keep(); box.replaceWith(switcher(view, draw, ways)); draw() }, "Show as"))
  return box
}

export const named = (view, name, content) => h("details", { className: "view", open: !view.shut?.[name], ontoggle: e => { (view.shut ??= {})[name] = !e.target.open; keep() } }, h("summary", {}, h("h2", {}, name)), content)

export function table(columns, items, view, draw, href) {
  const by = columns.find(c => c.name === view.sort)?.by, way = view.back ? -1 : 1
  const sorted = by ? [...items].sort((a, b) => { const [x, y] = [by(a), by(b)]; return x < y ? -way : x > y ? way : 0 }) : items
  const sort = name => { view.back = view.sort === name && !view.back; view.sort = name; keep(); draw() }
  if (!items.length) return h("p", { className: "none" }, "Nothing here. Clear the search or choose something else above.")
  return h("div", { className: "scroll" }, h("table", { className: "records" },
    h("thead", {}, h("tr", {}, columns.map(c => h("th", { className: c.num ? "num" : "", ariaSort: c.name !== view.sort ? null : view.back ? "descending" : "ascending" }, c.by ? button(c.name, () => sort(c.name)) : c.name)))),
    h("tbody", {}, sorted.map(item => h("tr", { onclick: e => { if (!e.target.closest("a, button, select, input")) location.hash = href(item) } }, columns.map((c, i) => h("td", { className: c.num ? "num" : "" }, i ? c.cell(item) : h("a", { href: href(item) }, c.cell(item)))))))))
}

const lift = (item, id) => ({ draggable: true, ondragstart: e => e.dataTransfer.setData("text", id(item)) })
const target = (items, id, drop) => ({ ondragover: e => { e.preventDefault(); e.currentTarget.classList.add("over") }, ondragleave: e => e.currentTarget.classList.remove("over"),
  ondrop: e => { e.preventDefault(); e.currentTarget.classList.remove("over"); const item = items.find(x => id(x) === e.dataTransfer.getData("text")); if (item) drop(item) } })
const id = item => item.id

export function board(stages, items, card, move, href) {
  return h("div", { className: "board", style: { "--columns": stages.length } }, stages.map(stage => { const here = items.filter(x => x.status === stage)
    return h("section", target(items, id, x => x.status !== stage && move(x, stage)), h("h3", {}, stage, h("span", { className: "num" }, here.length)), here.map(x => h("a", { className: "card", href: href(x), ...lift(x, id) }, card(x)))) }))
}

export function calendar(items, view, draw, label, move, href) {
  const now = new Date(), today = iso(now), loose = items.filter(x => !x.date), monday = now.getDate() - (now.getDay() + 6) % 7 + 28 * (view.page ?? 0)
  const days = Array.from({ length: 35 }, (_, i) => new Date(now.getFullYear(), now.getMonth(), monday + i))
  const go = by => { view.page = by && (view.page ?? 0) + by; keep(); draw() }
  const chip = x => h("a", { href: href(x), className: `chip ${["Ready", "Published"].includes(x.status) ? "on" : ""}`, title: x.status, ...lift(x, id) }, label(x))
  return h("div", { className: "calendar" }, h("div", { className: "between" }, h("span", { className: "soft" }, `${day(days[0])} to ${day(days[34])}`), h("div", { className: "actions" }, button("‹", () => go(-1), { ariaLabel: "Four weeks earlier" }), button("Today", () => go(0)), button("›", () => go(1), { ariaLabel: "Four weeks later" }))),
    h("div", { className: "month" }, days.slice(0, 7).map(d => h("b", {}, d.toLocaleDateString("en-GB", { weekday: "short" }))), days.map(d => { const at = iso(d), here = items.filter(x => x.date === at)
      return h("div", { className: `${at < today ? "gone" : at === today ? "today" : ""} ${here.length ? "" : "free"}`, ...target(items, id, x => move(x, at)) }, h("span", { className: "num" }, h("i", {}, d.toLocaleDateString("en-GB", { weekday: "short" })), d.getDate() === 1 || d === days[0] ? day(d) : d.getDate()), here.map(chip)) })),
    h("div", { className: "tray", ...target(items, id, x => move(x, "")) }, h("h3", {}, "No date yet"), loose.length ? loose.map(chip) : h("span", { className: "soft" }, "Everything has a date.")))
}

export function moveTo(type, item, to, done) {
  const steps = FLOW[type], lacks = steps.indexOf(to) > steps.indexOf(item.status) ? missing(type, item, to) : []
  const go = () => {
    const before = structuredClone(item)
    Object.assign(item, { status: to, moved: Date.now(), edited: Date.now() })
    if (type === "post" && to === "Published") item.sent = { title: item.title, text: item.text }
    if (type === "deal") { item.log.unshift({ at: iso(Date.now()), kind: "Moved", text: `${before.status} to ${to}` }); item.lost = "" }
    keep(); done()
    notice(`Moved to ${to}`, ["Undo", () => { Object.assign(item, before); keep(); done() }])
  }
  if (!lacks.length) return go()
  done()
  notice(`Still missing: ${lacks.join(", ")}`, ["Move anyway", go])
}

export function stages(type, item, done, more = []) {
  const to = next(type, item), lacks = to ? missing(type, item, to) : []
  return h("div", { className: "stages" }, field("Status", select([...FLOW[type], ...more], item.status, v => moveTo(type, item, v, done))),
    to && (lacks.length ? h("div", {}, h("span", { className: "soft" }, `Before it can be ${to}`), h("ul", {}, lacks.map(l => h("li", {}, l[0].toUpperCase() + l.slice(1))))) : button(`Move to ${to}`, () => moveTo(type, item, to, done), { className: "main" })))
}

export function history(item, done) {
  const versions = [...item.versions ?? []].reverse()
  const show = v => { const box = sheet(stamp(v.at), changed(v.was, item).map(k => h("div", { className: "compare" }, h("h3", {}, NAMES[k] ?? k), h("p", {}, plain(v.was[k]) || "Empty"), h("p", {}, plain(item[k]) || "Empty"))),
    h("p", { className: "soft" }, "Then on the left, now on the right."), h("div", { className: "actions" }, button("Bring this version back", () => { box.close(); restore(item, v); keep(); done(); notice(item.kind ? "Brought back as a draft" : "Brought back") }, { className: "main" }))); box.classList.add("wide") }
  const rows = versions.map(v => [v, changed(v.was, item)]).filter(([, c]) => c.length)
  return h("details", { className: "fold" }, h("summary", {}, "Earlier versions"), rows.length ? h("div", { className: "versions" }, rows.map(([v, c]) => button([h("b", {}, stamp(v.at)), h("span", {}, `${c.map(k => NAMES[k] ?? k).join(", ")} changed since`)], () => show(v)))) : h("p", { className: "soft" }, "None yet. A copy is kept each time you come back and change something."))
}

export function shelf(list, item, home, done) {
  const set = on => { item.archived = on; keep() }
  if (!item.archived) return button("Archive", () => { set(true); location.hash = home; notice("Archived", ["Bring it back", () => { set(false); dispatchEvent(new Event("hashchange")) }]) })
  return h("div", { className: "actions" }, button("Bring it back", () => { set(false); done() }), button("Delete", () => { const at = list.indexOf(item); list.splice(at, 1); keep(); location.hash = home; notice("Deleted", ["Undo", () => { list.splice(at, 0, item); keep(); dispatchEvent(new Event("hashchange")) }]) }))
}

export const when = d => d ? day(d) : h("span", { className: "soft" }, "No date")
