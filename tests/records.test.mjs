import test from "node:test"
import assert from "node:assert/strict"
import { carry, changed, follow, iso, likely, missing, next, note, problems, restore, same, stuck, worries } from "../studio/records.js"

const today = "2026-12-30", at = Date.parse("2026-12-30T12:00")
const video = more => ({ title: "Amp", status: "Idea", hook: "", thumb: "", date: "", ...more })
const deal = more => ({ status: "Talking", fee: 100, person: "Ana", what: "One clip", due: "2027-01-20", payBy: "", step: { text: "Call", date: "2027-01-02" }, log: [{ at: "2026-12-29", kind: "Call", text: "" }], moved: at, ...more })

test("dates are the ones on this computer's calendar", () => assert.equal(iso(new Date(2026, 0, 5, 0, 30)), "2026-01-05"))

test("a video needs its script before it counts as scripted", () => {
  assert.deepEqual(missing("video", video(), "Scripted"), ["a script"])
  assert.deepEqual(missing("video", video({ rows: [{ say: "Hello", show: "" }] }), "Scripted"), [])
})
test("what an earlier stage needs is still asked for later", () =>
  assert.deepEqual(missing("video", video({ rows: [{ say: "Hello", show: "Bench", done: false }] }), "Ready"), ["1 shot still to film", "a date", "words on the thumbnail"]))
test("the next stage follows, and the last one has none", () => {
  assert.equal(next("video", video()), "Scripted")
  assert.equal(next("video", video({ status: "Published" })), undefined)
  assert.equal(next("deal", deal({ status: "Lost" })), undefined)
})
test("a deal needs a fee before an offer and a payment date once invoiced", () => {
  assert.deepEqual(missing("deal", deal({ fee: 0 }), "Offer sent"), ["a fee"])
  assert.deepEqual(missing("deal", deal(), "Invoiced"), ["the day they should pay"])
})

test("a post needs text, a title where people see one, and has to fit", () => {
  assert.deepEqual(problems({ kind: "news", title: "", text: "" }), ["Write the text", "Write a title"])
  assert.deepEqual(problems({ kind: "thread", title: "", text: `ok\n---\n${"a".repeat(281)}` }), ["Post 2 is 1 character too long"])
  assert.deepEqual(problems({ kind: "work", title: "", text: "Hello" }), [])
})
test("a post with problems is not ready", () =>
  assert.deepEqual(missing("post", { kind: "work", title: "", text: "", date: "" }, "Ready"), ["Write the text", "a date"]))

test("edits in one sitting keep one earlier version", () => {
  const v = video({ edited: at - 36e5 })
  note(v, at); v.title = "B"; note(v, at + 1000); v.title = "C"
  assert.deepEqual(v.versions.map(x => x.was.title), ["Amp"])
  note(v, at + 36e5)
  assert.deepEqual(v.versions.map(x => x.was.title), ["Amp", "C"])
})
test("a version says what changed and does not hold other versions", () => {
  const v = video({ edited: 1 })
  note(v, at); v.title = "B"; v.hook = "Hi"
  assert.deepEqual(changed(v.versions[0].was, v), ["title", "hook"])
  assert.equal("versions" in v.versions[0].was, false)
})
test("bringing back a version can itself be undone, and a post comes back as a draft", () => {
  const p = { kind: "work", title: "", text: "Old", status: "Published", edited: 1 }
  note(p, at); p.text = "New"
  restore(p, p.versions[0], at + 1000)
  assert.equal(p.text, "Old"); assert.equal(p.status, "Draft")
  assert.equal(p.versions.at(-1).was.text, "New")
})

test("a video that has not moved for three weeks is stuck, an idea or a published one never is", () => {
  const old = { moved: at - 22 * 864e5 }
  assert.equal(stuck(video({ status: "Scripted", ...old }), at), 22)
  assert.equal(stuck(video(old), at), 0)
  assert.equal(stuck(video({ status: "Published", ...old }), at), 0)
})
test("a deal says what is wrong, worst first", () => {
  assert.deepEqual(worries(deal(), today), [])
  assert.deepEqual(worries(deal({ status: "Invoiced", payBy: "2026-12-18" }), today), ["12 days late"])
  assert.deepEqual(worries(deal({ step: null }), today), ["No next step"])
  assert.deepEqual(worries(deal({ step: { text: "Call", date: "2026-12-29" }, log: [{ at: "2026-12-10" }] }), today), ["Next step overdue", "Quiet for 20 days"])
  assert.deepEqual(worries(deal({ status: "Paid", step: null, log: [] }), today), [])
})
test("the forecast weighs open deals and leaves out paid and lost ones", () =>
  assert.equal(likely([deal({ fee: 1000 }), deal({ fee: 1000, status: "Agreed" }), deal({ status: "Paid" }), deal({ status: "Lost" })]), 1150))

test("a name typed in another case is the same one", () => {
  assert.equal(same(["Repairs"], " repairs "), "Repairs")
  assert.equal(same(["Repairs"], "Tools"), "Tools")
})
test("a published video and a post that is due say so", () => {
  assert.equal(follow("video", video(), today), "Write a script")
  assert.equal(follow("video", video({ status: "Ready", date: "2026-12-29" }), today), "Should be out by now")
  assert.equal(follow("post", { kind: "work", title: "", text: "Hi", date: today, status: "Ready" }, today), "Goes out today")
})

test("what was saved before the new screens is carried over", () => {
  const sample = { videos: [{ id: "amp", title: "Sample", series: "Repairs", hours: 9 }], posts: [{ id: "news", kind: "news", video: "turntable" }], deals: [{ id: "d1", company: "Harrow Flux", log: [] }], companies: [{ name: "Harrow Flux", people: [] }] }
  const got = carry({ ideas: [{ id: "amp", title: "Mine", rows: [{ say: "Hi", show: "" }] }, { id: "x", title: "Own" }], idea: "amp", pieces: [{ id: "news", name: "Newsletter", state: "ready", day: 1, title: "T", text: "Hi" }], piece: "news", scripts: [{ id: "s", title: "Script", rows: [{ say: "Yo", show: "" }] }],
    deals: [{ id: "d1", who: "Harrow Flux", stage: "Making", fee: 5, due: "2027-01-08", flags: [] }, { id: "z", who: "New Co", stage: "Invoiced", fee: 5, due: "2026-12-18", flags: [] }] }, sample, at)
  assert.deepEqual(got.videos.map(v => [v.title, v.status, v.series]), [["Mine", "Scripted", "Repairs"], ["Own", "Idea", ""], ["Script", "Scripted", ""]])
  assert.deepEqual([got.posts[0].kind, got.posts[0].status, got.posts[0].date, got.posts[0].video], ["news", "Ready", "2026-12-31", "turntable"])
  assert.deepEqual(got.deals.map(d => [d.company, d.status, d.payBy]), [["Harrow Flux", "Agreed", ""], ["New Co", "Invoiced", "2026-12-18"]])
  assert.deepEqual(got.companies.map(c => c.name), ["Harrow Flux", "New Co"])
  assert.equal(["ideas", "idea", "pieces", "piece", "scripts"].some(k => k in got), false)
  assert.deepEqual(carry(got, sample, at), got)
})
