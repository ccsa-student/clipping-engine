import test from "node:test"
import assert from "node:assert/strict"
import { follow, wentOut } from "../studio/records.js"
import { aboutOf, results, traits } from "../studio/results.js"

const today = "2026-12-30", at = (day, hour = 12) => new Date(`2026-12-${String(day).padStart(2, "0")}T${hour}:00:00`).getTime()
const post = more => ({ id: Math.random().toString(36), kind: "tiktok", run: "talk", moment: String(Math.random()), status: "Published", date: "2026-12-01", moved: at(1), text: "x", title: "", ...more })
const seen = (views, more = {}) => post({ views, counted: "2026-12-10", ...more })
const about = more => ({ seconds: 20, score: 80, title: "", says: "It works.", ...more })

test("a clip that went out three days ago asks for its views, once", () => {
  assert.equal(follow("post", post({ date: "2026-12-27" }), today), "Add its views")
  assert.equal(follow("post", post({ date: "2026-12-28", moved: at(28) }), today), "")
  assert.equal(follow("post", post({ date: "2026-12-27", views: 0 }), today), "")
  assert.equal(follow("post", post({ date: "2026-12-27", kind: "news" }), today), "")
  assert.equal(follow("post", post({ date: "2026-12-27", status: "Ready" }), today), "Should be out by now")
})
test("it went out on its date, or on the day it was moved when that was earlier or it has no date", () => {
  assert.equal(wentOut(post({ date: "2026-12-05", moved: at(8) })), "2026-12-05")
  assert.equal(wentOut(post({ date: "2026-12-25", moved: at(8) })), "2026-12-08")
  assert.equal(wentOut(post({ date: "", moved: at(8) })), "2026-12-08")
})
test("each clip is held against the usual of its own app", () => {
  const all = [100, 200, 300].map(v => seen(v)).concat([1000, 3000, 9000].map(v => seen(v, { kind: "shorts" })))
  assert.deepEqual(results(all, today).map(r => [r.post.views, r.times]), [[100, 0.5], [200, 1], [300, 1.5], [1000, 1 / 3], [3000, 1], [9000, 3]])
})
test("with fewer than three clips in an app there is no usual yet", () => {
  assert.deepEqual(results([seen(100), seen(900)], today).map(r => r.times), [null, null])
})
test("views that were counted too early stand there and are not compared", () => {
  const all = [seen(100), seen(200), seen(300), seen(5, { counted: "2026-12-02" })], got = results(all, today)
  assert.deepEqual(got.map(r => [r.early, r.times]), [[false, 0.5], [false, 1], [false, 1.5], [true, null]])
})
test("clips that are out and wait for their views are in the list, the rest is not", () => {
  const waiting = post(), got = results([waiting, post({ status: "Ready" }), seen(9, { kind: "blog" })], today)
  assert.deepEqual(got.map(r => [r.post, r.times, r.early]), [[waiting, null, false]])
})
test("no views at all is a number like any other", () => {
  assert.deepEqual(results([seen(0), seen(0), seen(0)], today).map(r => r.times), [null, null, null])
  assert.deepEqual(results([seen(0), seen(10), seen(20)], today).map(r => r.times), [0, 1, 2])
})
const many = (n, views, more) => Array.from({ length: n }, () => seen(views, { about: about(more) }))
const trait = (posts, name) => traits(results(posts, today)).find(t => t.name === name)

test("with five of each it says which kind did better", () => {
  const got = trait([...many(5, 100, { score: 0 }), ...many(6, 300)], "Who found the moment")
  assert.deepEqual(got.groups.map(g => [g.name, g.count]), [["The program", 6], ["You or an agent", 5]])
  assert.equal(got.groups[0].times / got.groups[1].times, 3)
  assert.equal(got.better, "The program")
})
test("with fewer than five of one kind it does not guess", () => {
  const got = trait([...many(4, 100, { score: 0 }), ...many(9, 300)], "Who found the moment")
  assert.deepEqual([got.better, got.enough], ["", false])
})
test("a small difference is none", () => {
  const got = trait([...many(5, 100, { score: 0 }), ...many(6, 110)], "Who found the moment")
  assert.deepEqual([got.better, got.enough], ["", true])
})
test("one moment that went to three apps counts once", () => {
  const spread = views => { const moment = String(Math.random()); return ["tiktok", "reels", "shorts"].map(kind => seen(views, { kind, moment, about: about() })) }
  assert.deepEqual(trait([...spread(1), ...spread(2), ...spread(3), seen(9, { about: about({ score: 0 }) })], "Who found the moment").groups.map(g => g.count), [1, 3])
})
test("the program's score is judged only on what the program found", () => {
  const got = trait([...many(5, 300, { score: 90 }), ...many(5, 100, { score: 60 }), ...many(3, 50, { score: 0 })], "What the program thought of it")
  assert.deepEqual([got.groups.map(g => g.count), got.better], [[5, 5], "Scored above 75"])
})
test("length, words on top and the first sentence are looked at too", () => {
  const all = [...many(5, 300, { seconds: 15, title: "Hey", says: "Is it? Yes." }), ...many(5, 100, { seconds: 40, says: "Yes. Is it?" })]
  assert.deepEqual(["Length", "Words on top", "First sentence"].map(name => trait(all, name).better), ["Up to 28 s", "With words on top", "A question"])
})
test("clips nothing is known about are left out, and without any there is nothing to say", () => {
  assert.deepEqual(traits(results([seen(1), seen(2), seen(3)], today)), [])
})
test("when all are alike in something, that is not listed", () => {
  assert.equal(trait([...many(9, 100)], "Length"), undefined)
})
test("what is kept about a clip comes from its moments", () => {
  const video = { seconds: 21.4, picks: [{ score: 80, title: "Hey", says: "One. Two." }, { score: 60, title: "", says: "Three." }] }
  assert.deepEqual(aboutOf(video), { seconds: 21.4, score: 70, title: "Hey", says: "One. Two." })
  assert.equal(aboutOf({ seconds: 5, picks: [{ score: 80, says: "a" }, { score: 0, says: "b" }] }).score, 0)
})
