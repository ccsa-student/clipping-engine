import { at, button, clock, h, icon, put } from "./kit.js"
import { face } from "./faces.js"
import { joined, leftOf, partAt, wordsAt } from "./timeline.js"

const PLAY = "M4 2.4v11.200a.8.8 0 0 0 1.200.7l9.300-5.600a.8.8 0 0 0 0-1.400L5.200 1.700A.8.8 0 0 0 4 2.400z", PAUSE = "M4 2h3v12H4zM9 2h3v12H9z", FULL = "M2 2h4.500v1.600H3.600v2.900H2zM9.500 2H14v4.500h-1.600V3.600H9.500zM2 9.500h1.600v2.900h2.900V14H2zM12.400 9.500H14V14H9.500v-1.600h2.900z"
const half = v => v / 2

export function phone(moved) {
  const film = h("video", { playsInline: true, preload: "metadata" }), canvas = h("canvas", { width: 540, height: 960, role: "img", ariaLabel: "Preview" }), pen = canvas.getContext("2d")
  const decks = [0, 1].map(() => h("video", { playsInline: true, preload: "auto", hidden: true })), skin = h("div", { className: "skin" }), empty = h("p", { className: "blank" }), images = new Map()
  let now = {}, deck = 0, i = 0, t = 0, going = false, timer, dressed = true, painted = false, loading = 0, broken = ""

  const start = button(icon(PLAY), () => going ? pause() : play(), { ariaLabel: "Play" })
  const bar = h("input", { type: "range", min: 0, max: 1, step: 0.01, value: 0, ariaLabel: "Position", oninput: () => seek(Number(bar.value)) })
  const told = h("span", { className: "num soft" }), note = h("p", { className: "soft note", role: "status" })
  const stage = h("div", { className: "stage", onclick: () => ready() && start.click() }, film, canvas, decks, skin, empty)
  const box = h("div", { className: "player" }, stage, h("div", { className: "controls" }, start, bar, told, button(icon(FULL), () => document.fullscreenElement ? document.exitFullscreen() : stage.requestFullscreen(), { ariaLabel: "Full screen" })),
    h("label", {}, h("input", { type: "checkbox", checked: dressed, onchange: e => { dressed = e.target.checked; skin.hidden = !dressed } }), " Show the app's own buttons"), note)

  const live = () => !!now.plan && !now.film, ready = () => !!now.film || live() && !broken
  const long = () => live() ? now.plan.seconds : film.duration || 0

  function words(key) {
    if (!key) return null
    let image = images.get(key)
    if (!image) {
      image = new Image()
      loading++
      image.onload = () => { loading--; if (!going) draw(); ahead() }
      image.onerror = () => { loading--; images.delete(key); ahead() }
      image.src = `/words/${key}.png`
      images.set(key, image)
      if (images.size > 400) images.delete(images.keys().next().value)
    }
    return image.complete && image.naturalWidth ? image : null
  }
  function ahead() {
    if (!live() || loading > 1) return
    const next = (now.plan.apps[now.app] ?? []).filter(e => e.words && e.to > t).slice(0, 40).find(e => !images.has(e.words))
    if (next) { words(next.words); ahead() }
  }

  function draw() {
    const el = decks[deck], part = live() && now.plan.parts[i]
    if (!part || el.readyState < 2 || el.dataset.clip !== part.clip) return
    const [wide, tall] = now.sizes[part.clip], x = el.videoWidth / wide, y = el.videoHeight / tall
    pen.fillStyle = "#000"
    pen.fillRect(0, 0, 540, 960)
    part.crops.forEach((crop, panel) => {
      const left = part.crops.length === 1 ? leftOf(part, part.from + t - part.at) : crop[0], to = part.to[panel].map(half)
      pen.save()
      if (part.layout === "cam_float" && panel) { pen.beginPath(); pen.arc(to[0] + to[2] / 2, to[1] + to[3] / 2, to[2] / 2, 0, 7); pen.clip() }
      pen.drawImage(el, left * x, crop[1] * y, crop[2] * x, crop[3] * y, ...to)
      pen.restore()
    })
    const text = words(wordsAt(now.plan.apps[now.app] ?? [], t))
    if (text) pen.drawImage(text, 0, 0, 540, 960)
    ahead()
    painted = true
    canvas.hidden = false
    empty.hidden = true
  }

  function cue(el, part, time) {
    if (el.dataset.from !== now.run || el.dataset.clip !== part.clip) {
      Object.assign(el.dataset, { from: now.run, clip: part.clip })
      el.src = at("source", now.run, part.clip)
    }
    if (Math.abs(el.currentTime - time) > 0.01) el.currentTime = time
    el.requestVideoFrameCallback?.(() => { if (!going && el === decks[deck]) draw() })
  }
  function prepare() {
    const { parts } = now.plan, next = parts.findIndex((p, k) => k > i && !joined(parts[k - 1], p))
    if (next > 0) cue(decks[1 - deck], parts[next], parts[next].from)
  }

  function tell() {
    bar.max = long() || 1
    bar.value = t
    bar.ariaValueText = `${clock(t)} of ${clock(long())}`
    told.textContent = `${clock(t)} / ${clock(long())}`
  }
  function dress() {
    skin.innerHTML = now.app ? `<svg viewBox="0 0 1080 1920" aria-hidden="true">${face(now.app, now.told ?? {})}</svg>` : ""
    skin.hidden = !dressed
  }

  function seek(to) {
    t = Math.max(0, Math.min(to, long() || to))
    if (live()) {
      i = partAt(now.plan.parts, t)
      const part = now.plan.parts[i], time = Math.min(part.from + t - part.at, part.from + part.seconds - 0.02)
      cue(decks[deck], part, time)
      if (going) decks[deck].play().catch(() => {})
      prepare()
      draw()
    } else if (now.film) film.currentTime = t
    tell()
    moved?.()
  }

  function step() {
    const part = now.plan.parts[i], after = now.plan.parts[i + 1], el = decks[deck]
    if (el.currentTime < part.from + part.seconds - 0.012 && !el.ended) {
      if (!el.seeking) t = part.at + Math.max(0, el.currentTime - part.from)
      return draw()
    }
    if (!after) { t = long(); tell(); return pause() }
    i++
    t = after.at
    if (joined(part, after)) return
    deck = 1 - deck
    cue(decks[deck], after, after.from)
    decks[deck].play().catch(() => {})
    el.pause()
    prepare()
  }
  function roll() {
    if (!going) return
    if (live()) step()
    else { t = film.currentTime; if (film.ended) pause() }
    tell()
    if (going) timer = requestAnimationFrame(roll)
  }

  function play(from) {
    if (!ready()) return
    if (from !== undefined || t >= long() - 0.05 && long()) seek(from ?? 0)
    going = true
    put(start, icon(PAUSE))
    start.ariaLabel = "Pause"
    ;(live() ? decks[deck] : film).play().catch(() => pause())
    timer = requestAnimationFrame(roll)
  }
  function pause() {
    if (!going) return
    going = false
    cancelAnimationFrame(timer)
    ;[film, ...decks].forEach(v => v.pause())
    put(start, icon(PLAY))
    start.ariaLabel = "Play"
    moved?.()
  }

  function show(next) {
    const same = now.key === next.key, was = going && same, from = same && (next.film || t < (next.plan?.seconds ?? 0) - 0.05) ? t : 0
    pause()
    if (broken !== next.run) broken = ""
    now = broken && next.last ? { ...next, film: next.last, note: "This browser cannot play the recording, so your changes show once you make it again." } : next
    film.hidden = !now.film
    canvas.hidden = !live() || !!broken || !painted
    empty.hidden = ready() && (!live() || painted)
    empty.textContent = broken ? "This browser cannot play the recording. Make the video to see it." : now.wrong || "Getting the preview"
    note.textContent = now.note ?? ""
    start.disabled = bar.disabled = !ready()
    if (now.film && film.dataset.src !== now.film.src) {
      film.dataset.src = film.src = now.film.src
      film.poster = now.film.poster
    }
    dress()
    t = from
    if (from || live()) seek(from)
    else tell()
    ahead()
    if (was) play()
  }

  film.onloadedmetadata = film.ondurationchange = tell
  decks.forEach(el => {
    el.onseeked = el.onloadeddata = () => { if (!going && el === decks[deck]) draw() }
    el.onerror = () => { if (live() && el === decks[deck]) { broken = now.run; show(now) } }
  })

  function source() {
    if (!now.plan?.parts.length) return null
    const part = now.plan.parts[partAt(now.plan.parts, t)]
    return { pick: part.pick, clip: part.clip, time: part.from + t - part.at }
  }
  function read() {
    const all = live() && !going && now.plan.apps[now.app]?.filter(e => e.words)
    if (!all || wordsAt(all, t)) return
    const next = all.find(e => e.from > t) ?? all[0]
    if (next) seek((next.from + next.to) / 2)
  }
  function reach(pick, time) {
    const own = now.plan?.parts.filter(p => p.pick === pick) ?? [], part = own.findLast(p => p.from <= time + 0.01) ?? own[0]
    if (part) seek(part.at + Math.max(0, Math.min(time - part.from, part.seconds - 0.05)))
    return !!part
  }

  return { box, show, play, pause, source, reach, read, draw, going: () => going, stop: () => { pause(); [film, ...decks].forEach(v => { v.removeAttribute("src"); v.load() }) } }
}
