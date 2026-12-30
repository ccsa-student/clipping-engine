import agents from "./agents.js"
import cleanup, { remove, spoken } from "./cleanup.js"
import { editor } from "./editor.js"
import { forget, remember, sent, withEdits } from "./edits.js"
import { fonts } from "./fonts.js"
import { ask, at, button, h, head, notice, put, tabs, upload } from "./kit.js"
import { STEPS, reading } from "./progress.js"

const TYPES = /\.(mp4|mov|mkv|webm|m4v|avi|ts|flv)$/i
const poster = run => { const v = run.videos[0], p = v?.posts[0]; return p && `${at("run", run.name, "05_post", v.name, `${p.file}-cover.jpg`)}?${v.made}` }

let started = false

export default function clips(page, wanted) {
  let runs = [], run, seen, away = false, turn = 0, job = { running: false, lines: [] }, open = wanted, view = {}, shape = "reel", sending, timer, gone = false, byFolder = false, desk
  const own = { names: [] }, keep = { on: false }
  const top = h("div", { className: "stack" }), right = h("div", { className: "stack", style: { "margin-top": "20px" } })
  put(page, head("Clip", "Long recordings in, the best moments out as vertical videos.", button("Clean up", () => cleanup(erase)), button("Connect an AI agent", agents)), top, right)

  const busy = () => job.running || !!sending
  const go = async act => {
    try { await act() } catch (e) { notice(e.message) }
    await look()
  }
  const begin = (path, asked) => go(async () => { await ask(path, asked); started = true })
  const choose = name => {
    if (name !== open) view = {}
    open = name
    const found = runs.find(r => r.name === open)
    run = found && (found.broken ? found : withEdits(found))
    side()
    detail()
  }
  async function erase(name) {
    if (name === open) { desk?.stop(); desk = undefined; put(right) }
    try {
      await ask(at("api", "runs", name, "delete"), {})
      forget(name)
      if (name === open) run = open = undefined
      notice("Deleted")
    } catch (e) {
      notice(e.message)
      if (name === open) detail()
    }
    await look()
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
        choose(show && job.run || runs.some(r => r.name === open) && open || started && job.run || (runs.find(r => !r.broken) ?? runs[0])?.name)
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
    const batch = `${chosen[0].name.replace(TYPES, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 30) || "clips"}-${Date.now().toString(36)}`, all = chosen.reduce((sum, f) => sum + f.size, 0) || 1
    let before = 0
    try {
      for (const [i, file] of chosen.entries()) {
        const say = `Copying ${file.name}${chosen.length > 1 ? `, ${i + 1} of ${chosen.length}` : ""}`
        const told = share => {
          sending = { say, share: (before + share * file.size) / all }
          const old = top.querySelector(".copying")
          if (old && !gone) old.replaceWith(copying())
        }
        sending = { say, share: before / all }
        side()
        await upload(at("api", "upload", batch, file.name), file, told)
        before += file.size
      }
      sending = undefined
      await begin("/api/runs", { upload: batch, shape })
    } catch (e) { notice(e.message) }
    sending = undefined
    side()
  }
  const meter = (share, label) => h("div", { className: `meter${share === null ? " open" : ""}`, role: "progressbar", ariaLabel: label, ariaValueNow: share === null ? null : String(Math.round(share * 100)), ariaValueMin: "0", ariaValueMax: "100" }, h("i", { style: { width: `${(share ?? 0) * 100}%` } }))
  const copying = () => h("div", { className: "copying" }, h("strong", {}, `${sending.say}, ${Math.floor(sending.share * 100)}%`), meter(sending.share, sending.say))

  function side() {
    const picker = h("input", { type: "file", multiple: true, accept: "video/*,.mkv,.ts,.flv", hidden: true, onchange: e => send(e.target.files) })
    const folder = h("input", { placeholder: "C:\\Videos\\stream", ariaLabel: "Folder on this computer", value: top.querySelector("form input")?.value ?? "" })
    const drop = h("section", { className: "drop", ondragover: e => { e.preventDefault(); drop.classList.add("over") }, ondragleave: () => drop.classList.remove("over"),
      ondrop: e => { e.preventDefault(); drop.classList.remove("over"); send(e.dataTransfer.files) } },
      sending ? copying() : h("div", {}, h("strong", {}, "Drop recordings here"), h("span", { className: "soft" }, "Everything stays on this computer")), picker,
      tabs([["reel", "One reel"], ["clips", "Separate clips"]], shape, v => { shape = v; side() }, "What to make"),
      h("div", { className: "actions" }, button("Use a folder", () => { byFolder = !byFolder; side() }, { ariaExpanded: String(byFolder) }), button("Choose files", () => picker.click(), { className: runs.length ? "" : "main", disabled: busy() })),
      byFolder && h("form", { onsubmit: e => { e.preventDefault(); begin("/api/runs", { folder: folder.value, shape }) } }, folder, h("button", { disabled: busy() }, "Start")))
    put(top, drop, runs.length > 0 && h("div", { className: "runs", role: "group", ariaLabel: "Made so far" }, runs.map(r =>
      button([poster(r) ? h("img", { src: poster(r), alt: "" }) : h("span", { className: "noimg" }), h("span", {}, h("b", {}, spoken(r.name)), r.broken ? "Cannot be read" : r.shape === "reel" ? "One reel" : `${r.picks.length} ${r.picks.length === 1 ? "clip" : "clips"}`, r.check && r.check !== "pass" ? ", needs a look" : "")],
        () => choose(r.name), { ariaPressed: String(r.name === open) }))))
  }

  function progress() {
    const box = right.querySelector(".progress")
    if (box) box.replaceWith(running())
  }

  function running() {
    const { step, say, share } = reading(job)
    return h("section", { className: "panel stack progress" }, h("div", { className: "between" }, h("h2", {}, job.running ? say : job.stopped ? "Stopped" : "This one did not work"), job.running && button("Stop", () => go(() => ask("/api/job/stop", {})))),
      job.running && h("div", { className: "actions" }, meter(share, say), share !== null && h("span", { className: "num soft" }, `${Math.round(share * 100)}%`)),
      h("ol", { className: "steps" }, STEPS.map(([, label], i) => h("li", { className: i < step ? "done" : i === step ? "now" : "", ariaCurrent: i === step ? "step" : null }, label))),
      job.failed && h("p", { className: "soft", style: { margin: 0, "white-space": "pre-wrap" } }, job.lines.slice(-6).join("\n")))
  }

  function detail() {
    const panel = (title, text, ...acts) => h("section", { className: "panel stack" }, h("h2", {}, title), [text].flat().map(t => h("p", { className: "soft", style: { margin: 0 } }, t)), acts.length > 0 && h("div", { className: "actions" }, acts))
    const making = job.running && job.run === open
    desk?.stop()
    desk = run && !run.broken && run.picks.length > 0 ? editor({ run, name: spoken(run.name), view, busy, making, fonts: own, keep, make: () => make(run), undo: () => { forget(run.name); choose(run.name) } }) : undefined
    put(right, (job.running || job.failed || job.stopped) && running(),
      run?.clash && panel("This changed somewhere else", "Your own changes are still here, but an agent or another window changed this video in the meantime. Keep one of the two.",
        button("Keep my changes", () => { remember({ ...run, stamp: run.latest }); choose(open) }), button("Use the other ones", () => { forget(open); choose(open) })),
      run?.broken ? !making && panel("This one cannot be read", [run.broken, `The file is in runs/${run.name}. Put it right and this page notices. Your other videos are not affected.`], button("Delete it", () => remove(run, erase)))
        : desk ? desk.box
        : !job.running && (run ? panel("This one was not finished", "Nothing was made from it. Start again with the same recording.", button("Delete it", () => remove(run, erase)))
          : panel("Start with a recording", "Six clips with half an hour of footage take about three minutes with an NVIDIA card. Without one, plan on a bit longer than the footage itself.")))
  }

  const make = ({ name, picks, runners_up, style, stamp }) => go(async () => {
    await ask(at("api", "runs", name, "picks"), { picks: picks.map(sent), runners_up: runners_up.map(sent), style, stamp, keep: keep.on })
    forget(name)
    if (run.name === name) run.edited = false
    started = true
  })

  side()
  document.addEventListener("visibilitychange", back)
  fonts().then(names => { own.names = names }, () => {}).then(look)
  return () => {
    if (right.contains(document.activeElement)) document.activeElement.blur()
    gone = true
    desk?.stop()
    clearTimeout(timer)
    document.removeEventListener("visibilitychange", back)
  }
}
