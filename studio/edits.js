const key = name => `studio-edits/${name}`
const PARTS = ["picks", "runners_up", "style", "restyled"]
const first = p => p.id ?? p.says_for?.[0] ?? p.start

export const remember = (run, store = localStorage) => store.setItem(key(run.name), JSON.stringify(Object.fromEntries(["stamp", ...PARTS].map(k => [k, run[k]]))))
export const forget = (name, store = localStorage) => store.removeItem(key(name))
export function withEdits(run, store = localStorage) {
  const mine = JSON.parse(store.getItem(key(run.name)) ?? "null")
  return { ...structuredClone(run), ...mine, latest: run.stamp, edited: !!mine, clash: !!mine && mine.stamp !== run.stamp }
}

export const momentOf = p => `${p.clip} ${Number.isInteger(first(p)) ? `${first(p)}.0` : first(p)}`
export function changed(p, changes) {
  const name = first(p)
  Object.assign(p, changes, { mine: true })
  if (first(p) !== name || "start" in changes && p.start !== name) p.id = name
  return p
}
export const sent = ({ mine, ...p }) => Object.fromEntries(Object.entries(p).filter(([, v]) => v !== undefined))
