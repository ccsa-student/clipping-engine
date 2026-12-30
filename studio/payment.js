import { button, day, examples, field, h, head, keep, mine, money, notice, put, s, select, sheet, state } from "./kit.js"
import { FLOW, LOST, iso, likely, open, same, worries } from "./records.js"
import { back, bar, board, found, look, moveTo, named, pickDay, pill, stages, table, way, when } from "./views.js"
import { plot, scale } from "./chart.js"

const KINDS = [["sponsors", "Sponsors", "#0b7fab"], ["ads", "Ads", "#c2410c"], ["campaigns", "Clip campaigns", "#7a3fbf"]]
const SOURCES = ["They wrote first", "You wrote first", "Sponsored you before", "A friend put you in touch", "An agency"]
const earned = c => { const v = c.views / 1000 * c.rate; return v < c.least ? 0 : Math.min(v, c.most) }
const days = d => Math.ceil((new Date(d) - Date.now()) / 864e5)
const sum = deals => deals.reduce((a, d) => a + Number(d.fee), 0)
const WAYS = ["List", "Board"], given = () => h("span", { className: "sample" }, "Example numbers, not connected yet")
const today = () => iso(Date.now())
const href = deal => `#/payment/${deal.id}`
const firm = name => `#/payment/company=${encodeURIComponent(name)}`
const company = name => state.companies.find(c => c.name === name)
const dealsOf = name => state.deals.filter(d => d.company === name)
const lastTalk = log => log.filter(l => l.kind !== "Moved").map(l => l.at).sort().at(-1) ?? ""
const flag = deal => { const [first] = worries(deal); return first && h("span", { className: `tag ${/late|overdue/.test(first) ? "bad" : "warn"}` }, first) }
const move = (deal, to, done) => to === "Lost" ? lose(deal, done) : moveTo("deal", deal, to, done)

export default function payment(page, id) {
  const deal = state.deals.find(d => d.id === id), one = id?.startsWith("company=") && company(id.slice(8))
  return deal ? record(page, deal) : one ? account(page, one) : home(page)
}

