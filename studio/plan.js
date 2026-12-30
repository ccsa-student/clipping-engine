import { button, clock, day, examples, field, h, head, keep, mine, notice, put, select, state, tabs } from "./kit.js"
import { FLOW, KINDS, follow, note, same, stuck } from "./records.js"
import { back, bar, board, calendar, found, history, look, moveTo, pickDay, pill, shelf, stages, table, way, when } from "./views.js"
import { newPosts } from "./publish.js"

const PACE = 2.6, WAYS = ["List", "Calendar", "Board"]
const long = text => (text.match(/\S+/g)?.length ?? 0) / PACE
const empty = () => ({ say: "", show: "", done: false })
const shots = video => video.rows.filter(r => r.show.trim())
const left = video => shots(video).filter(r => !r.done).length
const series = () => [...new Set(mine("videos").map(v => v.series).filter(Boolean))].sort()
const sponsors = video => state.deals.filter(d => d.video === video.id && d.status !== "Lost")
const href = video => `#/plan/${video.id}`
const upNext = video => [follow("video", video), stuck(video) > 0 && h("span", { className: "tag warn" }, `Not moved for ${stuck(video)} days`)]
let tab = "Script"

export default function plan(page, id) {
  const video = state.videos.find(v => v.id === id)
  return video ? record(page, video) : library(page)
}

function library(page) {
  const view = look("plan"), body = h("section", {}), add = h("input", { placeholder: "New idea", ariaLabel: "New idea" }), note = h("span", {})
  const redate = (video, date) => { note(video); video.date = date; keep(); draw(); notice(date ? `Moved to ${day(date)}` : "Date removed") }
  const columns = [
    { name: "Video", by: v => v.title.toLowerCase(), cell: v => [h("b", {}, v.title), h("small", {}, v.series || "No series")] },
    { name: "Status", by: v => FLOW.video.indexOf(v.status), cell: v => pill(v.status) },
    { name: "Next", cell: upNext },
    { name: "Goes out", by: v => v.date || "9999", cell: v => when(v.date) },
    { name: "Sponsor", cell: v => sponsors(v).map(d => d.company).join(", ") },
    { name: "Asked for", num: true, by: v => v.asks, cell: v => v.asks || "" },
    { name: "Edited", by: v => v.edited, cell: v => day(v.edited) },
  ]
  function draw() {
    const items = mine("videos").filter(v => !!v.archived === (view.status === "Archived") && (!view.status || view.status === "Archived" || v.status === view.status) && (!view.series || v.series === view.series) && found(view, v.title, v.series, v.hook, ...v.rows?.map(r => r.say) ?? []))
    const show = {
      List: () => table(columns, items, view, draw, href),
      Calendar: () => calendar(items, view, draw, v => v.title, redate, href),
      Board: () => board(FLOW.video, items, v => [h("b", {}, v.title), h("small", {}, v.date ? `Goes out ${day(v.date)}` : v.series), upNext(v)[1]], (v, to) => moveTo("video", v, to, draw), href),
    }
    put(body, show[way(view, WAYS)]())
    note.replaceChildren(examples("videos") || "")
  }
  const capture = h("form", { className: "capture", onsubmit: e => { e.preventDefault(); const title = add.value.trim(), id = Date.now().toString(36); if (!title) return add.focus(); add.value = ""
    state.videos.unshift({ id, title, status: "Idea", series: view.series ?? "", date: "", asks: 0, hours: 0, why: [], titles: [title], hook: "", thumb: title.split(" ")[0].slice(0, 9), edited: Date.now(), moved: Date.now() }); keep(); draw(); notice("Idea added", ["Open it", () => location.hash = `#/plan/${id}`]) } }, add, h("button", { className: "main" }, "Add"))
  put(page, head("Plan", ["Every video, from first idea to published.", note], capture), bar(view, draw, [["status", "Any status", [...FLOW.video, "Archived"].map(s => [s, s])], ["series", "Any series", series().map(s => [s, s])]], "videos", WAYS), body)
  draw()
}

