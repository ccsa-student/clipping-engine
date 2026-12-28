import { h, put, s } from "./kit.js"

export const scale = most => { const step = 10 ** Math.floor(Math.log10(most || 1)), nice = [1, 1.5, 2, 3, 4, 5, 6, 8, 10].find(k => k * step >= most) * step; return { top: nice, ticks: [0, nice / 2, nice] } }

export function plot(box, { high = 260, left = 44, right = 12, below = 26, count, top, ticks, y, x, label, hover, inner, title }) {
  const wide = Math.max(box.clientWidth, 280), w = wide - left - right, tall = high - below - 12, at = i => left + (count === 1 ? w / 2 : i / (count - 1) * w), up = v => 12 + tall * (1 - v / top)
  const line = s("line", { y1: 12, y2: 12 + tall, class: "cross", visibility: "hidden" }), dots = s("g"), tip = h("div", { className: "tip", hidden: true }), svg = s("svg", { width: wide, height: high, role: "img", "aria-label": title, tabindex: 0 },
    ticks.map(v => s("g", {}, s("line", { x1: left, x2: wide - right, y1: up(v), y2: up(v), class: v ? "grid" : "base" }), s("text", { x: left - 8, y: up(v) + 4, "text-anchor": "end" }, y(v)))), x.map(([i, t]) => s("text", { x: at(i), y: high - 6, "text-anchor": i === 0 ? "start" : i === count - 1 ? "end" : "middle" }, t)), inner(at, up, s), line, dots)
  let here = -1
  const show = i => {
    here = Math.max(0, Math.min(count - 1, i))
    const told = hover(here), px = at(here)
    for (const k of ["x1", "x2"]) line.setAttribute(k, px)
    line.setAttribute("visibility", "visible")
    dots.replaceChildren(...told.points.map(([v, color]) => s("circle", { cx: px, cy: up(v), r: 5, fill: color, class: "dot" })))
    tip.hidden = false
    put(tip, h("b", {}, told.title), told.lines.map(([color, name, v]) => h("div", {}, color && h("i", { style: { background: color } }), h("strong", { className: "num" }, v), " ", name)))
    tip.style.left = `${px > wide / 2 ? px - tip.offsetWidth - 14 : px + 14}px`
  }
  const hide = () => { tip.hidden = true; line.setAttribute("visibility", "hidden"); dots.replaceChildren(); hover(-1) }
  svg.onpointermove = e => show(Math.round((e.clientX - svg.getBoundingClientRect().left - left) / w * (count - 1)))
  svg.onpointerleave = svg.onblur = hide
  svg.onkeydown = e => { const by = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (by) { e.preventDefault(); show(here + by) } }
  put(box, svg, tip)
  box.setAttribute("aria-label", label ?? title)
}
