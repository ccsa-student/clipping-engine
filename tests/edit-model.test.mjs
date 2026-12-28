import { test } from "node:test"
import assert from "node:assert/strict"
import * as m from "../studio/edit-model.js"

const clip = (id, start, length, more = {}) => ({ id, start, in: 0, out: length, speed: 1, max: 60, keys: {}, ...more })
const project = (...tracks) => ({ magnet: true, tracks: tracks.map(([kind, ...clips], i) => ({ id: `t${i}`, kind, clips })) })
const spans = track => track.clips.map(c => [c.start, m.end(c)])

test("a split leaves both halves where they were, in the clip's own time", () => {
  const p = project(["main", clip("a", 0, 10, { speed: 2, out: 20, in: 0 })])
  m.split(p, 4, ["a"])
  assert.deepEqual(spans(p.tracks[0]), [[0, 4], [4, 10]])
  assert.deepEqual(p.tracks[0].clips.map(c => [c.in, c.out]), [[0, 8], [8, 20]])
})

test("without a selection everything under the playhead is split, locked tracks are not", () => {
  const p = project(["main", clip("a", 0, 10)], ["text", clip("b", 2, 4)], ["audio", clip("c", 0, 10)])
  p.tracks[2].locked = true
  m.split(p, 3, [])
  assert.deepEqual(p.tracks.map(t => t.clips.length), [2, 2, 1])
})

test("split halves keep a movement going across the cut", () => {
  const p = project(["main", clip("a", 0, 10, { x: 0, keys: { x: [[0, 0], [10, 100]] } })])
  m.split(p, 4, ["a"])
  const [a, b] = p.tracks[0].clips
  assert.equal(m.valueAt(a, "x", 4), 40)
  assert.equal(m.valueAt(b, "x", 4), 40)
  assert.equal(m.valueAt(b, "x", 10), 100)
})

test("the magnet closes gaps on the main track only", () => {
  const p = project(["main", clip("a", 0, 5), clip("b", 5, 5), clip("c", 10, 5)], ["overlay", clip("o", 7, 2)])
  m.remove(p, ["b"])
  assert.deepEqual(spans(p.tracks[0]), [[0, 5], [5, 10]])
  assert.deepEqual(spans(p.tracks[1]), [[7, 9]])
})

test("trimming stops at the footage, at the neighbour and before nothing is left", () => {
  const p = project(["audio", clip("a", 5, 5, { in: 2, out: 7, max: 9 }), clip("b", 11, 3)])
  m.trim(p, "a", "left", 0)
  assert.deepEqual([p.tracks[0].clips[0].start, p.tracks[0].clips[0].in], [3, 0])
  m.trim(p, "a", "right", 30)
  assert.equal(m.end(p.tracks[0].clips[0]), 11)
  m.trim(p, "a", "right", 0)
  assert.ok(m.end(p.tracks[0].clips[0]) > 3)
})

test("cutting away one side of the playhead keeps the other", () => {
  const p = project(["main", clip("a", 0, 10)])
  m.cutSide(p, 4, "left", ["a"])
  assert.deepEqual([spans(p.tracks[0])[0], p.tracks[0].clips[0].in], [[0, 6], 4])
})

test("a clip dropped between two on the main track goes in between", () => {
  const p = project(["main", clip("a", 0, 5), clip("b", 5, 5), clip("c", 10, 2)])
  m.move(p, "c", "t0", 4)
  assert.deepEqual(p.tracks[0].clips.map(c => c.id), ["a", "c", "b"])
  assert.deepEqual(spans(p.tracks[0]), [[0, 5], [5, 7], [7, 12]])
})

test("a clip dropped on another away from the main track lands beside it", () => {
  const p = project(["text", clip("a", 0, 5), clip("b", 8, 4)])
  m.move(p, "b", "t0", 3)
  assert.deepEqual(spans(p.tracks[0]), [[0, 5], [5, 9]])
})

test("snapping takes the nearest edge within reach", () => {
  assert.equal(m.snap(4.9, [0, 5, 5.2], 0.2), 5)
  assert.equal(m.snap(4.5, [0, 5], 0.2), 4.5)
})

test("subtitles survive being read and written", () => {
  const text = "1\n00:00:00,500 --> 00:00:01,250\nHello there\n\n2\n00:01:02,000 --> 00:01:03,000\nBye\n"
  assert.deepEqual(m.parseSrt(text.replaceAll("\n", "\r\n"))[1], { from: 62, to: 63, text: "Bye" })
  assert.equal(m.toSrt(m.parseSrt(text)), text)
})