function record(page, video) {
  const main = h("section", { className: "panel stack ideaside" }), side = h("aside", { className: "panel stack props" })
  let prompter
  const change = act => { note(video); act(); keep(); draw() }

  function draw(focus) {
    const writing = tab === "Script"
    put(main, h("input", { className: "title", value: video.title, ariaLabel: "Title", onchange: e => change(() => video.title = e.target.value.trim() || video.title) }),
      h("div", { className: "between" }, tabs([["Idea", "Idea"], ["Script", "Script"]], tab, t => { tab = t; draw() }, "Show"), writing && video.rows && button("Read it out", () => video.rows.some(r => r.say.trim()) ? read(video) : notice("Write something to say first"))),
      !writing ? angles(video) : video.rows ? script(video) : h("div", {}, h("p", { className: "soft" }, "No script yet. Start one, and the shot list and running time build themselves."), button("Write the script", () => change(() => video.rows = [{ ...empty(), say: video.hook, show: "The first thing people see" }, empty()]), { className: "main" })))
    facts()
    fit()
    document.fonts.ready.then(fit)
    if (focus !== undefined) main.querySelectorAll(".av:not(.avhead)")[focus]?.querySelector("textarea").focus()
  }

  function facts() {
    const posts = state.posts.filter(p => p.video === video.id && !p.archived)
    put(side, stages("video", video, draw), stuck(video) > 0 && h("p", { className: "tag warn" }, `Not moved for ${stuck(video)} days`),
      field("Goes out", pickDay(video.date, v => change(() => video.date = v), "Goes out")),
      field("Series", h("input", { value: video.series, list: "series", placeholder: "None", onchange: e => change(() => video.series = same(series(), e.target.value)) })), h("datalist", { id: "series" }, series().map(s => h("option", { value: s }))),
      field("Hours to make", h("input", { type: "number", min: 0, value: video.hours || "", onchange: e => change(() => video.hours = Number(e.target.value)) })),
      sponsors(video).length > 0 && h("div", { className: "links" }, h("h3", {}, "Sponsor"), sponsors(video).map(d => h("a", { href: `#/payment/${d.id}` }, d.company, h("span", {}, d.status)))),
      h("div", { className: "links" }, h("h3", {}, "Posts"), posts.map(p => h("a", { href: `#/publish/${p.id}` }, KINDS[p.kind], h("span", {}, p.status))), button("Make posts", () => newPosts(video.id))),
      history(video, draw), shelf(state.videos, video, "#/plan", draw))
  }

  const angles = video => [
    video.titles.length > 1 && h("div", {}, h("h3", {}, "Ways to say it"), video.titles.map(t => h("label", { className: "pick" }, h("input", { type: "radio", name: "title", checked: t === video.title, onchange: () => change(() => video.title = t) }), t))),
    video.why.length > 0 && h("div", {}, h("h3", {}, "Why now"), h("ul", {}, video.why.map(w => h("li", {}, w)))),
    h("div", { className: "pair2" }, field("First sentence", h("textarea", { rows: 2, value: video.hook, onchange: e => change(() => video.hook = e.target.value) })), field("Words on the thumbnail", h("input", { value: video.thumb, maxLength: 9, onchange: e => change(() => video.thumb = e.target.value) }))),
    h("div", { className: "thumbs" }, [["#c52f28", "#fff"], ["#d6c51d", "#14181a"], ["#14181a", "#fff"]].map(([back, ink], i) => h("button", { type: "button", className: "thumb", ariaPressed: String((video.back ?? 0) === i), ariaLabel: `Thumbnail ${i + 1}`, style: { background: back, color: ink }, onclick: () => change(() => video.back = i) }, video.thumb)))]

  const fit = () => main.querySelectorAll(".av textarea").forEach(grow)
  const grow = e => { e.style.height = "auto"; e.style.height = `${e.scrollHeight}px` }

  function script(video) {
    const { rows } = video, total = rows.reduce((a, r) => a + long(r.say), 0)
    let at = 0
    const area = (row, key, i, label) => h("textarea", { rows: 1, value: row[key], placeholder: key === "say" ? "What you say" : "What we see", ariaLabel: `${label}, part ${i + 1}`, oninput: e => { note(video); row[key] = e.target.value; grow(e.target); keep(); times(rows); facts() },
      onkeydown: e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); note(video); rows.splice(i + 1, 0, empty()); keep(); draw(i + 1) } else if (e.key === "Backspace" && !row.say && !row.show && rows.length > 1) { e.preventDefault(); note(video); rows.splice(i, 1); keep(); draw(Math.max(0, i - 1)) } } })
    return [h("div", {}, h("div", { className: "av avhead" }, h("span", {}, "Time"), h("span", {}, "Say"), h("span", {}, "Show"), h("span", {})),
      rows.map((r, i) => { const start = at; at += long(r.say); return h("div", { className: "av" }, h("span", { className: "num when" }, clock(start)), area(r, "say", i, "Say"), area(r, "show", i, "Show"), button("✕", () => change(() => rows.splice(i, 1)), { className: "plain", ariaLabel: `Remove part ${i + 1}`, disabled: rows.length === 1 })) })),
      h("div", { className: "actions" }, button("Add a part", () => { note(video); rows.push(empty()); keep(); draw(rows.length - 1) }), h("span", { className: "soft" }, h("b", { className: "runtime num" }, clock(total)), total > 60 ? " to say, too long for one short clip" : " to say, short enough for one clip")),
      long(rows[0].say) > 7 && h("p", { className: "soft" }, `The opening takes ${Math.round(long(rows[0].say))} seconds. Try to get to the point within five.`),
      shots(video).length > 0 && h("div", {}, h("h2", {}, left(video) ? `${left(video)} of ${shots(video).length} shots to film` : "Everything is filmed"), h("div", { className: "shots" }, shots(video).map(r => h("label", {}, h("input", { type: "checkbox", checked: r.done, onchange: () => change(() => r.done = !r.done) }), h("span", {}, r.show)))),
        !left(video) && button("Clip the recordings", () => location.hash = "#/clips", { className: "main" }))]
  }

  function times(rows) {
    let at = 0
    main.querySelectorAll(".when").forEach((e, i) => { e.textContent = clock(at); at += long(rows[i].say) })
    main.querySelector(".runtime").textContent = clock(at)
  }

  function read({ rows }) {
    let speed = 1, going = true, before = performance.now(), y = 0
    const words = h("div", { className: "words" }, rows.filter(r => r.say.trim()).map(r => h("p", {}, r.say)))
    const box = h("dialog", { className: "prompter", onclose: () => { cancelAnimationFrame(prompter); box.remove() }, onkeydown: e => { if (e.key === " ") { e.preventDefault(); toggle.click() } } }, h("div", { className: "window" }, words))
    const toggle = button("Pause", () => { going = !going; toggle.textContent = going ? "Pause" : "Go on" })
    box.append(h("div", { className: "actions" }, toggle, h("label", {}, "Speed ", h("input", { type: "range", min: 0.4, max: 2, step: 0.05, value: 1, oninput: e => speed = Number(e.target.value) })), button("Mirror", () => words.classList.toggle("mirror")), button("Close", () => box.close())))
    page.append(box)
    box.showModal()
    const total = rows.reduce((a, r) => a + long(r.say), 0)
    const roll = t => { if (going) y += (t - before) / 1000 * speed * words.scrollHeight / total; before = t; words.style.translate = `0 ${-y}px`; if (y > words.scrollHeight) return box.close(); prompter = requestAnimationFrame(roll) }
    prompter = requestAnimationFrame(roll)
  }

  put(page, back("plan", "All videos"), h("div", { className: "record" }, main, side))
  draw()
  return () => cancelAnimationFrame(prompter)
}
