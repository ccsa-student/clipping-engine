import { clock, h } from "./kit.js"
import * as m from "./edit-model.js"

export const RATIOS = { "9:16": [1080, 1920], "4:5": [1080, 1350], "1:1": [1080, 1080], "16:9": [1920, 1080] }
export const TEXTS = {
  "TikTok caption": { font: "TikTok Sans", weight: 650, size: 74, color: "#ffffff", outline: 9 },
  "TikTok label": { font: "TikTok Sans", weight: 650, size: 78, color: "#000000", box: "#ffffff" },
  "Reels box": { font: "Barlow Condensed", weight: 400, size: 88, color: "#ffffff", box: "#242526" },
  "Shorts classic": { font: "Roboto", weight: 900, size: 92, color: "#ffffff", shadow: true },
  "Plain": { font: "TikTok Sans", weight: 400, size: 70, color: "#ffffff" },
  "Wide headline": { font: "TikTok Sans", weight: 900, size: 96, color: "#ffffff", wide: true },
}
export const FILTERS = { None: "", Crisp: "contrast(1.15) saturate(1.1)", Warm: "sepia(.25) saturate(1.25)", Cold: "hue-rotate(12deg) saturate(.85) brightness(1.05)", Faded: "contrast(.82) brightness(1.1) saturate(.8)", Punchy: "contrast(1.3) saturate(1.45)", "Black and white": "grayscale(1) contrast(1.15)", Old: "sepia(.65) contrast(.9)" }
export const EFFECTS = { None: "", "Slow push in": "push", "Slow pull out": "pull", Shake: "shake", "Flash in": "flash", "Blur in": "blur", Heartbeat: "beat", Float: "float", Swing: "swing", Blink: "blink" }
export const BLENDS = { Normal: "normal", Screen: "screen", Multiply: "multiply", Overlay: "overlay", "Soft light": "soft-light", "Hard light": "hard-light", Lighten: "lighten", Darken: "darken", "Colour dodge": "color-dodge", "Colour burn": "color-burn", Difference: "difference", Brightness: "luminosity" }
export const MASKS = { None: "", Straight: "straight", Band: "band", Circle: "circle", Rectangle: "box", Heart: "heart", Star: "star" }
export const PACES = { None: null, Montage: [[0, 3], [0.3, 3], [0.42, 0.6], [0.62, 0.6], [0.74, 3], [1, 3]], Hero: [[0, 4], [0.35, 4], [0.45, 0.4], [0.6, 0.4], [0.7, 4], [1, 4]], Bullet: [[0, 5], [0.4, 5], [0.46, 0.3], [0.56, 0.3], [0.62, 5], [1, 5]], "Jump cut": [[0, 1], [0.35, 1], [0.42, 6], [0.58, 6], [0.65, 1], [1, 1]], "Flash in": [[0, 6], [0.45, 5], [0.6, 1], [1, 1]], "Flash out": [[0, 1], [0.4, 1], [0.55, 5], [1, 6]] }
export const EASES = { Even: "linear", Smooth: "smooth", "Slow start": "in", "Slow end": "out" }
export const RECIPES = {
  "Clean talk": { transition: "", effect: "", filter: "None", look: "TikTok caption", say: "Straight cuts, app-style captions" },
  "Fast cuts": { transition: "zoom", effect: "push", filter: "Punchy", look: "Wide headline", glow: "#ffe14a", say: "Zooms, strong colour, the word being said lights up" },
  "Calm story": { transition: "fade", effect: "push", filter: "Warm", look: "Plain", say: "Soft fades, warm colour, quiet words" },
  "Old film": { transition: "black", effect: "", filter: "Old", grade: { grain: 45, vignette: 55, fade: 30 }, look: "Reels box", say: "Grain, dark corners, faded colour" },
  "Product close-up": { transition: "left", effect: "pull", filter: "Crisp", grade: { sharpen: 20 }, look: "TikTok label", say: "Slides, crisp picture, labels" },
}
export const LATER = ["Remove background", "Captions for imported files", "Follow the person", "Track movement", "Steady a shaky shot", "Smooth slow motion", "Retouch face", "Split voice from music", "Remove noise", "Read text aloud", "Translate captions", "Fix eye contact", "Make a picture or video", "Sharpen to 4K"]
export const MOVES = { None: "", Fade: "fade", Pop: "pop", "Slide up": "up", "Slide in": "side", Spin: "spin", Bounce: "bounce", Focus: "focus", Glitch: "glitch", Typewriter: "type" }
export const CUTS = { None: "", "Cross fade": "fade", "Through black": "black", "Slide left": "left", "Push up": "up", "Zoom through": "zoom" }
export const EMOJI = ["👉", "👇", "🔥", "😂", "😱", "🤯", "❤️", "✅", "❌", "⭐", "💸", "🎯", "⚡", "🛠️", "🔌", "⏱️", "📌", "🎬", "👀", "🙌"]

