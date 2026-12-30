import { ask, at, button, copy, day, examples, field, h, head, keep, mine, notice, put, select, sheet, state, wrong } from "./kit.js"
import { CLIPS, EARLY, FLOW, KINDS, changed, follow, longest, note, parts, shownIn, titled } from "./records.js"
import { aboutOf, count, results, traits } from "./results.js"
import { back, bar, board, calendar, found, history, look, moveTo, pickDay, pill, shelf, stages, table, way, when } from "./views.js"

const WAYS = ["List", "Calendar", "Board", "Results"], NAMED = ["news", "thread", "work"]
const film = post => state.videos.find(v => v.id === post.video)
const source = post => film(post)?.title ?? post.from ?? ""
const opening = post => (post.title || parts(post)[0]).trim().split("\n")[0] || "Empty"
const href = post => `#/publish/${post.id}`
const reworked = post => post.status === "Published" && post.sent && changed(post.sent, { title: post.title, text: post.text }).length > 0
const upNext = post => [follow("post", post), reworked(post) && h("span", { className: "tag warn" }, "Edited since it went out")]
const against = times => times === null ? "" : `${times >= 10 ? Math.round(times) : Number(times.toFixed(1))}×`
const views = (post, done) => h("input", { type: "number", min: 0, value: post.views ?? "", placeholder: "Views", ariaLabel: `Views of ${opening(post)}, ${KINDS[post.kind]}`, onchange: e => { count(post, e.target.value); keep(); done() } })
const fresh = more => ({ id: Math.random().toString(36).slice(2), status: "Draft", video: "", date: "", title: "", text: "", edited: Date.now(), ...more })

export function newPosts(video = "") {
  const chosen = new Set(), pick = h("select", {}, h("option", { value: "" }, "No video"), mine("videos").filter(v => !v.archived).map(v => h("option", { value: v.id, selected: v.id === video }, v.title)))
  const create = e => {
    e.preventDefault()
    if (!chosen.size) return notice("Choose at least one place")
    const from = state.videos.find(v => v.id === pick.value), says = from?.rows?.map(r => r.say.trim()).filter(Boolean) ?? []
    const made = Object.keys(KINDS).filter(k => chosen.has(k)).map(kind => fresh({ kind, video: pick.value, title: titled(kind) ? from?.title ?? "" : "", text: kind === "dub" ? "" : says.join(["thread", "cards"].includes(kind) ? "\n---\n" : "\n\n") }))
    state.posts.unshift(...made); keep(); box.close(); location.hash = href(made[0])
  }
  const box = sheet("New posts", h("form", { className: "stack", onsubmit: create }, field("From this video", pick), h("div", { className: "field" }, h("span", {}, "For"), h("div", { className: "ticks" }, Object.entries(KINDS).map(([k, name]) => h("label", {}, h("input", { type: "checkbox", onchange: () => chosen.has(k) ? chosen.delete(k) : chosen.add(k) }), name)))),
    h("p", { className: "soft" }, "Each one starts from the script, ready for you to rewrite."), h("div", { className: "actions" }, h("button", { className: "main" }, "Make drafts"))))
}

const drafted = (run, video, kind) => state.posts.find(p => p.run === run.name && p.kind === kind && shownIn(p, run) === video)
export const hasDrafts = (run, video) => video.posts.every(p => drafted(run, video, p.file))
export function makeDrafts(run, name, video, app) {
  if (wrong()) return location.hash = "#/publish"
  const made = video.posts.filter(p => !drafted(run, video, p.file)).map(p => fresh({ kind: p.file, run: run.name, moment: video.moment, from: name, about: aboutOf(video), title: p.title ?? "", text: p.text ?? "" }))
  state.posts.unshift(...made); keep()
  location.hash = href(drafted(run, video, app))
  if (made.length) notice(`${made.length} ${made.length === 1 ? "draft" : "drafts"} made`)
}

export default function publish(page, id) {
  const post = state.posts.find(p => p.id === id)
  return post ? record(page, post) : library(page)
}

