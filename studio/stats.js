import { button, clock, day, h, head, put, s, sampleNote, short, state } from "./kit.js"
import { kept, videos, views } from "./sample.js"
import { plot, scale } from "./chart.js"

const APPS = [["tiktok", "TikTok", "#0b7fab"], ["reels", "Reels", "#c2410c"], ["shorts", "Shorts", "#7a3fbf"]]
const COLS = [["title", "Video"], ["views", "Views", short], ["watched", "Watched", v => `${Math.round(v * 100)}%`], ["follows", "New followers", short], ["sales", "Sales", String]]
let span = 28, on = new Set(APPS.map(([k]) => k)), sort = "views", table = false

export default function stats(page) {
  const filters = h("div", { className: "filters" }), sums = h("p", { className: "sum" }), legend = h("div", { className: "legend" }), chart = h("div", { className: "plot" }), hold = h("div", { className: "plot" }), script = h("p", { className: "said" }), list = h("div", { className: "scroll" }), topics = h("div")
  const words = state.scripts.find(x => x.id === "turntable")?.rows.map(r => r.say) ?? [], lengths = words.map(w => w.split(" ").length), whole = lengths.reduce((a, b) => a + b, 0) || 1
  const part = i => { let sum = 0; const at = i / (kept.length - 1) * whole; return lengths.findIndex(l => (sum += l) >= at) }

  function draw() {
    const data = views.slice(-span), before = views.slice(-2 * span, -span), apps = APPS.filter(([k]) => on.has(k)), total = l => l.reduce((a, d) => a + apps.reduce((b, [k]) => b + d[k], 0), 0), now = total(data), then = before.length === span ? total(before) : 0, by = then && Math.round((now / then - 1) * 100)
    put(filters, h("div", { className: "tabs" }, [[7, "7 days"], [28, "28 days"], [90, "90 days"]].map(([v, t]) => button(t, () => { span = v; draw() }, { ariaPressed: String(v === span) }))), APPS.map(([k, name]) => h("label", {}, h("input", { type: "checkbox", checked: on.has(k), onchange: () => { on.has(k) && on.size > 1 ? on.delete(k) : on.add(k); draw() } }), name)), button(table ? "Show the chart" : "Show the numbers", () => { table = !table; draw() }, { className: "plain" }))
    put(sums, h("b", {}, short(now)), ` views in ${span} days`, then ? `, ${Math.abs(by)}% ${by < 0 ? "fewer" : "more"} than the ${span} days before.` : ".")
    put(legend, apps.length > 1 && apps.map(([, name, c]) => h("span", {}, h("i", { style: { background: c } }), name)))
    if (table) put(chart, h("div", { className: "scroll numbers" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Day"), apps.map(([, n]) => h("th", { className: "num" }, n)))), h("tbody", {}, [...data].reverse().map(d => h("tr", {}, h("td", {}, day(d.date)), apps.map(([k]) => h("td", { className: "num" }, d[k].toLocaleString("en-GB")))))))))
    else {
      const { top, ticks } = scale(Math.max(...data.flatMap(d => apps.map(([k]) => d[k]))))
      plot(chart, { count: data.length, top, ticks, y: short, title: "Views per day by app", x: [0, Math.floor((data.length - 1) / 2), data.length - 1].map(i => [i, day(data[i].date)]), hover: i => i < 0 ? {} : ({ title: day(data[i].date), points: apps.map(([k, , c]) => [data[i][k], c]), lines: apps.map(([k, name, c]) => [c, name, data[i][k].toLocaleString("en-GB")]) }),
        inner: (at, up) => apps.map(([k, , c]) => s("path", { d: data.map((d, i) => `${i ? "L" : "M"}${at(i)} ${up(d[k])}`).join(""), stroke: c, class: "line" })) })
    }
    const mark = i => script.querySelectorAll("span").forEach((e, n) => e.classList.toggle("on", n === i))
    plot(hold, { high: 220, count: kept.length, top: 100, ticks: [0, 50, 100], y: v => `${v}%`, title: "How many people were still watching", x: [[0, "0:00"], [kept.length - 1, clock(kept.length - 1)]], hover: i => { mark(i < 0 ? -1 : part(i)); return i < 0 ? {} : { title: clock(i), points: [[kept[i], "#2b46b8"]], lines: [["", "still watching", `${kept[i]}%`]] } },
      inner: (at, up) => [s("rect", { x: at(12), y: 12, width: at(15) - at(12), height: up(0) - 12, class: "drop" }), s("path", { d: `${kept.map((v, i) => `${i ? "L" : "M"}${at(i)} ${up(v)}`).join("")}L${at(kept.length - 1)} ${up(0)}L${at(0)} ${up(0)}Z`, class: "under" }), s("path", { d: kept.map((v, i) => `${i ? "L" : "M"}${at(i)} ${up(v)}`).join(""), stroke: "#2b46b8", class: "line" }), s("text", { x: at(15) + 8, y: up(80) }, "A fifth of the audience leaves here")] })
    put(script, words.map((w, i) => h("span", { className: i === part(14) ? "lost" : "" }, `${w} `)))
    put(list, h("table", {}, h("thead", {}, h("tr", {}, COLS.map(([k, t, f]) => h("th", { className: f ? "num" : "", ariaSort: sort === k ? "descending" : null }, f ? h("button", { type: "button", className: "plain", ariaPressed: String(sort === k), onclick: () => { sort = k; draw() } }, t) : t)))), h("tbody", {}, [...videos].sort((a, b) => b[sort] - a[sort]).map(v => h("tr", {}, COLS.map(([k, , f]) => h("td", { className: f ? "num" : "" }, f ? f(v[k]) : v[k])))))))
    const grouped = Object.entries(Object.groupBy(videos, v => v.topic)).map(([name, l]) => ({ name, views: l.reduce((a, v) => a + v.views, 0), sales: l.reduce((a, v) => a + v.sales, 0) })).sort((a, b) => b.sales - a.sales), high = k => Math.max(...grouped.map(g => g[k]))
    put(topics, h("table", { className: "bars" }, h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", {}, "Views"), h("th", {}, "Sales"))), h("tbody", {}, grouped.map(g => h("tr", {}, h("td", {}, g.name), ["views", "sales"].map(k => h("td", {}, h("div", {}, h("i", { style: { width: `${g[k] / high(k) * 100 * 0.72}%` } }), h("span", { className: "num" }, short(g[k]))))))))))
  }
  put(page, head("Analytics", "What people watched, where they left, and which topics earn money."), h("section", { className: "panel" }, filters, sums, legend, chart), h("div", { className: "statpair" }, h("section", { className: "panel" }, h("h2", {}, "Where people leave"), h("p", { className: "soft" }, "The turntable that ate belts. Move along the line to see what you were saying."), hold, script),
    h("section", { className: "panel" }, h("h2", {}, "Topics that sell"), h("p", { className: "soft" }, "Audio gets the most views. Tools bring in the most sales."), topics)), h("section", { className: "panel" }, h("h2", {}, "Videos"), list), sampleNote())
  draw()
  addEventListener("resize", draw)
  return () => removeEventListener("resize", draw)
}