const partly = (filter, by) => filter.replace(/([a-z-]+)\(([\d.]+)(deg)?\)/g, (_, name, v, unit = "") => { const from = /contrast|saturate|brightness/.test(name) ? 1 : 0; return `${name}(${from + (v - from) * by}${unit})` })
const ease = v => 1 - (1 - v) ** 3
const part = (v, of) => Math.min(1, Math.max(0, v / of))

function arrive(kind, p) {
  const k = ease(p)
  return { fade: { opacity: p }, pop: { scale: 0.4 + 0.6 * (k + Math.sin(p * Math.PI) * 0.18), opacity: Math.min(1, p * 3) }, up: { y: 12 * (1 - k), opacity: p },
    side: { x: -60 * (1 - k), opacity: p }, spin: { rot: -180 * (1 - k), scale: k, opacity: p }, bounce: { y: -30 * Math.abs(Math.cos(p * Math.PI * 2.5)) * (1 - p), opacity: Math.min(1, p * 4) }, focus: { blur: 30 * (1 - k), opacity: p }, glitch: p < 1 ? { x: Math.sin(p * 90) * 4 * (1 - p), opacity: Math.sin(p * 60) > -0.4 ? 1 : 0.2 } : {} }[kind] ?? {}
}

function change(kind, p) {
  const k = ease(p)
  return { fade: { opacity: p }, black: { opacity: 1, light: p < 0.5 ? 0 : (p - 0.5) * 2 }, left: { x: 100 * (1 - k) }, up: { y: 100 * (1 - k) }, zoom: { scale: 1.8 - 0.8 * k, opacity: Math.min(1, p * 2) } }[kind] ?? {}
}

function effect(kind, t, long) {
  return { push: { scale: 1 + 0.14 * t / long }, pull: { scale: 1.14 - 0.14 * t / long }, shake: { x: Math.sin(t * 47) * 0.9, y: Math.cos(t * 39) * 0.7, scale: 1.03 },
    flash: { light: 1 + 3 * Math.max(0, 1 - t / 0.35) }, blur: { blur: 24 * Math.max(0, 1 - t / 0.6) }, beat: { scale: 1 + 0.06 * Math.max(0, Math.sin(t * 9)) ** 6 }, float: { y: Math.sin(t * 2.2) * 1.2 }, swing: { rot: Math.sin(t * 3) * 4 }, blink: { opacity: t * 2.5 % 1 < 0.6 ? 1 : 0.15 } }[kind] ?? {}
}

const SHAPES = { circle: (w, h) => `<ellipse rx="${w / 2}" ry="${h / 2}"/>`, box: (w, h) => `<rect x="${-w / 2}" y="${-h / 2}" width="${w}" height="${h}"/>`, straight: () => '<rect x="-3000" y="0" width="6000" height="3000"/>', band: (w, h) => `<rect x="-3000" y="${-h / 2}" width="6000" height="${h}"/>`,
  heart: (w, h) => `<path transform="scale(${w / 100} ${h / 100})" d="M0 48C-75 0-50-50-22-46-8-44 0-32 0-26 0-32 8-44 22-46 50-50 75 0 0 48z"/>`, star: (w, h) => `<path transform="scale(${w / 100} ${h / 100})" d="M0-50 14.700-20.200 47.600-15.500 23.800 7.700 29.400 40.500 0 25-29.400 40.500-23.800 7.700-47.600-15.500-14.700-20.200z"/>` }
export function masked(a, w, h) {
  const shape = SHAPES[a.shape](a.w / 100 * w, a.h / 100 * h), at = `translate(${w / 2 + a.x / 100 * w} ${h / 2 + a.y / 100 * h}) rotate(${a.rot})`, blur = a.feather * w / 500
  return `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"><filter id="f" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="${blur}"/></filter><mask id="m">${a.invert ? `<rect width="${w}" height="${h}" fill="#fff"/>` : ""}<g filter="url(#f)"><g transform="${at}" fill="${a.invert ? "#000" : "#fff"}">${shape}</g></g></mask><rect width="${w}" height="${h}" fill="#fff" mask="url(#m)"/></svg>`)}")`
}

