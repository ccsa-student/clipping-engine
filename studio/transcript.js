import agents from "./agents.js"
import { button, clock, copy, h, put, select, sheet } from "./kit.js"
import { choices, inside, kept, leave, reach, take } from "./said.js"

export default function transcript(ed) {
  const { run, view } = ed, { picks } = run, reel = run.shape === "reel", files = run.clips.filter(c => ed.lines(c)), box = h("div", { className: "stack" })
  const name = i => reel ? `Moment ${i + 1}` : `Clip ${i + 1}`
  let from = -1, to = -1, rows = []

  if (!files.length) return { box: h("p", { className: "soft" }, ed.unheard()) }
  const list = h("div", { className: "sentences script" }), bar = h("div", { className: "choice" }), count = h("span", { className: "soft num" })
  const find = h("input", { type: "search", placeholder: "Search what was said", ariaLabel: "Search what was said", oninput: () => look() })
  const file = () => files.includes(view.file) ? view.file : files[0], lines = () => ed.lines(file())
  const own = () => picks.map(p => p.clip === file() ? p : null)

  function look() {
    const word = find.value.trim().toLowerCase(), hits = lines().filter(l => l.text?.toLowerCase().includes(word)).length
    rows.forEach((row, i) => row.hidden = !!word && !lines()[i].text?.toLowerCase().includes(word))
    count.textContent = word ? hits ? `${hits} found` : "Nothing found" : ""
  }
  function click(i) {
    if (find.value) {
      find.value = ""
      look()
      rows[i].scrollIntoView({ block: "center" })
      rows[i].focus({ preventScroll: true })
    }
    if (from < 0 || from !== to) from = to = i
    else if (from === i) from = to = -1
    else to = i
    ed.trial(null)
    paint()
  }
  const clear = () => { from = to = -1; ed.trial(null); paint() }

  function use(act) {
    const [a, b] = [from, to]
    from = to = -1
    act(a, b)
    ed.trial(null)
    paint()
  }
  const add = () => use((a, b) => { const p = { clip: file(), ...take(lines(), a, b), title: "", mine: true }; ed.add(p) })
  const alter = (i, change) => use((a, b) => { const next = change(picks[i], lines(), a, b); next ? ed.change(picks[i], next) : ed.tell(`That would leave nothing of ${name(i).toLowerCase()}.`) })

  function paint() {
    const [a, b] = [Math.min(from, to), Math.max(from, to)], mine = own(), first = new Set(mine.flatMap(p => p ? inside(lines(), p).slice(0, 1) : []))
    lines().forEach((line, i) => {
      const at = mine.findIndex(p => p && inside([line], p).length), on = at >= 0 && kept(line, mine[at])
      rows[i].className = [i >= a && i <= b && a >= 0 && "chosen", at >= 0 && "used", at >= 0 && line.text && !on && "out"].filter(Boolean).join(" ")
      if (line.text) rows[i].ariaPressed = String(i >= a && i <= b && a >= 0)
      rows[i].dataset.in = first.has(i) ? name(at) : ""
    })
    if (from < 0) return put(bar, h("span", { className: "soft" }, "Click a sentence to choose it. Click another one to choose everything between."))
    const span = take(lines(), a, b), { inside: home, out, joins } = choices(lines(), mine, a, b)
    put(bar, h("span", { className: "num" }, `${span.end - span.start < 60 ? `${(span.end - span.start).toFixed(1)} s` : clock(span.end - span.start)} chosen`), h("div", { className: "actions" }, button("Clear", clear, { className: "plain" }), button("Play", () => ed.trial({ clip: file(), ...span })),
      home >= 0 && [button(`Show ${name(home).toLowerCase()}`, () => ed.open(home, "Moments")), button(out ? "Leave it out" : "Put it back", () => alter(home, (...asked) => leave(...asked, !out)), { className: "main" })],
      home < 0 && [joins.map(i => button(`Add to ${name(i).toLowerCase()}`, () => alter(i, reach))), button(reel ? "Add to the reel" : "Make this a clip", add, { className: "main" })]))
  }

  function draw() {
    rows = lines().map((line, i) => line.text ? button([h("span", { className: "num" }, clock(line.from)), h("span", {}, line.text)], () => click(i))
      : h("p", { className: "soft" }, h("span", { className: "num" }, clock(line.from)), h("span", {}, line.loud ? "Loud, nobody talks" : `Marker in the recording: ${line.marker}`)))
    put(list, rows)
    look()
    paint()
  }

  put(box, h("div", { className: "between" }, h("div", { className: "actions finder" }, files.length > 1 && select(files.map(f => [f, f]), file(), v => { view.file = v; from = to = -1; ed.trial(null); draw() }, { ariaLabel: "Recording" }), find, count), button("Let an agent choose", () => ask(run))), list, bar)
  draw()
  return { box }
}

function ask(run) {
  const text = `Choose the moments of the video “${run.name}” with the clipping-engine tools.

1. Read all of it with read_videos, from the first line to the last. The moments it already has are only a hint.
2. Look for ${run.shape === "reel" ? "the moments that make one reel together, the strongest first" : "every moment that works as a clip of its own, the best first"}. Somebody who knows nothing about the recording must be able to follow each one, and would stay after its first sentence.
3. Start on the first word that matters and end on the sentence that lands it. Cut dull sentences in between with "without".
4. Give ${run.shape === "reel" ? "the first one" : "each one"} a title of six words at most that promises nothing the clip does not deliver.
5. Save them with choose_moments, then tell me what you chose and why.`
  const box = sheet("Let an agent choose", h("p", {}, "The program goes by loudness and word lists. An agent like Claude reads everything first, so it also finds the quiet line that is the best of the day."),
    h("p", {}, "Paste this into an agent that is connected to the studio. What it chose shows up here by itself."), h("div", { className: "command" }, h("code", {}, text)),
    h("div", { className: "actions" }, button("Copy the text", () => copy(text, "Text"), { className: "main" }), button("Connect an AI agent", () => { box.close(); agents() })))
  box.classList.add("wide")
}
