import test from "node:test"
import assert from "node:assert/strict"
import { joined, leftOf, partAt, shifted, shotAt, wordsAt } from "../studio/timeline.js"

const parts = [{ clip: "a", from: 10, seconds: 2, at: 0 }, { clip: "a", from: 12, seconds: 1, at: 2 }, { clip: "a", from: 15, seconds: 3, at: 3 }]
test("a time in the video finds its place in the recording", () => {
  assert.deepEqual([0, 1.9, 2, 3.5, 99].map(t => partAt(parts, t)), [0, 0, 1, 2, 2])
})
test("two parts that follow on are played without a jump", () => {
  assert.deepEqual([joined(parts[0], parts[1]), joined(parts[1], parts[2]), joined(parts[0], { ...parts[1], clip: "b" })], [true, false, false])
})
test("the words are those of the moment they stand in", () => {
  const events = [{ from: 0, to: 1, words: "x" }, { from: 1, to: 2, words: "" }, { from: 2, to: 3, words: "y" }]
  assert.deepEqual([0.5, 1, 2.2, 3, 9].map(t => wordsAt(events, t)), ["x", "", "y", "y", "y"])
})
test("a crop glides to where the person went", () => {
  const part = { crops: [[100, 0, 600, 1080]], moves: [[5, 300]] }
  assert.deepEqual([4, 5, 5.35, 5.7, 9].map(t => Math.round(leftOf(part, t))), [100, 100, 200, 300, 300])
})
test("a crop that is dragged stays inside the picture, with everywhere it glides to", () => {
  const shots = [{ at: 0, crops: [[100, 0, 600, 1000]], moves: [[5, 300]] }, { at: 9, crops: [[0, 0, 1080, 540], [50, 60, 540, 640]], moves: [] }], size = [1920, 1080]
  assert.deepEqual(shifted(shots, 0, 0, 50, 20, size)[0], { at: 0, crops: [[150, 20, 600, 1000]], moves: [[5, 350]] })
  assert.deepEqual(shifted(shots, 0, 0, -500, 900, size)[0], { at: 0, crops: [[0, 80, 600, 1000]], moves: [[5, 200]] })
  assert.deepEqual(shifted(shots, 0, 0, 5000, 0, size)[0].moves, [[5, 1320]])
  assert.deepEqual(shifted(shots, 1, 1, 10, 10, size)[1].crops, [[0, 0, 1080, 540], [60, 70, 540, 640]])
  assert.deepEqual(shots[0].crops, [[100, 0, 600, 1000]])
})
test("the shot at a time is the last one that began", () => {
  assert.deepEqual([0, 8, 9, 20].map(t => shotAt([{ at: 1 }, { at: 9 }], t)), [0, 0, 1, 1])
})
