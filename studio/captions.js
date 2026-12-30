import { button, field, h, put, select, tabs } from "./kit.js"
import { addFont } from "./fonts.js"
import { wheel } from "./wheel.js"

const plain = name => name.replace(/\.\w+$/, "")

export default function captions(ed) {
  const { style } = ed.run, { fonts, keep } = ed, box = h("div", { className: "stack look" })
  const change = act => { act(); ed.restyle(); draw() }

  function draw() {
    put(box, field("Font", h("div", { className: "actions" }, select([["", "Each app's own"], ...fonts.names.map(n => [n, plain(n)])], style.font, v => change(() => style.font = v), { ariaLabel: "Font" }),
        button("Add a font", () => addFont(name => { fonts.names = [...new Set([...fonts.names, name])].sort(); change(() => style.font = name) })))),
      style.font && h("label", {}, h("input", { type: "checkbox", checked: style.titles, onchange: e => change(() => style.titles = e.target.checked) }), " Use it for the words on top as well"),
      h("div", { className: "stack", style: { gap: "8px" } }, h("span", { className: "soft" }, "Background"), tabs([["", "Each app's own"], ["#ffe14a", "A colour"]], style.background ? "#ffe14a" : "", v => { if (!v !== !style.background) change(() => style.background = v) }, "Background"),
        style.background && wheel(style.background, v => { style.background = v; ed.restyle() })),
      h("label", {}, h("input", { type: "checkbox", checked: keep.on, onchange: e => keep.on = e.target.checked }), " Keep this look for new videos"),
      h("p", { className: "soft", style: { margin: 0 } }, "The preview shows it as it will be, for the app chosen above it."))
  }
  draw()
  return { box }
}
