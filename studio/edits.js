const key = name => `studio-edits/${name}`
const PARTS = ["picks", "runners_up", "style"]

export const remember = (run, store = localStorage) => store.setItem(key(run.name), JSON.stringify(Object.fromEntries(["stamp", ...PARTS].map(k => [k, run[k]]))))
export const forget = (name, store = localStorage) => store.removeItem(key(name))
export function withEdits(run, store = localStorage) {
  const mine = JSON.parse(store.getItem(key(run.name)) ?? "null")
  return { ...structuredClone(run), ...mine, latest: run.stamp, edited: !!mine, clash: !!mine && mine.stamp !== run.stamp }
}
