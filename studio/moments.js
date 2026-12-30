import { button, clock, field, h, put, select } from "./kit.js"
import { crop } from "./crop.js"
import { after, before, inside, kept, toggle } from "./said.js"

const LAYOUTS = { auto: "Decide for me", full: "One tall crop", stack: "People stacked", cam_top: "Webcam on top", cam_under: "Webcam underneath", cam_float: "Webcam floating", fit: "Whole picture", as_is: "Leave as it is" }

export default function moments(ed) {
  const { run, view } = ed, picks = run.picks, spare = run.runners_up, reel = run.shape === "reel", box = h("div", { className: "stack" })
  let syncs = [], hear = () => {}

  const reorder = (act, p, name) => {
    const open = picks[view.which]
    act()
    view.which = Math.max(open ? picks.indexOf(open) : -1, reel ? -1 : 0)
    ed.reorder()
    const row = document.querySelectorAll(".moment")[picks.indexOf(p)]
    ;(row?.querySelector(`[aria-label="${name}"]:enabled`) ?? row?.querySelector(".opener") ?? document.querySelector(".opener"))?.focus({ preventScroll: true })
  }
  const long = i => ed.plan()?.picks[i]?.seconds ?? picks[i].end - picks[i].start

  function row(p, i) {
    const open = i === view.which, span = h("span", { className: "soft num" }), line = h("span", { className: "line" })
    syncs.push(() => {
      line.textContent = p.title || (p.says ?? "Reading what was said") || "Nobody talks here"
      span.textContent = `${reel ? "" : `Clip ${i + 1}, `}${p.clip}, ${clock(p.start)} to ${clock(p.end)}, ${Math.floor(long(i))} s`
    })
    const tool = (label, name, act, disabled) => button(label, () => reorder(act, p, name), { className: "plain", ariaLabel: name, title: name, disabled })
    return h("article", { className: `moment${open ? " open" : ""}` },
      h("div", { className: "momenthead" }, h("button", { type: "button", className: "opener", ariaExpanded: String(open), onclick: () => ed.open(open && reel ? -1 : i) }, ed.thumb(p), h("span", {}, line, span)),
        h("span", { className: "order" }, tool("↑", "Move earlier", () => picks.splice(i - 1, 0, ...picks.splice(i, 1)), !i), tool("↓", "Move later", () => picks.splice(i + 1, 0, ...picks.splice(i, 1)), i === picks.length - 1), tool("✕", "Remove", () => spare.unshift(...picks.splice(i, 1)), picks.length === 1))),
      open && detail(p, i))
  }

  function sentences(p) {
    const lines = ed.lines(p.clip)
    if (!lines) return h("p", { className: "soft" }, ed.unheard())
    const own = inside(lines, p), shown = [...before(lines, p, 2), ...own, ...after(lines, p, 2)]
    const flip = i => {
      const next = toggle(p, lines, i)
      next ? ed.change(p, next) : ed.tell("A moment needs at least one sentence. Remove the moment instead.")
    }
    return shown.map(i => { const line = lines[i], on = kept(line, p)
      return line.text ? button([h("span", { className: "num" }, clock(line.from)), h("span", {}, line.text)], () => flip(i), { ariaPressed: String(on), className: own.includes(i) ? on ? "used" : "used out" : "near", title: on ? "Leave this out" : "Bring this in" })
        : h("p", { className: "soft" }, line.loud ? "Loud, nobody talks" : `Marker in the recording: ${line.marker}`) })
  }

  function detail(p, i) {
    const number = (key, name) => { const input = h("input", { type: "number", step: 0.1, min: 0, value: p[key], onchange: e => ed.change(p, { [key]: Number(e.target.value) }) }); syncs.push(() => { if (input !== document.activeElement) input.value = p[key] }); return field(name, input) }
    const says = h("textarea", { rows: 2, value: p.says ?? "", oninput: e => ed.change(p, { says: e.target.value, says_for: [p.start, p.end, ...p.without ?? []] }) })
    syncs.push(() => { if (says !== document.activeElement) says.value = p.says ?? "" })
    const frame = crop(ed, p, i), talk = h("div", { className: "sentences" })
    hear = () => put(talk, sentences(p))
    hear()
    syncs.push(frame.sync)
    return h("div", { className: "stack detail" },
      h("div", { className: "stack", style: { gap: "6px" } }, h("h3", {}, "Click a sentence to leave it out or bring it in"), talk),
      h("div", { className: "set" }, field("Words on top", h("input", { value: p.title ?? "", placeholder: "None", oninput: e => ed.change(p, { title: e.target.value }) })), field("Framing", select(run.layouts.map(l => [l, LAYOUTS[l] ?? l]), p.layout || "auto", v => ed.change(p, { layout: v, shots: undefined }))), number("start", "Start, in seconds"), number("end", "End, in seconds")),
      field("Captions", says), frame.box, p.why && h("p", { className: "soft", style: { margin: 0 } }, `Why it was chosen: ${p.why}.`))
  }

  function draw() {
    syncs = []
    hear = () => {}
    put(box, h("div", {}, picks.map(row)), spare.length > 0 && h("details", { className: "fold", open: !!view.spare, ontoggle: e => view.spare = e.target.open }, h("summary", {}, `${spare.length} more to choose from`),
      h("div", { className: "sentences spare" }, spare.map((p, i) => h("div", {}, h("span", { className: "num soft" }, clock(p.start)), h("span", {}, p.title || p.says || "Nobody talks here"), h("span", { className: "actions" }, button("Play", () => ed.trial(p), { className: "plain" }), button("Use it", () => { picks.push(...spare.splice(i, 1)); view.which = picks.length - 1; ed.reorder() })))))))
    sync()
  }
  const sync = () => syncs.forEach(act => act())
  draw()
  return { box, sync, hear: () => hear() }
}