function home(page) {
  const view = look("payment"), top = h("section", { className: "owed" }), list = h("div", { className: "stack" }), firms = h("div", {}), clips = h("section", { className: "panel" }), chart = h("div", { className: "plot" }), note = h("span", {})

  function draw() {
    note.replaceChildren(examples("deals") || "")
    summary()
    deals()
    companies()
  }

  function summary() {
    const going = mine("deals").filter(open), late = going.filter(d => d.status === "Invoiced" && d.payBy && d.payBy < today())
    const todo = going.filter(d => late.includes(d) || !d.step || d.step.date <= today()).sort((a, b) => late.includes(b) - late.includes(a) || (a.step?.date ?? "9").localeCompare(b.step?.date ?? "9"))
    put(top, h("p", {}, late.length ? h("b", {}, `${money(sum(late))} is late. `) : h("b", { className: "fine" }, "Nobody is late with a payment. "), `${money(sum(going))} is still open, and about ${money(likely(mine("deals")))} of it is likely to come in.`),
      todo.length > 0 && h("div", { className: "todo" }, h("h3", {}, "To do today"), todo.map(d => h("div", {}, h("a", { href: href(d) }, h("b", {}, d.company), h("span", {}, d.step?.text ?? "Decide what happens next")), flag(d), late.includes(d) ? button("Write a reminder", () => remind(d, draw)) : button(d.step ? "Done" : "Plan it", () => step(d, draw))))))
  }

  function deals() {
    const columns = [
      { name: "Deal", by: d => d.company.toLowerCase(), cell: d => [h("b", {}, d.company), h("small", {}, d.what || "Not agreed yet")] },
      { name: "Status", by: d => FLOW.deal.indexOf(d.status), cell: d => [pill(d.status), d.lost && h("small", {}, d.lost)] },
      { name: "Fee", num: true, by: d => Number(d.fee), cell: d => d.fee ? money(d.fee) : "" },
      { name: "Next step", by: d => d.step?.date ?? "9999", cell: d => [d.step && `${d.step.text}, ${day(d.step.date)} `, flag(d)] },
      { name: "Work due", by: d => d.due || "9999", cell: d => when(d.due) },
      { name: "Last contact", by: d => lastTalk(d.log), cell: d => lastTalk(d.log) ? day(lastTalk(d.log)) : "" },
    ]
    const items = mine("deals").filter(d => (!view.status || (view.status === "Needs attention" ? worries(d).length : d.status === view.status)) && found(view, d.company, d.what, d.person, ...d.log.map(l => l.text)))
    put(list, way(view, WAYS) === "List" ? table(columns, items, view, deals, href) : board(FLOW.deal, items, d => [h("b", {}, d.company), h("small", {}, [d.fee && money(d.fee), d.what].filter(Boolean).join(", ")), flag(d)], (d, to) => move(d, to, draw), href))
  }

  function companies() {
    const rows = mine("companies").filter(c => found(view, c.name, ...c.people.flatMap(p => [p.name, p.email])))
    const order = look("companies"), columns = [
      { name: "Company", by: c => c.name.toLowerCase(), cell: c => h("b", {}, c.name) },
      { name: "Contact", cell: c => c.people[0] ? [c.people[0].name, h("small", {}, c.people[0].role)] : h("span", { className: "tag warn" }, "Nobody yet") },
      { name: "Open", num: true, by: c => sum(dealsOf(c.name).filter(open)), cell: c => money(sum(dealsOf(c.name).filter(open))) },
      { name: "Paid you", num: true, by: c => sum(dealsOf(c.name).filter(d => d.status === "Paid")), cell: c => money(sum(dealsOf(c.name).filter(d => d.status === "Paid"))) },
      { name: "Last contact", by: c => lastTalk(dealsOf(c.name).flatMap(d => d.log)), cell: c => { const at = lastTalk(dealsOf(c.name).flatMap(d => d.log)); return at ? day(at) : "" } },
    ]
    put(firms, table(columns, rows, order, companies, c => firm(c.name)))
  }

  const change = act => { act(); keep(); campaigns() }
  function campaigns() {
    put(clips, h("div", { className: "between" }, h("h3", {}, "Clip campaigns"), given()), h("div", { className: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, ["Clip", "For", "Per 1,000", "Views", "Earned", ""].map(t => h("th", { className: ["Per 1,000", "Earned"].includes(t) ? "num" : "" }, t)))), h("tbody", {}, state.campaigns.map(c => { const got = earned(c); return h("tr", {}, h("td", {}, c.clip), h("td", {}, c.who), h("td", { className: "num" }, `£${c.rate.toFixed(2)}`),
      h("td", {}, h("input", { type: "number", min: 0, value: c.views, ariaLabel: `Views of ${c.clip}`, onchange: e => change(() => c.views = Math.max(0, Number(e.target.value))) })), h("td", { className: "num" }, money(got), h("small", {}, got === c.most ? "The most it pays" : got ? `of ${money(c.most)}` : `${Math.ceil(c.least / c.rate * 1000 - c.views).toLocaleString("en-GB")} views to go`)),
      h("td", {}, h("label", { className: "nowrap" }, h("input", { type: "checkbox", checked: c.sent, onchange: () => change(() => c.sent = !c.sent) }), " Handed in"), !c.sent && h("div", { className: "tag bad" }, days(c.until) > 0 ? `${days(c.until)} ${days(c.until) === 1 ? "day" : "days"} left` : "Too late")))}) ))))
  }

  function income() {
    const all = state.income, sums = all.map(m => KINDS.reduce((a, [k]) => a + m[k], 0)), { top, ticks } = scale(Math.max(...sums)), month = m => { const d = new Date(); d.setDate(1); d.setMonth(d.getMonth() - m.back); return d.toLocaleDateString("en-GB", { month: "short" }) }
    plot(chart, { count: all.length, left: 70, right: 36, top, ticks, title: "Income over six months", y: money, x: all.map((m, i) => [i, month(m)]).map(([i, t]) => [i, t]), hover: i => i < 0 ? {} : ({ title: `${month(all[i])}, ${money(sums[i])}`, points: [], lines: KINDS.map(([k, name, c]) => [c, name, money(all[i][k])]) }),
      inner: (at, up) => all.map((m, i) => { let base = 0; return KINDS.map(([k, , c]) => { const from = base; base += m[k]; const y = up(base), tall = up(from) - y - (from ? 2 : 0); return tall > 0 && s("rect", { x: at(i) - 14, y, width: 28, height: tall, fill: c, rx: base === sums[i] ? 3 : 0 }) }) }) })
  }

  put(page, head("Payment", ["Who you work with, what comes next, and what they owe you.", note], button("Add a deal", () => add(), { className: "main" })), top,
    bar(view, draw, [["status", "Any status", ["Needs attention", ...FLOW.deal, "Lost"].map(s => [s, s])]], "deals and companies", WAYS),
    named(view, "Deals", list), named(view, "Companies", firms), named(view, "Money", h("div", { className: "paid" }, h("div", { className: "stack" }, h("section", { className: "panel" }, h("div", { className: "between" }, h("h3", {}, "Money in"), given()), h("div", { className: "legend" }, KINDS.map(([, name, c]) => h("span", {}, h("i", { style: { background: c } }), name))), chart), clips), rate())))
  draw()
  campaigns()
  income()
  chart.closest("details").addEventListener("toggle", income)
  addEventListener("resize", income)
  return () => removeEventListener("resize", income)
}

