import test from "node:test"
import assert from "node:assert/strict"
import { store } from "../studio/store.js"

const sample = { area: "clips", videos: [{ id: "amp", title: "Example", edited: 1 }], posts: [], deals: [], companies: [], campaigns: [] }
const shelf = (kept = {}) => ({ kept, getItem: k => kept[k] ?? null, setItem(k, v) { kept[k] = v }, removeItem(k) { delete kept[k] }, keys: () => Object.keys(kept) })
const refused = (status, message) => Object.assign(Error(message), { status })
const calm = () => new Promise(done => setTimeout(done, 5))

function server(records = null) {
  const s = { version: records ? "v0" : "", records, saves: 0, off: false, broken: "", ask: async (path, body) => {
    await null
    if (s.off) throw Error("The studio is not running.")
    if (s.broken) throw refused(500, s.broken)
    if (!body) return structuredClone({ version: s.version, records: s.records })
    if (body.version !== s.version) throw refused(409, "Something else was saved")
    s.records = structuredClone(body.records)
    s.version = `v${++s.saves}`
    return { version: s.version }
  } }
  return s
}
async function open(s, storage = shelf(), more = {}) {
  const at = store({ ask: s.ask, storage, sample, ...more })
  await at.load()
  return at
}
const titles = x => x.videos.map(v => v.title)

