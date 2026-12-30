const DAY = 864e5
export const iso = d => new Date(d).toLocaleDateString("sv")
export const apart = (from, to) => Math.round((Date.parse(to) - Date.parse(from)) / DAY)
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`

export const FLOW = { video: ["Idea", "Scripted", "Filmed", "Ready", "Published"], post: ["Draft", "Ready", "Published"], deal: ["New", "Talking", "Offer sent", "Agreed", "Invoiced", "Paid"] }
export const KINDS = { news: "Newsletter", thread: "Thread", cards: "Carousel", work: "LinkedIn", blog: "Blog post", dub: "Spanish version", tiktok: "TikTok", reels: "Instagram Reels", shorts: "YouTube Shorts" }
export const LOST = ["Fee too low", "Bad timing", "No reply", "Contract terms", "Not a fit"]
const CHANCE = { New: 0.1, Talking: 0.25, "Offer sent": 0.5, Agreed: 0.9, Invoiced: 0.95 }
const QUIET = { New: 7, Talking: 10, "Offer sent": 7, Agreed: 21, Invoiced: 30 }
const TITLED = { news: 60, blog: 60, shorts: 100 }
const LONGEST = { thread: 280, work: 3000, tiktok: 4000, reels: 2200, shorts: 5000 }

export const CLIPS = ["tiktok", "reels", "shorts"], EARLY = 3
export const wentOut = post => [post.date, post.moved && iso(post.moved)].filter(Boolean).sort()[0] ?? iso(post.edited)

export const parts = post => post.text.split("\n---\n")
export const longest = kind => LONGEST[kind]
export const titled = kind => kind in TITLED

export function problems(post) {
  const over = (text, most) => text.trim().length - most, { kind } = post
  return [
    !post.text.trim() && "Write the text",
    titled(kind) && !post.title.trim() && "Write a title",
    titled(kind) && over(post.title, TITLED[kind]) > 0 && `The title is ${plural(over(post.title, TITLED[kind]), "character")} too long to show in full`,
    ...(kind in LONGEST ? kind === "thread" ? parts(post) : [post.text] : []).map((t, i) => over(t, LONGEST[kind]) > 0 && `${kind === "thread" ? `Post ${i + 1}` : "The text"} is ${plural(over(t, LONGEST[kind]), "character")} too long`),
  ].filter(Boolean)
}

const filming = v => v.rows?.filter(r => r.show.trim() && !r.done).length ?? 0
const NEEDS = {
  video: { Scripted: v => [!v.rows?.some(r => r.say.trim()) && "a script"], Filmed: v => [filming(v) > 0 && `${plural(filming(v), "shot")} still to film`], Ready: v => [!v.date && "a date", !v.thumb && "words on the thumbnail"] },
  post: { Ready: p => [...problems(p), !p.date && "a date"] },
  deal: { Talking: d => [!d.person && "someone to talk to"], "Offer sent": d => [!d.what && "what you make for them", !Number(d.fee) && "a fee"], Agreed: d => [!d.due && "the day the work is due"], Invoiced: d => [!d.payBy && "the day they should pay"] },
}
export const missing = (type, item, to) => FLOW[type].slice(0, FLOW[type].indexOf(to) + 1).flatMap(stage => NEEDS[type][stage]?.(item) ?? []).filter(Boolean)
export const next = (type, item) => FLOW[type][FLOW[type].indexOf(item.status) + 1 || Infinity]

export function follow(type, item, today = iso(Date.now())) {
  if (item.status === "Published") return CLIPS.includes(item.kind) && item.views === undefined && apart(wentOut(item), today) >= EARLY ? "Add its views" : ""
  if (item.status === "Ready" && item.date) return item.date < today ? "Should be out by now" : item.date === today ? "Goes out today" : ""
  const [first] = missing(type, item, next(type, item))
  return !first ? `Can move to ${next(type, item)}` : first.startsWith("a ") ? `${first === "a script" ? "Write" : "Pick"} ${first}` : first[0].toUpperCase() + first.slice(1)
}

export const stuck = (video, now = Date.now()) => {
  const days = Math.floor((now - (video.moved ?? now)) / DAY)
  return ["Idea", "Published"].includes(video.status) || days < 21 ? 0 : days
}

const KEPT = ["versions", "sent", "edited", "moved", "status", "archived", "run", "moment", "clip", "example", "views", "counted", "about"]
export const flatly = (value, change = v => v) => JSON.stringify(value, (_, v) => v && typeof v === "object" && !Array.isArray(v) ? Object.fromEntries(Object.entries(v).sort(([a], [b]) => a < b ? -1 : 1)) : change(v))
const alike = (a, b) => flatly(a) === flatly(b)
const copyOf = item => structuredClone(Object.fromEntries(Object.entries(item).filter(([k]) => !KEPT.includes(k))))
export const changed = (was, item) => [...new Set([...Object.keys(was), ...Object.keys(copyOf(item))])].filter(k => !KEPT.includes(k) && !alike(was[k], item[k]))
export function note(item, now = Date.now(), always) {
  if (always || now - (item.edited ?? 0) > 6e5) item.versions = [...item.versions ?? [], { at: item.edited ?? now, was: copyOf(item) }].slice(-20)
  item.edited = now
}
export function restore(item, { was }, now = Date.now()) {
  note(item, now, true)
  for (const k of changed(was, item)) k in was ? item[k] = structuredClone(was[k]) : delete item[k]
  if (item.kind) item.status = "Draft"
}

export const open = deal => deal.status in CHANCE
export const likely = deals => deals.reduce((sum, d) => sum + Number(d.fee) * (CHANCE[d.status] ?? 0), 0)
export function worries(deal, today = iso(Date.now())) {
  if (!open(deal)) return []
  const last = deal.log.map(l => l.at).sort().at(-1) ?? iso(deal.moved), quiet = apart(last, today), late = deal.status === "Invoiced" && deal.payBy ? apart(deal.payBy, today) : 0
  return [late > 0 && `${plural(late, "day")} late`, !deal.step && "No next step", deal.step?.date < today && "Next step overdue", quiet > QUIET[deal.status] && `Quiet for ${quiet} days`].filter(Boolean)
}

export const same = (list, name) => list.find(x => x.toLowerCase() === name.trim().toLowerCase()) ?? name.trim()

export const shownIn = (post, run) => run?.videos.find(v => {
  const own = v.posts.find(p => p.file === post.kind)
  return own && (post.moment ? v.moment === post.moment : own.text === post.text)
})

const LISTS = ["videos", "posts", "deals", "companies", "campaigns"]
const keyOf = item => item.id ?? item.name
export const kept = state => Object.fromEntries([...LISTS, "name"].map(part => [part, state[part]]))

const fields = (a, b) => [...new Set([...Object.keys(a), ...Object.keys(b)])]
const untouched = (item, was) => !!was && fields(item, was).every(k => alike(item[k], was[k]))

const still = value => flatly(value, v => typeof v === "number" && v > 1e12 || /^\d{4}-\d\d-\d\d$/.test(v) ? 0 : v)
const asGiven = (item, was) => fields(item, was).every(k => k === "example" || still(item[k]) === still(was[k]))
export const marked = sample => ({ ...sample, ...Object.fromEntries(LISTS.map(list => [list, sample[list].map(x => ({ ...x, example: true }))])) })
export const shown = list => list.some(x => !x.example) ? list.filter(x => x.example !== true) : list
export function settle(state, was) {
  for (const list of LISTS) {
    const before = new Map((was[list] ?? []).map(x => [keyOf(x), x]))
    for (const x of state[list]) if (x.example === true && !untouched(x, before.get(keyOf(x)))) x.example = "edited"
  }
}

function blend(mine, was, theirs) {
  for (const k of fields(mine, theirs)) if (alike(mine[k], was[k])) k in theirs ? mine[k] = theirs[k] : delete mine[k]
  return mine
}

export function merge(mine, was, theirs) {
  for (const list of LISTS) {
    const [own, before, other] = [mine, was, theirs].map(s => new Map((s[list] ?? []).map(x => [keyOf(x), x]))), order = [...own.keys()]
    const all = [...other].filter(([k, x]) => own.has(k) || !untouched(x, before.get(k))).map(([k, x]) => own.has(k) ? blend(own.get(k), before.get(k) ?? {}, x) : x)
    for (const [k, x] of [...own].filter(([k, x]) => !other.has(k) && !untouched(x, before.get(k))).reverse()) {
      const later = order.slice(order.indexOf(k) + 1), at = all.findIndex(y => later.includes(keyOf(y)))
      all.splice(at < 0 ? all.length : at, 0, x)
    }
    ;(mine[list] ??= []).splice(0, Infinity, ...all)
  }
  if (alike(mine.name, was.name)) mine.name = theirs.name
  return mine
}

const last = item => Math.max(item.edited ?? 0, item.moved ?? 0)
export function bring(state, old) {
  for (const list of LISTS) {
    const known = new Map(state[list].map((x, i) => [keyOf(x), i])), own = (old[list] ?? []).filter(x => x.example !== true)
    for (const x of own) { const at = known.get(keyOf(x)); if (at !== undefined && (state[list][at].example === true || last(x) > last(state[list][at]))) state[list][at] = x }
    state[list].unshift(...own.filter(x => !known.has(keyOf(x))))
  }
  state.name ||= old.name
}

export function carry(state, sample, now = Date.now()) {
  const { ideas, idea, pieces, piece, scripts, ...kept } = state, known = (list, id) => list.find(x => x.id === id)
  if (ideas) {
    for (const s of scripts ?? []) known(ideas, s.id) ? Object.assign(known(ideas, s.id), s) : ideas.push(s)
    kept.videos = ideas.map(i => {
      const v = { series: "", date: "", asks: 0, hours: 0, why: [], titles: [i.title], hook: i.rows?.[0]?.say ?? "", thumb: i.title.split(" ")[0].slice(0, 9), edited: now, moved: now, ...known(sample.videos, i.id), ...i }
      return { ...v, status: !v.rows ? "Idea" : filming(v) || !v.rows.some(r => r.show.trim()) ? "Scripted" : "Filmed" }
    })
  }
  if (kept.posts) kept.posts = kept.posts.map(({ clip, ...p }) => clip ? { ...p, run: clip.split("/")[0], moment: clip.endsWith("/reel") ? "all" : "" } : p)
  if (pieces) kept.posts = pieces.map(({ name, state, day, ...p }) => ({ edited: now, ...known(sample.posts, p.id), ...p, kind: p.id, status: state === "ready" ? "Ready" : "Draft", date: day === null ? "" : iso(now + day * DAY) }))
  if (kept.deals?.some(d => d.who)) {
    kept.companies = structuredClone(sample.companies)
    kept.deals = kept.deals.map(({ who, stage, ...d }) => {
      if (!kept.companies.some(c => c.name === who)) kept.companies.push({ name: who, people: [] })
      const status = stage === "Making" ? "Agreed" : stage
      return { person: "", source: "", step: null, log: [], moved: now, ...known(sample.deals, d.id), ...d, company: who, status, payBy: ["Invoiced", "Paid"].includes(status) ? d.due : "" }
    })
  }
  for (const list of LISTS) if (kept[list]) kept[list] = kept[list].map(x => { const given = !x.example && sample[list]?.find(s => keyOf(s) === keyOf(x)); return given ? { ...x, example: asGiven(x, given) || "edited" } : x })
  return kept
}
