import { at, button, h, put } from "./kit.js"
import { leftOf, shifted, shotAt } from "./timeline.js"

export function crop(ed, p, index) {
  const box = h("div", { className: "stack crop" }), video = h("video", { muted: true, playsInline: true, preload: "auto", src: at("source", ed.run.name, p.clip) }), frames = h("div", { className: "frames" }), about = h("div", { className: "between" })
  const original = h("div", { className: "original" }, video, frames)
  let which = 0

  const told = () => ed.plan()?.picks[index], size = () => ed.sizes()?.[p.clip]
  function time() {
    const now = ed.player.source()
    return now?.pick === index ? now.time : told().start
  }
  function show(shots) {
    const before = told().shots
    told().shots = shots
    for (const part of ed.plan().parts.filter(x => x.pick === index && shotAt(shots, x.from) === which)) {
      shots[which].crops.forEach((c, i) => { part.crops[i] = [part.crops[i][0] + c[0] - before[which].crops[i][0], c[1], c[2], c[3]] })
      part.moves = part.moves.map(([t, x]) => [t, x + shots[which].crops[0][0] - before[which].crops[0][0]])
    }
    ed.player.draw()
    place()
  }

  function place() {
    const shot = told().shots[which], [wide, tall] = size()
    shot.crops.forEach((c, i) => {
      const left = i ? c[0] : leftOf(shot, time()), frame = frames.children[i]
      Object.assign(frame.style, { left: `${left / wide * 100}%`, top: `${c[1] / tall * 100}%`, width: `${c[2] / wide * 100}%`, height: `${c[3] / tall * 100}%` })
    })
  }

  function handle(panel, many) {
    const move = (from, dx, dy) => show(shifted(from, which, panel, dx, dy, size()))
    const done = () => ed.change(p, { shots: told().shots })
    return h("div", { className: "frame", tabIndex: 0, role: "group", ariaLabel: `${many > 1 ? `Crop ${panel + 1} of ${many}` : "Crop"}. Move it with the arrow keys.`,
      onpointerdown: e => {
        const { currentTarget: me } = e, from = structuredClone(told().shots), scale = size()[0] / original.clientWidth
        e.preventDefault()
        me.focus({ preventScroll: true })
        me.setPointerCapture(e.pointerId)
        let moved = false
        me.onpointermove = now => { moved = true; move(from, (now.clientX - e.clientX) * scale, (now.clientY - e.clientY) * scale) }
        me.onpointerup = me.onpointercancel = () => { me.onpointermove = me.onpointerup = me.onpointercancel = null; if (moved) done() }
      },
      onkeydown: e => {
        const [x, y] = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key] ?? []
        if (x === undefined) return
        e.preventDefault()
        move(told().shots, x * size()[0] / 100, y * size()[1] / 100)
      }, onkeyup: e => { if (e.key.startsWith("Arrow")) done() } })
  }

  function sync() {
    if (!told()?.shots?.length || !size()) return put(box)
    const { shots, framed } = told(), at = time(), [wide, tall] = size()
    which = Math.min(shotAt(shots, at), shots.length - 1)
    const { crops } = shots[which], fixed = crops.every(c => c[2] === wide && c[3] === tall)
    if (Math.abs(video.currentTime - at) > 0.04) video.currentTime = at
    original.style.aspectRatio = `${wide} / ${tall}`
    if (frames.children.length !== crops.length) put(frames, crops.map((_, i) => handle(i, crops.length)))
    original.classList.toggle("whole", fixed)
    const go = by => ed.player.reach(index, Math.max(shots[which + by].at, p.start) + 0.05)
    put(about, h("span", { className: "soft" }, !framed ? ed.framing() ? "Finding out where people sit. This takes a few seconds." : "Not looked at yet, so this is a guess." : fixed ? "The whole picture is shown, so there is nothing to move." : "Drag the frame over the original to choose what is shown."),
      h("div", { className: "actions" }, shots.length > 1 && [button("‹", () => go(-1), { ariaLabel: "Shot before", disabled: !which }), h("span", { className: "soft num" }, `Shot ${which + 1} of ${shots.length}`), button("›", () => go(1), { ariaLabel: "Next shot", disabled: which === shots.length - 1 })],
        p.shots && button("Let the program decide", () => ed.change(p, { shots: undefined }), { className: "plain" })))
    if (!box.children.length) put(box, h("h3", {}, "What is shown"), original, about)
    place()
  }
  return { box, sync }
}
