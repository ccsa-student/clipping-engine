import { ask, button, clock, day, h, head, notice, put, s, sampleNote, short, state } from "./kit.js"
import { channels } from "./sample.js"
import { plot, scale } from "./chart.js"
import { APPS, connect, leave, named } from "./connect.js"

const share = v => `${Math.round(v * 100)}%`
const full = v => v.toLocaleString("en-GB")
const watched = v => v.watched !== null && v.watched !== undefined ? share(v.watched) : v.held ? `${v.held.toFixed(1)} s` : "–"
const usually = v => v.times ? `${v.times.toFixed(1)}×` : "–"
const COLS = [["title", "Clip"], ["app", "App"], ["posted", "Posted", v => day(v.posted)], ["views", "Views", v => short(v.views)], ["times", "Against usual", usually], ["watched", "Watched", watched], ["likes", "Likes", v => short(v.likes ?? 0)]]
const FACTS = [["likes", "Likes", short], ["comments", "Comments", short], ["shares", "Shares", short], ["saves", "Saves", short], ["follows", "New followers", short], ["watched", "Watched on average", share], ["held", "Watched on average", v => `${v.toFixed(1)} s`]]
const ends = n => [...new Set([0, Math.floor((n - 1) / 2), n - 1])]
const today = back => new Date(Date.now() - back * 864e5).toISOString().slice(0, 10)
const middle = list => { const l = list.filter(v => v !== null && v !== undefined).sort((a, b) => a - b); return l.length > 2 ? l[Math.floor(l.length / 2)] : null }
const to = v => `#/analytics/${v.app}/${encodeURIComponent(v.id)}`
const picture = v => v.picture ? h("img", { src: v.picture, alt: "", loading: "lazy", referrerPolicy: "no-referrer" }) : h("span", { className: "noimg" }, v.title)
let span = 28, sort = "views", table = false

const path = (values, at, up) => values.map((v, i) => v === null ? "" : `${i && values[i - 1] !== null ? "L" : "M"}${at(i)} ${up(v)}`).join("")

function days(box, dates, lines) {
  const { top, ticks } = scale(Math.max(1, ...lines.flatMap(l => l.values)))
  plot(box, { count: dates.length, top, ticks, y: short, title: "Views per day", x: ends(dates.length).map(i => [i, day(dates[i])]),
    hover: i => { const known = i < 0 ? [] : lines.filter(l => l.values[i] !== null); return { title: dates[i] && day(dates[i]), points: known.map(l => [l.values[i], l.colour]), lines: known.length ? known.map(l => [l.colour, l.name, full(l.values[i])]) : [["", "No numbers for this day", ""]] } },
    inner: (at, up) => lines.map(l => s("path", { d: path(l.values, at, up), stroke: l.colour, class: "line" })) })
}