function library(page) {
  const view = look("publish"), body = h("section", {})
  const redate = (post, date) => { note(post); post.date = date; keep(); draw(); notice(date ? `Moved to ${day(date)}` : "Date removed") }
  const columns = [
    { name: "Post", by: p => opening(p).toLowerCase(), cell: p => [h("b", {}, opening(p)), h("small", {}, source(p) || "No video")] },
    { name: "For", by: p => KINDS[p.kind], cell: p => h("span", { className: "nowrap" }, KINDS[p.kind]) },
    { name: "Status", by: p => FLOW.post.indexOf(p.status), cell: p => pill(p.status) },
    { name: "Next", cell: upNext },
    { name: "Goes out", by: p => p.date || "9999", cell: p => when(p.date) },
    { name: "Edited", by: p => p.edited, cell: p => day(p.edited) },
  ]
  function draw() {
    const items = mine("posts").filter(p => !!p.archived === (view.status === "Archived") && (!view.status || view.status === "Archived" || p.status === view.status) && (!view.kind || p.kind === view.kind) && (!view.video || p.video === view.video) && found(view, p.title, p.text, source(p), KINDS[p.kind]))
    const show = {
      List: () => table(columns, items, view, draw, href),
      Calendar: () => calendar(items, view, draw, p => `${KINDS[p.kind]}: ${opening(p)}`, redate, href),
      Results: () => learned(items),
      Board: () => board(FLOW.post, items, p => [h("b", {}, opening(p)), h("small", {}, [KINDS[p.kind], p.date && day(p.date)].filter(Boolean).join(", ")), upNext(p)[1]], (p, to) => moveTo("post", p, to, draw), href),
    }
    put(body, show[way(view, WAYS)]())
  }
  const outcomes = [
    { name: "Clip", by: r => opening(r.post).toLowerCase(), cell: r => [h("b", {}, opening(r.post)), h("small", {}, source(r.post) || "No video")] },
    { name: "For", by: r => KINDS[r.post.kind], cell: r => h("span", { className: "nowrap" }, KINDS[r.post.kind]) },
    { name: "Went out", by: r => r.out, cell: r => day(r.out) },
    { name: "Views", num: true, by: r => r.post.views ?? -1, cell: r => views(r.post, draw) },
    { name: "Counted", by: r => r.after ?? -1, cell: r => r.after === null ? "" : [`After ${r.after} ${r.after === 1 ? "day" : "days"}`, r.early && h("small", {}, "Too early to compare")] },
    { name: "Against the usual", num: true, by: r => r.times ?? -1, cell: r => against(r.times) },
    { name: "Score", num: true, by: r => r.post.about?.score ?? 0, cell: r => r.post.about?.score || "" },
  ]
  function learned(items) {
    const rows = results(mine("posts")), found = traits(rows), order = look("results")
    if (order.sort === "Edited") order.sort = "Went out"
    if (!rows.length) return h("p", { className: "none" }, "No clip is out yet. Move one to Published, and add its views here a few days later.")
    return h("div", { className: "stack" }, found.length > 0 && h("section", { className: "panel stack" }, h("div", {}, h("h2", {}, "What does better"), h("p", { className: "soft" }, "Every clip is held against the usual views of its app, so TikTok and Shorts can be compared. It is a hint and no proof.")),
      h("div", { className: "traits" }, found.map(t => h("article", { className: "trait" }, h("h3", {}, t.name), h("b", {}, t.better ? `${t.better}, so far` : t.enough ? "No real difference so far" : "Too few to tell"),
        h("dl", {}, t.groups.map(g => [h("dt", {}, g.name), h("dd", { className: "num" }, `${against(g.times)} the usual`, h("small", {}, `${g.count} ${g.count === 1 ? "clip" : "clips"}`))])))))),
      table(outcomes, rows.filter(r => items.includes(r.post)), order, draw, r => href(r.post)),
      h("p", { className: "soft" }, `The usual is the middle one of all your clips in that app. It needs three clips that were counted at least ${EARLY} days after they went out.`))
  }
  const used = state.videos.filter(v => mine("posts").some(p => p.video === v.id))
  put(page, head("Publish", ["Every post, for every place it goes.", examples("posts")], button("New posts", () => newPosts(), { className: "main" })),
    bar(view, draw, [["status", "Any status", [...FLOW.post, "Archived"].map(s => [s, s])], ["kind", "Any place", Object.entries(KINDS)], ["video", "Any video", used.map(v => [v.id, v.title])]], "posts", WAYS), body)
  draw()
}

