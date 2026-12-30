import test from "node:test"
import assert from "node:assert/strict"
import { forget, remember, withEdits } from "../studio/edits.js"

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
