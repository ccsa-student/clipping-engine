import { ask, button, clock, copy, field, h, head, notice, put, select } from "./kit.js"

const STEPS = [["watch", "Hearing the words"], ["pick", "Choosing moments"], ["frame", "Fitting to a phone"], ["render", "Making the videos"], ["post", "Covers and checks"]]
const TYPES = /\.(mp4|mov|mkv|webm|m4v|avi|ts|flv)$/i
const LAYOUTS = { auto: "Decide for me", full: "One tall crop", stack: "People stacked", cam_top: "Webcam on top", cam_under: "Webcam underneath", cam_float: "Webcam floating", fit: "Whole picture", as_is: "Leave as it is" }
const at = (...parts) => "/" + parts.map(encodeURIComponent).join("/")
const poster = run => run.videos[0]?.posts[0] && at("run", run.name, "05_post", run.videos[0].name, `${run.videos[0].posts[0].file}-cover.jpg`)
const spoken = name => name.replace(/^\d{4}-\d\d-\d\d-/, "").replaceAll("-", " ").replace(/^./, c => c.toUpperCase())

export default function clips(page, wanted) {
  let runs = [], job = { running: false, lines: [] }, open = wanted, shape = "reel", app = 0, which = 0, sending = "", timer, gone = false, changed = false
  const left = h("div", { className: "stack" }), right = h("div", { className: "stack" })
  put(page, head("Clip it", "Give it long recordings. It finds the moments, cuts them, fits them to a phone and writes the captions. Everything stays on this computer."),
    h("div", { className: "two" }, left, right))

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
    const folder = h("input", { placeholder: "C:\\Videos\\stream" })
    const from = left.querySelector(".folder input")?.value
    if (from) folder.value = from
    const drop = h("div", { className: "drop", ondragover: e => { e.preventDefault(); drop.classList.add("over") }, ondragleave: () => drop.classList.remove("over"),
      ondrop: e => { e.preventDefault(); drop.classList.remove("over"); send(e.dataTransfer.files) } },
      h("strong", {}, sending || "Drop recordings here"), picker, button("Choose files", () => picker.click(), { disabled: busy() }),
      h("div", { className: "choice" }, [["reel", "One reel of the best moments"], ["clips", "A separate clip of each"]].map(([v, label]) =>
        button(label, () => { shape = v; side() }, { ariaPressed: String(shape === v) }))),
      h("form", { className: "field folder", style: { width: "100%", "text-align": "left" }, onsubmit: e => { e.preventDefault(); go(() => ask("/api/runs", { folder: folder.value, shape })).then(detail) } },
        h("span", {}, "Or use a folder without copying it"), h("div", { style: { display: "flex", gap: "6px" } }, folder, h("button", { className: "main", disabled: busy() }, "Start"))))
    put(left, drop, h("section", {}, h("h2", { style: { margin: "0 0 8px" } }, "Made so far"), runs.length ? h("div", { className: "runs" }, runs.map(r =>
      button([poster(r) ? h("img", { src: poster(r), alt: "" }) : h("span", { className: "noimg" }), h("span", {}, h("b", {}, spoken(r.name)),
        h("span", { className: "soft" }, r.shape === "reel" ? "One reel" : `${r.picks.length} clips`, r.check && r.check !== "pass" ? ", needs a look" : ""))],
      () => { if (changed && !confirm("Leave without making your changes?")) return; changed = false; open = r.name; which = app = 0; side(); detail() }, { ariaPressed: String(r.name === open) })))
      : h("p", { className: "soft" }, "Nothing yet. Your first videos will show up here.")))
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
    const video = run.videos[which] ?? run.videos[0], post = video.posts[app] ?? video.posts[0], bad = video.checks.filter(([ok]) => !ok)
    const file = name => at("run", run.name, "04_render", video.name, name)
    const plain = [post.title && `Title: ${post.title}`, post.text].filter(Boolean).join("\n\n")
    const player = h("video", { className: "phone", controls: true, playsInline: true, src: `${file(`${post.file}.mp4`)}?${run.made}`, poster: at("run", run.name, "05_post", video.name, `${post.file}-cover.jpg`) })
    return h("section", { className: "panel stack" },
      h("div", { style: { display: "flex", gap: "12px", "justify-content": "space-between", "flex-wrap": "wrap" } }, h("h2", {}, spoken(run.name)),
        h("div", { className: "actions" }, button("Edit it", () => location.hash = `#/edit/${encodeURIComponent(`${run.name}|${video.name}`)}`, { className: "main" }), button("Use it everywhere", () => location.hash = "#/everywhere"))),
      run.videos.length > 1 && h("div", { className: "tabs" }, run.videos.map((v, i) => button(`Clip ${i + 1}`, () => { which = i; detail() }, { ariaPressed: String(i === which) }))),
      h("div", { className: "result" }, player, h("div", { className: "stack" },
        h("div", { className: "tabs" }, video.posts.map((p, i) => button(p.name, () => { app = i; detail() }, { ariaPressed: String(i === app) }))),
        h("div", { className: "stack", style: { gap: "8px" } }, h("h3", {}, "Post text"), h("p", { className: "posttext" }, plain || "No words in this one yet."), h("div", {}, button("Copy text", () => copy(plain, "Post text")))),
        h("div", { className: "stack", style: { gap: "8px" } }, h("h3", {}, bad.length ? "Fix before posting" : "Every automatic check passed"),
          h("ul", { className: "checks" }, bad.map(([, line]) => h("li", { className: "bad" }, line)), run.by_hand.map(line => h("li", { className: "look" }, line)))),
        h("div", { className: "actions" }, [[`${post.file}.mp4`, "Download video"], ["clean.mp4", "Without words"], ["captions.srt", "Subtitles"], ["cutlist.edl", "Cut list"]].map(([name, label]) =>
          h("a", { href: file(name), download: `${run.name}-${video.name}-${name}` }, label))))))
  }

  function moments(run) {
    const picks = run.picks, spare = run.runners_up, redo = () => { changed = true; again.replaceWith(again = moments(run)) }
    const number = (p, key) => h("input", { type: "number", step: 0.1, min: 0, value: p[key], ariaLabel: key === "start" ? "Starts at second" : "Ends at second", onchange: e => { p[key] = Number(e.target.value); redo() } })
    const row = (p, i) => {
      const seen = h("video", { muted: true, preload: "metadata", playsInline: true, src: `${at("source", run.name, p.clip)}#t=${p.start},${p.end}`, title: "Play this moment",
        onclick: () => { if (!seen.paused) return seen.pause(); seen.muted = false; seen.currentTime = p.start; seen.play() }, ontimeupdate: () => seen.currentTime >= p.end && seen.pause() })
      return h("article", { className: "moment" }, h("div", {}, seen, h("p", { className: "soft num", style: { margin: "6px 0 0" } }, `${p.clip}, ${clock(p.start)}`)),
        h("div", { className: "stack", style: { gap: "10px" } }, h("div", { className: "set" }, field("Start", number(p, "start")), field("End", number(p, "end")),
          field("Words on top", h("input", { value: p.title ?? "", placeholder: "None", onchange: e => { p.title = e.target.value; changed = true } })),
          field("Framing", select(run.layouts.map(l => [l, LAYOUTS[l] ?? l]), p.layout || "auto", v => { p.layout = v; changed = true }))),
          field("Captions", h("textarea", { rows: 2, value: p.says ?? "", onchange: e => { p.says = e.target.value; changed = true } })),
          h("p", { className: "soft", style: { margin: 0 } }, `${p.score} out of 100. ${(p.why ?? "").replace(/^./, c => c.toUpperCase())}.`)),
        h("div", { className: "side" }, button("↑", () => { picks.splice(i - 1, 0, ...picks.splice(i, 1)); redo() }, { disabled: !i, ariaLabel: "Move earlier" }),
          button("↓", () => { picks.splice(i + 1, 0, ...picks.splice(i, 1)); redo() }, { disabled: i === picks.length - 1, ariaLabel: "Move later" }),
          button("Remove", () => { spare.unshift(...picks.splice(i, 1)); redo() }, { disabled: picks.length === 1 })))
    }
    let again = h("section", { className: "panel" }, h("div", { style: { display: "flex", "justify-content": "space-between", gap: "12px", "margin-bottom": "14px", "flex-wrap": "wrap" } },
      h("div", {}, h("h2", {}, "The moments it chose"), h("p", { className: "soft", style: { margin: "4px 0 0" } }, "It hears loudness and wording, not jokes. Change what it got wrong and have it made again.")),
      button("Make it again", () => { changed = false; go(() => ask(at("api", "runs", run.name, "picks"), { picks, runners_up: spare })).then(detail) }, { className: "main", disabled: busy() })),
      picks.map(row), spare.length > 0 && h("details", { style: { "border-top": "1px solid #d3d8d9", "padding-top": "14px" } }, h("summary", { style: { cursor: "pointer", "font-weight": 700 } }, `${spare.length} more it nearly chose`),
        h("table", { style: { "margin-top": "8px" } }, spare.map((p, i) => h("tr", {}, h("td", { className: "num", style: { "text-align": "left", "white-space": "nowrap" } }, `${p.clip} ${clock(p.start)}`), h("td", {}, p.says || "Nobody talks here"),
          h("td", {}, button("Use it", () => { picks.push(...spare.splice(i, 1)); redo() })))))))
    return again
  }

  side()
  look().then(detail, e => { put(right, h("section", { className: "panel" }, h("h2", {}, "The engine is not answering"), h("p", {}, e.message))) })
  return () => { gone = true; clearTimeout(timer) }
}