function rate() {
  const box = h("section", { className: "panel stack" }), v = { views: 120000, kind: 1, use: 0 }, out = h("p", { className: "price" })
  const tell = () => { const mid = v.views / 1000 * 18 * v.kind * (1 + v.use); put(out, h("b", {}, `${money(Math.round(mid * 0.8 / 50) * 50)} to ${money(Math.round(mid * 1.25 / 50) * 50)}`), h("span", {}, "A starting point for the talk, not a market price.")) }
  put(box, h("h3", {}, "What to charge"), field("Usual views per video", h("input", { type: "number", min: 0, step: 1000, value: v.views, oninput: e => { v.views = Number(e.target.value); tell() } })), field("What they get", select([["0.35", "A short clip"], ["1", "A mention in a video"], ["2.2", "A whole video"]], "1", x => { v.kind = Number(x); tell() })),
    field("They may use it in ads", select([["0", "No"], ["0.3", "For 90 days"], ["1", "For ever"]], "0", x => { v.use = Number(x); tell() })), out)
  tell()
  return box
}

const timeline = (log, about) => h("ol", { className: "log" }, log.map(l => h("li", { className: l.kind === "Moved" ? "moved" : "" }, h("span", {}, day(l.at)), h("div", {}, h("b", {}, l.kind), l.about && about && h("small", {}, l.about), h("p", {}, l.text)))))

