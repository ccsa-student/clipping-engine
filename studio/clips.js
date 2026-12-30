import { ask, button, clock, copy, field, h, head, notice, put, select } from "./kit.js"
import { forget, remember, withEdits } from "./edits.js"
import { addFont, fonts, own } from "./fonts.js"
import { readable } from "./hsl.js"
import { wheel } from "./wheel.js"
import agents from "./agents.js"
import { fromClip } from "./publish.js"

const STEPS = [["watch", "Hearing the words"], ["pick", "Choosing moments"], ["frame", "Fitting to a phone"], ["render", "Making the videos"], ["post", "Covers and checks"]]
const TYPES = /\.(mp4|mov|mkv|webm|m4v|avi|ts|flv)$/i
const LAYOUTS = { auto: "Decide for me", full: "One tall crop", stack: "People stacked", cam_top: "Webcam on top", cam_under: "Webcam underneath", cam_float: "Webcam floating", fit: "Whole picture", as_is: "Leave as it is" }
const LOOKS = {
  tiktok: { font: "TikTok Sans", weight: 650, size: 74, color: "#ffffff", outline: 9 },
  reels: { font: "Barlow Condensed", weight: 400, size: 88, color: "#ffffff", box: "#242526" },
  shorts: { font: "Roboto", weight: 900, size: 92, color: "#ffffff", shadow: true },
}
const at = (...parts) => "/" + parts.map(encodeURIComponent).join("/")
const cover = (run, video, post) => `${at("run", run.name, "05_post", video.name, `${post.file}-cover.jpg`)}?${video.made}`
const poster = run => run.videos[0]?.posts[0] && cover(run, run.videos[0], run.videos[0].posts[0])
const spoken = name => name.replace(/^\d{4}-\d\d-\d\d-/, "").replaceAll("-", " ").replace(/^./, c => c.toUpperCase())

const momentOf = p => `${p.clip} ${p.says_for?.[0] ?? p.start}`
let started = false

