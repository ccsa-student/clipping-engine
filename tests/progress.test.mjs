import test from "node:test"
import assert from "node:assert/strict"
import { reading } from "../studio/progress.js"

const at = (...lines) => reading({ lines })
test("before the first step it is starting", () => {
  assert.deepEqual(at(), { step: -1, say: "Starting the engine", share: null })
})
test("each step says what it does, also before its first line", () => {
  assert.deepEqual(at("watch"), { step: 0, say: "Listening to what is said", share: null })
  assert.deepEqual(at("watch", "pick", "frame"), { step: 2, say: "Finding out where people sit in the picture", share: null })
  assert.equal(at("watch", "pick", "frame", "render", "post").say, "Making covers and checking the result")
})
test("hearing a recording shows how far it is", () => {
  assert.deepEqual(at("watch", "  watching my talk.mp4"), { step: 0, say: "Listening to my talk.mp4", share: null })
  assert.deepEqual(at("watch", "  watching my talk.mp4", "  hearing my talk.mp4, 40%"), { step: 0, say: "Listening to my talk.mp4", share: 0.4 })
})
test("a slower way of listening is said, and the share stays", () => {
  const slow = "  the graphics card cannot be used here, so this takes longer (no cublas)"
  assert.deepEqual(at("watch", "  watching a.mp4", slow), { step: 0, say: "Listening to a.mp4. The graphics card cannot be used here, so this takes longer.", share: null })
})
test("rendering counts all videos together", () => {
  assert.deepEqual(at("render", "  rendering clip-2, 2 of 4"), { step: 3, say: "Making clip 2 of 4", share: 0.25 })
  assert.deepEqual(at("render", "  rendering clip-2, 2 of 4, 40%"), { step: 3, say: "Making clip 2 of 4", share: 0.35 })
  assert.deepEqual(at("render", "  rendering reel, 1 of 1, 60%"), { step: 3, say: "Making the reel", share: 0.6 })
})
test("lines from an earlier step are not taken for this one", () => {
  assert.equal(at("watch", "  hearing a.mp4, 100%", "pick", "  1. 12.0 s  a.mp4 0:03  Hello, 50%").say, "Choosing the moments")
})