function told(post) {
  const { after, early, times } = results(mine("posts")).find(r => r.post === post) ?? {}
  if (after === undefined || after === null) return `Add them ${EARLY} days or more after it went out. Results shows what does better.`
  return early ? `Counted after ${after} ${after === 1 ? "day" : "days"}. Count again from day ${EARLY} on, so it can be compared.` : times === null ? "Results compares it once three clips in this app are counted." : `${against(times)} the usual in this app.`
}

function record(page, post) {
  const main = h("section", { className: "panel desk" }), files = h("div", { className: "actions" }), side = h("aside", { className: "panel stack props" }), others = h("nav", { className: "tabs", ariaLabel: "Same video" })
  const change = act => { note(post); act(); keep(); draw() }
  const write = (text, done, props = {}) => h("div", { contentEditable: "plaintext-only", role: "textbox", ariaMultiLine: "true", spellcheck: true, oninput: e => { note(post); done(e.target.innerText.replace(/\n$/, "")); keep(); count(); facts() }, ...props }, text)
  const part = i => v => { const all = parts(post); all[i] = v; post.text = all.join("\n---\n") }
  const count = () => { const most = longest(post.kind); main.querySelectorAll("[data-count]").forEach(e => { const n = e.previousElementSibling.innerText.trim().length; e.textContent = `${n} of ${most}`; e.className = n > most ? "num over" : "num soft" }) }
  const title = label => write(post.title, v => post.title = v, { className: "subject", ariaLabel: label, data: { hint: label } }), text = () => write(post.text, v => post.text = v, { ariaLabel: "Text", data: { hint: "Write the text" } }), counted = () => h("span", { data: { count: 1 } })
  const screen = h("div", { className: "screen" }), clip = () => h("article", { className: "clip" }, post.run && screen, h("div", {}, titled(post.kind) && title("Title"), text(), counted()))
  const me = () => h("b", {}, state.name || (post.example ? "Second Bench" : "Your name"))
  const looks = {
    news: () => h("article", { className: "mail" }, h("p", { className: "soft" }, "From ", me()), title("Subject"), text()),
    thread: () => h("article", { className: "thread" }, parts(post).map((t, i) => h("div", {}, h("i"), h("div", {}, me(), write(t, part(i), { ariaLabel: `Post ${i + 1}` }), counted()))), button("Add a post", () => change(() => post.text += "\n---\n"))),
    cards: () => h("article", { className: "cardsrow" }, parts(post).map((t, i) => h("div", { className: i % 2 ? "alt" : "" }, write(t, part(i), { ariaLabel: `Card ${i + 1}` }), h("span", { className: "num" }, `${i + 1}/${parts(post).length}`))), button("+", () => change(() => post.text += "\n---\nNext"), { ariaLabel: "Add a card" })),
    work: () => h("article", { className: "work" }, h("div", { className: "who" }, h("i"), me()), text(), counted()),
    blog: () => h("article", { className: "blog" }, title("Title"), text()),
    dub: () => h("article", { className: "dub" }, h("div", {}, h("h3", {}, "You say"), film(post)?.rows?.map(r => h("p", {}, r.say))), h("div", {}, h("h3", {}, "They hear"), write(post.text, v => post.text = v, { lang: "es", ariaLabel: "Spanish text", data: { hint: "Write the Spanish text" } }))),
    tiktok: clip, reels: clip, shorts: clip,
  }

  function draw() {
    const family = state.posts.filter(p => !p.archived && (post.run ? p.run === post.run && p.moment === post.moment : post.video && p.video === post.video))
    others.hidden = family.length < 2
    put(others, family.map(p => h("a", { href: href(p), ariaCurrent: p === post ? "page" : null }, KINDS[p.kind])))
    put(main, h("div", { className: "between deskbar" }, h("h2", {}, KINDS[post.kind]), h("div", { className: "actions" }, files, button("Copy text", () => copy([post.title, post.text.replaceAll("\n---\n", "\n\n")].filter(Boolean).join("\n\n"), KINDS[post.kind]), { className: "main" }))), looks[post.kind]())
    count()
    facts()
  }

  function facts() {
    put(side, stages("post", post, draw), reworked(post) && h("p", { className: "tag warn" }, "Edited since it went out"),
      field("Goes out", pickDay(post.date, v => change(() => post.date = v), "Goes out")),
      NAMED.includes(post.kind) && field("Your name, on every post", h("input", { value: state.name ?? "", placeholder: "As people see it", onchange: e => { state.name = e.target.value.trim(); keep(); draw() } })),
      field("From this video", select([["", "None"], ...[...new Set([...mine("videos").filter(v => !v.archived), film(post)])].filter(Boolean).map(v => [v.id, v.title])], post.video, v => change(() => post.video = v))),
      film(post) && h("div", { className: "links" }, h("a", { href: `#/plan/${post.video}` }, "Open the video", h("span", {}, film(post).status))),
      post.status === "Published" && CLIPS.includes(post.kind) && [field("Views", views(post, facts)), h("p", { className: "soft" }, told(post))],
      post.kind === "blog" && field(`Summary for search, ${(post.summary ?? "").length} of 160`, h("textarea", { rows: 3, value: post.summary ?? "", maxLength: 160, onchange: e => change(() => post.summary = e.target.value) })),
      post.status !== "Published" && h("p", { className: "soft" }, "Nothing is sent from here. Copy it over, then move it to Published."), history(post, draw), shelf(state.posts, post, "#/publish", draw))
  }

  async function play() {
    put(files)
    const say = (text, ...more) => put(screen, h("div", { className: "phone gone" }, h("p", {}, text), ...more))
    say("Looking for its video")
    const runs = await ask("/api/runs").catch(e => say(e.message))
    if (!runs) return
    const run = runs.find(r => r.name === post.run), video = shownIn(post, run), there = run?.videos.filter(v => v.posts.some(p => p.file === post.kind)) ?? []
    if (video && !post.moment) { post.moment = video.moment; keep() }
    if (video && (post.status !== "Published" || !post.about)) { post.about = aboutOf(video); keep() }
    if (!run) return say("Its video is not in the runs folder any more.")
    if (run.broken) return say(`Its video cannot be shown. ${run.broken}`)
    if (!video && !post.moment && there.length) return say("Which clip does this text belong to?", select([["", "Choose"], ...there.map(v => [v.moment, v.posts.find(p => p.file === post.kind).text.slice(0, 40) || v.name])], "", v => { post.moment = v; keep(); draw(); play() }, { ariaLabel: "Clip" }))
    if (!video) return say("The moment this was written for is not in the video any more.")
    if (!video.whole) return say("Its video is being made, or was not finished. See Clip.")
    const src = `${at("run", run.name, "04_render", video.name, `${post.kind}.mp4`)}?${video.made}`, cover = `${at("run", run.name, "05_post", video.name, `${post.kind}-cover.jpg`)}?${video.made}`
    const get = (href, label, file) => h("a", { className: "button", href, download: `${run.name}-${video.name}-${file}` }, label)
    put(files, get(src, "Download video", `${post.kind}.mp4`), get(cover, "Download cover", `${post.kind}-cover.jpg`))
    put(screen, h("video", { className: "phone", controls: true, playsInline: true, src, poster: cover }))
  }

  put(page, h("div", { className: "between" }, back("publish", "All posts"), others), h("div", { className: "record" }, main, side))
  draw()
  if (post.run) play()
}