test("the first visit shows the examples and writes nothing", async () => {
  const s = server(), at = await open(s)
  at.keep()
  await calm()
  assert.deepEqual(titles(at.state), ["Example"])
  assert.equal(s.saves, 0)
})
test("a change is in the file, and there in another browser", async () => {
  const s = server(), at = await open(s)
  at.state.videos.unshift({ id: "a", title: "Mine" })
  at.keep()
  await calm()
  assert.deepEqual(titles(s.records), ["Mine", "Example"])
  assert.deepEqual(titles((await open(s)).state), ["Mine", "Example"])
})
test("an example with parts inside stays an example, and a change to such a part from elsewhere is taken over", async () => {
  const s = server(), given = { ...sample, videos: [{ id: "amp", title: "Example", rows: [{ say: "Hi", done: true }] }] }, one = store({ ask: s.ask, storage: shelf(), sample: given }), two = store({ ask: s.ask, storage: shelf(), sample: given })
  await one.load()
  one.state.name = "Ada"; one.keep()
  await calm()
  assert.equal(one.state.videos[0].example, true)
  await two.load()
  one.state.videos[0].rows[0].say = "Hello"; one.keep()
  await calm()
  two.state.name = "Bea"; two.keep()
  await calm()
  assert.deepEqual([s.records.name, s.records.videos[0].rows[0].say, s.records.videos[0].example], ["Bea", "Hello", "edited"])
})
test("where you are and how a list is sorted stay in the browser", async () => {
  const s = server(), storage = shelf(), at = await open(s, storage)
  Object.assign(at.state, { area: "plan", views: { plan: { find: "x" } } })
  at.keep()
  await calm()
  assert.equal(s.saves, 0)
  const again = await open(s, storage)
  assert.deepEqual([again.state.area, again.state.views.plan.find], ["plan", "x"])
})
test("typing fast is saved in full, one save at a time", async () => {
  const s = server(), at = await open(s)
  for (const title of ["M", "Mi", "Min", "Mine"]) { at.state.videos[0].title = title; at.keep() }
  await calm()
  assert.deepEqual(titles(s.records), ["Mine"])
  assert.ok(s.saves <= 2)
})
test("two windows that change different things both keep them", async () => {
  const s = server({ videos: [{ id: "a", title: "A", hook: "" }] }), one = await open(s), two = await open(s)
  one.state.videos[0].title = "A1"; one.keep()
  two.state.videos[0].hook = "H2"; two.keep()
  await calm()
  assert.deepEqual([s.records.videos[0].title, s.records.videos[0].hook], ["A1", "H2"])
  assert.deepEqual([two.state.videos[0].title, two.state.videos[0].hook], ["A1", "H2"])
})
test("what changed elsewhere comes in on asking, and the page is told once", async () => {
  let drawn = 0
  const s = server({ videos: [{ id: "a", title: "A" }] }), one = await open(s), two = await open(s, shelf(), { redraw: () => drawn++ }), held = two.state.videos[0]
  one.state.videos[0].title = "A1"; one.keep()
  await calm()
  await two.pull()
  await two.pull()
  assert.equal(held.title, "A1")
  assert.equal(drawn, 1)
})
test("with the studio stopped a change waits, and is saved when it is back", async () => {
  const said = [], s = server(), storage = shelf(), at = await open(s, storage, { tell: text => said.push(text), later: act => { at.again = act } })
  s.off = true
  at.state.videos.unshift({ id: "a", title: "Mine" }); at.keep()
  await calm()
  at.keep()
  await calm()
  assert.equal(said.length, 1)
  s.off = false
  at.again()
  await calm()
  assert.deepEqual(titles(s.records), ["Mine", "Example"])
  assert.equal(storage.keys().filter(k => k.startsWith("studio-unsaved/")).length, 0)
})
test("a change that was still waiting when the page closed is there next time, next to newer ones", async () => {
  const s = server({ videos: [{ id: "a", title: "A" }] }), storage = shelf(), at = await open(s, storage, { later: () => {} })
  s.off = true
  at.state.videos.push({ id: "b", title: "Waiting" }); at.keep()
  await calm()
  s.off = false
  const other = await open(s)
  other.state.videos[0].title = "A1"; other.keep()
  await calm()
  const again = await open(s, storage)
  await calm()
  assert.deepEqual(titles(again.state).sort(), ["A1", "Waiting"])
  assert.deepEqual(titles(s.records).sort(), ["A1", "Waiting"])
  assert.equal(storage.keys().filter(k => k.startsWith("studio-unsaved/")).length, 0)
})
test("what a browser kept from before moves into the file once, without its examples", async () => {
  const old = { area: "publish", name: "Ada", videos: [{ id: "a", title: "Old", edited: 5 }, { id: "amp", title: "Example", edited: 1, example: true }], posts: [{ id: "p", kind: "tiktok", text: "", title: "" }] }
  const s = server({ videos: [{ id: "b", title: "New" }] }), storage = shelf({ "studio-1": JSON.stringify(old) }), at = await open(s, storage)
  await calm()
  assert.deepEqual([titles(s.records), s.records.posts.length, s.records.name, at.state.area], [["Old", "New"], 1, "Ada", "publish"])
  at.state.videos.splice(0, 1); at.keep()
  await calm()
  assert.deepEqual(titles((await open(s, storage)).state), ["New"])
  assert.equal(JSON.parse(storage.kept["studio-1-moved"]).name, "Ada")
})
test("of two copies of one record the one changed last is kept", async () => {
  const s = server({ videos: [{ id: "a", title: "Newer", edited: 9 }, { id: "b", title: "Older", edited: 2 }] })
  const old = { videos: [{ id: "a", title: "Old", edited: 5 }, { id: "b", title: "Changed since", edited: 5 }] }
  assert.deepEqual(titles((await open(s, shelf({ "studio-1": JSON.stringify(old) }))).state), ["Newer", "Changed since"])
})
test("a file that cannot be read is said, and nothing is written over it", async () => {
  const s = server({ videos: [] })
  s.broken = "records.json cannot be read."
  const at = await open(s)
  assert.equal(at.wrong(), "records.json cannot be read.")
  at.state.videos.unshift({ id: "a", title: "Mine" }); at.keep()
  s.broken = ""
  await calm()
  assert.equal(s.saves, 0)
  await at.load()
  assert.equal(at.wrong(), "")
  assert.deepEqual(titles(at.state), [])
})
