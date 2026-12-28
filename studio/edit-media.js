const strips = new Map(), waves = new Map()
let sound

const loaded = (e, event, src) => new Promise((yes, no) => {
  e.addEventListener(event, () => yes(e), { once: true })
  e.addEventListener("error", () => no(Error("This file cannot be played here")), { once: true })
  if (src) e.src = src
})

export async function inspect(file) {
  const src = URL.createObjectURL(file), kind = file.type.split("/")[0]
  const base = { name: file.name, src, kind, local: true }
  if (kind === "image") {
    const e = await loaded(new Image(), "load", src)
    return { ...base, max: 1e6, width: e.naturalWidth, height: e.naturalHeight }
  }
  const e = await loaded(document.createElement(kind === "audio" ? "audio" : "video"), "loadedmetadata", src)
  return { ...base, kind: kind === "audio" ? "audio" : "video", max: Number.isFinite(e.duration) ? e.duration : 3600, width: e.videoWidth, height: e.videoHeight }
}

export const peaksOf = media => waves.get(media?.src)
export function strip(media, ready) {
  if (strips.has(media.src)) return strips.get(media.src)
  const found = []
  strips.set(media.src, found)
  const build = async () => {
    const e = document.createElement("video")
    e.muted = true
    e.preload = "auto"
    await loaded(e, "loadeddata", media.src)
    const count = Math.min(36, Math.max(4, Math.ceil(e.duration / 1.5))), wide = Math.round(54 * e.videoWidth / e.videoHeight)
    for (let i = 0; i < count; i++) {
      const seen = loaded(e, "seeked")
      e.currentTime = (i + 0.5) * e.duration / count
      await seen
      const picture = Object.assign(document.createElement("canvas"), { width: wide, height: 54 })
      picture.getContext("2d").drawImage(e, 0, 0, wide, 54)
      found.push({ at: e.currentTime, picture })
      if (i % 9 === 8 || i === count - 1) ready()
    }
    e.removeAttribute("src")
    e.load()
  }
  build().catch(() => {})
  return found
}

export function wave(media, ready) {
  if (waves.has(media.src)) return waves.get(media.src)
  waves.set(media.src, null)
  const build = async () => {
    const got = await (await fetch(media.src)).blob()
    if (got.size > 2e8) return
    sound ??= new AudioContext()
    const data = (await sound.decodeAudioData(await got.arrayBuffer())), line = data.getChannelData(0), step = Math.floor(data.sampleRate / 40)
    const peaks = new Float32Array(Math.ceil(line.length / step))
    for (let i = 0; i < line.length; i += 8) peaks[Math.floor(i / step)] = Math.max(peaks[Math.floor(i / step)], Math.abs(line[i]))
    waves.set(media.src, peaks)
    ready()
  }
  build().catch(() => {})
  return null
}

function wav(samples, rate) {
  const view = new DataView(new ArrayBuffer(44 + samples.length * 2)), word = (at, text) => [...text].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)))
  word(0, "RIFF"); view.setUint32(4, 36 + samples.length * 2, true); word(8, "WAVEfmt "); view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true)
  view.setUint32(24, rate, true); view.setUint32(28, rate * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true); word(36, "data"); view.setUint32(40, samples.length * 2, true)
  samples.forEach((v, i) => view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, v)) * 32000, true))
  return `data:audio/wav;base64,${btoa(Array.from(new Uint8Array(view.buffer), b => String.fromCharCode(b)).join(""))}`
}

const RATE = 22050, wavy = (f, t) => Math.sin(2 * Math.PI * f * t), hiss = () => Math.random() * 2 - 1
let last = 0
const smooth = (v, amount) => last += (v - last) * amount
export const sounds = Object.entries({
  Pop: [0.12, t => wavy(520 - 2600 * t, t) * Math.exp(-t * 38)],
  Click: [0.05, t => hiss() * Math.exp(-t * 160)],
  Ding: [1.2, t => (wavy(1318, t) + 0.5 * wavy(2637, t) + 0.25 * wavy(3951, t)) * 0.5 * Math.exp(-t * 4.5)],
  Whoosh: [0.6, t => smooth(hiss(), 0.05 + 0.5 * Math.sin(Math.PI * t / 0.6)) * Math.sin(Math.PI * t / 0.6) ** 2 * 1.4],
  Thud: [0.45, t => wavy(95 - 90 * t, t) * Math.exp(-t * 9)],
  Riser: [1.8, t => (smooth(hiss(), 0.05 + 0.3 * t) * 0.6 + wavy(180 + 170 * t * t, t) * 0.4) * (t / 1.8) ** 2],
  Buzzer: [0.5, t => Math.sign(wavy(140, t)) * 0.4 * Math.min(1, (0.5 - t) * 20)],
}).map(([name, [long, make]]) => ({ name, max: long, get src() { return wav(Array.from({ length: Math.round(RATE * long) }, (_, i) => make(i / RATE)), RATE) } }))
