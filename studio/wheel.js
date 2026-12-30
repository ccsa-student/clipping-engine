import { h } from "./kit.js"
import { toHex, toHsl } from "./hsl.js"

const within = (v, high) => Math.max(0, Math.min(high, v))

export function wheel(hex, live, done = () => {}) {
  let colour = toHsl(hex)
  const dot = h("i"), disc = h("div", { className: "disc", tabIndex: 0, role: "slider", ariaLabel: "Colour", ariaValueMin: "0", ariaValueMax: "360" }, dot)
  const light = h("input", { type: "range", min: 0, max: 100, ariaLabel: "Lightness", oninput: () => set([colour[0], colour[1], Number(light.value)]), onchange: done })
  const code = h("input", { ariaLabel: "Colour code", maxLength: 7, spellcheck: false, onchange: () => { if (/^#?[0-9a-f]{6}$/i.test(code.value)) { set(toHsl(`#${code.value.replace("#", "")}`)); done() } else draw() } })

  function draw() {
    const [hue, strength, l] = colour, turn = hue / 180 * Math.PI, plain = `hsl(0 0% ${l}%)`
    disc.style.background = `radial-gradient(closest-side, ${plain}, transparent), conic-gradient(from 90deg, ${[0, 60, 120, 180, 240, 300, 360].map(a => `hsl(${a} 100% ${l}%)`)})`
    Object.assign(dot.style, { left: `${50 + strength / 2 * Math.cos(turn)}%`, top: `${50 + strength / 2 * Math.sin(turn)}%`, background: toHex(colour) })
    light.style.background = `linear-gradient(90deg, #000, hsl(${hue} ${strength}% 50%), #fff)`
    light.value = l
    code.value = toHex(colour)
    disc.ariaValueNow = String(Math.round(hue))
    disc.ariaValueText = `Hue ${Math.round(hue)}, strength ${Math.round(strength)}%`
  }
  function set(next) { colour = next; draw(); live(toHex(colour)) }
  const point = e => {
    const box = disc.getBoundingClientRect(), x = e.clientX - box.left - box.width / 2, y = e.clientY - box.top - box.height / 2
    set([(Math.atan2(y, x) * 180 / Math.PI + 360) % 360, within(Math.hypot(x, y) / box.width * 200, 100), colour[2]])
  }
  disc.onpointerdown = e => { disc.setPointerCapture(e.pointerId); point(e); disc.onpointermove = point }
  disc.onpointerup = disc.onpointercancel = () => { disc.onpointermove = null; done() }
  disc.onkeydown = e => {
    const [turn, by] = { ArrowLeft: [-3, 0], ArrowRight: [3, 0], ArrowUp: [0, 3], ArrowDown: [0, -3] }[e.key] ?? []
    if (turn === undefined) return
    e.preventDefault()
    set([(colour[0] + turn + 360) % 360, within(colour[1] + by, 100), colour[2]])
  }
  disc.onkeyup = done
  draw()
  return h("div", { className: "wheel" }, disc, h("div", {}, light, code))
}
