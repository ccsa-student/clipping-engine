import { ask, h, notice } from "./kit.js"

export const fonts = () => ask("/api/fonts")

export function addFont(then) {
  h("input", { type: "file", accept: ".ttf,.otf", onchange: async e => {
    const file = e.target.files[0]
    try {
      await ask(`/api/fonts/${encodeURIComponent(file.name)}`, file, "PUT")
      then(file.name)
    } catch (wrong) { notice(wrong.message) }
  } }).click()
}
