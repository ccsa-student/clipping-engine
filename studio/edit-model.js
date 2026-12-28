const LEAST = 0.1
let count = 0

export const newId = () => `${Date.now().toString(36)}${(count++).toString(36)}`
const STEPS = 200
const speedAt = (curve, f) => {
  const next = curve.findIndex(([k]) => k > f)
  if (next < 1) return next ? curve.at(-1)[1] : curve[0][1]
  const [[a, from], [b, to]] = [curve[next - 1], curve[next]]
  return from + (to - from) * (f - a) / (b - a)
}
const share = curve => Array.from({ length: STEPS }, (_, i) => 1 / STEPS / speedAt(curve, (i + 0.5) / STEPS))
export const rate = c => c.curve ? 1 / share(c.curve).reduce((a, b) => a + b, 0) : c.speed
export const length = c => (c.out - c.in) / rate(c)
export function sourceAt(c, passed) {
  if (!c.curve) return near(c.in + passed * c.speed)
  const span = c.out - c.in
  let left = passed / span, done = 0
  for (const part of share(c.curve)) {
    if (part >= left) return c.in + span * (done + left / part / STEPS)
    left -= part
    done += 1 / STEPS
  }
  return c.out
}
export function timeOf(c, source) {
  if (!c.curve) return (source - c.in) / c.speed
  const f = (source - c.in) / (c.out - c.in) * STEPS, parts = share(c.curve)
  return (c.out - c.in) * parts.reduce((sum, part, i) => sum + part * within(f - i, 0, 1), 0)
}
export const speedNow = (c, passed) => c.curve ? speedAt(c.curve, (sourceAt(c, passed) - c.in) / (c.out - c.in)) : c.speed
const slice = (curve, a, b) => [[0, speedAt(curve, a)], ...curve.filter(([k]) => k > a && k < b).map(([k, v]) => [(k - a) / (b - a), v]), [1, speedAt(curve, b - 1e-9)]]
export const end = c => c.start + length(c)
export const duration = p => Math.max(0, ...p.tracks.flatMap(t => t.clips.map(end)))
export const find = (p, id) => {
  const track = p.tracks.find(t => t.clips.some(c => c.id === id))
  return { track, clip: track?.clips.find(c => c.id === id) }
}
function near(v) { return Math.round(v * 1e6) / 1e6 }
const sort = track => track.clips.sort((a, b) => a.start - b.start)
const under = (c, t) => c.start + 0.01 < t && t < end(c) - 0.01
const within = (v, low, high) => Math.min(Math.max(v, low), high)

export function pack(p, track) {
  sort(track)
  if (track.kind !== "main" || !p.magnet) return
  let at = 0
  for (const c of track.clips) {
    c.start = near(at)
    at = end(c)
  }
}

const cuttable = (p, t, ids) => p.tracks.filter(k => !k.locked).flatMap(k => k.clips.filter(c => under(c, t) && (!ids.length || ids.includes(c.id))).map(c => [k, c]))

export function valueAt(c, prop, t) {
  const keys = c.keys?.[prop]
  if (!keys?.length) return c[prop]
  const at = t - c.start, next = keys.findIndex(([k]) => k > at)
  if (next === 0) return keys[0][1]
  if (next < 0) return keys.at(-1)[1]
  const [[a, from], [b, to]] = [keys[next - 1], keys[next]]
  return near(from + (to - from) * EASE[c.ease ?? "linear"]((at - a) / (b - a)))
}
const EASE = { linear: v => v, smooth: v => v * v * (3 - 2 * v), in: v => v ** 2.2, out: v => 1 - (1 - v) ** 2.2 }

function shiftKeys(c, by) {
  c.keys = Object.fromEntries(Object.entries(c.keys ?? {}).map(([k, v]) => [k, v.map(([t, x]) => [near(t - by), x])]))
}

export function split(p, t, ids) {
  return cuttable(p, t, ids).map(([track, c]) => {
    const later = structuredClone(c), at = sourceAt(c, t - c.start), f = (at - c.in) / (c.out - c.in)
    if (c.curve) [c.curve, later.curve] = [slice(c.curve, 0, f), slice(c.curve, f, 1)]
    Object.assign(later, { id: newId(), start: t, in: at, transition: null })
    shiftKeys(later, t - c.start)
    c.out = at
    track.clips.push(later)
    sort(track)
    return later.id
  })
}

export function cutSide(p, t, side, ids) {
  for (const [track, c] of cuttable(p, t, ids)) {
    const at = sourceAt(c, t - c.start), f = (at - c.in) / (c.out - c.in)
    if (c.curve) c.curve = side === "left" ? slice(c.curve, f, 1) : slice(c.curve, 0, f)
    if (side === "left") {
      shiftKeys(c, t - c.start)
      Object.assign(c, { in: at, start: t })
    } else c.out = at
    pack(p, track)
  }
}

export function remove(p, ids) {
  for (const track of p.tracks.filter(t => !t.locked)) {
    track.clips = track.clips.filter(c => !ids.includes(c.id))
    pack(p, track)
  }
}

export function trim(p, id, edge, t) {
  const { track, clip: c } = find(p, id), i = track.clips.indexOf(c), free = track.kind === "main" && p.magnet, pace = rate(c)
  if (edge === "left") {
    const low = Math.max(c.start - c.in / pace, free ? -1e9 : i ? end(track.clips[i - 1]) : 0)
    const to = within(t, low, end(c) - LEAST), by = to - c.start
    shiftKeys(c, by)
    c.in = near(c.in + by * pace)
    c.start = near(to)
  } else {
    const high = Math.min(c.start + (c.max - c.in) / pace, free ? 1e9 : track.clips[i + 1]?.start ?? 1e9)
    c.out = near(c.in + (within(t, c.start + LEAST, high) - c.start) * pace)
  }
  pack(p, track)
}

