import test from "node:test"
import assert from "node:assert/strict"
import { carry, changed, follow, iso, likely, marked, merge, missing, next, note, problems, restore, same, settle, shown, shownIn, stuck, worries } from "../studio/records.js"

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

const records = more => ({ videos: [], posts: [], deals: [], companies: [], campaigns: [], ...structuredClone(more) })
const titles = state => state.videos.map(v => v.title)
test("two windows keep what each of them added", () => {
  const was = records({ videos: [{ id: "a", title: "Old" }] })
  const mine = records({ videos: [{ id: "m", title: "Mine" }, ...was.videos] }), theirs = records({ videos: [{ id: "t", title: "Theirs" }, ...was.videos] })
  assert.deepEqual(titles(merge(mine, was, theirs)), ["Theirs", "Mine", "Old"])
})
test("two windows can change different parts of one record", () => {
  const was = records({ posts: [{ id: "a", text: "Old", date: "", summary: "x" }] }), mine = structuredClone(was), theirs = structuredClone(was), list = mine.posts, open = list[0]
  open.text = "Mine"; theirs.posts[0].date = "2027-01-01"; delete theirs.posts[0].summary
  merge(mine, was, theirs)
  assert.equal(mine.posts[0], open)
  assert.equal(mine.posts, list)
  assert.deepEqual(open, { id: "a", text: "Mine", date: "2027-01-01" })
})
test("where both changed the same part, the one being saved stays", () => {
  const was = records({ posts: [{ id: "a", text: "Old" }] }), mine = structuredClone(was), theirs = structuredClone(was)
  mine.posts[0].text = "Mine"; theirs.posts[0].text = "Theirs"
  assert.equal(merge(mine, was, theirs).posts[0].text, "Mine")
})
test("what one window deleted stays deleted, unless the other was working on it", () => {
  const was = records({ videos: [{ id: "a", title: "A" }, { id: "b", title: "B" }, { id: "c", title: "C" }] }), mine = structuredClone(was), theirs = structuredClone(was)
  mine.videos.splice(0, 1); mine.videos[1].title = "C, better"; theirs.videos.splice(1, 2)
  assert.deepEqual(titles(merge(mine, was, theirs)), ["C, better"])
})
test("the order of a record's fields does not count as a change", () => {
  const was = records({ posts: [{ id: "a", text: "Old", date: "" }] }), mine = records({ posts: [{ date: "", id: "a", text: "Old" }] })
  assert.deepEqual(merge(mine, was, records()).posts, [])
})
test("a company is known by its name", () => {
  const was = records({ companies: [{ name: "Acme", people: [] }] }), mine = structuredClone(was), theirs = structuredClone(was)
  theirs.companies[0].people.push({ name: "Ana" })
  assert.deepEqual(merge(mine, was, theirs).companies, [{ name: "Acme", people: [{ name: "Ana" }] }])
})

const film = (name, moment, text) => ({ name, moment, posts: [{ file: "tiktok", text }] })
test("a draft stays with its moment when the clips change places", () => {
  const run = { videos: [film("clip-1", "a.mp4 46", "Hooks"), film("clip-2", "a.mp4 13", "A camera")] }
  assert.equal(shownIn({ kind: "tiktok", moment: "a.mp4 13", text: "Rewritten" }, run).name, "clip-2")
  assert.equal(shownIn({ kind: "tiktok", moment: "a.mp4 99", text: "Hooks" }, run), undefined)
  assert.equal(shownIn({ kind: "tiktok", moment: "a.mp4 13" }, undefined), undefined)
})
test("a draft from before that is told by its text, and otherwise shows no video at all", () => {
  const kept = carry({ posts: [{ id: "1", kind: "tiktok", clip: "talk/clip-1", text: "A camera" }, { id: "2", kind: "tiktok", clip: "talk/clip-1", text: "Rewritten" }, { id: "3", kind: "tiktok", clip: "talk/reel", text: "x" }, { id: "4", kind: "work", text: "y" }] }, records())
  const run = { videos: [film("clip-1", "a.mp4 46", "Hooks"), film("clip-2", "a.mp4 13", "A camera")] }
  assert.deepEqual(kept.posts.map(p => [p.run, p.moment, "clip" in p]), [["talk", "", false], ["talk", "", false], ["talk", "all", false], [undefined, undefined, false]])
  assert.deepEqual(kept.posts.slice(0, 2).map(p => shownIn(p, run)?.name), ["clip-2", undefined])
})
test("bringing back a version leaves the draft on its own video", () => {
  const p = { kind: "tiktok", title: "", text: "New", status: "Draft", run: "talk", moment: "a.mp4 13", versions: [{ at, was: { kind: "tiktok", title: "", text: "Old", clip: "talk/clip-1" } }] }
  assert.deepEqual(changed(p.versions[0].was, p), ["text"])
  restore(p, p.versions[0], at)
  assert.deepEqual([p.text, p.run, p.moment, "clip" in p], ["Old", "talk", "a.mp4 13", false])
})

const examples = marked(records({ videos: [{ id: "amp", title: "Amp", date: "2026-12-30", edited: at }, { id: "kit", title: "Kit", date: "", edited: at }] }))
test("examples are shown until there is something of your own", () => {
  assert.deepEqual(titles({ videos: shown(examples.videos) }), ["Amp", "Kit"])
  assert.deepEqual(titles({ videos: shown([{ id: "x", title: "Mine" }, ...examples.videos]) }), ["Mine"])
  assert.deepEqual(shown([]), [])
})
test("an example you changed stays, and does not send the others away", () => {
  const now = structuredClone(examples)
  now.videos[0].title = "My amp"
  settle(now, examples)
  assert.deepEqual(titles({ videos: shown(now.videos) }), ["My amp", "Kit"])
  assert.deepEqual(titles({ videos: shown([{ id: "x", title: "Mine" }, ...now.videos]) }), ["Mine", "My amp"])
})
test("a renamed example company is a changed one", () => {
  const was = marked(records({ companies: [{ name: "Acme", people: [] }] })), now = structuredClone(was)
  now.companies[0].name = "Acme Ltd"
  settle(now, was)
  assert.equal(now.companies[0].example, "edited")
})
test("examples stored before they were marked are found, whatever day they were stored", () => {
  const plain = records({ videos: [{ id: "amp", title: "Amp", date: "2026-11-02", edited: at - 9e9 }, { id: "kit", title: "My kit", date: "", edited: at }, { id: "x", title: "Mine" }] })
  assert.deepEqual(carry(plain, examples).videos.map(v => v.example), [true, "edited", undefined])
})
test("being an example does not count as a change, and is not kept in versions", () => {
  const v = structuredClone(examples.videos[0])
  note(v, at + 36e5)
  assert.equal("example" in v.versions[0].was, false)
  assert.deepEqual(changed(v.versions[0].was, { ...v, example: "edited" }), [])
})
test("your name comes over from the window it was changed in", () => {
  const was = records({ name: "Old" })
  assert.equal(merge(records({ name: "Old" }), was, records({ name: "New" })).name, "New")
  assert.equal(merge(records({ name: "Mine" }), was, records({ name: "Old" })).name, "Mine")
})