const ramp = [[0, 0.5], [0.5, 4], [1, 0.5]]

test("a speed curve changes how long a clip lasts, and still ends on its last picture", () => {
  const c = clip("a", 0, 10, { curve: ramp })
  const long = m.length(c)
  assert.ok(long > 5 && long < 10)
  assert.ok(Math.abs(m.sourceAt(c, 0)) < 1e-6 && Math.abs(m.sourceAt(c, long) - 10) < 0.02)
  assert.ok(m.sourceAt(c, long * 0.2) < 1.6)
})

test("splitting a curved clip changes neither its length nor what is shown when", () => {
  const p = project(["main", clip("a", 0, 10, { curve: ramp })]), whole = structuredClone(p.tracks[0].clips[0]), long = m.length(whole)
  m.split(p, long * 0.4, ["a"])
  const [a, b] = p.tracks[0].clips
  assert.ok(Math.abs(m.end(b) - long) < 0.05)
  assert.ok(Math.abs(m.sourceAt(b, long * 0.3) - m.sourceAt(whole, long * 0.7)) < 0.1)
  assert.ok(Math.abs(a.out - b.in) < 1e-6)
})

test("movement can ease in and out", () => {
  const c = clip("a", 0, 10, { keys: { x: [[0, 0], [10, 100]] } })
  assert.equal(m.valueAt({ ...c, ease: "smooth" }, "x", 5), 50)
  assert.ok(m.valueAt({ ...c, ease: "smooth" }, "x", 2) < 15 && m.valueAt({ ...c, ease: "out" }, "x", 2) > 30)
})

const heard = (seconds, loud) => Float32Array.from({ length: seconds * 40 }, (_, i) => loud(i / 40) ? 0.6 : 0.004)

test("gaps in the talk are found with a little air left around them", () => {
  const gaps = m.quiet(heard(10, t => t < 3 || t > 5), 0, 10, 0.5)
  assert.equal(gaps.length, 1)
  assert.ok(gaps[0][0] > 3 && gaps[0][0] < 3.3 && gaps[0][1] < 5.05 && gaps[0][1] > 4.7)
})

test("beats are found where the sound jumps", () => {
  const beats = m.beats(heard(4, t => t % 0.5 < 0.1))
  assert.ok(beats.length >= 6 && beats.length <= 8)
  for (const b of beats) assert.ok(Math.abs(b / 0.5 - Math.round(b / 0.5)) < 0.12)
})

test("cutting out stretches closes the holes and takes the words with them", () => {
  const p = project(["text", clip("w", 1, 1), clip("x", 7, 1)], ["main", clip("a", 0, 10)])
  m.cutOut(p, [[3, 5]])
  assert.equal(m.end(p.tracks[1].clips.at(-1)), 8)
  assert.deepEqual(spans(p.tracks[0]), [[1, 2], [5, 6]])
})

test("a place in the footage can be found on the timeline again, at any speed", () => {
  for (const c of [clip("a", 3, 10, { speed: 2 }), clip("a", 3, 10, { curve: ramp })]) for (const at of [0, 1, m.length(c) * 0.7]) assert.ok(Math.abs(m.timeOf(c, m.sourceAt(c, at)) - at) < 0.02)
})

test("captions stay on their words when the footage is sped up, split or removed", () => {
  const cap = (id, start, length) => ({ ...clip(id, start, length), caption: true })
  const p = project(["text", cap("w", 2, 2), cap("x", 8, 1)], ["main", clip("a", 0, 10, { media: "v" })])
  const held = m.pin(p)
  p.tracks[1].clips[0].speed = 2
  m.repin(p, held)
  assert.deepEqual(spans(p.tracks[0]), [[1, 2], [4, 4.5]])
  const again = m.pin(p)
  m.split(p, 3, ["a"])
  p.tracks[1].clips.shift()
  m.pack(p, p.tracks[1])
  m.repin(p, again)
  assert.deepEqual(spans(p.tracks[0]), [[1, 1.5]])
})

test("an overlay that starts exactly at a cut follows the clip it sits on", () => {
  const p = project(["overlay", clip("o", 4.999, 2)], ["main", clip("a", 0, 5, { media: "v" }), clip("b", 5, 5, { media: "w" })])
  const held = m.pin(p)
  p.tracks[1].clips.unshift(clip("new", -1, 3, { media: "x" }))
  m.pack(p, p.tracks[1])
  m.repin(p, held)
  assert.ok(Math.abs(p.tracks[0].clips[0].start - 7.999) < 0.01)
})
