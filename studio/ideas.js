import { button, copy, field, h, head, keep, notice, put, sampleNote, select, state } from "./kit.js"

const ORDER = { asks: ["Most asked for", (a, b) => b.asks - a.asks], hours: ["Quickest to make", (a, b) => a.hours - b.hours], fit: ["Best fit for the channel", (a, b) => b.fit - a.fit || b.asks - a.asks] }
let order = "asks", pick = 0

export default function ideas(page) {
  const list = h("section", { className: "ranks" }), side = h("section", { className: "ideaside" }), add = h("input", { placeholder: "An idea of your own", ariaLabel: "An idea of your own" })
  const now = () => state.ideas.find(i => i.id === state.idea) ?? state.ideas[0]
  const make = idea => {
    if (!state.scripts.some(s => s.id === idea.id)) state.scripts.unshift({ id: idea.id, title: idea.titles[pick] ?? idea.title, rows: [{ say: idea.hook, show: "The first thing people see", done: false }, { say: "", show: "", done: false }] })
    state.script = idea.id
    keep()
    location.hash = "#/making"
  }

  function draw() {
    const ranked = [...state.ideas].sort(ORDER[order][1]), most = Math.max(...ranked.map(i => i.asks), 1), idea = now()
    put(list, ranked.map((i, n) => h("button", { type: "button", className: "rank", ariaPressed: String(i === idea), onclick: () => { state.idea = i.id; pick = 0; keep(); draw() } }, h("b", { className: "place" }, n + 1),
      h("span", { className: "what" }, h("strong", {}, i.title), h("span", { className: "soft" }, i.asks ? `${i.asks} people asked, ` : "Your own idea, ", `about ${i.hours} hours to make`), h("i", { style: { width: `${i.asks / most * 100}%` } })))))
    if (!idea) return put(side, h("h2", {}, "No ideas left"), h("p", {}, "Write one down above."))
    const title = idea.titles[pick] ?? idea.title, big = h("input", { value: idea.thumb, maxLength: 9, onchange: e => { idea.thumb = e.target.value; keep(); draw() } })
    put(side, h("div", { className: "thumbs" }, [["#c52f28", "#fff"], ["#d6c51d", "#14181a"], ["#14181a", "#fff"]].map(([back, ink], i) => h("button", { type: "button", className: "thumb", ariaPressed: String((idea.back ?? 0) === i), ariaLabel: `Thumbnail ${i + 1}`, style: { background: back, color: ink }, onclick: () => { idea.back = i; keep(); draw() } }, idea.thumb))),
      h("h2", {}, title), h("div", { className: "stack", style: { gap: "4px" } }, h("h3", {}, "Titles to test"), idea.titles.map((t, i) => h("label", { className: "pick" }, h("input", { type: "radio", name: "title", checked: i === pick, onchange: () => { pick = i; draw() } }), t, h("span", { className: "soft num" }, `${t.length} letters`)))),
      h("div", {}, h("h3", {}, "Why now"), h("ul", {}, idea.why.map(w => h("li", {}, w)))), h("div", { className: "pair2" }, field("First sentence", h("textarea", { rows: 2, value: idea.hook, onchange: e => { idea.hook = e.target.value; keep() } })), field("Words on the thumbnail", big)),
      h("div", { className: "actions" }, button("Make this one", () => make(idea), { className: "main" }), button("Copy title", () => copy(title, "Title")), button("Not this one", () => { const at = state.ideas.indexOf(idea); state.ideas.splice(at, 1); state.idea = state.ideas[0]?.id; keep(); draw(); notice("Idea removed", ["Bring it back", () => { state.ideas.splice(at, 0, idea); state.idea = idea.id; keep(); draw() }]) })))
  }
  put(page, head("What to make", "Ideas from what your viewers ask, what they search for and what worked before. The best one is at the top."),
    h("div", { className: "ideabar" }, h("form", { onsubmit: e => { e.preventDefault(); const t = add.value.trim(); if (!t) return add.focus(); const id = Date.now().toString(36); state.ideas.push({ id, title: t, asks: 0, hours: 6, fit: 3, why: ["You thought of it"], titles: [t], hook: "", thumb: t.split(" ")[0].slice(0, 9) }); state.idea = id; pick = 0; add.value = ""; keep(); draw() } }, add, h("button", {}, "Add")),
      field("Show first", select(Object.entries(ORDER).map(([k, [label]]) => [k, label]), order, v => { order = v; draw() }))), h("div", { className: "ideas" }, list, side), sampleNote())
  draw()
}