function record(page, deal) {
  const main = h("section", { className: "panel stack" }), side = h("aside", { className: "panel stack props" })
  const change = act => { act(); deal.edited = Date.now(); keep(); draw() }
  let more = false
  const line = (label, key, props = {}) => field(label, h("input", { value: deal[key] || "", onchange: e => change(() => deal[key] = props.type === "number" ? Number(e.target.value) : e.target.value.trim()), ...props }))
  const date = (label, key) => field(label, pickDay(deal[key], v => change(() => deal[key] = v), label))

  function draw() {
    const people = company(deal.company)?.people ?? [], kind = select(["Email", "Call", "Meeting", "Note"], "Email", () => {}, { ariaLabel: "What it was" }), text = h("input", { placeholder: "What was said", ariaLabel: "What was said" }), video = state.videos.find(v => v.id === deal.video)
    const late = deal.status === "Invoiced" && deal.payBy && deal.payBy < today()
    put(main, h("div", { className: "between" }, h("div", {}, h("h2", { className: "big" }, h("a", { href: firm(deal.company) }, deal.company)), h("p", { className: "soft" }, deal.what || "Nothing agreed yet")), late && button("Write a reminder", () => remind(deal, draw))),
      open(deal) && h("div", { className: "nextup" }, h("div", {}, h("h3", {}, "Next step"), deal.step ? h("p", {}, h("b", {}, deal.step.text), `, ${day(deal.step.date)}`) : h("p", {}, "Nothing planned. A deal without a next step tends to go quiet.")), worries(deal).map(w => h("span", { className: `tag ${/late|overdue/.test(w) ? "bad" : "warn"}` }, w)), button(deal.step ? "Done" : "Plan it", () => step(deal, draw))),
      deal.lost && h("p", { className: "flagged" }, `Lost: ${deal.lost}`),
      deal.flags.map(f => h("p", { className: "flagged" }, f)),
      h("div", { className: "stack", style: { gap: "12px" } }, h("h2", {}, "What happened"), h("form", { className: "logform", onsubmit: e => { e.preventDefault(); if (!text.value.trim()) return text.focus(); change(() => deal.log.unshift({ at: today(), kind: kind.value, text: text.value.trim() })) } }, kind, text, h("button", {}, "Add")),
        deal.log.length ? timeline(deal.log) : h("p", { className: "soft" }, "Nothing yet. Add each email or call, and you never have to search your inbox before replying.")))
    put(side, stages("deal", deal, draw, deal.status === "Lost" ? ["Lost"] : []), line("What you make for them", "what"), line("Fee in pounds", "fee", { type: "number", min: 0 }),
      field("Who you talk to", select([["", "Nobody yet"], ...people.map(p => [p.name, p.name]), ["+", "Add someone"]], deal.person, v => v === "+" ? person(deal.company, p => change(() => deal.person = p.name), draw) : change(() => deal.person = v))),
      date("Work due", "due"), date("They pay by", "payBy"),
      field("Video", select([["", "None"], ...[...new Set([...mine("videos").filter(v => !v.archived), video])].filter(Boolean).map(v => [v.id, v.title])], deal.video, v => change(() => deal.video = v))), video && h("div", { className: "links" }, h("a", { href: `#/plan/${video.id}` }, "Open the video", h("span", {}, video.status))),
      h("details", { className: "fold", open: more, ontoggle: e => more = e.target.open }, h("summary", {}, "Contract and more"), h("div", { className: "stack", style: { gap: "16px", "margin-top": "14px" } }, date("They can use it until", "rights"),
        field("Watch out for in the contract", h("textarea", { rows: 2, value: deal.flags.join("\n"), onchange: e => change(() => deal.flags = e.target.value.split("\n").map(l => l.trim()).filter(Boolean)) })),
        field("How it started", select([["", "Not noted"], ...SOURCES], deal.source, v => change(() => deal.source = v))))),
      h("div", { className: "actions" }, open(deal) && button("Mark as lost", () => lose(deal, draw)), button("Delete", () => { const at = state.deals.indexOf(deal); state.deals.splice(at, 1); keep(); location.hash = "#/payment"; notice("Deal deleted", ["Undo", () => { state.deals.splice(at, 0, deal); keep(); dispatchEvent(new Event("hashchange")) }]) })))
  }
  put(page, back("payment", "Payment"), h("div", { className: "record" }, main, side))
  draw()
}

function account(page, one) {
  const main = h("section", { className: "panel stack" }), side = h("aside", { className: "panel stack props" })

  function draw() {
    const deals = dealsOf(one.name), log = deals.flatMap(d => d.log.map(l => ({ ...l, about: d.what }))).sort((a, b) => b.at.localeCompare(a.at))
    put(main, h("input", { className: "title", value: one.name, ariaLabel: "Company", onchange: e => rename(e.target.value.trim()) }),
      h("div", {}, h("h2", {}, "Deals"), h("div", { className: "links" }, deals.map(d => h("a", { href: href(d) }, d.what || "Nothing agreed yet", h("span", {}, [d.fee && money(d.fee), d.status].filter(Boolean).join(", ")))), button("Add a deal", () => add(one.name)))),
      h("div", {}, h("h2", {}, "What happened"), log.length ? timeline(log, deals.length > 1) : h("p", { className: "soft" }, "Nothing yet.")))
    put(side, h("h2", {}, "People"), one.people.map(p => h("div", { className: "person" }, h("b", {}, p.name), h("small", {}, p.role), p.email && h("a", { href: `mailto:${p.email}` }, p.email), button("✕", () => { one.people.splice(one.people.indexOf(p), 1); for (const d of deals) if (d.person === p.name) d.person = ""; keep(); draw() }, { className: "plain", ariaLabel: `Remove ${p.name}` }))), h("div", {}, button("Add someone", () => person(one.name, draw))),
      h("dl", {}, h("dt", {}, "Paid you"), h("dd", {}, money(sum(deals.filter(d => d.status === "Paid")))), h("dt", {}, "Still open"), h("dd", {}, money(sum(deals.filter(open))))))
  }
  const rename = name => {
    if (!name || state.companies.some(c => c !== one && c.name.toLowerCase() === name.toLowerCase())) { notice(name ? "You already have a company with that name" : "A company needs a name"); return draw() }
    for (const d of dealsOf(one.name)) d.company = name
    one.name = name; keep(); location.replace(firm(name))
  }
  put(page, back("payment", "Payment"), h("div", { className: "record" }, main, side))
  draw()
}

