import { CLIPS, EARLY, apart, iso, wentOut } from "./records.js"

const FEW = 5, USUAL = 3, CLEAR = 1.25
const middle = list => { const all = [...list].sort((a, b) => a - b), at = all.length >> 1; return all.length % 2 ? all[at] : (all[at - 1] + all[at]) / 2 }
const grouped = (list, key) => list.reduce((all, x) => all.set(key(x), [...all.get(key(x)) ?? [], x]), new Map())

export function aboutOf({ seconds, picks }) {
  const scores = picks.map(p => p.score ?? 0)
  return { seconds, score: scores.every(Boolean) ? Math.round(scores.reduce((a, b) => a + b) / scores.length) : 0, title: picks[0].title ?? "", says: picks[0].says ?? "" }
}

export function results(posts, today = iso(Date.now())) {
  const rows = posts.filter(p => p.status === "Published" && CLIPS.includes(p.kind)).map(post => {
    const out = wentOut(post), after = post.views === undefined ? null : apart(out, post.counted)
    return { post, out, after, early: after !== null && after < EARLY, times: null }
  })
  for (const [, own] of grouped(rows.filter(r => r.after !== null && !r.early), r => r.post.kind)) {
    const usual = middle(own.map(r => r.post.views))
    if (own.length >= USUAL && usual) for (const r of own) r.times = r.post.views / usual
  }
  return rows
}

export function count(post, views, today = iso(Date.now())) {
  if (views === "") { delete post.views; delete post.counted } else Object.assign(post, { views: Math.max(0, Math.round(Number(views))), counted: today })
}

const split = (name, clips, value, low, high) => {
  const at = Math.round(middle(clips.map(value)))
  return [name, clips, c => value(c) > at ? high(at) : low(at)]
}

export function traits(rows) {
  const clips = [...grouped(rows.filter(r => r.times !== null && r.post.about), r => `${r.post.run} ${r.post.moment}`).values()].map(own => ({ ...own[0].post.about, times: middle(own.map(r => r.times)) }))
  const found = clips.filter(c => c.score > 0)
  return [
    ["Who found the moment", clips, c => c.score > 0 ? "The program" : "You or an agent"],
    split("What the program thought of it", found, c => c.score, at => `Scored ${at} or less`, at => `Scored above ${at}`),
    split("Length", clips, c => c.seconds, at => `Up to ${at} s`, at => `Longer than ${at} s`),
    ["Words on top", clips, c => c.title ? "With words on top" : "Without"],
    ["First sentence", clips, c => /^[^.!?]*\?/.test(c.says) ? "A question" : "Something else"],
  ].flatMap(([name, own, kind]) => {
    const groups = [...grouped(own, kind)].map(([name, all]) => ({ name, count: all.length, times: middle(all.map(c => c.times)) })).sort((a, b) => b.times - a.times)
    if (groups.length < 2) return []
    const enough = groups.every(g => g.count >= FEW)
    return { name, groups, enough, better: enough && groups[0].times >= CLEAR * groups[1].times ? groups[0].name : "" }
  })
}
