import test from "node:test"
import assert from "node:assert/strict"
import { changed, forget, momentOf, remember, sent, withEdits } from "../studio/edits.js"

const shelf = () => { const kept = new Map(); return { getItem: k => kept.get(k) ?? null, setItem: (k, v) => kept.set(k, v), removeItem: k => kept.delete(k) } }
const run = more => ({ name: "talk", stamp: "one", picks: [{ clip: "a.mp4", start: 1, title: "" }], runners_up: [], style: { font: "" }, videos: [{ name: "reel" }], ...more })

test("edits come back after the page was left", () => {
  const store = shelf(), open = withEdits(run(), store)
  assert.equal(open.edited, false)
  open.picks[0].title = "Mine"; open.style.font = "Mine.ttf"
  remember(open, store)
  const back = withEdits(run({ videos: [{ name: "reel", whole: true }] }), store)
  assert.deepEqual([back.edited, back.clash, back.picks[0].title, back.style.font, back.videos[0].whole], [true, false, "Mine", "Mine.ttf", true])
})
test("editing leaves what the engine said alone, so it can be undone", () => {
  const store = shelf(), said = run(), open = withEdits(said, store)
  open.picks[0].title = "Mine"
  remember(open, store); forget("talk", store)
  assert.equal(withEdits(said, store).picks[0].title, "")
})
test("each run has its own edits", () => {
  const store = shelf(), open = withEdits(run(), store)
  remember(open, store)
  assert.equal(withEdits(run({ name: "other" }), store).edited, false)
})
test("a run changed somewhere else since is a clash, until one of the two is chosen", () => {
  const store = shelf(), open = withEdits(run(), store)
  open.picks[0].title = "Mine"
  remember(open, store)
  const back = withEdits(run({ stamp: "two", picks: [] }), store)
  assert.deepEqual([back.clash, back.stamp, back.latest, back.picks[0].title], [true, "one", "two", "Mine"])
  remember({ ...back, stamp: back.latest }, store)
  assert.equal(withEdits(run({ stamp: "two" }), store).clash, false)
})
test("a moment goes by its clip and the time it was first chosen with", () => {
  assert.deepEqual([{ clip: "a b.mp4", start: 4 }, { clip: "a", start: 4.5, says_for: [1, 9] }, { clip: "a", start: 3, says_for: [3, 9], id: 13.96 }].map(momentOf), ["a b.mp4 4.0", "a 1.0", "a 13.96"])
})
test("a changed start keeps the name, and marks the moment as changed", () => {
  const p = { clip: "a", start: 13.96, end: 20, says_for: [13.96, 20] }
  changed(p, { start: 12 })
  assert.deepEqual([momentOf(p), p.start, p.mine], ["a 13.96", 12, true])
  p.says_for = [12, 20]
  changed(p, { start: 11 })
  assert.equal(momentOf(p), "a 13.96")
})
test("a changed title needs no new name", () => {
  const p = { clip: "a", start: 13.96, end: 20 }
  assert.deepEqual(changed(p, { title: "Mine" }), { clip: "a", start: 13.96, end: 20, title: "Mine", mine: true })
})
test("what the page notes for itself is not sent to the engine", () => {
  assert.deepEqual(sent({ clip: "a", start: 1, mine: true, shots: undefined, without: [] }), { clip: "a", start: 1, without: [] })
})
test("a changed look is remembered with the other edits", () => {
  const store = shelf(), open = withEdits(run(), store)
  open.restyled = true
  remember(open, store)
  assert.equal(withEdits(run(), store).restyled, true)
})
