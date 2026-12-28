import { button, copy, field, h, head, keep, notice, put, sampleNote, select, state } from "./kit.js"

const LIMIT = { thread: 280, work: 3000 }
const DAYS = Array.from({ length: 7 }, (_, i) => new Date(Date.now() + i * 864e5))
const named = d => d.toLocaleDateString("en-GB", { weekday: "short", day: "numeric" })

export default function everywhere(page) {
  const left = h("section", { className: "forms" }), middle = h("section", { className: "desk" }), week = h("section", { className: "week" })
  const now = () => state.pieces.find(p => p.id === state.piece) ?? state.pieces[0]
  const change = act => { act(); keep(); draw() }
  const write = (text, done, props = {}) => h("div", { contentEditable: "plaintext-only", role: "textbox", ariaMultiLine: "true", spellcheck: true, oninput: e => { done(e.target.innerText.replace(/\n$/, "")); keep(); count() }, ...props }, text)
  const parts = p => p.text.split("\n---\n")
  const part = (p, i) => v => { const all = parts(p); all[i] = v; p.text = all.join("\n---\n") }
  const count = () => { const most = LIMIT[now().id]; middle.querySelectorAll("[data-count]").forEach(e => { const n = e.previousElementSibling.innerText.trim().length; e.textContent = `${n} of ${most}`; e.className = n > most ? "num over" : "num soft" }) }
  const looks = {
    news: p => h("article", { className: "mail" }, h("p", { className: "soft" }, "From Second Bench"), write(p.title, v => p.title = v, { className: "subject", ariaLabel: "Subject" }), write(p.text, v => p.text = v, { ariaLabel: "Text" })),
    thread: p => h("article", { className: "thread" }, parts(p).map((t, i) => h("div", {}, h("i"), h("div", {}, h("b", {}, "Second Bench"), write(t, part(p, i), { ariaLabel: `Post ${i + 1}` }), h("span", { data: { count: 1 } })))), button("Add a post", () => change(() => p.text += "\n---\n"))),
    cards: p => h("article", { className: "cardsrow" }, parts(p).map((t, i) => h("div", { className: i % 2 ? "alt" : "" }, write(t, part(p, i), { ariaLabel: `Card ${i + 1}` }), h("span", { className: "num" }, `${i + 1}/${parts(p).length}`))), button("+", () => change(() => p.text += "\n---\nNext"), { ariaLabel: "Add a card" })),
    work: p => h("article", { className: "work" }, h("div", { className: "who" }, h("i"), h("b", {}, "Second Bench")), write(p.text, v => p.text = v, { ariaLabel: "Text" }), h("span", { data: { count: 1 } })),
    blog: p => h("article", { className: "blog" }, write(p.title, v => p.title = v, { className: "subject", ariaLabel: "Title" }), write(p.text, v => p.text = v, { ariaLabel: "Text" })),
    dub: p => h("article", { className: "dub" }, h("div", {}, h("h3", {}, "You say"), state.scripts.find(s => s.id === "turntable")?.rows.slice(0, 2).map(r => h("p", {}, r.say))), h("div", {}, h("h3", {}, "They hear"), write(p.text, v => p.text = v, { lang: "es", ariaLabel: "Spanish text" }))),
  }

  function draw() {
    const p = now()
    put(left, state.pieces.map(x => button([h("b", {}, x.name), h("span", {}, x.state === "ready" ? x.day === null ? "Ready, no day yet" : `Ready for ${named(DAYS[x.day])}` : "Draft")], () => change(() => state.piece = x.id), { ariaPressed: String(x === p), className: x.state })))
    put(middle, h("div", { className: "deskbar" }, h("h2", {}, p.name), h("div", { className: "actions" }, field("Goes out", select([["", "No day yet"], ...DAYS.map((d, i) => [String(i), named(d)])], p.day === null ? "" : String(p.day), v => change(() => p.day = v === "" ? null : Number(v)))), button("Copy text", () => copy([p.title, p.text.replaceAll("\n---\n", "\n\n")].filter(Boolean).join("\n\n"), p.name)),
      button(p.state === "ready" ? "Back to draft" : "Mark as ready", () => change(() => p.state = p.state === "ready" ? "draft" : "ready"), { className: p.state === "ready" ? "" : "main" }))), looks[p.id](p))
    put(week, h("h2", {}, "This week"), h("div", { className: "days" }, DAYS.map((d, i) => h("div", { ondragover: e => e.preventDefault(), ondrop: e => { e.preventDefault(); const x = state.pieces.find(x => x.id === e.dataTransfer.getData("text")); if (x) { change(() => x.day = i); notice(`${x.name} moved to ${named(d)}`) } } }, h("span", {}, i ? named(d) : "Today"),
      state.pieces.filter(x => x.day === i).map(x => h("button", { type: "button", draggable: true, className: x.state, ondragstart: e => e.dataTransfer.setData("text", x.id), onclick: () => change(() => state.piece = x.id) }, x.name))))))
    count()
  }
  put(page, head("Use it everywhere", "One video, written again for each place it can go. Here: The turntable that ate belts."), h("div", { className: "every" }, left, middle), week, sampleNote())
  draw()
}