export function dress(e, c, t, k, leaving, frame) {
  const at = t - c.start, long = m.length(c), v = p => m.valueAt(c, p, Math.min(t, m.end(c)))
  const layers = [effect(c.effect, at, long), arrive(c.come, part(at, c.comeFor ?? 0.4)), c.go ? arrive(c.go, part(long - at, c.goFor ?? 0.4)) : {}, c.transition && at < c.transition.long ? change(c.transition.kind, part(at, c.transition.long)) : {}]
  if (leaving) layers.length = 0
  const sum = (p, from) => layers.reduce((a, l) => p === "x" || p === "y" || p === "rot" || p === "blur" ? a + (l[p] ?? 0) : a * (l[p] ?? 1), from)
  const a = c.adjust ?? {}, warm = a.warmth ?? 0, tone = `${partly(FILTERS[c.filter] ?? "", (c.filterBy ?? 100) / 100)} brightness(${(1 + (a.brightness ?? 0) / 100) * sum("light", 1)}) contrast(${1 + (a.contrast ?? 0) / 100}) saturate(${1 + (a.saturation ?? 0) / 100}) ${warm > 0 ? `sepia(${warm / 160})` : warm < 0 ? `hue-rotate(${-warm / 5}deg)` : ""} blur(${(a.blur ?? 0) * k + sum("blur", 0) * k}px)`
  const shape = c.mask ? masked(c.mask, frame[0], frame[1]) : ""
  if (e.shape !== shape) { e.style.maskImage = shape; e.style.maskSize = "100% 100%"; e.shape = shape }
  if (c.type === "adjust") { e.style.backdropFilter = tone; e.style.opacity = v("opacity"); return }
  e.style.mixBlendMode = c.blend ?? "normal"
  e.style.transform = `translate(${v("x") * k}px, ${v("y") * k}px) translate(${sum("x", 0)}%, ${sum("y", 0)}%) rotate(${v("rot") + sum("rot", 0)}deg) scale(${sum("scale", v("scale")) * (c.mirror ? -1 : 1)}, ${sum("scale", v("scale"))})`
  e.style.opacity = sum("opacity", v("opacity"))
  e.style.filter = tone
  const cut = c.crop ?? {}
  e.style.clipPath = c.crop ? `inset(${cut.top ?? 0}% ${cut.right ?? 0}% ${cut.bottom ?? 0}% ${cut.left ?? 0}%)` : ""
}

export function letter(e, c, k, t) {
  const l = c.look, inner = e.firstChild, passed = (t - c.start) / m.length(c), split = l.glow || l.bend || c.come === "type", key = `${c.text}|${!!l.glow}|${!!l.bend}|${split}`
  if (inner.key !== key) {
    inner.key = key
    inner.replaceChildren(...!split ? [c.text] : (l.bend || c.come === "type" && !l.glow ? [...c.text] : c.text.split(/(?<=\s)/)).map(w => h("span", {}, w)))
  }
  Object.assign(inner.style, { font: `${l.italic ? "italic " : ""}${l.weight} ${l.size * k}px/${l.lead ?? 1.22} "${l.font}"`, fontStretch: l.wide ? "135%" : "100%", color: l.color, background: l.box ?? "none", padding: l.box ? `${.2 * l.size * k}px ${.4 * l.size * k}px` : 0, letterSpacing: `${(l.space ?? 0) * k}px`, textAlign: l.align ?? "center", textDecoration: l.under ? "underline" : "none",
    borderRadius: `${.2 * l.size * k}px`, webkitTextStroke: l.outline ? `${l.outline * k}px ${l.edge ?? "#000"}` : "", paintOrder: "stroke fill", textShadow: [l.shadow && `0 ${4 * k}px ${9 * k}px #000b`, l.neon && [8, 20, 44].map(r => `0 0 ${r * k}px ${l.neon}`).join(",")].filter(Boolean).join(",") || "none" })
  if (!split) return
  const spans = [...inner.children], sizes = spans.map(s => s.textContent.length), all = sizes.reduce((a, b) => a + b, 0)
  let sum = 0
  const typed = c.come === "type" ? (t - c.start) / Math.min(m.length(c) * 0.7, all * 0.06) * all : all
  spans.forEach((s, i) => {
    const from = sum / all, to = (sum += sizes[i]) / all, turn = (i - (spans.length - 1) / 2) / spans.length * (l.bend ?? 0) / 100 * Math.PI
    s.style.visibility = sum <= typed + 0.01 ? "" : "hidden"
    s.style.color = l.glow && passed >= from && passed < to ? l.glow : ""
    s.style.display = l.bend ? "inline-block" : ""
    s.style.whiteSpace = l.bend ? "pre" : ""
    s.style.transform = l.bend ? `translateY(${spans.length * l.size * k * 0.55 / (l.bend / 100 * Math.PI) * (1 - Math.cos(turn))}px) rotate(${turn}rad)` : ""
  })
}

const row = (...kids) => h("div", { className: "irow" }, kids)
export function slider(label, value, low, high, step, live, done, extra) {
  const box = h("input", { type: "number", min: low, max: high, step, value: +value.toFixed(2), ariaLabel: label, onchange: e => { live(Number(e.target.value)); done() } })
  return row(h("span", {}, label), h("input", { type: "range", min: low, max: high, step, value, ariaLabel: `${label} slider`, oninput: e => { box.value = e.target.value; live(Number(e.target.value)) }, onchange: done }), box, extra ?? h("i"))
}
export const swatches = (label, options, now, pick) => h("fieldset", { className: "tiles" }, h("legend", {}, label), Object.keys(options).map(name =>
  h("button", { type: "button", ariaPressed: String((now ?? "None") === name || options[name] === now && !!now), onclick: () => pick(name) }, name)))
export const timecode = t => `${clock(t).padStart(5, "0")}:${String(Math.floor(t % 1 * 30)).padStart(2, "0")}`
