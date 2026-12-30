import { ask, button, clock, field, h, keep, notice, s, save, put, select, state } from "./kit.js"
import * as m from "./edit-model.js"
import { inspect, peaksOf, sounds, strip, wave } from "./edit-media.js"
import { BLENDS, CUTS, dress, EASES, EFFECTS, EMOJI, FILTERS, LATER, letter, MASKS, MOVES, PACES, RATIOS, RECIPES, slider, swatches, TEXTS, timecode } from "./edit-look.js"
import { grade, HUES, needed, readCube, TONES } from "./edit-grade.js"
import { tune, VOICES, wake, wants } from "./edit-sound.js"
import { curve } from "./edit-curve.js"
import { addFont, fonts, own } from "./fonts.js"
import { readable } from "./hsl.js"
import { wheel } from "./wheel.js"

const ICONS = {
  Media: "M3 5h14v10H3zM8 8l4 2-4 2z", Templates: "M3 3h6v8H3zM11 3h6v4h-6zM11 9h6v8h-6zM3 13h6v4H3z", more: "M4.500 9.200a.8.8 0 1 0 .1 0zM10 9.200a.8.8 0 1 0 .1 0zM15.500 9.200a.8.8 0 1 0 .1 0z", cover: "M3 4h14v12H3zM3 13l4-4 4 4 2-2 4 4", Audio: "M7 15V5l9-2v10M7 15a2 2 0 1 1-4 0 2 2 0 0 1 4 0zm9-2a2 2 0 1 1-4 0 2 2 0 0 1 4 0z", Text: "M4 6V4h12v2M10 4v12M8 16h4", Captions: "M3 4h14v12H3zM6 10h4M6 13h8", Stickers: "M10 3a7 7 0 1 0 7 7h-7z", Effects: "M10 3l2 5 5 2-5 2-2 5-2-5-5-2 5-2z",
  Transitions: "M3 5h6v10H3zM17 5h-6v10h6zM5 10h10", Filters: "M8 8a4 4 0 1 0 0 .1M12 8a4 4 0 1 0 0 .1M10 12a4 4 0 1 0 0 .1", Adjust: "M4 6h12M4 10h12M4 14h12M7 4v4M13 8v4M8 12v4",
  blade: "M7.500 6.800L16 14M7.500 13.200L16 6M6 3.500a2 2 0 1 0 .1 0zM6 12.500a2 2 0 1 0 .1 0z", plus: "M10 4v12M4 10h12", keys: "M3 5h14v10H3zM6 8h.1M9 8h.1M12 8h.1M14.500 8h.1M7 12h6",
  select: "M5 3l10 8-5 .7L8 17z", undo: "M7 5L3 9l4 4M3 9h9a4 4 0 0 1 0 8h-2", redo: "M13 5l4 4-4 4M17 9H8a4 4 0 0 0 0 8h2", split: "M10 3v14M7 6H3v8h4M13 6h4v8h-4", left: "M10 3v14M13 6h4v8h-4M3 7l4 6M7 7l-4 6", right: "M10 3v14M7 6H3v8h4M13 7l4 6M17 7l-4 6",
  bin: "M4 6h12M8 6V4h4v2M6 6l1 10h6l1-10", mark: "M6 3h8v9l-4 4-4-4z", freeze: "M10 3v14M4 6.500l12 7M16 6.500l-12 7", reverse: "M10 5l-6 5 6 5zM17 5l-6 5 6 5z", mirror: "M10 3v14M8 6L3 14h5M12 6l5 8h-5", turn: "M15 6a6 6 0 1 0 1 6M16 3v4h-4", crop: "M6 2v12h12M2 6h12v12",
  gaps: "M3 5v10M6 8v4M14 8v4M17 5v10M8 10h4M9.500 8.500L8 10l1.500 1.500M10.500 8.500L12 10l-1.500 1.500", mic: "M8 4a2 2 0 0 1 4 0v6a2 2 0 0 1-4 0zM5 10a5 5 0 0 0 10 0M10 15v3", magnet: "M4 4h4v6a2 2 0 0 0 4 0V4h4v6a6 6 0 0 1-12 0zM4 7h4M12 7h4", snap: "M10 2v16M3 7h4v6H3M17 7h-4v6h4", link: "M8 12l4-4M9 6l2-2a3.500 3.500 0 0 1 5 5l-2 2M11 14l-2 2a3.500 3.500 0 0 1-5-5l2-2", axis: "M10 3v14M5 8l-2 2 2 2M15 8l2 2-2 2",
  fit: "M3 5v10M17 5v10M6 10h8M8 8l-2 2 2 2M12 8l2 2-2 2", lock: "M5 9h10v8H5zM7 9V6a3 3 0 0 1 6 0v3", open: "M5 9h10v8H5zM7 9V6a3 3 0 0 1 5.500-1.500", eye: "M2 10s3-5 8-5 8 5 8 5-3 5-8 5-8-5-8-5zM10 8a2 2 0 1 0 .1 0", shut: "M2 10s3 5 8 5 8-5 8-5M4 13l-1 2M10 15v2M16 13l1 2", loud: "M3 8v4h3l4 3V5L6 8zM13 7a4 4 0 0 1 0 6M15 5a7 7 0 0 1 0 10", mute: "M3 8v4h3l4 3V5L6 8zM13 8l4 4M17 8l-4 4",
  play: "M6 4l10 6-10 6z", pause: "M6 4h3v12H6zM11 4h3v12h-3z", full: "M3 7V3h4M13 3h4v4M17 13v4h-4M7 17H3v-4", key: "M10 4l6 6-6 6-6-6z",
}
const icon = name => s("svg", { viewBox: "0 0 20 20", class: "icon", "aria-hidden": "true" }, s("path", { d: ICONS[name] }))
const TABS = ["Media", "Audio", "Text", "Stickers", "Effects", "Transitions", "Captions", "Filters", "Adjust", "Templates"]
const HOLDS = { main: "video", overlay: "video", text: "text", audio: "audio" }
const KEYS = [["Space", "Play or pause"], ["← →", "One frame back or on, five with Shift"], ["Home End", "Start or end"], ["Ctrl+B", "Split at the playhead"], ["Q W", "Cut away what is left or right of the playhead"], ["Delete", "Delete the selection"], ["B A", "Split tool, select tool"], ["Ctrl+Z", "Undo, with Shift redo"], ["Ctrl+C X V D", "Copy, cut, paste, duplicate"], ["Ctrl+Alt+C V", "Copy and paste the look of a clip"], ["Ctrl+G", "Group, with Shift ungroup"], ["Right click", "Everything else you can do with a clip"], ["Ctrl+T", "Add text"], ["P N ~", "Main track magnet, snapping, linkage"], ["S", "Preview while hovering"], ["M", "Add a marker"], ["Ctrl + -", "Zoom the timeline, Shift+Z to fit"], ["Ctrl+I Ctrl+E", "Import, export"]]
const base = { x: 0, y: 0, scale: 1, rot: 0, opacity: 1, volume: 1, speed: 1, keys: {} }
const fresh = (name = "Untitled edit") => ({ name, ratio: "9:16", back: "#000000", magnet: true, media: [], marks: [], tracks: [{ id: m.newId(), kind: "main", clips: [] }] })

