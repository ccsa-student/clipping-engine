const middle = line => (line.from + line.to) / 2
const within = (line, p) => middle(line) >= p.start && middle(line) <= p.end
const cut = (line, p) => (p.without ?? []).some(([a, b]) => middle(line) >= a && middle(line) <= b)
const spoken = (lines, a, b) => lines.map((line, i) => [line, i]).filter(([line, i]) => line.text && i >= Math.min(a, b) && i <= Math.max(a, b))
const spans = p => ({ start: p.start, end: p.end, without: (p.without ?? []).map(part => [...part]) })

export const kept = (line, p) => !!line.text && within(line, p) && !cut(line, p)

function tidy(p) {
  const parts = []
  for (const [a, b] of p.without.filter(([a, b]) => b > p.start && a < p.end).sort((x, y) => x[0] - y[0])) {
    const last = parts.at(-1)
    if (last && a - last[1] <= 0.5) last[1] = Math.max(last[1], b)
    else parts.push([a, b])
  }
  return { ...p, without: parts }
}

function strike(p, lines, line) {
  const left = lines.filter(l => l !== line && kept(l, p))
  if (!left.length) return null
  if (left[0].from > line.from) return tidy({ ...p, start: left[0].from })
  if (left.at(-1).to < line.to) return tidy({ ...p, end: left.at(-1).to })
  return tidy({ ...p, without: [...p.without, [line.from, line.to]] })
}

function restore(p, lines, line) {
  const others = lines.filter(l => l !== line && l.text)
  const without = p.without.flatMap(([a, b]) => b <= line.from || a >= line.to ? [[a, b]] : [[a, Math.min(b, line.from)], [Math.max(a, line.to), b]].filter(([x, y]) => y > x && others.some(l => middle(l) >= x && middle(l) <= y)))
  return tidy({ start: Math.min(p.start, line.from), end: Math.max(p.end, line.to), without })
}

export const toggle = (p, lines, i) => kept(lines[i], p) ? strike(spans(p), lines, lines[i]) : restore(spans(p), lines, lines[i])

export function take(lines, a, b) {
  const both = spoken(lines, a, b)
  return { start: both[0][0].from, end: both.at(-1)[0].to }
}

export function inside(lines, p) {
  return lines.flatMap((line, i) => within(line, p) ? [i] : [])
}
export const before = (lines, p, many) => lines.flatMap((line, i) => line.text && middle(line) < p.start ? [i] : []).slice(-many)
export const after = (lines, p, many) => lines.flatMap((line, i) => line.text && middle(line) > p.end ? [i] : []).slice(0, many)

export function leave(p, lines, a, b, back) {
  let now = spans(p)
  for (const [line] of spoken(lines, a, b)) {
    if (!within(line, now) || kept(line, now) === back) continue
    now = back ? restore(now, lines, line) : strike(now, lines, line)
    if (!now) return null
  }
  return now
}

export function reach(p, lines, a, b) {
  return spoken(lines, a, b).reduce((now, [line]) => kept(line, now) ? now : restore(now, lines, line), spans(p))
}

export function choices(lines, picks, a, b) {
  const chosen = spoken(lines, a, b).map(([line]) => line)
  const home = picks.findIndex(p => p && chosen.every(line => within(line, p)))
  if (home >= 0) return { inside: home, out: chosen.some(line => kept(line, picks[home])), joins: [] }
  const [from, to] = [chosen[0].from, chosen.at(-1).to]
  const touches = p => !lines.some(line => line.text && !chosen.includes(line) && !within(line, p) && middle(line) > Math.min(to, p.end) && middle(line) < Math.max(from, p.start))
  return { inside: -1, out: false, joins: picks.flatMap((p, i) => p && touches(p) ? [i] : []) }
}
