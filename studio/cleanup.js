import { ask, button, day, h, notice, put, sheet, state } from "./kit.js"

export const spoken = name => name.replace(/^\d{4}-\d\d-\d\d-/, "").replaceAll("-", " ").replace(/^./, c => c.toUpperCase())
const weight = n => n >= 1e9 ? `${(n / 1e9).toFixed(1)} GB` : n >= 1e6 ? `${Math.round(n / 1e6)} MB` : "Under 1 MB"
const many = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`

const sure = (title, act, ...kids) => new Promise(done => {
  const yes = button("Delete it", async () => { yes.disabled = true; await act(); box.close() }, { className: "danger" })
  const box = sheet(title, kids, h("div", { className: "actions" }, yes, button("Keep it", () => box.close())))
  box.addEventListener("close", done)
})

export async function remove({ name, videos }, erase) {
  const told = (await ask("/api/disk")).runs.find(r => r.name === name) ?? { videos: 0, working: 0, copies: 0 }
  const drafts = state.posts.filter(p => p.run === name && !p.archived && p.status !== "Published").length
  await sure(`Delete ${spoken(name)}?`, () => erase(name), h("p", {}, "This cannot be undone. What goes:"),
    h("ul", {}, h("li", {}, `${videos.length ? `${many(videos.length, "finished video")}, with covers, texts and your edits` : "Everything that was made so far"}. ${weight(told.videos)}`),
      told.copies > 0 && h("li", {}, `The recordings you dropped in for it. ${weight(told.copies)}. The studio works on copies, so check that you still have the originals.`),
      told.working > 0 && h("li", {}, `Its working files. ${weight(told.working)}`)),
    drafts > 0 && h("p", {}, `${many(drafts, "draft")} on Publish ${drafts === 1 ? "keeps its" : "keep their"} text and ${drafts === 1 ? "loses its" : "lose their"} video.`),
    h("p", { className: "soft" }, "Recordings in your own folders stay where they are."))
}

export default async function cleanup(erase) {
  const body = h("div", { className: "stack" }), box = sheet("Clean up", body)
  box.classList.add("wide")
  const tell = e => notice(e.message)
  const row = (name, more, size, act) => h("div", {}, h("span", {}, h("b", {}, name), h("small", {}, more)), h("span", { className: "num" }, weight(size)), act)

  async function draw() {
    const [told, runs] = await Promise.all([ask("/api/disk"), ask("/api/runs")]), all = r => r.videos + r.working + r.copies
    const tidy = async () => { await ask("/api/disk/tidy", {}).then(() => notice(`${weight(told.working)} freed`), tell); await draw() }
    const unload = async ({ name, files, size }) => {
      await sure("Delete this recording?", () => ask("/api/disk/spare", { name }).then(() => notice("Deleted"), tell), h("p", {}, `${files.join(", ")}, ${weight(size)}. This cannot be undone. The studio works on copies, so check that you still have the original.`))
      await draw()
    }
    put(body, h("p", { className: "soft" }, `${weight(told.free)} free on this computer.`),
      h("div", { className: "sizes" }, row("Working files", "Kept so that a change is quick. Without them the next change to a video takes longer, once.", told.working, button("Remove", tidy, { disabled: !told.working }))),
      told.runs.length > 0 && h("div", {}, h("h3", {}, "Videos"), h("div", { className: "sizes" }, [...told.runs].sort((a, b) => all(b) - all(a)).map(r => { const run = runs.find(x => x.name === r.name) ?? { name: r.name, videos: [] }
        return row(spoken(r.name), [many(run.videos.length, "video"), run.made && `made ${day(run.made * 1000)}`, r.copies > 0 && "with copies of its recordings"].filter(Boolean).join(", "), all(r), button("Delete", () => remove(run, erase).then(draw).catch(tell))) }))),
      told.spare.length > 0 && h("div", {}, h("h3", {}, "Recordings no video uses"), h("p", { className: "soft" }, "Copies of files you dropped in."), h("div", { className: "sizes" }, told.spare.map(s => row(s.files.join(", ") || s.name, `Copied ${day(s.at * 1000)}`, s.size, button("Delete", () => unload(s)))))))
  }
  await draw().catch(e => { box.close(); tell(e) })
}