export default function edit(page, from) {
  let p = state.edit ?? fresh(), t = 0, playing = false, tab = "Media", side = 0, zoom = 40, picked = [], tool = "select", snapping = true, linkage = true, skim = false, over = null
  let undo = [], redo = [], held = [], runs = [], frame, gone = false, dragged, looks, replacing, recorder, before = 0, mine = []
  const shown = new Map()
  const bin = h("section", { className: "ebin" }), stage = h("div", { className: "stage" }), stageBox = h("div", { className: "stagebox" }, stage), under = h("div", { className: "under" })
  const inspector = h("section", { className: "inspect" }), tools = h("div", { className: "tools" }), heads = h("div", { className: "heads" }), lanes = h("div", { className: "lanes" }), roll = h("div", { className: "roll" }, lanes), top = h("div", { className: "etop" })
  const importer = h("input", { type: "file", multiple: true, hidden: true, accept: "video/*,audio/*,image/*,.srt,.cube", onchange: e => { bring(e.target.files); e.target.value = "" } })
  const sheet = h("dialog", { className: "sheet" }), menu = h("div", { className: "menu", popover: "auto", role: "menu" }), again = () => gone || lanes.querySelector(".dragging") || drawTime()
  put(page, h("div", { className: "editor", ondragover: e => e.preventDefault(), ondrop: e => { e.preventDefault(); e.dataTransfer.files.length && bring(e.dataTransfer.files) } }, top, bin, h("section", { className: "player" }, stageBox, under), inspector, h("section", { className: "time" }, tools, h("div", { className: "tracks" }, heads, roll)), importer, sheet, menu))

  const mediaOf = c => p.media.find(x => x.id === c.media)
  const selected = () => picked.map(id => m.find(p, id).clip).filter(Boolean)
  const all = () => p.tracks.flatMap(k => k.clips)
  const size = () => RATIOS[p.ratio]
  const store = () => { state.edit = { ...p, media: p.media.map(x => x.local ? { ...x, src: "" } : x) }; try { keep() } catch { notice("This edit has become too big to be kept after closing") } }

  function change(act) {
    const main = () => JSON.stringify(p.tracks.find(k => k.kind === "main").clips.map(c => [c.id, c.start, c.in, c.out, c.speed, c.curve, c.media])), was = JSON.stringify(p), before = main(), pins = linkage && p.magnet ? m.pin(p) : []
    act()
    if (main() !== before) m.repin(p, pins, picked)
    p.tracks = p.tracks.filter(k => k.kind === "main" || k.clips.length)
    if (JSON.stringify(p) === was) return draw()
    undo.push(was)
    if (undo.length > 80) undo.shift()
    redo = []
    store()
    draw()
  }
  function step(back) {
    const [from, to] = back ? [undo, redo] : [redo, undo]
    if (!from.length) return
    const links = p.media
    to.push(JSON.stringify(p))
    p = JSON.parse(from.pop())
    p.media = links
    store()
    draw()
  }

  function add(kind, c, trackId) {
    const main = p.tracks.find(k => k.kind === "main")
    let track = p.tracks.find(k => k.id === trackId && HOLDS[k.kind] === HOLDS[kind] && !k.locked)
    const clear = k => !k.locked && k.clips.every(o => c.start >= m.end(o) - 0.001 || c.start + m.length(c) <= o.start + 0.001)
    track ||= kind === "main" ? main : c.type !== "adjust" && p.tracks.find(k => k.kind === kind && clear(k))
    if (!track) {
      track = { id: m.newId(), kind, clips: [] }
      kind === "audio" ? p.tracks.push(track) : kind === "text" ? p.tracks.unshift(track) : p.tracks.splice(p.tracks.findIndex(k => HOLDS[k.kind] === "video"), 0, track)
    }
    track.clips.push(c)
    m.move(p, c.id, track.id, c.start)
    picked = [c.id]
    return c
  }
  const clipOf = (x, start, long = x.kind === "image" ? 4 : x.max) => ({ ...structuredClone(base), id: m.newId(), type: x.kind, media: x.id, start, in: 0, out: long, max: x.max })
  const wordsOf = (text, look, start, long, y = 0) => ({ ...structuredClone(base), id: m.newId(), type: "text", text, look: structuredClone(TEXTS[look] ?? look), start, in: 0, out: long, max: 1e6, y })
  const use = (x, start = t, trackId) => {
    if (!x.src) return importer.click()
    const old = replacing && m.find(p, replacing).clip
    replacing = null
    if (old && (x.kind === "audio") === (old.type === "audio")) return change(() => { const long = old.out - old.in; Object.assign(old, { media: x.id, type: x.kind, max: x.max, in: 0, out: Math.min(long, x.max) }); m.pack(p, m.find(p, old.id).track) })
    change(() => add(x.kind === "audio" ? "audio" : "main", clipOf(x, start), trackId))
    side = 0
  }
  const lay = (lines, look = "TikTok caption") => {
    const words = lines.map(l => ({ ...wordsOf(l.text, look, l.from, Math.max(l.to - l.from, 0.2), 230 * size()[1] / 1920), caption: true }))
    const track = { id: m.newId(), kind: "text", clips: words }
    p.tracks = [track, ...p.tracks.filter(k => !k.clips.length || !k.clips.every(c => c.caption))]
  }

  async function bring(files) {
    for (const file of files) {
      if (/\.srt$/i.test(file.name)) { const text = await file.text(); change(() => lay(m.parseSrt(text))); continue }
      if (/\.cube$/i.test(file.name)) { try { const lut = readCube(await file.text(), file.name.replace(/\.cube$/i, "")); if (!selected().some(c => c.type === "video" || c.type === "image")) throw Error("Select a video on the timeline first"); change(() => selected().forEach(c => c.grade = { ...c.grade, lut })) } catch (e) { notice(e.message) } continue }
      try {
        const x = await inspect(file), known = p.media.find(o => o.local && o.name === x.name)
        if (known) Object.assign(known, { src: x.src })
        else p.media.push({ id: m.newId(), ...x })
      } catch (e) { notice(`${file.name}: ${e.message}`) }
    }
    store()
    draw()
  }
  async function engine(run, video) {
    const at = ["run", run.name, "04_render", video.name].map(encodeURIComponent).join("/")
    let x = p.media.find(o => o.src === `/${at}/clean.mp4`)
    if (!x) {
      x = { id: m.newId(), kind: "video", name: `${run.name.slice(11)}${run.shape === "reel" ? "" : ` ${video.name}`}`, src: `/${at}/clean.mp4`, max: video.seconds, width: 1080, height: 1920, words: `/${at}/captions.srt` }
      p.media.push(x)
    }
    return x
  }
  async function engineWords(x, from = 0) {
    const text = await (await fetch(x.words)).text()
    return m.parseSrt(text).map(l => ({ ...l, from: l.from + from, to: l.to + from }))
  }

  function go(to, scroll = true) {
    t = Math.min(Math.max(0, to), m.duration(p))
    paint()
    if (!scroll) return
    const x = t * zoom
    if (x < roll.scrollLeft || x > roll.scrollLeft + roll.clientWidth - 40) roll.scrollLeft = Math.max(0, x - 80)
  }
  function play(on = !playing) {
    playing = on && m.duration(p) > 0
    if (playing) wake()
    if (playing && t >= m.duration(p) - 0.05) t = 0
    before = performance.now()
    cancelAnimationFrame(frame)
    if (playing) frame = requestAnimationFrame(tick)
    paint()
    drawUnder()
  }
  function tick(now) {
    t += (now - before) / 1000
    before = now
    if (t >= m.duration(p)) { t = m.duration(p); playing = false; drawUnder() }
    go(t)
    if (playing) frame = requestAnimationFrame(tick)
  }

  const plays = c => c.type === "video" || c.type === "audio"
  function paint() {
    const at = over ?? t, [w, high] = size(), room = stageBox.getBoundingClientRect(), k = Math.min((room.width - 24) / w, (room.height - 24) / high)
    Object.assign(stage.style, { width: `${w * k}px`, height: `${high * k}px`, background: p.back })
    const live = new Set()
    for (const [i, track] of p.tracks.entries()) {
      for (const [n, c] of track.clips.entries()) {
        const next = track.clips[n + 1], leaving = next?.transition && track.kind === "main" && at >= next.start && at < next.start + next.transition.long
        const on = at >= c.start && at < m.end(c) || at === m.duration(p) && m.end(c) >= at - 0.001 || leaving, soon = c.start > at && c.start - at < 1.2
        if (!on && (!soon || !plays(c)) || c.type !== "audio" && track.hidden) continue
        const x = mediaOf(c)
        if (c.type !== "text" && c.type !== "adjust" && !x?.src) continue
        live.add(c.id)
        let e = shown.get(c.id)
        if (!e) {
          e = c.type === "text" ? h("div", { className: "word" }, h("span")) : c.type === "adjust" ? h("div", { className: "layer" }) : c.type === "image" ? h("img", { src: x.src, alt: "", onload: paint }) : h(c.type === "audio" ? "audio" : "video", { src: x.src, preload: "auto", playsInline: true, onseeked: () => playing || paint(), onloadeddata: () => paint() })
          e.dataset.id = c.id
          shown.set(c.id, e)
          stage.append(e)
        }
        const face = c.type === "video" || c.type === "image" ? panes(e, c, on, at, track.kind === "main") : e
        if (face !== e) e.style.visibility = "hidden"
        face.style.visibility = on ? "visible" : "hidden"
        face.style.zIndex = (p.tracks.length - i) * 2
        face.classList.toggle("on", picked.includes(c.id) && !playing)
        if (c.type !== "audio") dress(face, c, at, k, leaving, [w, high])
        if (c.type === "text") letter(e, c, k, at)
        if (c.type === "video" || c.type === "audio") run(e, c, track, on ? Math.min(at, m.end(c) - 0.02) : c.start, on && !leaving)
      }
    }
    for (const [id, e] of shown) if (!live.has(id)) { drop(e); shown.delete(id) }
    const line = lanes.querySelector(".needle")
    if (line) line.style.left = `${t * zoom}px`
    const told = under.querySelector(".now")
    if (told) told.textContent = timecode(at)
  }
  const drop = e => { e.pause?.(); e.pane?.remove(); e.back?.remove(); e.remove() }
  function panes(e, c, on, at, main) {
    const graded = needed(c.grade), soft = main && p.fill === "blur"
    const sheetFor = (key, want) => { if (want && !e[key]) { e[key] = h("canvas", { width: 2, height: 2 }); e[key].dataset.id = c.id; e.after(e[key]) } else if (!want && e[key]) { e[key].remove(); e[key] = null } }
    sheetFor("pane", graded)
    sheetFor("back", soft)
    if (graded && on) grade(e.pane, e, c.grade, at)
    if (soft) {
      const [w, high] = size(), wide = e.videoWidth || e.naturalWidth, tall = e.videoHeight || e.naturalHeight, much = Math.max(90 / wide, 90 * high / w / tall), pen = e.back.getContext("2d")
      if (e.back.width !== 90) Object.assign(e.back, { width: 90, height: Math.round(90 * high / w) })
      Object.assign(e.back.style, { visibility: on ? "visible" : "hidden", zIndex: 0, filter: "blur(14px)", transform: "scale(1.12)", objectFit: "fill" })
      if (on && wide && e.readyState !== 1) pen.drawImage(e, (90 - wide * much) / 2, (e.back.height - tall * much) / 2, wide * much, tall * much)
    }
    return graded ? e.pane : e
  }
  function run(e, c, track, at, on) {
    const from = m.sourceAt(c, at - c.start), want = c.still ?? (c.reverse ? c.out - (from - c.in) : from), pace = m.speedNow(c, at - c.start), moving = playing && on && !c.reverse && c.still === undefined
    if (Math.abs(e.currentTime - want) > (moving ? 0.25 : 0.02) && !(e.seeking && !moving)) e.currentTime = want
    if (Math.abs(e.playbackRate - pace) > 0.02) e.playbackRate = Math.min(16, Math.max(0.1, pace))
    e.preservesPitch = !c.pitched
    const fade = Math.min(1, c.fadeIn ? (at - c.start) / c.fadeIn : 1, c.fadeOut ? (m.end(c) - at) / c.fadeOut : 1)
    const loud = Math.max(0, m.valueAt(c, "volume", at) * fade)
    if (e.wired || playing && wants(c)) { e.wired = true; e.volume = 1; tune(e, c, loud) } else e.volume = Math.min(1, loud)
    e.muted = !!track.muted || !!c.reverse
    if (moving && e.paused) e.play().catch(() => {})
    if (!moving && !e.paused) e.pause()
  }

  const near = (at, skip = []) => snapping ? m.snap(at, [0, t, ...p.marks, ...all().filter(c => !skip.includes(c.id)).flatMap(c => [c.start, m.end(c)])], 8 / zoom) : at
  const timeAt = e => Math.max(0, (e.clientX - lanes.getBoundingClientRect().left) / zoom)
  function follow(moving, done) {
    const stop = e => { removeEventListener("pointermove", moving); removeEventListener("pointerup", stop); removeEventListener("pointercancel", stop); done?.(e) }
    addEventListener("pointermove", moving)
    addEventListener("pointerup", stop)
    addEventListener("pointercancel", stop)
  }
  function grab(e, c, track, box) {
    if (e.button) return
    e.stopPropagation()
    if (tool === "split") return change(() => { m.split(p, near(timeAt(e)), [c.id]) })
    const mates = c.group ? all().filter(o => o.group === c.group).map(o => o.id) : [c.id]
    if (e.shiftKey || e.ctrlKey) picked = picked.includes(c.id) ? picked.filter(i => i !== c.id) : [...new Set([...picked, ...mates])]
    else if (!picked.includes(c.id)) { picked = mates; side = 0 }
    const edge = e.target.dataset.edge, x0 = e.clientX, y0 = e.clientY
    mark()
    if (track.locked) return
    if (edge) {
      const was = JSON.stringify(p)
      let last
      return follow(ev => { p = Object.assign(JSON.parse(was), { media: p.media }); last = near(timeAt(ev), [c.id]); m.trim(p, c.id, edge, last); drawTime(); paint() },
        () => { p = Object.assign(JSON.parse(was), { media: p.media }); if (last !== undefined) change(() => m.trim(p, c.id, edge, last)) })
    }
    let landed
    follow(ev => {
      if (!landed && Math.hypot(ev.clientX - x0, ev.clientY - y0) < 4) return
      const by = (ev.clientX - x0) / zoom, left = near(c.start + by, picked), right = near(m.end(c) + by, picked) - m.length(c)
      const start = Math.max(0, Math.abs(left - c.start - by) > 1e-6 ? left : right)
      box.classList.add("dragging")
      box.style.transform = `translate(${(start - c.start) * zoom}px, ${ev.clientY - y0}px)`
      const lane = [...lanes.querySelectorAll(".lane")].find(l => { const r = l.getBoundingClientRect(); return ev.clientY >= r.top && ev.clientY < r.bottom })
      landed = { start, to: p.tracks.find(k => k.id === lane?.dataset.id && HOLDS[k.kind] === HOLDS[track.kind] && !k.locked), up: !lane && ev.clientY < lanes.querySelector(".lane").getBoundingClientRect().top }
    }, () => {
      if (!landed) return inspect2()
      const group = selected().filter(o => o !== c), by = landed.start - c.start
      change(() => {
        if (landed.up && track.kind === "main") { track.clips = track.clips.filter(k => k !== c); m.pack(p, track); c.start = landed.start; return add("overlay", c) }
        m.move(p, c.id, (landed.to ?? track).id, landed.start)
        for (const o of group) { const k = m.find(p, o.id).track; if (k.kind !== "main" && !k.locked) m.move(p, o.id, k.id, o.start + by) }
      })
    })
  }

  const cut = (label, name, act, more = {}) => h("button", { type: "button", title: label, ariaLabel: label, onclick: act, ...more }, icon(name))
  const toggle = (label, name, on, act) => cut(label, name, act, { ariaPressed: String(on) })
  const aim = () => {
    const under = c => c.start < t && t < m.end(c), chosen = selected().filter(under)
    return (chosen.length ? chosen : p.tracks.find(k => k.kind === "main").clips.filter(under)).map(c => c.id).concat("none")
  }
  const need = act => () => selected().length ? change(() => selected().forEach(act)) : notice("Select a clip on the timeline first")
  const erase = () => picked.length && change(() => { m.remove(p, picked); picked = [] })
  const hold = () => { held = structuredClone(selected()).map(c => ({ c, kind: m.find(p, c.id).track.kind })) }
  const paste = (at = t) => held.length && change(() => { const first = Math.min(...held.map(x => x.c.start)); const made = held.map(({ c, kind }) => add(kind, { ...structuredClone(c), id: m.newId(), start: at + c.start - first }).id); picked = made })
  function freeze() {
    const c = selected().find(c => c.type === "video" && t > c.start && t < m.end(c)) ?? p.tracks.find(k => k.kind === "main").clips.find(c => c.type === "video" && t > c.start && t < m.end(c))
    if (!c) return notice("Put the playhead on a video first")
    change(() => { const { track } = m.find(p, c.id), still = m.sourceAt(c, t - c.start); m.split(p, t, [c.id]); const id = m.newId(); track.clips.push({ ...structuredClone(c), id, start: t, in: 0, out: 3, speed: 1, curve: null, still, max: 1e6, keys: {}, transition: null }); m.move(p, id, track.id, t + 0.001); picked = [id] })
  }
  async function speak() {
    if (recorder) return recorder.stop()
    try {
      const mic = await navigator.mediaDevices.getUserMedia({ audio: true }), parts = [], began = performance.now(), start = t
      recorder = new MediaRecorder(mic)
      recorder.ondataavailable = e => parts.push(e.data)
      recorder.onstop = () => {
        mic.getTracks().forEach(k => k.stop())
        const x = { id: m.newId(), kind: "audio", name: `Voiceover ${p.media.filter(o => o.voice).length + 1}`, voice: true, local: true, max: (performance.now() - began) / 1000, src: URL.createObjectURL(new Blob(parts)) }
        recorder = null
        play(false)
        p.media.push(x)
        change(() => add("audio", clipOf(x, start)))
      }
      recorder.start()
      play(true)
      drawTools()
    } catch { recorder = null; notice("The browser has no access to a microphone") }
  }
  const fit = () => { zoom = Math.min(200, Math.max(2, (roll.clientWidth - 60) / Math.max(m.duration(p), 5))); drawTime(); drawTools() }
  const zoomTo = v => { const middle = t * zoom - roll.scrollLeft; zoom = Math.min(300, Math.max(2, v)); drawTime(); roll.scrollLeft = t * zoom - middle; drawTools() }

  function drawTools() {
    const gap = () => h("i", { className: "gap" })
    put(tools, toggle("Select tool (A)", "select", tool === "select", () => { tool = "select"; drawTools() }), toggle("Split tool (B)", "blade", tool === "split", () => { tool = "split"; drawTools() }), gap(),
      cut("Undo (Ctrl+Z)", "undo", () => step(true), { disabled: !undo.length }), cut("Redo (Ctrl+Shift+Z)", "redo", () => step(false), { disabled: !redo.length }), gap(),
      cut("Split at the playhead (Ctrl+B)", "split", () => change(() => m.split(p, t, aim()))), cut("Delete left of the playhead (Q)", "left", () => change(() => m.cutSide(p, t, "left", aim()))), cut("Delete right of the playhead (W)", "right", () => change(() => m.cutSide(p, t, "right", aim()))),
      cut("Delete (Del)", "bin", erase), cut("Crop", "crop", need(c => { c.crop ??= { top: 0, right: 0, bottom: 0, left: 0 }; side = 0 })),
      cut("More tools", "more", e => pull(e.currentTarget.getBoundingClientRect(), item("Freeze this frame", freeze), item("Reverse", need(c => c.reverse = !c.reverse)), item("Mirror", need(c => c.mirror = !c.mirror)), item("Turn by 90 degrees", need(c => c.rot = (c.rot + 90) % 360)), h("hr"), item("Add a marker", () => change(() => p.marks.push(t))), item("Cut every silent gap", closeGaps))), h("i", { className: "push" }),
      cut(recorder ? "Stop recording" : "Record a voiceover", "mic", speak, { className: recorder ? "rec" : "" }), gap(), toggle("Main track magnet (P)", "magnet", p.magnet, () => change(() => { p.magnet = !p.magnet; m.pack(p, p.tracks.find(k => k.kind === "main")) })),
      toggle("Snapping (N)", "snap", snapping, () => { snapping = !snapping; drawTools() }), toggle("Linkage: words and overlays follow the main track (~)", "link", linkage, () => { linkage = !linkage; drawTools() }), toggle("Preview while hovering (S)", "axis", skim, () => { skim = !skim; drawTools() }), gap(),
      cut("Fit the timeline (Shift+Z)", "fit", fit), h("input", { type: "range", min: 0, max: 100, value: Math.log(zoom / 2) / Math.log(150) * 100, ariaLabel: "Timeline zoom", oninput: e => zoomTo(2 * 150 ** (e.target.value / 100)) }))
  }

  function drawTime() {
    const long = m.duration(p), width = Math.max(long * zoom + 400, roll.clientWidth), every = [0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300].find(v => v * zoom >= 64) ?? 600
    const ruler = h("div", { className: "ruler", onpointerdown: e => { go(near(timeAt(e))); follow(ev => go(near(timeAt(ev)))) } }, Array.from({ length: Math.ceil(Math.min(width, 40000) / zoom / every) }, (_, i) => h("span", { style: { left: `${i * every * zoom}px` } }, every < 1 ? `${(i * every).toFixed(1)}` : clock(i * every))),
      p.marks.map((at, i) => h("button", { type: "button", className: "flag", title: "Marker, click to remove", style: { left: `${at * zoom}px` }, onpointerdown: e => e.stopPropagation(), onclick: () => change(() => p.marks.splice(i, 1)) })))
    lanes.style.width = `${width}px`
    put(lanes, ruler, p.tracks.map(track => h("div", { className: `lane ${track.kind}${track.hidden ? " off" : ""}${track.locked ? " locked" : ""}`, data: { id: track.id } }, track.clips.map(c => block(c, track)),
      track.kind === "main" && !track.clips.length && h("p", {}, "Drag clips here, or press + on one above"))), h("div", { className: "needle", style: { left: `${t * zoom}px` }, onpointerdown: e => { e.stopPropagation(); follow(ev => go(near(timeAt(ev)))) } }))
    put(heads, h("div", { className: "corner" }), p.tracks.map(track => h("div", { className: `hd ${track.kind}` }, icon({ main: "Media", overlay: "Media", text: "Text", audio: "Audio" }[track.kind]),
      cut(track.locked ? "Unlock track" : "Lock track", track.locked ? "lock" : "open", () => change(() => track.locked = !track.locked), { ariaPressed: String(!!track.locked) }),
      track.kind !== "audio" ? cut(track.hidden ? "Show track" : "Hide track", track.hidden ? "shut" : "eye", () => change(() => track.hidden = !track.hidden), { ariaPressed: String(!!track.hidden) }) : h("i"),
      track.kind !== "text" ? cut(track.muted ? "Unmute track" : "Mute track", track.muted ? "mute" : "loud", () => change(() => track.muted = !track.muted), { ariaPressed: String(!!track.muted) }) : h("i"))))
  }
  function block(c, track) {
    const x = mediaOf(c), wide = Math.max(m.length(c) * zoom, 4), look = h("canvas"), name = c.type === "text" ? c.text : c.type === "adjust" ? "Adjustment" : x?.name ?? "Missing file"
    const box = h("div", { className: `clip ${c.type}${picked.includes(c.id) ? " on" : ""}${x && !x.src ? " missing" : ""}`, data: { id: c.id }, tabIndex: 0, ariaLabel: `${name}, ${clock(c.start)}`, title: name, style: { left: `${c.start * zoom}px`, width: `${wide}px` }, onkeydown: e => { if (e.key === "Enter") { picked = [c.id]; draw() } } },
      x && look, h("b", {}, c.still !== undefined ? "Frozen, " : "", c.curve ? "Speed curve, " : c.speed !== 1 ? `${+c.speed.toFixed(2)}x, ` : "", name), c.transition && h("em", { title: "Transition" }), Object.values(c.keys ?? {}).flat().map(([at]) => h("u", { style: { left: `${at * zoom}px` } })), h("i", { data: { edge: "left" } }), h("i", { data: { edge: "right" } }))
    box.onpointerdown = e => grab(e, c, track, box)
    box.oncontextmenu = e => { e.preventDefault(); if (!picked.includes(c.id)) picked = [c.id]; mark(); context(e, c, track) }
    if (x?.src) film(look, c, x, wide)
    return box
  }
  function film(look, c, x, wide) {
    const w = look.width = Math.min(Math.ceil(wide), 12000), pen = look.getContext("2d"), when = px => { const v = m.sourceAt(c, px / zoom); return c.still ?? (c.reverse ? c.out - (v - c.in) : v) }, high = look.height = c.type === "audio" ? 34 : 58, sound = c.type === "audio" ? 34 : 14
    if (c.type === "video") {
      const seen = strip(x, again)
      if (seen.length) for (let px = 0; px < w; px += seen[0].picture.width) pen.drawImage(seen.reduce((a, b) => Math.abs(b.at - when(px)) < Math.abs(a.at - when(px)) ? b : a).picture, px, 0, seen[0].picture.width, 44)
    }
    const line = c.type !== "image" && wave(x, again)
    if (!line) return
    pen.fillStyle = c.type === "audio" ? "#d7f5dd" : "#9fe0af"
    for (let px = 0; px < w; px += 2) { const v = (line[Math.floor(when(px) * 40)] ?? 0) * (sound - 3); pen.fillRect(px, high - v - 1, 1.4, v + 1) }
  }
  function mark() {
    lanes.querySelectorAll(".clip").forEach(e => e.classList.toggle("on", picked.includes(e.dataset.id)))
    drawInspector()
    paint()
  }
  const inspect2 = () => drawInspector()

  function drawUnder() {
    put(under, h("span", { className: "num" }, h("b", { className: "now" }, timecode(t)), ` / ${timecode(m.duration(p))}`), cut(playing ? "Pause (Space)" : "Play (Space)", playing ? "pause" : "play", () => play(), { className: "go" }),
      h("span", {}, select(Object.keys(RATIOS), p.ratio, v => change(() => p.ratio = v), { ariaLabel: "Shape of the video" }), cut(p.cover === undefined ? "Use this frame as the cover" : `Cover is the frame at ${clock(p.cover)}. Use this one instead`, "cover", () => { change(() => p.cover = t); notice("This frame is the cover") }, { ariaPressed: String(p.cover !== undefined) }), cut("Full screen", "full", () => stageBox.requestFullscreen())))
  }

  function drawBin() {
    const seenIn = x => x.kind === "video" && x.src ? h("video", { src: `${x.src}#t=1`, muted: true, preload: "metadata" }) : x.kind === "image" && x.src ? h("img", { src: x.src, alt: "" }) : h("span", { className: "ph" }, icon(x.kind === "audio" ? "Audio" : "Media"))
    const tile = x => h("div", { className: "item", draggable: !!x.src, ondragstart: () => dragged = x, ondragend: () => dragged = null }, seenIn(x), h("span", {}, x.src ? x.name : `${x.name}: choose it again`), h("small", {}, x.max < 1e5 ? clock(x.max) : ""), button(x.src ? "+" : "…", () => use(x), { ariaLabel: x.src ? `Add ${x.name}` : `Find ${x.name}` }))
    const card = (name, act, inner) => h("button", { type: "button", className: "card", onclick: act }, inner, h("span", {}, name))
    const setAll = (prop, v) => selected().some(c => c.type !== "audio") ? change(() => selected().forEach(c => c[prop] = v)) : notice("Select a clip on the timeline first")
    const cap = p.tracks.find(k => k.clips.length && k.clips.every(c => c.caption))
    const bodies = {
      Media: () => [h("div", { className: "bar" }, button("Import", () => importer.click())), p.media.some(x => x.kind !== "audio") && h("div", { className: "grid" }, p.media.filter(x => x.kind !== "audio").map(tile)),
        runs.length > 0 && [h("h3", {}, "From your clips"), h("div", { className: "grid" }, runs.flatMap(r => r.videos.map(v => h("div", { className: "item" }, h("img", { src: `/run/${r.name}/05_post/${v.name}/${v.posts[0].file}-cover.jpg`, alt: "", loading: "lazy" }), h("span", {}, `${r.name.slice(11)}${r.shape === "reel" ? "" : ` ${v.name}`}`), h("small", {}, clock(v.seconds)),
          button("+", async () => use(await engine(r, v)), { ariaLabel: `Add ${r.name} ${v.name}` })))))]],
      Audio: () => [h("div", { className: "bar" }, button("Import", () => importer.click()), button(recorder ? "Stop recording" : "Record", speak)), p.media.some(x => x.kind === "audio") && h("div", { className: "list" }, p.media.filter(x => x.kind === "audio" && !x.fx).map(tile)), h("h3", {}, "Sound effects"),
        h("div", { className: "list" }, sounds.map(x => h("div", { className: "item" }, cut(`Hear ${x.name}`, "play", () => new Audio(x.src).play()), h("span", {}, x.name), h("small", {}, `${x.max.toFixed(1)} s`), button("+", () => { let own = p.media.find(o => o.fx === x.name); if (!own) p.media.push(own = { id: m.newId(), kind: "audio", name: x.name, fx: x.name, src: x.src, max: x.max }); use(own) }, { ariaLabel: `Add ${x.name}` })))),
        button("Mark the beats", findBeats), h("p", {}, "Trending music has to be added inside each app, where it is licensed.")],
      Text: () => h("div", { className: "cards" }, Object.entries(TEXTS).map(([name, l]) => card(name, () => { change(() => add("text", wordsOf("Your text", name, t, 3, -200))); side = 0 }, h("b", { className: "sampletext", style: { font: `${l.weight} 15px "${l.font}"`, "font-stretch": l.wide ? "135%" : "100%", color: l.color, background: l.box ?? "none", "-webkit-text-stroke": l.outline ? "3px #000" : "0", "paint-order": "stroke fill", "text-shadow": l.shadow ? "0 1px 3px #000" : "none" } }, "Your text")))),
      Captions: () => cap ? [h("div", { className: "bar" }, field("Style for all", select(Object.keys(TEXTS), "", v => change(() => cap.clips.forEach(c => c.look = structuredClone(TEXTS[v]))))), button("Save as SRT", () => save(`${p.name}.srt`, srt()))),
        h("p", {}, "Edit the video by its words. Scissors cut a line out of the video as well."), h("ol", { className: "script" }, cap.clips.map(c => h("li", { data: { from: c.start } }, button(clock(c.start), () => { picked = [c.id]; go(c.start + 0.01); mark() }), h("input", { value: c.text, ariaLabel: `Caption at ${clock(c.start)}`, onchange: e => change(() => c.text = e.target.value) }),
          cut("Cut this line out of the video", "blade", () => change(() => { const a = c.start, b = m.end(c), track = p.tracks.find(k => k.kind === "main"); m.split(p, a, track.clips.map(k => k.id)); m.split(p, b, track.clips.map(k => k.id)); picked = []; m.remove(p, [c.id, ...track.clips.filter(k => k.start >= a - 0.01 && m.end(k) <= b + 0.01).map(k => k.id)]) })))))]
        : [h("div", { className: "bar" }, button("Import SRT", () => importer.click())), p.media.some(x => x.words) ? h("div", {}, button("Add the captions of your clip", async () => { const c = all().find(c => mediaOf(c)?.words), lines = await engineWords(mediaOf(c ?? { media: p.media.find(x => x.words).id }), (c?.start ?? 0) - (c?.in ?? 0)); change(() => lay(lines)) })) : null, h("p", {}, "Videos made in Clip already come with captions. Captions for imported files are not connected yet.")],
      Stickers: () => h("div", { className: "cards emoji" }, EMOJI.map(v => h("button", { type: "button", className: "card", ariaLabel: `Add ${v}`, onclick: () => change(() => add("text", wordsOf(v, { ...TEXTS.Plain, size: 220 }, t, 3))) }, v))),
      Effects: () => [h("p", {}, "Applies to the selected clip."), h("div", { className: "cards" }, Object.entries(EFFECTS).map(([name, v]) => card(name, () => setAll("effect", v))))],
      Transitions: () => [h("p", {}, "Select a clip on the main track. The transition goes at its start."), h("div", { className: "cards" }, Object.entries(CUTS).map(([name, v]) => card(name, () => { const c = selected()[0], track = c && m.find(p, c.id).track; if (track?.kind !== "main" || !track.clips.indexOf(c)) return notice("Select a clip on the main track that has another one before it"); change(() => c.transition = v ? { kind: v, long: 0.5 } : null) })))],
      Filters: () => [h("p", {}, "Applies to the selected clip."), h("div", { className: "cards" }, Object.entries(FILTERS).map(([name, v]) => card(name, () => setAll("filter", name), h("i", { className: "swatch", style: { filter: v || "none" } }))))],
      Templates: () => [h("p", {}, "Sets cuts, colour, movement and caption style for the whole edit. You can undo it."), h("div", { className: "list" }, Object.entries(RECIPES).map(([name, r]) => h("button", { type: "button", className: "recipe", onclick: () => recipe(name, r) }, h("b", {}, name), h("span", {}, r.say))))],
      Adjust: () => [h("div", { className: "bar" }, button("Add an adjustment layer", () => { change(() => add("overlay", { ...structuredClone(base), id: m.newId(), type: "adjust", start: t, in: 0, out: 5, max: 1e6 })); side = 0 }), button("Import a LUT", () => importer.click())), h("p", {}, "A layer changes everything under it for as long as it lasts. The sliders below change every clip at once."), ["brightness", "contrast", "saturation", "warmth"].map(k => slider(k.replace(/^./, c => c.toUpperCase()), p.adjust?.[k] ?? 0, -100, 100, 1, v => { p.adjust = { ...p.adjust, [k]: v }; all().filter(c => c.type === "video" || c.type === "image").forEach(c => c.adjust = { ...c.adjust, [k]: v }); paint() }, () => { store(); drawInspector() }))],
    }
    put(bin, h("div", { className: "etabs" }, TABS.map(name => h("button", { type: "button", ariaPressed: String(name === tab), onclick: () => { tab = name; drawBin() } }, icon(name), name))), h("div", { className: "ebody" }, bodies[tab]()))
  }
  const srt = () => m.toSrt((p.tracks.find(k => k.clips.length && k.clips.every(c => c.caption))?.clips ?? []).map(c => ({ from: c.start, to: m.end(c), text: c.text })))

  function drawInspector() {
    const chosen = selected(), c = chosen[0]
    if (!c) return put(inspector, h("h2", {}, "Project"), h("div", { className: "ebody" }, field("Shape", select(Object.keys(RATIOS), p.ratio, v => change(() => p.ratio = v))), field("Behind the video", select([["", "A colour"], ["blur", "The video, blurred"]], p.fill ?? "", v => change(() => p.fill = v))), !p.fill && field("Colour", h("input", { type: "color", value: p.back, onchange: e => change(() => p.back = e.target.value) })),
      h("p", {}, "Select a clip on the timeline to change it. Right-click a clip for more."), later()))
    let was = JSON.stringify(p)
    const pins = linkage && p.magnet ? m.pin(p) : [], paced = () => { m.repin(p, pins, picked); done(); drawInspector() }
    const live = act => v => { chosen.filter(o => o.type === c.type).forEach(o => act(o, v)); paint() }
    const done = () => { const now = JSON.stringify(p); if (now === was) return; undo.push(was); redo = []; was = now; store(); drawTime(); drawTools() }
    const setKey = (o, prop, v) => {
      if (!o.keys[prop]?.length) return o[prop] = v
      const at = Math.round((t - o.start) * 100) / 100, known = o.keys[prop].find(([k]) => Math.abs(k - at) < 0.04)
      known ? known[1] = v : o.keys[prop].push([at, v])
      o.keys[prop].sort((a, b) => a[0] - b[0])
    }
    const diamond = prop => { const at = t - c.start, here = c.keys[prop]?.findIndex(([k]) => Math.abs(k - at) < 0.04) ?? -1; return cut(here >= 0 ? "Remove this keyframe" : "Add a keyframe here", "key", () => change(() => { if (here >= 0) c.keys[prop].splice(here, 1); else if (t >= c.start && t <= m.end(c)) { const v = m.valueAt(c, prop, t); (c.keys[prop] ??= []).push([Math.round(at * 100) / 100, v]); c.keys[prop].sort((a, b) => a[0] - b[0]) } }), { className: "key", ariaPressed: String(here >= 0) }) }
    const keyed = (label, prop, low, high, stepBy, by = 1) => slider(label, m.valueAt(c, prop, t) * by, low, high, stepBy, live((o, v) => setKey(o, prop, v / by)), () => { done(); drawInspector() }, diamond(prop))
    const [w, high] = size(), x = mediaOf(c)
    const place = () => [chosen.length > 1 && chosen.every(o => o.type !== "audio") && h("fieldset", { className: "tiles" }, h("legend", {}, "Arrange these on the screen"), Object.keys(SPLITS).map(n => button(n, () => arrange(n)))), keyed("Size", "scale", 10, 400, 1, 100), keyed("Across", "x", -w, w, 1), keyed("Down", "y", -high, high, 1), keyed("Turn", "rot", -180, 180, 1), keyed("Opacity", "opacity", 0, 100, 1, 100),
      h("fieldset", { className: "tiles even" }, h("legend", {}, "Align"), [["Left", -1, 0], ["Middle", 0, 0], ["Right", 1, 0], ["Top", 0, -1], ["Bottom", 0, 1]].map(([n, a, b]) => button(n, () => align(c, a, b)))),
      h("div", { className: "irow wrap" },
        field("Movement", select(Object.entries(EASES).map(([n, v]) => [v, n]), c.ease ?? "linear", v => change(() => c.ease = v))), c.type !== "text" && field("Blend", select(Object.entries(BLENDS).map(([n, v]) => [v, n]), c.blend ?? "normal", v => change(() => c.blend = v))), x?.width > 0 && button("Fill the frame", () => change(() => { const a = x.width / x.height, b = w / high; c.scale = Math.max(a / b, b / a); c.x = c.y = 0 })), button("Reset", () => change(() => Object.assign(c, structuredClone(base), { speed: c.speed, volume: c.volume, crop: null, mirror: false, mask: null, blend: null }))))]
    const cropping = () => c.crop && [h("h3", {}, "Crop"), ["top", "right", "bottom", "left"].map(k => slider(k.replace(/^./, v => v.toUpperCase()), c.crop[k], 0, 49, 1, live((o, v) => (o.crop ??= { top: 0, right: 0, bottom: 0, left: 0 })[k] = v), done))]
    const masking = () => [swatches("Mask", MASKS, c.mask?.shape, v => change(() => c.mask = MASKS[v] ? { x: 0, y: 0, w: 60, h: 40, rot: 0, feather: 0, ...c.mask, shape: MASKS[v] } : null)), c.mask && [["Across", "x", -60, 60], ["Down", "y", -60, 60], ["Width", "w", 2, 200], ["Height", "h", 2, 200], ["Turn", "rot", -180, 180], ["Soft edge", "feather", 0, 100]].map(([label, k, low, top]) => slider(label, c.mask[k], low, top, 1, live((o, v) => { if (o.mask) o.mask[k] = v }), done)), c.mask && h("label", {}, h("input", { type: "checkbox", checked: !!c.mask.invert, onchange: () => change(() => c.mask.invert = !c.mask.invert) }), " Show what is outside")]
    const graded = act => live((o, v) => { o.grade = { ...o.grade }; act(o.grade, v) })
    const keying = () => [h("label", {}, h("input", { type: "checkbox", checked: !!c.grade?.key, onchange: e => change(() => { c.grade = { ...c.grade, key: e.target.checked ? { color: "#00c040", reach: 34, soft: 12 } : undefined } }) }), " Remove a green or blue screen"), c.grade?.key && [field("Screen colour", h("input", { type: "color", value: c.grade.key.color, oninput: e => graded((g, v) => g.key = { ...g.key, color: v })(e.target.value), onchange: done })), slider("Strength", c.grade.key.reach, 1, 100, 1, graded((g, v) => g.key = { ...g.key, reach: v }), done), slider("Soft edge", c.grade.key.soft, 0, 60, 1, graded((g, v) => g.key = { ...g.key, soft: v }), done)], masking(), later()]
    const speed = () => [swatches("Curve", PACES, Object.keys(PACES).find(n => JSON.stringify(PACES[n]) === JSON.stringify(c.curve)) ?? "", v => change(() => { c.curve = structuredClone(PACES[v]); m.pack(p, m.find(p, c.id).track) })), c.curve && curve(c.curve, { low: 0.1, top: 8, log: true, label: "Speed over the clip", live: v => { c.curve = v; m.pack(p, m.find(p, c.id).track); drawTime(); paint() }, done: paced }), !c.curve && slider("Speed", c.speed, 0.1, 8, 0.05, live((o, v) => { if (o.still === undefined && v >= 0.1) o.speed = v }), () => { m.pack(p, m.find(p, c.id).track); paced() }), h("div", { className: "tiles even" }, [0.5, 1, 1.5, 2, 3].map(v => button(`${v}x`, () => change(() => { c.curve = null; c.speed = v; m.pack(p, m.find(p, c.id).track) })))), h("label", {}, h("input", { type: "checkbox", checked: !c.pitched, onchange: () => change(() => c.pitched = !c.pitched) }), " Keep voices at their own pitch"), h("p", {}, `Lasts ${m.length(c).toFixed(1)} s`)]
    const loud = () => [keyed("Volume", "volume", 0, 300, 1, 100), slider("Fade in", c.fadeIn ?? 0, 0, 5, 0.1, live((o, v) => o.fadeIn = v), done), slider("Fade out", c.fadeOut ?? 0, 0, 5, 0.1, live((o, v) => o.fadeOut = v), done), slider("Left or right", c.pan ?? 0, -100, 100, 1, live((o, v) => o.pan = v), done), h("div", { className: "irow wrap" }, button("Even out loudness", level), c.type === "audio" && button("Lower it under speech", duck)), [["clearer", "Clearer voice"], ["rumble", "Cut rumble and hiss"]].map(([k, label]) => h("label", {}, h("input", { type: "checkbox", checked: !!c[k], onchange: () => change(() => c[k] = !c[k]) }), ` ${label}`)), swatches("Voice", VOICES, c.voice, v => change(() => c.voice = VOICES[v]))]
    const moves = () => [swatches("Coming in", MOVES, c.come, v => change(() => c.come = MOVES[v])), c.come && c.come !== "type" && slider("Takes", c.comeFor ?? 0.4, 0.1, 3, 0.1, live((o, v) => o.comeFor = v), done), swatches("Going out", Object.fromEntries(Object.entries(MOVES).filter(([, v]) => v !== "type")), c.go, v => change(() => c.go = MOVES[v])), c.go && slider("Takes", c.goFor ?? 0.4, 0.1, 3, 0.1, live((o, v) => o.goFor = v), done), swatches("While it plays", EFFECTS, c.effect, v => change(() => c.effect = EFFECTS[v])),
      c.transition && slider("Transition", c.transition.long, 0.1, 2, 0.1, live((o, v) => { if (o.transition) o.transition.long = v }), done)]
    const toned = () => TONES.map(k => slider(k.replace(/^./, v => v.toUpperCase()), c.grade?.[k] ?? 0, ["fade", "sharpen", "vignette", "grain"].includes(k) ? 0 : -100, 100, 1, graded((g, v) => g[k] = v), done))
    const fine = () => c.type === "adjust" || c.type === "text" ? null : [toned(), h("h3", {}, "Curves"), h("div", { className: "tiles" }, [["all", "All"], ["red", "Red"], ["green", "Green"], ["blue", "Blue"]].map(([k, n]) => button(n, () => { line = k; drawInspector() }, { ariaPressed: String(line === k) }))), curve(c.grade?.curves?.[line] ?? [[0, 0], [1, 1]], { low: 0, top: 1, grow: true, label: `${line} curve`, live: v => { c.grade = { ...c.grade, curves: { ...c.grade?.curves, [line]: v } }; paint() }, done }),
      h("h3", {}, "Colour wheels"), h("div", { className: "irow wrap" }, [["lift", "Dark"], ["gamma", "Middle"], ["gain", "Bright"]].map(([k, n]) => field(n, h("input", { type: "color", value: `#${(c.grade?.[k] ?? [128, 128, 128]).map(v => v.toString(16).padStart(2, "0")).join("")}`, oninput: e => graded((g, v) => g[k] = [1, 3, 5].map(i => parseInt(v.slice(i, i + 2), 16)))(e.target.value), onchange: done })))), h("p", {}, "Grey changes nothing."),
      h("h3", {}, "One colour at a time"), h("div", { className: "tiles" }, Object.keys(HUES).map(n => button(n, () => { hue = n; drawInspector() }, { ariaPressed: String(hue === n) }))), ["Hue", "Strength", "Light"].map((n, i) => slider(n, c.grade?.hsl?.[hue]?.[i] ?? 0, -100, 100, 1, graded((g, v) => { const was = [...g.hsl?.[hue] ?? [0, 0, 0]]; was[i] = v; g.hsl = { ...g.hsl, [hue]: was } }), done)),
      h("h3", {}, "Look file (LUT)"), c.grade?.lut ? [h("p", {}, c.grade.lut.name), slider("Strength", c.grade.lut.amount, 0, 100, 1, graded((g, v) => g.lut = { ...g.lut, amount: v }), done), button("Remove it", () => change(() => { c.grade = { ...c.grade, lut: undefined } }))] : button("Import a .cube file", () => importer.click()), button("Reset all colour", () => change(() => { c.grade = null; c.adjust = null; c.filter = null }))]
    const colour = () => [swatches("Filter", FILTERS, c.filter, v => change(() => c.filter = v)), c.filter && c.filter !== "None" && [slider("Strength", c.filterBy ?? 100, 0, 100, 1, live((o, v) => o.filterBy = v), done), button("Use this filter on every clip", () => change(() => all().filter(o => o.type === "video" || o.type === "image").forEach(o => Object.assign(o, { filter: c.filter, filterBy: c.filterBy }))))], ["brightness", "contrast", "saturation", "warmth"].map(k => slider(k.replace(/^./, v => v.toUpperCase()), c.adjust?.[k] ?? 0, -100, 100, 1, live((o, v) => o.adjust = { ...o.adjust, [k]: v }), done)), slider("Blur", c.adjust?.blur ?? 0, 0, 60, 1, live((o, v) => o.adjust = { ...o.adjust, blur: v }), done), fine()]
    const together = c.caption ? m.find(p, c.id)?.track.clips ?? chosen : chosen, dressed = act => v => { together.forEach(o => o.look && act(o.look, v)); paint() }, faced = v => { dressed((l, f) => Object.assign(l, { font: f, weight: f.startsWith("own ") ? 700 : l.weight }))(v); done() }
    const words = () => [field("Words", h("textarea", { rows: 3, value: c.text, oninput: e => { c.text = e.target.value; paint() }, onchange: done })), field("Style", select([["", "Choose a style"], ...Object.keys(TEXTS)], "", v => v && change(() => chosen.forEach(o => { if (o.look) o.look = structuredClone(TEXTS[v]) })))),
      field("Font", h("div", { className: "bar" }, select([...new Set([...Object.values(TEXTS).map(l => l.font), c.look.font])].filter(f => !f.startsWith("own ")).map(f => [f, f]).concat(mine.map(n => [own(n), n.replace(/\.\w+$/, "")])), c.look.font, faced), button("Add a font", () => addFont(name => { mine = [...new Set([...mine, name])].sort(); faced(own(name)); drawInspector() })))),
      slider("Letters", c.look.size, 20, 300, 1, live((o, v) => o.look.size = v), done), h("div", { className: "irow wrap" }, field("Colour", h("input", { type: "color", value: c.look.color, oninput: e => live((o, v) => o.look.color = v)(e.target.value), onchange: done })), button([h("i", { className: "chip", style: { background: c.look.box ?? "transparent" } }), "Background"], e => pull(e.currentTarget.getBoundingClientRect(), wheel(c.look.box ?? "#ffe14a", dressed((l, v) => { l.box = v; delete l.outline; if (/^#(0{6}|f{6})$/i.test(l.color)) l.color = readable(v) }), () => { done(); drawInspector() }), item("No background", () => { dressed(l => { delete l.box; if (l.color === "#000000") Object.assign(l, { color: "#ffffff", outline: 9 }) })(); done(); drawInspector() })))), h("div", { className: "tiles" }, [["Bold", () => c.look.weight > 600, () => c.look.weight = c.look.weight > 600 ? 400 : 800], ["Italic", () => c.look.italic, () => c.look.italic = !c.look.italic], ["Underline", () => c.look.under, () => c.look.under = !c.look.under], ["Shadow", () => c.look.shadow, () => c.look.shadow = !c.look.shadow], ["Glow", () => c.look.neon, () => c.look.neon = c.look.neon ? null : "#ff3df2"], ["Light up the word being said", () => c.look.glow, () => { const on = c.look.glow ? null : "#ffe14a"; (c.caption ? m.find(p, c.id).track.clips : [c]).forEach(o => o.look.glow = on) }]].map(([n, on, act]) => button(n, () => change(act), { ariaPressed: String(!!on()) }))),
      field("Line up", select(["left", "center", "right"].map(v => [v, { left: "Left", center: "Middle", right: "Right" }[v]]), c.look.align ?? "center", v => change(() => c.look.align = v))), slider("Outline", c.look.outline ?? 0, 0, 30, 1, live((o, v) => o.look.outline = v), done), h("div", { className: "irow wrap" }, field("Outline colour", h("input", { type: "color", value: c.look.edge ?? "#000000", oninput: e => live((o, v) => o.look.edge = v)(e.target.value), onchange: done })), c.look.neon && field("Glow colour", h("input", { type: "color", value: c.look.neon, oninput: e => live((o, v) => o.look.neon = v)(e.target.value), onchange: done }))), slider("Spacing", c.look.space ?? 0, -10, 60, 1, live((o, v) => o.look.space = v), done), slider("Lines", c.look.lead ?? 1.22, 0.8, 2.5, 0.05, live((o, v) => o.look.lead = v), done), slider("Bend", c.look.bend ?? 0, -100, 100, 1, live((o, v) => o.look.bend = v), done)]
    const parts = c.type === "text" ? { Text: words, Position: place, Motion: moves } : c.type === "audio" ? { Audio: loud, Speed: speed } : c.type === "adjust" ? { Layer: () => [keyed("Opacity", "opacity", 0, 100, 1, 100), colour()], Mask: masking } : { Video: () => [place(), cropping()], Cutout: keying, ...c.type === "video" && { Audio: loud, Speed: speed }, Motion: moves, Adjust: colour }
    const names = Object.keys(parts)
    side = Math.min(side, names.length - 1)
    put(inspector, h("div", { className: "etabs small" }, names.map((n, i) => h("button", { type: "button", ariaPressed: String(i === side), onclick: () => { side = i; drawInspector() } }, n))), h("div", { className: "ebody" }, chosen.length > 1 && h("p", {}, `${chosen.length} clips selected`), parts[names[side]]()))
  }

  let line = "all", hue = "Red"
  const later = () => h("details", { className: "fold later" }, h("summary", {}, "Needs AI, not connected yet"), h("div", { className: "tiles" }, LATER.map(n => button(n, () => {}, { disabled: true }))))
  const SPLITS = { "Top and bottom": [[0, 0, 1, 0.5], [0, 0.5, 1, 0.5]], "Side by side": [[0, 0, 0.5, 1], [0.5, 0, 0.5, 1]], "Three high": [[0, 0, 1, 1 / 3], [0, 1 / 3, 1, 1 / 3], [0, 2 / 3, 1, 1 / 3]], "Small in the corner": [[0, 0, 1, 1], [0.6, 0.06, 0.34, 0.24]], "Four": [[0, 0, 0.5, 0.5], [0.5, 0, 0.5, 0.5], [0, 0.5, 0.5, 0.5], [0.5, 0.5, 0.5, 0.5]] }
  const fitted = c => { const [w, high] = size(), x = mediaOf(c), a = x.width / x.height; return a > w / high ? [w, w / a] : [high * a, high] }
  function arrange(name) {
    const [w, high] = size(), order = selected().filter(c => c.type === "video" || c.type === "image").sort((a, b) => p.tracks.findIndex(k => k.clips.includes(b)) - p.tracks.findIndex(k => k.clips.includes(a)))
    if (order.length < 2) return notice("Select two or more videos that play at the same time")
    change(() => order.slice(0, SPLITS[name].length).forEach((c, i) => {
      const [x, y, a, b] = SPLITS[name][i], [cw, ch] = fitted(c), much = Math.max(a * w / cw, b * high / ch), sideways = (1 - a / much) * 50, down = (1 - b / much) * 50
      Object.assign(c, { scale: much, x: (x + a / 2 - 0.5) * w, y: (y + b / 2 - 0.5) * high, rot: 0, keys: {}, crop: { left: sideways, right: sideways, top: down, bottom: down } })
    }))
  }
  function align(c, a, b) {
    const [w, high] = size(), box = c.type === "text" ? (r => { const k = stage.clientWidth / w; return [r.width / k, r.height / k] })(shown.get(c.id)?.firstChild.getBoundingClientRect() ?? { width: 0, height: 0 }) : fitted(c).map(v => v * c.scale)
    change(() => { if (a || !b) c.x = a * (w - box[0]) / 2; if (b || !a) c.y = b * (high - box[1]) / 2; delete c.keys.x; delete c.keys.y })
  }
  const heard = c => peaksOf(mediaOf(c))
  const placed = (c, at) => c.start + (at - c.in) / m.rate(c)
  const talk = () => p.tracks.find(k => k.kind === "main").clips.filter(c => c.type === "video" && heard(c))
  function findBeats() {
    const c = selected().find(heard)
    if (!c) return notice("Select a clip with sound first")
    change(() => p.marks = [...new Set([...p.marks, ...m.beats(heard(c)).filter(b => b >= c.in && b <= c.out).map(b => placed(c, b))])].sort((a, b) => a - b))
    notice(`${p.marks.length} markers. Clips snap to them.`)
  }
  function closeGaps() {
    const gaps = talk().filter(c => !c.curve && !c.reverse && c.still === undefined).flatMap(c => m.quiet(heard(c), c.in, c.out).map(g => g.map(at => placed(c, at)))), sum = gaps.reduce((a, [x, y]) => a + y - x, 0)
    if (!gaps.length) return notice("There are no silent gaps on the main track")
    change(() => { m.cutOut(p, gaps); picked = [] })
    notice(`${gaps.length} gaps cut, ${sum.toFixed(1)} seconds shorter`)
  }
  function level() {
    const found = selected().filter(heard)
    if (!found.length) return notice("The sound is still being read")
    change(() => found.forEach(c => { const loud = [...heard(c).slice(c.in * 40, c.out * 40)].sort((a, b) => a - b); c.volume = Math.round(Math.min(3, 0.7 / Math.max(0.02, loud[Math.floor(loud.length * 0.95)])) * 100) / 100; delete c.keys.volume }))
  }
  function duck() {
    const c = selected()[0], spans = talk().flatMap(k => { const gaps = m.quiet(heard(k), k.in, k.out, 0.8, 0); let from = k.in; return [...gaps, [k.out, k.out]].map(([a, b]) => { const span = [placed(k, from), placed(k, a)]; from = b; return span }) }).filter(([a, b]) => b - a > 0.2 && b > c.start && a < m.end(c))
    if (!spans.length) return notice("Nobody talks on the main track while this plays")
    change(() => { const v = c.volume, low = v * 0.25, keys = [[0, v]]; for (const [a, b] of spans) keys.push([a - c.start - 0.25, v], [a - c.start, low], [b - c.start, low], [b - c.start + 0.35, v]); c.keys.volume = keys.filter(([k]) => k >= 0 && k <= m.length(c)).sort((a, b) => a[0] - b[0]) })
  }
  const detach = c => change(() => { const { track } = m.find(p, c.id); add("audio", { ...structuredClone(c), id: m.newId(), type: "audio", transition: null, effect: null, mask: null, grade: null, keys: c.keys.volume ? { volume: c.keys.volume } : {} }); c.volume = 0; delete c.keys.volume; picked = [c.id]; m.pack(p, track) })
  const LOOK = ["adjust", "filter", "grade", "mask", "blend", "effect", "come", "go", "scale", "x", "y", "rot", "opacity", "crop"]
  const copyLook = () => { const c = selected()[0]; if (c) { looks = structuredClone(Object.fromEntries([...LOOK, "look"].filter(k => c[k] !== undefined).map(k => [k, c[k]]))); notice("Look copied") } }
  const pasteLook = () => looks ? change(() => selected().forEach(c => { const { look, ...rest } = structuredClone(looks); Object.assign(c, rest); if (c.type === "text" && look) c.look = look })) : notice("Copy the look of a clip first")
  const group = on => picked.length && change(() => { const id = on ? m.newId() : null; selected().forEach(c => c.group = id) })
  function recipe(name, r) {
    if (!p.tracks.find(k => k.kind === "main").clips.length) return notice("Put a video on the timeline first")
    change(() => {
      p.tracks.find(k => k.kind === "main").clips.forEach((c, i) => Object.assign(c, { transition: i && r.transition ? { kind: r.transition, long: 0.4 } : null, effect: r.effect, filter: r.filter, grade: { ...c.grade, ...Object.fromEntries(TONES.map(k => [k, r.grade?.[k] ?? 0])) } }))
      all().filter(c => c.type === "text" && c.caption).forEach(c => c.look = { ...structuredClone(TEXTS[r.look]), glow: r.glow })
    })
    notice(`${name} applied`, ["Undo", () => step(true)])
  }
  const item = (label, act, off) => h("button", { type: "button", role: "menuitem", disabled: !!off, onclick: () => { menu.hidePopover(); act() } }, label)
  function pull(at, ...kids) {
    put(menu, kids)
    menu.showPopover()
    menu.style.left = `${Math.min(at.left, innerWidth - menu.offsetWidth - 8)}px`
    menu.style.top = `${Math.min(at.bottom, innerHeight - menu.offsetHeight - 8)}px`
  }
  function context(e, c, track) {
    const sound = c.type === "video" || c.type === "audio"
    pull({ left: e.clientX, bottom: e.clientY }, item("Copy", hold), item("Paste", () => paste(), !held.length), item("Duplicate", () => { hold(); paste(Math.max(...selected().map(m.end))) }), item("Delete", erase), h("hr"), item("Copy its look", copyLook), item("Paste look", pasteLook, !looks), item("Replace with another file", () => { replacing = c.id; tab = "Media"; drawBin(); notice("Press + on the new file. Everything else stays.") }, !c.media),
      h("hr"), item(selected().some(o => o.group) ? "Ungroup" : "Group", () => group(!selected().some(o => o.group)), picked.length < 2 && !c.group), track.kind === "main" ? item("Move to an overlay track", () => change(() => { track.clips = track.clips.filter(k => k !== c); m.pack(p, track); add("overlay", c) })) : track.kind === "overlay" && c.type !== "adjust" && item("Move to the main track", () => change(() => { track.clips = track.clips.filter(k => k !== c); add("main", c) })),
      c.type === "video" && item("Take the sound out as its own clip", () => detach(c)), sound && [item("Mark the beats", findBeats), item("Even out loudness", level)], track.kind === "main" && item("Cut every silent gap", closeGaps), c.type === "video" && item("Freeze this frame", freeze))
  }

  const pop = (...kids) => { put(sheet, ...kids, button("Close", () => sheet.close())); sheet.showModal() }
  function exporting() {
    const long = m.duration(p), set = { name: p.name, high: "1080", rate: "30", bits: "Recommended", kind: "MP4, H.264" }, note = h("p", { className: "num" })
    const guess = () => note.textContent = `${clock(long)} long, about ${Math.max(1, Math.round(long * ({ 1080: 10, 1440: 18, 2160: 40 })[set.high] * ({ Lower: 0.6, Recommended: 1, Higher: 1.6 })[set.bits] * (set.rate === "60" ? 1.4 : 1) / 8))} MB`
    guess()
    pop(h("h2", {}, "Export"), field("Name", h("input", { value: set.name })), h("div", { className: "pair" }, field("Resolution", select([["1080", "1080p"], ["1440", "2K"], ["2160", "4K"]], set.high, v => { set.high = v; guess() })), field("Frame rate", select(["24", "25", "30", "50", "60"], set.rate, v => { set.rate = v; guess() })), field("Bit rate", select(["Lower", "Recommended", "Higher"], set.bits, v => { set.bits = v; guess() })), field("Format", select(["MP4, H.264", "MOV, H.264"], set.kind, v => set.kind = v))), note,
      h("p", {}, "Making the finished video is not connected yet. You can save the subtitles and the edit itself."), h("div", { className: "actions" }, button("Export video", () => {}, { className: "main", disabled: true }), button("Save subtitles", () => srt() ? save(`${p.name}.srt`, srt()) : notice("There are no captions in this edit")), button("Save the edit", () => save(`${p.name}.json`, JSON.stringify(state.edit ?? p, null, 1), "application/json"))))
  }
  function drawTop() {
    put(top, h("input", { value: p.name, ariaLabel: "Name of this edit", onchange: e => change(() => p.name = e.target.value || "Untitled edit") }), 
      h("div", {}, cut("New edit", "plus", () => { if (all().length && !confirm("Start a new edit? This one will be replaced.")) return; undo = []; redo = []; p = fresh(); picked = []; t = 0; store(); draw() }), cut("Shortcuts", "keys", () => pop(h("h2", {}, "Shortcuts"), h("table", {}, KEYS.map(([k, v]) => h("tr", {}, h("td", {}, h("b", {}, k)), h("td", {}, v)))))), button("Export", exporting, { className: "main" })))
  }
  function draw() { picked = picked.filter(id => m.find(p, id).clip); t = Math.min(t, m.duration(p)); drawTop(); drawBin(); drawTools(); drawTime(); drawUnder(); drawInspector(); paint() }

  roll.ondragover = e => { if (dragged) e.preventDefault() }
  roll.ondrop = e => { if (!dragged) return; e.preventDefault(); e.stopPropagation(); use(dragged, near(timeAt(e)), e.target.closest(".lane")?.dataset.id) }
  roll.onpointerdown = e => {
    if (e.button || e.target.closest(".clip, .needle, .ruler")) return
    const edge = lanes.getBoundingClientRect(), x0 = e.clientX, y0 = e.clientY, area = h("div", { className: "marquee" })
    let wide = false
    follow(ev => {
      wide ||= Math.hypot(ev.clientX - x0, ev.clientY - y0) > 5
      if (!wide) return
      const [l, r, a, b] = [Math.min(x0, ev.clientX), Math.max(x0, ev.clientX), Math.min(y0, ev.clientY), Math.max(y0, ev.clientY)]
      lanes.append(area)
      Object.assign(area.style, { left: `${l - edge.left}px`, top: `${a - edge.top}px`, width: `${r - l}px`, height: `${b - a}px` })
      picked = [...lanes.querySelectorAll(".clip")].filter(k => { const q = k.getBoundingClientRect(); return q.left < r && q.right > l && q.top < b && q.bottom > a }).map(k => k.dataset.id)
      mark()
    }, () => { area.remove(); if (!wide) { picked = []; go(near(timeAt(e))); mark() } })
  }
  roll.onpointermove = e => { if (!skim || playing || e.buttons) return; over = Math.min(timeAt(e), m.duration(p)); paint() }
  roll.onpointerleave = () => { if (over !== null) { over = null; paint() } }
  roll.addEventListener("wheel", e => { if (e.ctrlKey) { e.preventDefault(); zoomTo(zoom * (e.deltaY < 0 ? 1.2 : 1 / 1.2)) } else if (e.shiftKey || !e.deltaY) return }, { passive: false })
  roll.onscroll = () => heads.scrollTop = roll.scrollTop
  stage.onpointerdown = e => {
    const id = e.target.closest("[data-id]")?.dataset.id, c = id && m.find(p, id).clip
    picked = c ? [id] : []
    mark()
    if (!c || m.find(p, id).track.locked) return
    e.preventDefault()
    const k = stage.clientWidth / size()[0], was = JSON.stringify(p), x0 = e.clientX, y0 = e.clientY, x = m.valueAt(c, "x", t), y = m.valueAt(c, "y", t)
    const shift = (prop, v) => { const keys = c.keys[prop]; if (!keys?.length) return c[prop] = v; const at = t - c.start, one = keys.find(([a]) => Math.abs(a - at) < 0.04); one ? one[1] = v : keys.push([at, v]); keys.sort((a, b) => a[0] - b[0]) }
    follow(ev => { const nx = x + (ev.clientX - x0) / k, ny = y + (ev.clientY - y0) / k; shift("x", Math.abs(nx) < 14 ? 0 : Math.round(nx)); shift("y", Math.abs(ny) < 14 ? 0 : Math.round(ny)); paint() },
      () => { if (JSON.stringify(p) === was) return; undo.push(was); redo = []; store(); draw() })
  }
  stage.onwheel = e => { const c = selected()[0]; if (!c || c.type === "audio") return; e.preventDefault(); c.scale = Math.max(0.1, c.scale * (e.deltaY < 0 ? 1.04 : 1 / 1.04)); paint(); drawInspector(); store() }

  function keys(e) {
    if (sheet.open || e.target.matches("input:not([type=range]), textarea, select")) return
    const ctrl = e.ctrlKey || e.metaKey, k = e.key.length === 1 ? e.key.toLowerCase() : e.key, on = (test, act) => { if (test) { e.preventDefault(); act(); return true } }
    if (ctrl && e.altKey) return on(k === "c", copyLook) || on(k === "v", pasteLook)
    if (ctrl) return on(k === "g", () => group(!e.shiftKey)) || on(k === "b", () => change(() => m.split(p, t, e.shiftKey ? [] : aim()))) || on(k === "z", () => step(!e.shiftKey)) || on(k === "y", () => step(false)) || on(k === "c", hold) || on(k === "x", () => { hold(); erase() }) || on(k === "v", () => paste()) || on(k === "d", () => { hold(); paste(Math.max(...selected().map(m.end))) }) ||
      on(k === "a", () => { picked = all().map(c => c.id); mark() }) || on(k === "t", () => { change(() => add("text", wordsOf("Your text", "TikTok caption", t, 3, -200))) }) || on(k === "i", () => importer.click()) || on(k === "e", exporting) || on(k === "=" || k === "+", () => zoomTo(zoom * 1.4)) || on(k === "-", () => zoomTo(zoom / 1.4))
    if (e.altKey) return
    on(k === " " && !e.target.matches("button"), () => play()) || on(k === "q", () => change(() => m.cutSide(p, t, "left", aim()))) || on(k === "w", () => change(() => m.cutSide(p, t, "right", aim()))) || on(k === "Delete" || k === "Backspace", erase) || on(k === "ArrowLeft", () => go(t - (e.shiftKey ? 5 : 1) / 30)) || on(k === "ArrowRight", () => go(t + (e.shiftKey ? 5 : 1) / 30)) || on(k === "Home", () => go(0)) || on(k === "End", () => go(1e9)) ||
      on(k === "b", () => { tool = "split"; drawTools() }) || on(k === "a", () => { tool = "select"; drawTools() }) || on(k === "p", () => tools.querySelector("[title^=Main]").click()) || on(k === "n", () => { snapping = !snapping; drawTools() }) || on(k === "~" || k === "`", () => { linkage = !linkage; drawTools() }) || on(k === "s", () => { skim = !skim; drawTools() }) || on(k === "m", () => change(() => p.marks.push(t))) || on(k === "z" && e.shiftKey, fit)
  }
  addEventListener("keydown", keys)
  const watch = new ResizeObserver(paint)
  watch.observe(stageBox)
  draw()
  ask("/api/runs").then(async found => {
    if (gone) return
    runs = found.filter(r => r.videos.length)
    const [name, video] = (from ?? "").split("|"), run = runs.find(r => r.name === name), v = run?.videos.find(v => v.name === video)
    if (v && !p.media.some(x => x.src.includes(`/${encodeURIComponent(run.name)}/04_render/${v.name}/`))) {
      if (all().length && !confirm("Open this video as a new edit? The one you have now will be replaced.")) return draw()
      p = fresh(`${name.slice(11)}${run.shape === "reel" ? "" : ` ${v.name}`}`)
      const x = await engine(run, v), lines = await engineWords(x)
      add("main", clipOf(x, 0))
      lay(lines)
      picked = []
      undo = []
      store()
      draw()
      fit()
    } else { draw(); if (all().length) fit() }
  }).catch(() => {})
  fonts().then(names => { mine = names; gone || drawInspector() }, () => {})
  return () => { gone = true; play(false); recorder?.stop(); removeEventListener("keydown", keys); watch.disconnect(); for (const e of shown.values()) drop(e) }
}
