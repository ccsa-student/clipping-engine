import { ask, h, notice } from "./kit.js"

const loaded = new Set()
export const own = name => `own ${name}`

export async function fonts() {
  const names = await ask("/api/fonts")
  await Promise.all(names.filter(n => !loaded.has(n)).map(async n => {
    loaded.add(n)
    await new FontFace(own(n), `url("/own-font/${encodeURIComponent(n)}")`, { weight: "100 900" }).load().then(f => document.fonts.add(f), () => {})
  }))
  return names
}

export function addFont(then) {
  h("input", { type: "file", accept: ".ttf,.otf", onchange: async e => {
    const file = e.target.files[0]
    try {
      await ask(`/api/fonts/${encodeURIComponent(file.name)}`, file, "PUT")
      await fonts()
      then(file.name)
    } catch (wrong) { notice(wrong.message) }
  } }).click()
}