export function move(p, id, trackId, start) {
  const { track: from, clip: c } = find(p, id), to = p.tracks.find(t => t.id === trackId)
  from.clips = from.clips.filter(k => k !== c)
  if (from !== to) pack(p, from)
  start = Math.max(0, start)
  if (to.kind === "main" && p.magnet) {
    const before = to.clips.filter(k => (k.start + end(k)) / 2 < start + (from === to ? 0 : 0.01)).length
    to.clips.splice(before, 0, c)
    let at = 0
    for (const k of to.clips) {
      k.start = near(at)
      at = end(k)
    }
    return
  }
  sort(to)
  for (const k of to.clips) if (start < end(k) && k.start < start + length(c)) start = end(k)
  c.start = near(start)
  to.clips.push(c)
  sort(to)
}

export const snap = (t, points, reach) => {
  const best = points.reduce((a, b) => Math.abs(b - t) < Math.abs(a - t) ? b : a, Infinity)
  return Math.abs(best - t) <= reach ? best : t
}

const stamp = s => {
  const ms = Math.round(s * 1000), two = v => String(Math.floor(v)).padStart(2, "0")
  return `${two(ms / 3600000)}:${two(ms / 60000 % 60)}:${two(ms / 1000 % 60)},${String(ms % 1000).padStart(3, "0")}`
}
const secondsOf = s => s.replace(",", ".").split(":").reduce((sum, v) => sum * 60 + Number(v), 0)

export const parseSrt = text => [...text.replaceAll("\r", "").matchAll(/([\d:,.]+) --> ([\d:,.]+).*\n([\s\S]*?)(?=\n\n|\n*$)/g)]
  .map(([, from, to, said]) => ({ from: secondsOf(from), to: secondsOf(to), text: said.trim() }))
export const toSrt = lines => lines.map((l, i) => `${i + 1}\n${stamp(l.from)} --> ${stamp(l.to)}\n${l.text}\n`).join("\n")

export function cutOut(p, spans) {
  for (const [from, to] of [...spans].sort((a, b) => b[0] - a[0])) {
    const main = p.tracks.find(t => t.kind === "main")
    for (const t of [from, to]) split(p, t, main.clips.map(c => c.id))
    main.clips = main.clips.filter(c => c.start < from - 0.005 || end(c) > to + 0.005)
    for (const track of p.tracks.filter(t => !t.locked)) {
      if (track.kind === "text") track.clips = track.clips.filter(c => c.start < from || end(c) > to)
      if (track.kind !== "audio") for (const c of track.clips) if (c.start >= to - 0.005) c.start = near(c.start - (to - from))
    }
    pack(p, main)
  }
}

const steadyClip = c => !c.reverse && c.still === undefined
export function pin(p) {
  const main = p.tracks.find(t => t.kind === "main")
  return p.tracks.filter(t => t !== main && !t.locked).flatMap(t => t.clips).flatMap(c => {
    const host = main.clips.find(b => b.start <= c.start && c.start < end(b))
    return host ? [{ id: c.id, host: host.id, media: host.media, start: c.start - host.start, from: sourceAt(host, c.start - host.start), to: sourceAt(host, Math.min(end(c), end(host)) - host.start), steady: steadyClip(host), long: length(c), at: c.start }] : []
  })
}

export function repin(p, pins, skip = []) {
  const main = p.tracks.find(t => t.kind === "main"), gone = []
  for (const k of pins) {
    const { clip: c } = find(p, k.id)
    if (!c || skip.includes(k.id)) continue
    const holds = b => b.media === k.media && steadyClip(b) && b.in - 0.02 <= k.from && k.from < b.out - 0.02
    const same = main.clips.find(b => b.id === k.host), kept = same && (!k.steady || k.from <= same.out + 0.02 && k.from >= same.in - 0.02), host = kept ? same : main.clips.find(holds) ?? (c.caption ? null : same)
    if (!host) {
      if (c.caption) gone.push(c.id)
      continue
    }
    if (!k.steady || !steadyClip(host)) {
      c.start = near(host.start + k.start)
      continue
    }
    c.start = near(host.start + Math.max(0, timeOf(host, k.from)))
    if (c.caption && near(length(c)) === near(k.long)) c.out = near(c.in + Math.max(0.05, timeOf(host, Math.min(k.to, host.out)) - timeOf(host, Math.max(k.from, host.in))) * c.speed)
  }
  remove(p, gone)
}

const PEAKS = 40
export function quiet(peaks, from, to, least = 0.6, air = 0.12) {
  const loud = [...peaks].sort((a, b) => a - b)[Math.floor(peaks.length * 0.9)] ?? 0, found = []
  let start = null
  for (let i = Math.floor(from * PEAKS); i <= Math.min(Math.ceil(to * PEAKS), peaks.length); i++) {
    if (i < Math.min(to * PEAKS, peaks.length) && peaks[i] < loud * 0.12) start ??= i
    else if (start !== null) {
      if ((i - start) / PEAKS >= least) found.push([start / PEAKS + air, i / PEAKS - air])
      start = null
    }
  }
  return found
}

export function beats(peaks) {
  const rise = Array.from(peaks, (v, i) => Math.max(0, v - (peaks[i - 1] ?? 0))), strong = Math.max(...rise) * 0.35, found = []
  rise.forEach((v, i) => {
    const around = rise.slice(Math.max(0, i - 6), i + 7)
    if (v > strong && v === Math.max(...around) && i / PEAKS - (found.at(-1) ?? -1) > 0.2) found.push(i / PEAKS)
  })
  return found
}
