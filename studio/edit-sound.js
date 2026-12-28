export const VOICES = { None: "", Telephone: "phone", Radio: "radio", Muffled: "muffled", Echo: "echo", "Large hall": "hall", Robot: "robot" }
let ctx
const wired = new WeakMap()

export const wake = () => ctx?.resume()
export const wants = c => !!(c.voice || c.clearer || c.rumble || c.pan || c.volume > 1 || (c.keys?.volume ?? []).some(([, v]) => v > 1))

function hall() {
  const made = ctx.createBuffer(2, ctx.sampleRate * 2.2, ctx.sampleRate)
  for (const side of [0, 1]) made.getChannelData(side).forEach((_, i, line) => line[i] = (Math.random() * 2 - 1) * (1 - i / line.length) ** 3)
  return made
}

const filter = (type, frequency, gain = 0) => {
  const n = ctx.createBiquadFilter()
  n.type = type
  n.frequency.value = frequency
  n.gain.value = gain
  return n
}
const level = v => { const n = ctx.createGain(); n.gain.value = v; return n }
const beside = (make, wet) => into => { const out = level(1), side = make(), amount = level(wet); into.connect(out); into.connect(side).connect(amount).connect(out); return out }
const VOICE = {
  phone: () => [filter("highpass", 500), filter("lowpass", 2900), filter("peaking", 1700, 9)],
  radio: () => [filter("highpass", 260), filter("lowpass", 4600), filter("peaking", 2400, 5)],
  muffled: () => [filter("lowpass", 480)],
  echo: () => [beside(() => { const d = ctx.createDelay(1), back = level(0.42); d.delayTime.value = 0.27; d.connect(back).connect(d); return d }, 0.6)],
  hall: () => [beside(() => { const n = ctx.createConvolver(); n.buffer = hall(); return n }, 0.5)],
  robot: () => [into => { const ring = level(0), wave = ctx.createOscillator(); wave.frequency.value = 55; wave.connect(ring.gain); wave.start(); into.connect(ring); return ring }],
}

export function tune(e, c, volume) {
  ctx ??= new AudioContext()
  const kind = JSON.stringify([c.voice, c.clearer, c.rumble])
  let w = wired.get(e)
  if (!w) wired.set(e, w = { from: ctx.createMediaElementSource(e), gain: ctx.createGain(), pan: ctx.createStereoPanner() })
  if (w.kind !== kind) {
    w.from.disconnect()
    const steps = [...c.rumble ? [filter("highpass", 110), filter("lowpass", 9000)] : [], ...c.clearer ? [filter("highpass", 80), filter("peaking", 260, -3), filter("peaking", 3200, 5), ctx.createDynamicsCompressor()] : [], ...VOICE[c.voice]?.() ?? []]
    steps.reduce((into, s) => typeof s === "function" ? s(into) : into.connect(s), w.from).connect(w.gain).connect(w.pan).connect(ctx.destination)
    w.kind = kind
  }
  w.gain.gain.value = volume
  w.pan.pan.value = (c.pan ?? 0) / 100
}
