import { button, day, field, h, head, keep, money, notice, put, s, sampleNote, select, state } from "./kit.js"
import { plot, scale } from "./chart.js"

const STAGES = ["Talking", "Agreed", "Making", "Invoiced", "Paid"], KINDS = [["sponsors", "Sponsors", "#0b7fab"], ["ads", "Ads", "#c2410c"], ["campaigns", "Clip campaigns", "#7a3fbf"]]
const late = d => d.stage === "Invoiced" && d.due < new Date().toISOString().slice(0, 10)
const earned = c => { const v = c.views / 1000 * c.rate; return v < c.least ? 0 : Math.min(v, c.most) }
const days = d => Math.ceil((new Date(d) - Date.now()) / 864e5)
let open = "d1"

export default function paid(page) {
  const top = h("section", { className: "owed" }), deals = h("section", { className: "panel" }), side = h("aside", { className: "stack" }), clips = h("section", { className: "panel" }), chart = h("div", { className: "plot" }), dialog = h("dialog", { className: "form" })
  const change = act => { act(); keep(); draw() }

  function draw() {
    const waiting = state.deals.filter(d => d.stage === "Invoiced"), overdue = waiting.filter(late), coming = state.deals.filter(d => ["Agreed", "Making"].includes(d.stage)), sum = l => l.reduce((a, d) => a + Number(d.fee), 0)
    put(top, h("p", {}, overdue.length ? h("b", {}, `${overdue.map(d => d.who).join(" and ")} ${overdue.length > 1 ? "are" : "is"} ${Math.max(...overdue.map(d => -days(d.due)))} days late with ${money(sum(overdue))}. `) : h("b", {}, "Nobody is late with a payment. "), `${money(sum(coming))} is agreed and still to be made.`), overdue.length > 0 && button("Write a reminder", () => remind(overdue[0])))
    const deal = state.deals.find(d => d.id === open) ?? state.deals[0]
    put(deals, h("div", { className: "deskbar" }, h("h2", {}, "Sponsors"), button("Add a deal", add)), h("div", { className: "scroll" }, h("table", { className: "pickable" }, h("thead", {}, h("tr", {}, ["Who", "What", "Due", "Fee", "Stage"].map(t => h("th", { className: t === "Fee" ? "num" : "" }, t)))), h("tbody", {}, [...state.deals].sort((a, b) => STAGES.indexOf(a.stage) - STAGES.indexOf(b.stage)).map(d =>
      h("tr", { className: d === deal ? "on" : "", onclick: e => { if (!e.target.closest("select")) { open = d.id; draw() } } }, h("td", {}, h("button", { type: "button", className: "name" }, d.who), d.flags.length > 0 && h("span", { className: "tag warn" }, "Read the contract")), h("td", {}, d.what), h("td", { className: "nowrap" }, day(d.due), " ", late(d) && h("span", { className: "tag bad" }, "Late")), h("td", { className: "num" }, money(d.fee)), h("td", {}, select(STAGES, d.stage, v => change(() => { d.stage = v }), { ariaLabel: `Stage of ${d.who}` }))))))))
    if (deal) put(side, h("section", { className: "panel stack" }, h("div", {}, h("h2", {}, deal.who), h("p", { className: "soft" }, deal.what)), deal.flags.length ? deal.flags.map(f => h("p", { className: "flagged" }, f)) : h("p", {}, "Nothing unusual in this contract."), h("div", { className: "actions" }, deal.stage !== "Paid" && button("Mark as paid", () => { const was = deal.stage; change(() => deal.stage = "Paid"); notice(`${deal.who} marked as paid`, ["Undo", () => change(() => deal.stage = was)]) }), button("Remove", () => { const i = state.deals.indexOf(deal); change(() => state.deals.splice(i, 1)); notice(`${deal.who} removed`, ["Bring it back", () => change(() => state.deals.splice(i, 0, deal))]) }))), rate)
    else put(side, rate)
    put(clips, h("h2", {}, "Clip campaigns"), h("p", { className: "soft" }, "Type in the views and see what each clip has earned so far."), h("div", { className: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, ["Clip", "For", "Per 1,000", "Views", "Earned", "Link"].map(t => h("th", { className: ["Per 1,000", "Earned"].includes(t) ? "num" : "" }, t)))), h("tbody", {}, state.campaigns.map(c => { const got = earned(c); return h("tr", {}, h("td", {}, c.clip), h("td", {}, c.who), h("td", { className: "num" }, `£${c.rate.toFixed(2)}`),
      h("td", {}, h("input", { type: "number", min: 0, value: c.views, ariaLabel: `Views of ${c.clip}`, onchange: e => change(() => c.views = Math.max(0, Number(e.target.value))) })), h("td", { className: "num" }, money(got), h("div", { className: "meter", title: `The most is ${money(c.most)}` }, h("i", { style: { width: `${got / c.most * 100}%` } })), got ? got === c.most && "The most it pays" : `${Math.ceil(c.least / c.rate * 1000 - c.views).toLocaleString("en-GB")} views to go`),
      h("td", {}, h("label", { className: "nowrap" }, h("input", { type: "checkbox", checked: c.sent, onchange: () => change(() => c.sent = !c.sent) }), " Handed in"), !c.sent && h("div", { className: "tag bad" }, days(c.until) > 0 ? `${days(c.until)} ${days(c.until) === 1 ? "day" : "days"} left` : "Too late")))}) ))))
    income()
  }

  const rate = (() => {
    const box = h("section", { className: "panel stack" }), v = { views: 120000, kind: 1, use: 0 }, out = h("p", { className: "price" })
    const tell = () => { const mid = v.views / 1000 * 18 * v.kind * (1 + v.use); put(out, h("b", {}, `${money(Math.round(mid * 0.8 / 50) * 50)} to ${money(Math.round(mid * 1.25 / 50) * 50)}`), h("span", {}, "A starting point for the talk, not a market price.")) }
    put(box, h("h2", {}, "What to charge"), field("Usual views per video", h("input", { type: "number", min: 0, step: 1000, value: v.views, oninput: e => { v.views = Number(e.target.value); tell() } })), field("What they get", select([["0.35", "A short clip"], ["1", "A mention in a video"], ["2.2", "A whole video"]], "1", x => { v.kind = Number(x); tell() })),
      field("They may use it in ads", select([["0", "No"], ["0.3", "For 90 days"], ["1", "For ever"]], "0", x => { v.use = Number(x); tell() })), out)
    tell()
    return box
  })()

  function income() {
    const all = state.income, sums = all.map(m => KINDS.reduce((a, [k]) => a + m[k], 0)), { top, ticks } = scale(Math.max(...sums)), month = m => { const d = new Date(); d.setDate(1); d.setMonth(d.getMonth() - m.back); return d.toLocaleDateString("en-GB", { month: "short" }) }
    plot(chart, { count: all.length, left: 70, right: 36, top, ticks, title: "Income over six months", y: money, x: all.map((m, i) => [i, month(m)]).map(([i, t]) => [i, t]), hover: i => i < 0 ? {} : ({ title: `${month(all[i])}, ${money(sums[i])}`, points: [], lines: KINDS.map(([k, name, c]) => [c, name, money(all[i][k])]) }),
      inner: (at, up) => all.map((m, i) => { let base = 0; return KINDS.map(([k, , c]) => { const from = base; base += m[k]; const y = up(base), tall = up(from) - y - (from ? 2 : 0); return tall > 0 && s("rect", { x: at(i) - 14, y, width: 28, height: tall, fill: c, rx: base === sums[i] ? 3 : 0 }) }) }) })
  }
  const say = (...kids) => { put(dialog, ...kids); dialog.showModal() }
  const remind = d => { const text = h("textarea", { rows: 9, value: `Hi,\n\nThe invoice for “${d.what}” (${money(d.fee)}) was due on ${day(d.due)} and has not arrived yet.\n\nCould you tell me when it will be paid?\n\nThank you` }); say(h("h2", {}, `Reminder to ${d.who}`), text, h("div", { className: "actions" }, button("Copy text", () => { navigator.clipboard.writeText(text.value).then(() => notice("Reminder copied"), () => notice("The browser did not allow copying")); dialog.close() }, { className: "main" }), button("Close", () => dialog.close()))) }
  const add = () => { const who = h("input", { required: true }), what = h("input", { required: true }), fee = h("input", { type: "number", min: 0, required: true }), due = h("input", { type: "date", required: true }); say(h("h2", {}, "Add a deal"), h("form", { className: "stack", onsubmit: e => { e.preventDefault(); const id = Date.now().toString(36); open = id; change(() => state.deals.push({ id, who: who.value, what: what.value, fee: Number(fee.value), due: due.value, stage: "Talking", flags: [] })); dialog.close() } }, field("Who", who), field("What you make for them", what), field("Fee in pounds", fee), field("Due", due), h("div", { className: "actions" }, h("button", { className: "main" }, "Add deal"), button("Close", () => dialog.close())))) }

  put(page, head("Paid work", "Who owes you what, what you still owe them, and what your campaign clips have earned."), top, h("div", { className: "paid" }, h("div", { className: "stack" }, deals, clips, h("section", { className: "panel" }, h("h2", {}, "Money in"), h("div", { className: "legend" }, KINDS.map(([, name, c]) => h("span", {}, h("i", { style: { background: c } }), name))), chart)), side), sampleNote(), dialog)
  draw()
  addEventListener("resize", income)
  return () => removeEventListener("resize", income)
}