export default function stats(page, app, id) {
  let told, timer, gone = false, redraw = () => {}
  const top = h("div"), body = h("div", { className: "stack" }), sampled = () => APPS.every(([k]) => !told[k].connected)
  const all = () => sampled() ? channels : told
  if (!APPS.some(([k]) => k === app)) app = ""

  async function look() {
    told = await ask("/api/stats")
    if (gone) return
    clearTimeout(timer)
    if (APPS.some(([k]) => told[k].busy)) timer = setTimeout(look, 1500)
    draw()
  }
  const again = () => look().catch(e => notice(e.message))

  function draw() {
    const missing = APPS.filter(([k]) => !told[k].connected)
    put(top, head("Analytics", ["How your clips did, and which ones to make more of.", sampled() && sampleNote()], missing.length > 0 && button("Connect an account", () => connect(missing.some(([k]) => k === app) ? app : missing[0][0], again), { className: sampled() ? "main" : "" })),
      h("nav", { className: "tabs apps", ariaLabel: "App" }, [["", "All"], ...APPS].map(([k, name]) => h("a", { href: `#/analytics/${k}`, ariaCurrent: k === app ? "page" : null }, name))))
    const video = id && all()[app]?.videos.find(v => v.id === id)
    if (video) clip(video)
    else overview()
  }

  function overview() {
    const apps = APPS.filter(([k]) => (!app || k === app) && (sampled() || told[k].connected)), videos = apps.flatMap(([k]) => all()[k].videos).sort((a, b) => b.views - a.views), here = app && told[app]
    if (!apps.length) return put(body, h("section", { className: "panel" }, h("h2", {}, `${named(app)} is not connected`), here.error && h("p", { className: "wrong" }, here.error), h("p", { className: "soft" }, "Connect it to see its clips here."), button(`Connect ${named(app)}`, () => connect(app, again), { className: "main" })))
    const wrong = APPS.filter(([k]) => told[k].error && (!app || k === app))
    put(body, wrong.map(([k, name]) => h("div", { className: "flagged between" }, h("span", {}, `${name}: ${told[k].error}`), button("Connect again", () => connect(k, again)))),
      here?.connected && h("div", { className: "between soft account" }, h("span", {}, here.busy ? `Reading ${here.account || named(app)}` : `${here.account}, read ${here.at ? new Date(here.at).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "not yet"}`),
        h("div", { className: "actions" }, button("Read again", () => ask(`/api/accounts/${app}/refresh`, {}).then(again, e => notice(e.message)), { disabled: here.busy }), button("Disconnect", () => leave(app, again)))),
      chart(apps), videos.length > 0 && [best(videos), list(videos)], sampled() && !app && topics())
    redraw()
  }

  function chart(apps) {
    const sums = h("p", { className: "sum" }), box = h("div", { className: "plot" }), buttons = h("div", { className: "filters" })
    const known = apps.map(([k, name, colour]) => ({ name, colour, by: Object.fromEntries(all()[k].days) })).filter(l => Object.keys(l.by).length)
    const names = known.length ? known.map(l => Object.keys(l.by).sort()) : [], first = names.map(n => n[0]).sort()[0], last = names.map(n => n.at(-1)).sort().at(-1)
    function show() {
      const until = Math.max(0, Math.round((Date.parse(today(0)) - Date.parse(last ?? today(0))) / 864e5)), range = (from, count) => Array.from({ length: count }, (_, i) => today(from + count - 1 - i))
      const dates = range(until, span), before = range(until + span, span), at = (l, d, i) => d < names[i][0] || d > names[i].at(-1) ? null : l.by[d] ?? 0, total = list => list.reduce((sum, d) => sum + known.reduce((a, l, i) => a + (at(l, d, i) ?? 0), 0), 0)
      const now = total(dates), then = first <= before[0] ? total(before) : 0, by = then && Math.round((now / then - 1) * 100)
      put(buttons, h("div", { className: "tabs" }, [7, 28, 90].map(v => button(`${v} days`, () => { span = v; show() }, { ariaPressed: String(v === span) }))), known.length > 0 && button(table ? "Show the chart" : "Show the numbers", () => { table = !table; show() }, { className: "plain" }))
      if (!known.length) {
        const count = apps.reduce((n, [k]) => n + all()[k].videos.length, 0)
        put(sums, h("b", {}, short(apps.reduce((n, [k]) => n + all()[k].videos.reduce((a, v) => a + v.views, 0), 0))), `views on ${count} clip${count === 1 ? "" : "s"} so far`)
        return put(box, h("p", { className: "soft" }, apps.some(([k]) => told[k].busy) ? "Reading your clips." : count ? `${apps.map(([, n]) => n).join(" and ")} only gives totals, so views per day are counted from today. Come back tomorrow.` : "No clips there yet."))
      }
      put(sums, h("b", {}, short(now)), `views${known.length < apps.length ? ` on ${known.map(l => l.name).join(" and ")}` : ""} in ${span} days`, then ? `, ${Math.abs(by)}% ${by < 0 ? "fewer" : "more"} than the ${span} days before` : "")
      const lines = known.map((l, i) => ({ ...l, values: dates.map(d => at(l, d, i)) }))
      if (!table) return days(box, dates, lines)
      put(box, h("div", { className: "scroll numbers" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Day"), lines.map(l => h("th", { className: "num" }, l.name)))), h("tbody", {}, dates.map((d, i) => h("tr", {}, h("td", {}, day(d)), lines.map(l => h("td", { className: "num" }, l.values[i] === null ? "–" : full(l.values[i]))))).reverse()))))
    }
    redraw = show
    return h("section", { className: "panel" }, buttons, sums, known.length > 1 && h("div", { className: "legend" }, known.map(l => h("span", {}, h("i", { style: { background: l.colour } }), l.name))), box)
  }

  const best = videos => h("section", { className: "panel" }, h("h2", {}, "Your best clips"), h("div", { className: "best" }, videos.slice(0, 5).map(v => h("a", { href: to(v) }, picture(v), h("b", {}, v.title), h("span", {}, `${short(v.views)} views${app ? "" : ` on ${named(v.app)}`}`), v.times >= 1.5 && h("span", { className: "up" }, `${usually(v)} your usual`)))))

  function list(videos) {
    const box = h("div", { className: "scroll" }), cols = COLS.filter(([k]) => !app || k !== "app")
    const fill = () => put(box, h("table", { className: "pickable" }, h("thead", {}, h("tr", {}, cols.map(([k, t, f]) => h("th", { className: f ? "num" : "", ariaSort: sort === k ? "descending" : null }, f ? button(t, () => { sort = k; fill() }, { className: "plain", ariaPressed: String(sort === k) }) : t)))),
      h("tbody", {}, [...videos].sort((a, b) => sort === "posted" ? b.posted.localeCompare(a.posted) : (b[sort] ?? b.held / 1e3 ?? 0) - (a[sort] ?? a.held / 1e3 ?? 0)).map(v => h("tr", { onclick: () => location.hash = to(v) }, cols.map(([k, , f]) => h("td", { className: f ? "num" : "" }, k === "title" ? h("a", { href: to(v), className: "name" }, v.title) : k === "app" ? named(v.app) : f(v))))))))
    fill()
    return h("section", { className: "panel" }, h("h2", {}, "All clips"), box)
  }

  function topics() {
    const grouped = Object.entries(Object.groupBy(channels.tiktok.videos, v => v.topic)).map(([name, l]) => ({ name, views: APPS.reduce((a, [k]) => a + channels[k].videos.filter(v => v.topic === name).reduce((b, v) => b + v.views, 0), 0), sales: l.reduce((a, v) => a + v.sales, 0) })).sort((a, b) => b.sales - a.sales), high = k => Math.max(...grouped.map(g => g[k]))
    return h("section", { className: "panel" }, h("h2", {}, "Topics that sell"), h("table", { className: "bars" }, h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", {}, "Views"), h("th", {}, "Sales"))), h("tbody", {}, grouped.map(g => h("tr", {}, h("td", {}, g.name), ["views", "sales"].map(k => h("td", {}, h("div", {}, h("i", { style: { width: `${g[k] / high(k) * 72}%` } }), h("span", { className: "num" }, short(g[k]))))))))))
  }

  async function clip(v) {
    const others = all()[app].videos, line = h("div", { className: "plot" }), hold = h("div", { className: "plot" }), said = h("p", { className: "said" }), colour = APPS.find(([k]) => k === app)[2]
    const leaving = h("section", { className: "panel" }, h("h2", {}, "Where people leave"), hold, said)
    put(body, h("div", {}, h("a", { className: "button", href: `#/analytics/${app}` }, `All ${named(app)} clips`)), h("section", { className: "panel clipstats" }, picture(v), h("div", { className: "stack" },
      h("div", { className: "between" }, h("h2", {}, v.title), v.link && h("a", { className: "button", href: v.link, target: "_blank", rel: "noreferrer" }, `Open in ${named(app)}`)),
      h("p", { className: "sum" }, h("b", {}, full(v.views)), "views", v.times ? `, ${v.times.toFixed(1)} times your usual` : "", `. Posted ${day(v.posted)}${v.seconds ? `, ${clock(v.seconds)} long` : ""}.`),
      h("dl", { className: "facts" }, FACTS.filter(([k]) => v[k] !== null && v[k] !== undefined).map(([k, name, f]) => { const usual = middle(others.map(o => o[k])); return h("div", {}, h("dt", {}, name), h("dd", {}, f(v[k])), usual !== null && h("dd", { className: "soft" }, `usually ${f(usual)}`)) })))),
      h("section", { className: "panel" }, h("h2", {}, "Views per day"), line), leaving)
    const more = sampled() ? v : await ask(`/api/stats/${app}/${encodeURIComponent(v.id)}`).catch(e => ({ days: [], kept: null, error: e.message }))
    if (gone) return
    redraw = () => {
      if (more.days.length > 1) days(line, more.days.map(d => d[0]), [{ name: "views", colour, values: more.days.map(d => d[1]) }])
      else put(line, h("p", { className: "soft" }, more.error ?? (app === "shorts" ? "YouTube has no days for this one yet. They arrive about two days late." : `${named(app)} only gives totals, so days are counted from when you connected. Come back tomorrow.`)))
      if (more.kept) retention(more.kept, v)
      else put(hold, h("p", { className: "soft" }, app === "shorts" ? "YouTube has not worked this out for this clip yet." : `${named(app)} does not share this. YouTube does.`))
    }
    redraw()

    function retention(kept, v) {
      const words = state.scripts.find(x => x.id === v.script)?.rows.map(r => r.say) ?? [], lengths = words.map(w => w.split(" ").length), whole = lengths.reduce((a, b) => a + b, 0) || 1, time = i => clock(i / (kept.length - 1) * v.seconds)
      const part = i => { let sum = 0; return lengths.findIndex(l => (sum += l) >= i / (kept.length - 1) * whole) }, step = Math.max(1, Math.round(kept.length / 14)), drops = kept.map((k, i) => i < kept.length * 0.08 || i + step >= kept.length * 0.95 ? 0 : k - kept[i + step]), worst = drops.indexOf(Math.max(...drops)), high = Math.max(100, ...kept)
      const mark = i => said.querySelectorAll("span").forEach((e, n) => e.classList.toggle("on", n === i))
      plot(hold, { high: 220, count: kept.length, top: high, ticks: [0, 50, 100], y: n => `${n}%`, title: "How many people were still watching", x: [[0, "0:00"], [kept.length - 1, time(kept.length - 1)]], hover: i => { mark(i < 0 ? -1 : part(i)); return i < 0 ? {} : { title: time(i), points: [[kept[i], "var(--accent)"]], lines: [["", "still watching", `${kept[i]}%`]] } },
        inner: (at, up) => [drops[worst] > 4 && [s("rect", { x: at(worst), y: 12, width: at(worst + step) - at(worst), height: up(0) - 12, class: "fell" }), s("text", worst > kept.length / 2 ? { x: at(worst) - 8, y: 24, "text-anchor": "end" } : { x: at(worst + step) + 8, y: 24 }, `${drops[worst]}% leave here`)], s("path", { d: `${path(kept, at, up)}L${at(kept.length - 1)} ${up(0)}L${at(0)} ${up(0)}Z`, class: "under" }), s("path", { d: path(kept, at, up), stroke: "var(--accent)", class: "line" })] })
      put(said, words.map((w, i) => h("span", { className: i === part(worst + 1) ? "lost" : "" }, `${w} `)))
    }
  }

  put(page, top, body)
  look().catch(e => put(body, h("section", { className: "panel" }, h("h2", {}, "The studio is not answering"), h("p", {}, e.message))))
  const resized = () => redraw()
  addEventListener("resize", resized)
  return () => { gone = true; clearTimeout(timer); removeEventListener("resize", resized) }
}
