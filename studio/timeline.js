const GLIDE = 0.7

const last = (items, starts) => Math.max(0, items.findLastIndex(starts))

export const partAt = (parts, t) => last(parts, p => p.at <= t + 1e-6)
export const shotAt = (shots, t) => last(shots, s => s.at <= t + 1e-6)
export const wordsAt = (events, t) => events[last(events, e => e.from <= t + 1e-6)]?.words ?? ""
export const joined = (a, b) => a.clip === b.clip && Math.abs(a.from + a.seconds - b.from) < 0.02

export function leftOf(part, t) {
  let x = part.crops[0][0], from = x
  for (const [at, to] of part.moves) {
    const u = Math.max(0, Math.min(1, (t - at) / GLIDE))
    x += (to - from) * u * u * (3 - 2 * u)
    from = to
  }
  return x
}

export function shifted(shots, which, panel, dx, dy, [wide, tall]) {
  const now = structuredClone(shots), shot = now[which], crop = shot.crops[panel], moves = panel ? [] : shot.moves
  const lefts = [crop[0], ...moves.map(([, x]) => x)]
  const by = Math.round(Math.max(-Math.min(...lefts), Math.min(dx, wide - crop[2] - Math.max(...lefts))))
  crop[0] += by
  crop[1] = Math.round(Math.max(0, Math.min(crop[1] + dy, tall - crop[3])))
  for (const move of moves) move[1] += by
  return now
}