export default function clips(page, wanted) {
  let runs = [], run, seen, away = false, turn = 0, job = { running: false, lines: [] }, open = wanted, shape = "reel", app = 0, which = 0, sending = "", timer, gone = false, byFolder = false, mine = [], styling = false, keeping = false
  const top = h("div", { className: "stack" }), right = h("div", { className: "stack", style: { "margin-top": "20px" } }), wide = new Set()
  put(page, head("Clip", "Long recordings in, the best moments out as vertical videos.", button("Connect an AI agent", agents)), top, right)

  const busy = () => job.running || sending
  const go = async act => {
    try { await act() } catch (e) { notice(e.message) }
    await look()
  }
  const begin = (path, asked) => go(async () => { await ask(path, asked); started = true })
  const touched = () => {
    run.edited = true
    remember(run)
    right.querySelectorAll("[data-undo]").forEach(e => e.hidden = false)
  }
  const choose = name => {
    if (name !== open) which = app = 0
    open = name
    const found = runs.find(r => r.name === open)
    run = found && (found.broken ? found : withEdits(found))
    side()
    detail()
  }
  const announce = () => notice(...job.failed ? ["That did not work. What went wrong is on the page."] : job.run === open ? ["Your videos are ready"] : [`${spoken(job.run)} is ready`, ["Show", () => choose(job.run)]])

  async function look() {
    const mine = ++turn
    clearTimeout(timer)
    try {
      const told = await ask("/api/now"), fresh = seen === undefined || told.running !== job.running || !told.running && told.changed !== seen, list = fresh ? await ask("/api/runs") : runs
      if (gone || mine !== turn) return
      const done = (job.running || started) && !told.running
      job = told
      if (fresh) { runs = list; seen = told.changed }
      if (fresh || away) {
        if (right.contains(document.activeElement)) document.activeElement.blur()
        if (run?.edited) remember(run)
        const show = done && started && !job.failed && !run?.edited, clashed = run?.clash
        choose(show && job.run || open || started && job.run || (runs.find(r => !r.broken) ?? runs[0])?.name)
        if (run?.clash && !clashed) notice("This video changed somewhere else too. Choose at the top which changes to keep.", ["Go there", () => scrollTo({ top: 0, behavior: "smooth" })])
        else if (done && !job.stopped) announce()
        if (done) started = false
      } else if (job.running) progress()
      away = false
    } catch (e) {
      if (gone || mine !== turn) return
      if (seen === undefined) put(right, h("section", { className: "panel" }, h("h2", {}, "The engine is not answering"), h("p", {}, e.message)))
      else if (!away) notice(e.message)
      away = true
    }
    timer = setTimeout(back, job.running && !away ? 1200 : 4000)
  }
  const back = () => document.hidden || look()

  async function send(files) {
    const chosen = [...files].filter(f => TYPES.test(f.name))
    if (!chosen.length) return notice("Those are not video files")
    if (busy()) return notice("One job at a time. This one is still running.")
    const batch = `${chosen[0].name.replace(TYPES, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 30) || "clips"}-${Date.now().toString(36)}`
    try {
      for (const [i, file] of chosen.entries()) {
        sending = `Copying ${file.name} (${i + 1} of ${chosen.length})`
        side()
        await ask(at("api", "upload", batch, file.name), file, "PUT")
      }
      sending = ""
      await begin("/api/runs", { upload: batch, shape })
    } catch (e) { notice(e.message) }
    sending = ""
    side()
  }

  function side() {
    const picker = h("input", { type: "file", multiple: true, accept: "video/*,.mkv,.ts,.flv", hidden: true, onchange: e => send(e.target.files) })
    const folder = h("input", { placeholder: "C:\\Videos\\stream", ariaLabel: "Folder on this computer", value: top.querySelector("form input")?.value ?? "" })
    const drop = h("section", { className: "drop", ondragover: e => { e.preventDefault(); drop.classList.add("over") }, ondragleave: () => drop.classList.remove("over"),
      ondrop: e => { e.preventDefault(); drop.classList.remove("over"); send(e.dataTransfer.files) } },
      h("div", {}, h("strong", {}, sending || "Drop recordings here"), h("span", { className: "soft" }, "Everything stays on this computer")), picker,
      h("div", { className: "tabs" }, [["reel", "One reel"], ["clips", "Separate clips"]].map(([v, label]) => button(label, () => { shape = v; side() }, { ariaPressed: String(shape === v) }))),
      h("div", { className: "actions" }, button("Use a folder", () => { byFolder = !byFolder; side() }, { ariaExpanded: String(byFolder) }), button("Choose files", () => picker.click(), { className: "main", disabled: busy() })),
      byFolder && h("form", { onsubmit: e => { e.preventDefault(); begin("/api/runs", { folder: folder.value, shape }) } }, folder, h("button", { disabled: busy() }, "Start")))
    put(top, drop, runs.length > 0 && h("div", { className: "runs", role: "group", ariaLabel: "Made so far" }, runs.map(r =>
      button([poster(r) ? h("img", { src: poster(r), alt: "" }) : h("span", { className: "noimg" }), h("span", {}, h("b", {}, spoken(r.name)), r.broken ? "Cannot be read" : r.shape === "reel" ? "One reel" : `${r.picks.length} clips`, r.check && r.check !== "pass" ? ", needs a look" : "")],
        () => choose(r.name), { ariaPressed: String(r.name === open) }))))
  }

  function progress() {
    const box = right.querySelector(".progress")
    if (box) box.replaceWith(running())
  }

  function running() {
    const said = job.lines.filter(l => STEPS.some(([k]) => k === l)), step = STEPS.findIndex(([k]) => k === said.at(-1))
    return h("section", { className: "panel stack progress" }, h("h2", {}, job.running ? "Working on it" : job.stopped ? "Stopped" : "This one did not work"),
      h("ol", { className: "steps" }, STEPS.map(([, label], i) => h("li", { className: i < step ? "done" : i === step ? "now" : "" }, label))),
      h("p", { className: "soft", style: { margin: 0, "white-space": "pre-wrap" } }, job.failed ? job.lines.slice(-6).join("\n") : job.lines.at(-1)?.startsWith("  ") ? job.lines.at(-1).trim() : "Starting"),
      job.running && h("div", {}, button("Stop", () => go(() => ask("/api/job/stop", {})))))
  }

  function detail() {
    const panel = (title, text, ...acts) => h("section", { className: "panel stack" }, h("h2", {}, title), [text].flat().map(t => h("p", { className: "soft", style: { margin: 0 } }, t)), acts.length > 0 && h("div", { className: "actions" }, acts))
    const finish = () => button("Finish it", () => make(run), { className: "main", disabled: busy() || run.clash }), whole = run?.videos.every(v => v.whole), mine = job.running && job.run === open
    put(right, (job.running || job.failed || job.stopped) && running(),
      run?.clash && panel("This changed somewhere else", "Your own changes are still here, but an agent or another window changed this video in the meantime. Keep one of the two.",
        button("Keep my changes", () => { remember({ ...run, stamp: run.latest }); choose(open) }), button("Use the other ones", () => { forget(open); choose(open) })),
      run?.broken ? !mine && panel("This one cannot be read", [run.broken, `The file is in runs/${run.name}. Put it right and this page notices. Your other videos are not affected.`])
        : run?.videos.length ? [whole ? result(run) : !mine && panel("This one was not finished", "It stopped halfway, so its videos and their texts do not belong together yet.", finish()), styles(run), moments(run)]
        : !job.running && (run ? panel("This one was not finished", "Nothing was made from it. Make it again to finish.", ...run.picks.length ? [finish()] : [])
          : panel("Start with a recording", "Six clips with half an hour of footage take about three minutes with an NVIDIA card. Without one, plan on a bit longer than the footage itself.")))
  }

  function result(run) {
    const video = run.videos[which] ?? run.videos[0], post = video.posts[app] ?? video.posts[0], bad = video.checks.filter(([ok]) => !ok), eyes = run.by_hand.length
    const file = name => `${at("run", run.name, "04_render", video.name, name)}?${video.made}`
    const plain = [post.title && `Title: ${post.title}`, post.text].filter(Boolean).join("\n\n")
    const player = h("video", { className: "phone", controls: true, playsInline: true, src: file(`${post.file}.mp4`), poster: cover(run, video, post) })
    const get = (name, label) => h("a", { className: "button", href: file(name), download: `${run.name}-${video.name}-${name}` }, label)
    return h("section", { className: "panel result" }, player, h("div", { className: "stack", style: { gap: "26px" } },
      h("div", { className: "between" }, h("h2", {}, spoken(run.name)), h("div", { className: "actions" }, button("Publish", () => fromClip(run, spoken(run.name), video, app), { className: "main" }))),
      h("div", { className: "actions" }, run.videos.length > 1 && h("div", { className: "tabs" }, run.videos.map((v, i) => button(`Clip ${i + 1}`, () => { which = i; detail() }, { ariaPressed: String(i === which) }))),
        h("div", { className: "tabs" }, video.posts.map((p, i) => button(p.name, () => { app = i; detail() }, { ariaPressed: String(i === app) })))),
      h("div", { className: "stack", style: { gap: "8px" } }, h("div", { className: "between" }, h("h3", {}, "Post text"), button("Copy", () => copy(plain, "Post text"), { className: "plain" })), h("p", { className: "posttext" }, plain || "No words in this one yet.")),
      h("div", { className: "actions" }, get(`${post.file}.mp4`, "Download video"), get("clean.mp4", "Without words"), get("captions.srt", "Subtitles"), get("cutlist.edl", "Cut list")),
      h("details", { className: "fold", open: bad.length > 0 }, h("summary", {}, bad.length ? "Fix before posting" : "Checks passed", eyes > 0 && `, ${eyes} to look at yourself`),
        h("ul", { className: "checks" }, bad.map(([, line]) => h("li", { className: "bad" }, line)), run.by_hand.map(line => h("li", {}, line))))))
  }

  const make = ({ name, picks, runners_up, style, stamp }) => go(async () => {
    await ask(at("api", "runs", name, "picks"), { picks, runners_up, style, stamp, keep: keeping })
    forget(name)
    if (run.name === name) run.edited = false
    started = true
  })

  function styles(run) {
    const style = run.style, video = run.videos[which] ?? run.videos[0], post = video.posts[app] ?? video.posts[0], usual = LOOKS[post.file], k = 0.2
    const line = run.picks.find(p => p.says)?.says.split(" ").slice(0, 4).join(" ") || "Your words here", words = h("span", {}, line)
    const paint = () => {
      const box = style.background || usual.box
      Object.assign(words.style, { font: `${style.font ? 700 : usual.weight} ${usual.size * k}px/1.25 "${style.font ? own(style.font) : usual.font}"`, color: style.background ? readable(style.background) : usual.color, background: box || "none", padding: box ? "6px 9px" : 0, webkitTextStroke: usual.outline && !style.background ? `${usual.outline * k}px #000` : "", paintOrder: "stroke fill", textShadow: usual.shadow && !style.background ? "0 1px 3px #000b" : "none" })
    }
    const change = act => { act(); touched(); box.replaceWith(box = styles(run)) }
    let box = h("details", { className: "panel look", open: styling, ontoggle: e => styling = e.target.open }, h("summary", {}, h("h2", {}, "How captions look"), h("span", { className: "soft" }, [style.font.replace(/\.\w+$/, "") || "Each app's own", style.background && `on ${style.background}`].filter(Boolean).join(" "))),
      h("div", { className: "lookset" }, h("div", { className: "sampleframe" }, h("video", { muted: true, preload: "metadata", src: `${at("run", run.name, "04_render", video.name, "clean.mp4")}?${video.made}#t=1` }), words),
        h("div", { className: "stack" }, field("Font", h("div", { className: "actions" }, select([["", "Each app's own"], ...mine.map(n => [n, n.replace(/\.\w+$/, "")])], style.font, v => change(() => style.font = v), { ariaLabel: "Font" }), button("Add a font", () => addFont(name => { mine = [...new Set([...mine, name])].sort(); change(() => style.font = name) })))),
          style.font && h("label", {}, h("input", { type: "checkbox", checked: style.titles, onchange: e => change(() => style.titles = e.target.checked) }), " Use it for the words on top as well"),
          h("div", { className: "stack", style: { gap: "8px" } }, h("span", { className: "soft" }, "Background"), h("div", { className: "tabs" }, [["", "Each app's own"], ["#ffe14a", "A colour"]].map(([v, label]) => button(label, () => change(() => style.background = v), { ariaPressed: String(!style.background === !v) }))), style.background && wheel(style.background, v => { style.background = v; touched(); paint() })),
          h("div", { className: "actions" }, button("Make it again", () => make(run), { className: "main", disabled: busy() || run.clash }), h("label", {}, h("input", { type: "checkbox", checked: keeping, onchange: e => keeping = e.target.checked }), " Keep for new videos")))))
    paint()
    return box
  }

  function moments(run) {
    const picks = run.picks, spare = run.runners_up, redo = () => { touched(); again.replaceWith(again = moments(run)) }
    const number = (p, key) => h("input", { type: "number", step: 0.1, min: 0, value: p[key], onchange: e => { p[key] = Number(e.target.value); redo() } })
    const row = (p, i) => {
      const seen = h("video", { muted: true, preload: "metadata", playsInline: true, src: `${at("source", run.name, p.clip)}#t=${p.start},${p.end}`, title: "Play this moment",
        onclick: e => { e.preventDefault(); if (!seen.paused) return seen.pause(); seen.muted = false; seen.currentTime = p.start; seen.play() }, ontimeupdate: () => seen.currentTime >= p.end && seen.pause() })
      const tool = (label, name, act, disabled) => button(label, e => { e.preventDefault(); act(); redo() }, { className: "plain", ariaLabel: name, title: name, disabled })
      return h("details", { className: "moment", open: wide.has(momentOf(p)), ontoggle: e => e.target.open ? wide.add(momentOf(p)) : wide.delete(momentOf(p)) },
        h("summary", {}, seen, h("span", {}, h("span", { className: "line" }, p.title || p.says || "Nobody talks here"), h("span", { className: "soft num" }, `${p.clip}, ${clock(p.start)} to ${clock(p.end)}`)), h("span", { className: "soft num", title: "Score out of 100" }, p.score),
          h("span", { className: "order" }, tool("↑", "Move earlier", () => picks.splice(i - 1, 0, ...picks.splice(i, 1)), !i), tool("↓", "Move later", () => picks.splice(i + 1, 0, ...picks.splice(i, 1)), i === picks.length - 1), tool("✕", "Remove", () => spare.unshift(...picks.splice(i, 1)), picks.length === 1))),
        h("div", { className: "stack" }, h("div", { className: "set" }, field("Start", number(p, "start")), field("End", number(p, "end")),
          field("Framing", select(run.layouts.map(l => [l, LAYOUTS[l] ?? l]), p.layout || "auto", v => { p.layout = v; touched() })), field("Words on top", h("input", { value: p.title ?? "", placeholder: "None", oninput: e => { p.title = e.target.value; touched() } }))),
          field("Captions", h("textarea", { rows: 2, value: p.says ?? "", oninput: e => { p.says = e.target.value; touched() } })), p.why && h("p", { className: "soft", style: { margin: 0 } }, `${p.why.replace(/^./, c => c.toUpperCase())}.`)))
    }
    let again = h("section", { className: "panel" }, h("div", { className: "between", style: { "margin-bottom": "12px" } }, h("h2", {}, "The moments it chose"),
      h("div", { className: "actions" }, button("Undo my changes", () => { forget(run.name); choose(run.name) }, { className: "plain", hidden: !run.edited, data: { undo: 1 } }), button("Make it again", () => make(run), { disabled: busy() || run.clash }))),
      picks.map(row), spare.length > 0 && h("details", { className: "fold", style: { "border-top": "1px solid var(--line)", "padding-top": "16px" } }, h("summary", {}, `${spare.length} more it nearly chose`),
        h("table", {}, spare.map((p, i) => h("tr", {}, h("td", { className: "soft num nowrap", style: { "text-align": "left" } }, `${p.clip} ${clock(p.start)}`), h("td", {}, p.says || "Nobody talks here"),
          h("td", {}, button("Use it", () => { picks.push(...spare.splice(i, 1)); redo() })))))))
    return again
  }

  side()
  document.addEventListener("visibilitychange", back)
  fonts().then(names => { mine = names }, () => {}).then(look)
  return () => {
    if (right.contains(document.activeElement)) document.activeElement.blur()
    gone = true
    clearTimeout(timer)
    document.removeEventListener("visibilitychange", back)
  }
}
