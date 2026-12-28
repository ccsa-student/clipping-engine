import { s } from "./kit.js"

export function curve(points, { low, top, log, grow, label, live, done }) {
  const W = 240, H = 120, dots = points.map(k => [...k])
  const up = v => H - (log ? Math.log(v / low) / Math.log(top / low) : (v - low) / (top - low)) * H
  const back = y => { const f = Math.min(1, Math.max(0, 1 - y / H)); return Math.round((log ? low * (top / low) ** f : low + f * (top - low)) * 100) / 100 }
  const svg = s("svg", { viewBox: `-8 -8 ${W + 16} ${H + 16}`, class: "curve", role: "group", "aria-label": label })
  const at = e => { const r = svg.getBoundingClientRect(), k = (W + 16) / r.width; return [(e.clientX - r.left) * k - 8, (e.clientY - r.top) * k - 8] }
  const limit = (i, x) => i === 0 ? 0 : i === dots.length - 1 ? 1 : Math.min(dots[i + 1][0] - 0.02, Math.max(dots[i - 1][0] + 0.02, x))
  const tell = () => live(dots.map(k => [...k]))

  function draw() {
    svg.replaceChildren(s("path", { class: "cgrid", d: `M0 0H${W}V${H}H0zM0 ${log ? up(1) : H / 2}H${W}M${W / 2} 0V${H}` }), s("path", { class: "cline", d: dots.map(([x, y], i) => `${i ? "L" : "M"}${x * W} ${up(y)}`).join("") }),
      ...dots.map(([x, y], i) => s("circle", { cx: x * W, cy: up(y), r: 6, tabindex: 0, role: "slider", "aria-label": `Point ${i + 1}`, "aria-valuenow": y, onpointerdown: e => drag(e, i), onkeydown: e => nudge(e, i),
        ondblclick: () => { if (!grow || !i || i === dots.length - 1) return; dots.splice(i, 1); draw(); tell(); done() } })))
  }
  function drag(e, i) {
    e.preventDefault()
    e.stopPropagation()
    const move = ev => { const [x, y] = at(ev); dots[i] = [limit(i, x / W), back(y)]; draw(); tell() }
    const stop = () => { removeEventListener("pointermove", move); removeEventListener("pointerup", stop); done() }
    addEventListener("pointermove", move)
    addEventListener("pointerup", stop)
  }
  function nudge(e, i) {
    const by = { ArrowUp: -4, ArrowDown: 4 }[e.key]
    if (!by) return
    e.preventDefault()
    dots[i][1] = back(up(dots[i][1]) + by)
    draw()
    svg.querySelectorAll("circle")[i].focus()
    tell()
    done()
  }
  svg.addEventListener("pointerdown", e => {
    if (!grow || e.target.tagName === "circle") return
    const [x, y] = at(e), i = dots.findIndex(([k]) => k > x / W)
    if (i < 1) return
    dots.splice(i, 0, [x / W, back(y)])
    draw()
    drag(e, i)
  })
  draw()
  return svg
}
