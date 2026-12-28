import { button, clock, h, head, keep, notice, put, sampleNote, select, state } from "./kit.js"

const PACE = 2.6
const long = text => (text.match(/\S+/g)?.length ?? 0) / PACE

export default function making(page) {
  const sheet = h("section", { className: "sheetpaper" }), side = h("aside", { className: "stack" })
  let prompter
  const now = () => state.scripts.find(s => s.id === state.script) ?? state.scripts[0]
  const change = act => { act(); keep(); draw() }

  function draw(focus) {
    const script = now(), total = script.rows.reduce((a, r) => a + long(r.say), 0)
    let at = 0
    const grow = e => { e.style.height = "auto"; e.style.height = `${e.scrollHeight}px` }
    const area = (row, key, i, label) => h("textarea", { rows: 1, value: row[key], placeholder: key === "say" ? "What you say" : "What we see", ariaLabel: `${label}, part ${i + 1}`, oninput: e => { row[key] = e.target.value; grow(e.target); keep(); times() },
      onkeydown: e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); script.rows.splice(i + 1, 0, { say: "", show: "", done: false }); keep(); draw(i + 1) } else if (e.key === "Backspace" && !row.say && !row.show && script.rows.length > 1) { e.preventDefault(); script.rows.splice(i, 1); keep(); draw(Math.max(0, i - 1)) } } })
    put(sheet, h("div", { className: "scripthead" }, h("input", { className: "title", value: script.title, ariaLabel: "Title", onchange: e => { script.title = e.target.value; keep() } })), h("div", { className: "av avhead" }, h("span", {}, "Time"), h("span", {}, "Say"), h("span", {}, "Show"), h("span", {})),
      script.rows.map((r, i) => { const start = at; at += long(r.say); return h("div", { className: "av" }, h("span", { className: "num when" }, clock(start)), area(r, "say", i, "Say"), area(r, "show", i, "Show"), button("✕", () => change(() => script.rows.splice(i, 1)), { className: "plain", ariaLabel: `Remove part ${i + 1}`, disabled: script.rows.length === 1 })) }),
      button("Add a part", () => { script.rows.push({ say: "", show: "", done: false }); keep(); draw(script.rows.length - 1) }))
    sheet.querySelectorAll("textarea").forEach(grow)
    if (focus !== undefined) sheet.querySelectorAll(".av:not(.avhead)")[focus]?.querySelector("textarea").focus()
    const shots = script.rows.filter(r => r.show.trim()), left = shots.filter(r => !r.done).length
    put(side, h("section", { className: "panel" }, h("h2", {}, `Runs ${clock(total)}`), h("p", { className: "soft" }, total > 60 ? "Too long for one short clip, fine as a full video." : "Short enough to be a clip by itself."), h("p", {}, long(script.rows[0].say) > 7 ? `The opening takes ${Math.round(long(script.rows[0].say))} seconds. Try to get to the point within five.` : "The opening gets to the point quickly.")),
      h("section", { className: "panel" }, h("h2", {}, left ? `${left} of ${shots.length} shots to film` : "Everything is filmed"), h("div", { className: "shots" }, shots.map(r => h("label", {}, h("input", { type: "checkbox", checked: r.done, onchange: () => change(() => r.done = !r.done) }), h("span", {}, r.show)))),
        !left && shots.length > 0 && button("Clip the recordings", () => location.hash = "#/clips", { className: "main" })))
  }
  function times() {
    let at = 0
    sheet.querySelectorAll(".when").forEach((e, i) => { e.textContent = clock(at); at += long(now().rows[i].say) })
    side.querySelector("h2").textContent = `Runs ${clock(at)}`
  }
  function read() {
    let speed = 1, going = true, before = performance.now(), y = 0
    const words = h("div", { className: "words" }, now().rows.filter(r => r.say.trim()).map(r => h("p", {}, r.say)))
    const box = h("dialog", { className: "prompter", onclose: () => { cancelAnimationFrame(prompter); box.remove() }, onkeydown: e => { if (e.key === " ") { e.preventDefault(); toggle.click() } } }, h("div", { className: "window" }, words))
    const toggle = button("Pause", () => { going = !going; toggle.textContent = going ? "Pause" : "Go on" })
    box.append(h("div", { className: "actions" }, toggle, h("label", {}, "Speed ", h("input", { type: "range", min: 0.4, max: 2, step: 0.05, value: 1, oninput: e => speed = Number(e.target.value) })), button("Mirror", () => words.classList.toggle("mirror")), button("Close", () => box.close())))
    page.append(box)
    box.showModal()
    const total = now().rows.reduce((a, r) => a + long(r.say), 0) || 1
    const roll = t => { if (going) y += (t - before) / 1000 * speed * words.scrollHeight / total; before = t; words.style.translate = `0 ${-y}px`; if (y > words.scrollHeight) return box.close(); prompter = requestAnimationFrame(roll) }
    prompter = requestAnimationFrame(roll)
  }
  put(page, head("Making it", "Write what you say next to what people see. The times follow your words, at a normal speaking pace.", select(state.scripts.map(s => [s.id, s.title]), state.script, v => change(() => state.script = v), { ariaLabel: "Script" }),
    button("New script", () => { const id = Date.now().toString(36); state.scripts.unshift({ id, title: "Untitled", rows: [{ say: "", show: "", done: false }] }); state.script = id; keep(); dispatchEvent(new HashChangeEvent("hashchange")) }), button("Read it out", () => now().rows.some(r => r.say.trim()) ? read() : notice("Write something to say first"), { className: "main" })), h("div", { className: "making" }, sheet, side), sampleNote())
  draw()
  return () => cancelAnimationFrame(prompter)
}