const form = (title, label, fields, done) => { const box = sheet(title, h("form", { className: "stack", onsubmit: e => { e.preventDefault(); if (done() !== false) box.close() } }, fields, h("div", { className: "actions" }, h("button", { className: "main" }, label)))); return box }

function person(name, done, closed) {
  const who = h("input", { required: true }), role = h("input", {}), email = h("input", { type: "email" })
  form(`Someone at ${name}`, "Add", [field("Name", who), field("What they do", role), field("Email", email)], () => {
    const { people } = company(name), typed = email.value.trim(), had = people.find(p => p.email && p.email.toLowerCase() === typed.toLowerCase())
    const p = had ?? { name: who.value.trim(), role: role.value.trim(), email: typed }
    if (had) notice(`${had.name} already has that email`); else people.push(p)
    keep(); done(p)
  }).addEventListener("close", () => closed?.())
}

function step(deal, done) {
  const text = h("input", { required: true, placeholder: "Send the first draft" }), date = h("input", { type: "date", required: true, value: iso(Date.now() + 7 * 864e5) }), said = h("input", { placeholder: "Leave empty if nothing did" })
  form(deal.step ? `Done: ${deal.step.text}` : "Next step", "Save", [deal.step && field("What came of it", said), field("What happens next", text), field("When", date)], () => {
    if (deal.step) deal.log.unshift({ at: today(), kind: "Done", text: [deal.step.text, said.value.trim()].filter(Boolean).join(". ") })
    deal.step = { text: text.value.trim(), date: date.value }; keep(); done()
  })
}

function lose(deal, done) {
  const why = h("select", {}, LOST.map(r => h("option", {}, r)))
  form("Mark as lost", "Mark as lost", [field("Why", why)], () => { const { value } = why; moveTo("deal", deal, "Lost", () => { deal.lost = deal.status === "Lost" ? value : ""; keep(); done() }) })
}

function remind(deal, done) {
  const text = h("textarea", { rows: 9, value: `Hi${deal.person ? ` ${deal.person.split(" ")[0]}` : ""},\n\nThe invoice for “${deal.what}” (${money(deal.fee)}) was due on ${day(deal.payBy)} and has not arrived yet.\n\nCould you tell me when it will be paid?\n\nThank you` })
  form(`Reminder to ${deal.company}`, "Copy and note it down", [text, h("p", { className: "soft" }, "This adds “Reminded them” to the deal and sets a new check in a week.")], () => {
    navigator.clipboard.writeText(text.value).then(() => {
      deal.log.unshift({ at: today(), kind: "Email", text: "Reminded them about the payment." }); deal.step = { text: "Check whether they paid", date: iso(Date.now() + 7 * 864e5) }; keep(); done()
      notice("Reminder copied. Paste it into your email.")
    }, () => notice("The browser did not allow copying"))
  })
}

function add(name = "") {
  const who = h("input", { required: true, value: name, list: "companies" }), what = h("input", {}), fee = h("input", { type: "number", min: 0 }), next = h("input", { required: true, placeholder: "Reply to their email" }), date = h("input", { type: "date", required: true, value: iso(Date.now() + 2 * 864e5) }), source = h("select", {}, SOURCES.map(o => h("option", {}, o)))
  form("Add a deal", "Add deal", [field("Company", who), h("datalist", { id: "companies" }, mine("companies").map(c => h("option", { value: c.name }))), field("What you make for them, if you know", what), field("Fee in pounds, if you know", fee), field("How it started", source), h("div", { className: "pair" }, field("What happens next", next), field("When", date))], () => {
    const id = Date.now().toString(36), firmName = same(state.companies.map(c => c.name), who.value)
    if (!company(firmName)) state.companies.push({ name: firmName, people: [] })
    state.deals.push({ id, company: firmName, person: company(firmName).people[0]?.name ?? "", source: source.value, what: what.value.trim(), video: "", fee: Number(fee.value), status: "New", due: "", payBy: "", rights: "", moved: Date.now(), step: { text: next.value.trim(), date: date.value }, flags: [], log: [] })
    keep(); location.hash = `#/payment/${id}`
  })
}
