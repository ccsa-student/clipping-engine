import test from "node:test"
import assert from "node:assert/strict"
import { after, before, choices, inside, kept, leave, reach, take, toggle } from "../studio/said.js"

const lines = [
  { from: 0, to: 2, text: "Nobody tells you this." }, { from: 2.2, to: 4, text: "It is dull." }, { from: 4.1, to: 6, text: "I bought a camera." },
  { from: 6.1, to: 8, text: "Um, well." }, { from: 8, to: 8, marker: "Good bit" }, { from: 8.2, to: 10, text: "Nobody noticed." }, { from: 10.4, to: 12, text: "That was it." },
]
const pick = more => ({ clip: "a.mp4", start: 4.1, end: 10, ...more })
const says = p => lines.filter(l => kept(l, p)).map(l => l.text)

test("a sentence in the middle is left out and comes back", () => {
  const without = toggle(pick(), lines, 3)
  assert.deepEqual(without, { start: 4.1, end: 10, without: [[6.1, 8]] })
  assert.deepEqual(says(pick(without)), ["I bought a camera.", "Nobody noticed."])
  assert.deepEqual(toggle(pick(without), lines, 3), { start: 4.1, end: 10, without: [] })
})
test("leaving out the first or the last one makes the moment shorter", () => {
  assert.deepEqual(toggle(pick(), lines, 2), { start: 6.1, end: 10, without: [] })
  assert.deepEqual(toggle(pick(), lines, 5), { start: 4.1, end: 8, without: [] })
  assert.deepEqual(toggle(pick({ without: [[6.1, 8]] }), lines, 2), { start: 8.2, end: 10, without: [] })
})
test("a sentence before or after comes in, with what lies between", () => {
  assert.deepEqual(toggle(pick(), lines, 6), { start: 4.1, end: 12, without: [] })
  assert.deepEqual(toggle(pick(), lines, 0), { start: 0, end: 10, without: [] })
  assert.deepEqual(toggle(pick({ without: [[6.1, 8]] }), lines, 6), { start: 4.1, end: 12, without: [[6.1, 8]] })
})
test("edges set by hand stay where they are", () => {
  assert.deepEqual(toggle(pick({ start: 3.9, end: 10.3 }), lines, 3), { start: 3.9, end: 10.3, without: [[6.1, 8]] })
})
test("the last sentence of a moment cannot be left out", () => {
  assert.equal(toggle(pick({ start: 4.1, end: 6 }), lines, 2), null)
})
test("neighbours left out become one part, and splitting it keeps the rest out", () => {
  const wide = pick({ start: 0, end: 12 }), one = { ...wide, ...toggle(wide, lines, 1) }, two = { ...one, ...toggle(one, lines, 2) }, three = { ...two, ...toggle(two, lines, 3) }
  assert.deepEqual(three.without, [[2.2, 8]])
  assert.deepEqual(says({ ...three, ...toggle(three, lines, 2) }), ["Nobody tells you this.", "I bought a camera.", "Nobody noticed.", "That was it."])
})
test("a part cut out by hand inside a sentence stays cut out", () => {
  assert.deepEqual(toggle(pick({ without: [[4.2, 4.4]] }), lines, 3).without, [[4.2, 4.4], [6.1, 8]])
})
test("a moment in which nobody talks can grow over a sentence", () => {
  assert.deepEqual(toggle({ start: 12.5, end: 15 }, lines, 6), { start: 10.4, end: 15, without: [] })
})
test("two clicks take everything between them, in either order", () => {
  assert.deepEqual(take(lines, 5, 2), { start: 4.1, end: 10 })
})
test("what stands around a moment can be shown with it", () => {
  assert.deepEqual([before(lines, pick(), 2), inside(lines, pick()), after(lines, pick(), 2)], [[0, 1], [2, 3, 4, 5], [6]])
})
test("a choice inside a moment can be left out, or put back once it is", () => {
  const p = pick()
  assert.deepEqual(choices(lines, [p], 3, 3), { inside: 0, out: true, joins: [] })
  assert.deepEqual(leave(p, lines, 3, 3, false), { start: 4.1, end: 10, without: [[6.1, 8]] })
  const cut = pick({ without: [[6.1, 8]] })
  assert.deepEqual(choices(lines, [cut], 3, 3), { inside: 0, out: false, joins: [] })
  assert.deepEqual(leave(cut, lines, 3, 3, true).without, [])
})
test("a choice that touches a moment can join it, and one elsewhere cannot", () => {
  assert.deepEqual(choices(lines, [pick(), pick({ start: 0, end: 2 })], 6, 6), { inside: -1, out: false, joins: [0] })
  assert.deepEqual(choices(lines, [pick({ start: 0, end: 2 })], 5, 6), { inside: -1, out: false, joins: [] })
  assert.deepEqual(reach(pick({ without: [[6.1, 8]] }), lines, 5, 6), { start: 4.1, end: 12, without: [[6.1, 8]] })
})
