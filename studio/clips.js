import { ask, button, clock, copy, field, h, head, notice, put, select } from "./kit.js"

const STEPS = [["watch", "Hearing the words"], ["pick", "Choosing moments"], ["frame", "Fitting to a phone"], ["render", "Making the videos"], ["post", "Covers and checks"]]
const TYPES = /\.(mp4|mov|mkv|webm|m4v|avi|ts|flv)$/i
const LAYOUTS = { auto: "Decide for me", full: "One tall crop", stack: "People stacked", cam_top: "Webcam on top", cam_under: "Webcam underneath", cam_float: "Webcam floating", fit: "Whole picture", as_is: "Leave as it is" }
const at = (...parts) => "/" + parts.map(encodeURIComponent).join("/")
const poster = run => run.videos[0]?.posts[0] && at("run", run.name, "05_post", run.videos[0].name, `${run.videos[0].posts[0].file}-cover.jpg`)
const spoken = name => name.replace(/^\d{4}-\d\d-\d\d-/, "").replaceAll("-", " ").replace(/^./, c => c.toUpperCase())

export default function clips(page, wanted) {
  let runs = [], job = { running: false, lines: [] }, open = wanted, shape = "reel", app = 0, which = 0, sending = "", timer, gone = false, changed = false, byFolder = false
  const top = h("div", { className: "stack" }), right = h("div", { className: "stack", style: { "margin-top": "20px" } }), wide = new Set()
  put(page, head("Clip", "Long recordings in, the best moments out as vertical videos."), top, right)

  const now = () => runs.find(r => r.name === open)
  const busy = () => job.running || sending
  const go = async act => {
    try { await act(); await look() } catch (e) { notice(e.message) }
  }

  async function look() {
    const before = job.running
    job = await ask("/api/job")
    if (gone) return
    if (!job.running) runs = await ask("/api/runs")
    if (before && !job.running) {
      if (job.failed) notice("That did not work. What went wrong is on the page.")
      else if (!job.stopped) { open = job.run; changed = false; notice("Your videos are ready") }
    }
    open ??= runs[0]?.name
    clearTimeout(timer)
    if (job.running) timer = setTimeout(() => look().catch(e => notice(e.message)), 1200)
    side()
    if (!(before && job.running)) detail()
    else progress()
  }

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
      await ask("/api/runs", { upload: batch, shape })
    } catch (e) { notice(e.message) }
    sending = ""
    await look()
    detail()
  }

  function side() {
    const picker = h("input", { type: "file", multiple: true, accept: "video/*,.mkv,.ts,.flv", hidden: true, onchange: e => send(e.target.files) })
    const folder = h("input", { placeholder: "C:\\Videos\\stream", ariaLabel: "Folder on this computer", value: top.querySelector("form input")?.value ?? "" })
    const drop = h("section", { className: "drop", ondragover: e => { e.preventDefault(); drop.classList.add("over") }, ondragleave: () => drop.classList.remove("over"),
      ondrop: e => { e.preventDefault(); drop.classList.remove("over"); send(e.dataTransfer.files) } },
      h("div", {}, h("strong", {}, sending || "Drop recordings here"), h("span", { className: "soft" }, "Everything stays on this computer")), picker,
      h("div", { className: "tabs" }, [["reel", "One reel"], ["clips", "Separate clips"]].map(([v, label]) => button(label, () => { shape = v; side() }, { ariaPressed: String(shape === v) }))),
      h("div", { className: "actions" }, button("Use a folder", () => { byFolder = !byFolder; side() }, { ariaExpanded: String(byFolder) }), button("Choose files", () => picker.click(), { className: "main", disabled: busy() })),
      byFolder && h("form", { onsubmit: e => { e.preventDefault(); go(() => ask("/api/runs", { folder: folder.value, shape })).then(detail) } }, folder, h("button", { disabled: busy() }, "Start")))
    put(top, drop, runs.length > 0 && h("div", { className: "runs", role: "group", ariaLabel: "Made so far" }, runs.map(r =>
      button([poster(r) ? h("img", { src: poster(r), alt: "" }) : h("span", { className: "noimg" }), h("span", {}, h("b", {}, spoken(r.name)), r.shape === "reel" ? "One reel" : `${r.picks.length} clips`, r.check && r.check !== "pass" ? ", needs a look" : "")],
        () => { if (changed && !confirm("Leave without making your changes?")) return; changed = false; open = r.name; which = app = 0; side(); detail() }, { ariaPressed: String(r.name === open) }))))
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
    const run = now()
    put(right, (job.running || job.failed || job.stopped) && running(), run?.videos.length ? [result(run), moments(run)] : !job.running && h("section", { className: "panel" },
      h("h2", {}, run ? "This one was not finished" : "Start with a recording"), h("p", { className: "soft" }, run ? "Nothing was made from it. Make it again to finish." : "Six clips with half an hour of footage take about three minutes with an NVIDIA card. Without one, plan on a bit longer than the footage itself."),
      run?.picks.length > 0 && button("Finish it", () => go(() => ask(at("api", "runs", run.name, "picks"), { picks: run.picks, runners_up: run.runners_up })), { className: "main", disabled: busy() })))
  }

  function result(run) {
    const video = run.videos[which] ?? run.videos[0], post = video.posts[app] ?? video.posts[0], bad = video.checks.filter(([ok]) => !ok), eyes = run.by_hand.length
    const file = name => at("run", run.name, "04_render", video.name, name)
    const plain = [post.title && `Title: ${post.title}`, post.text].filter(Boolean).join("\n\n")
    const player = h("video", { className: "phone", controls: true, playsInline: true, src: `${file(`${post.file}.mp4`)}?${run.made}`, poster: at("run", run.name, "05_post", video.name, `${post.file}-cover.jpg`) })
    const get = (name, label) => h("a", { className: "button", href: file(name), download: `${run.name}-${video.name}-${name}` }, label)
    return h("section", { className: "panel result" }, player, h("div", { className: "stack", style: { gap: "26px" } },
      h("div", { className: "between" }, h("h2", {}, spoken(run.name)), h("div", { className: "actions" }, button("Publish", () => location.hash = "#/everywhere"), button("Edit", () => location.hash = `#/edit/${encodeURIComponent(`${run.name}|${video.name}`)}`, { className: "main" }))),
      h("div", { className: "actions" }, run.videos.length > 1 && h("div", { className: "tabs" }, run.videos.map((v, i) => button(`Clip ${i + 1}`, () => { which = i; detail() }, { ariaPressed: String(i === which) }))),
        h("div", { className: "tabs" }, video.posts.map((p, i) => button(p.name, () => { app = i; detail() }, { ariaPressed: String(i === app) })))),
      h("div", { className: "stack", style: { gap: "8px" } }, h("div", { className: "between" }, h("h3", {}, "Post text"), button("Copy", () => copy(plain, "Post text"), { className: "plain" })), h("p", { className: "posttext" }, plain || "No words in this one yet.")),
      h("div", { className: "actions" }, get(`${post.file}.mp4`, "Download video"), get("clean.mp4", "Without words"), get("captions.srt", "Subtitles"), get("cutlist.edl", "Cut list")),
      h("details", { className: "fold", open: bad.length > 0 }, h("summary", {}, bad.length ? "Fix before posting" : "Checks passed", eyes > 0 && `, ${eyes} to look at yourself`),
        h("ul", { className: "checks" }, bad.map(([, line]) => h("li", { className: "bad" }, line)), run.by_hand.map(line => h("li", {}, line))))))
  }

  function moments(run) {
    const picks = run.picks, spare = run.runners_up, redo = () => { changed = true; again.replaceWith(again = moments(run)) }
    const number = (p, key) => h("input", { type: "number", step: 0.1, min: 0, value: p[key], onchange: e => { p[key] = Number(e.target.value); redo() } })
    const row = (p, i) => {
      const seen = h("video", { muted: true, preload: "metadata", playsInline: true, src: `${at("source", run.name, p.clip)}#t=${p.start},${p.end}`, title: "Play this moment",
        onclick: e => { e.preventDefault(); if (!seen.paused) return seen.pause(); seen.muted = false; seen.currentTime = p.start; seen.play() }, ontimeupdate: () => seen.currentTime >= p.end && seen.pause() })
      const tool = (label, name, act, disabled) => button(label, e => { e.preventDefault(); act(); redo() }, { className: "plain", ariaLabel: name, title: name, disabled })
      return h("details", { className: "moment", open: wide.has(p), ontoggle: e => e.target.open ? wide.add(p) : wide.delete(p) },
        h("summary", {}, seen, h("span", {}, h("span", { className: "line" }, p.title || p.says || "Nobody talks here"), h("span", { className: "soft num" }, `${p.clip}, ${clock(p.start)} to ${clock(p.end)}`)), h("span", { className: "soft num", title: "Score out of 100" }, p.score),
          h("span", { className: "order" }, tool("↑", "Move earlier", () => picks.splice(i - 1, 0, ...picks.splice(i, 1)), !i), tool("↓", "Move later", () => picks.splice(i + 1, 0, ...picks.splice(i, 1)), i === picks.length - 1), tool("✕", "Remove", () => spare.unshift(...picks.splice(i, 1)), picks.length === 1))),
        h("div", { className: "stack" }, h("div", { className: "set" }, field("Start", number(p, "start")), field("End", number(p, "end")),
          field("Framing", select(run.layouts.map(l => [l, LAYOUTS[l] ?? l]), p.layout || "auto", v => { p.layout = v; changed = true })), field("Words on top", h("input", { value: p.title ?? "", placeholder: "None", onchange: e => { p.title = e.target.value; changed = true } }))),
          field("Captions", h("textarea", { rows: 2, value: p.says ?? "", onchange: e => { p.says = e.target.value; changed = true } })), p.why && h("p", { className: "soft", style: { margin: 0 } }, `${p.why.replace(/^./, c => c.toUpperCase())}.`)))
    }
    let again = h("section", { className: "panel" }, h("div", { className: "between", style: { "margin-bottom": "12px" } }, h("h2", {}, "The moments it chose"),
      button("Make it again", () => { changed = false; go(() => ask(at("api", "runs", run.name, "picks"), { picks, runners_up: spare })).then(detail) }, { disabled: busy() })),
      picks.map(row), spare.length > 0 && h("details", { className: "fold", style: { "border-top": "1px solid var(--line)", "padding-top": "16px" } }, h("summary", {}, `${spare.length} more it nearly chose`),
        h("table", {}, spare.map((p, i) => h("tr", {}, h("td", { className: "soft num nowrap", style: { "text-align": "left" } }, `${p.clip} ${clock(p.start)}`), h("td", {}, p.says || "Nobody talks here"),
          h("td", {}, button("Use it", () => { picks.push(...spare.splice(i, 1)); redo() })))))))
    return again
  }

  side()
  look().then(detail, e => { put(right, h("section", { className: "panel" }, h("h2", {}, "The engine is not answering"), h("p", {}, e.message))) })
  return () => { gone = true; clearTimeout(timer) }
}
