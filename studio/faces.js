const safe = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;")
const lines = (text, x, y, width, most) => {
  const out = [""]
  for (const w of text.split(/\s+/)) (out.at(-1) + w).length > width ? out.push(w + " ") : out[out.length - 1] += w + " "
  if (out.length > most) out[most - 1] = out[most - 1].trim() + "…"
  return out.slice(0, most).map((l, i) => `<text x="${x}" y="${y + i * 50}">${safe(l)}</text>`).join("")
}
const heart = y => `<path transform="translate(1000 ${y}) scale(2.6)" d="M0 14C-9 7-16 1-16-6c0-5 4-9 8-9 4 0 7 2 8 5 1-3 4-5 8-5 4 0 8 4 8 9 0 7-7 13-16 20z"/>`
const chat = y => `<path transform="translate(1000 ${y})" d="M-38 0a38 34 0 1 1 20 30l-20 8 6-18a34 34 0 0 1-6-20z"/>`
const send = y => `<path transform="translate(1000 ${y})" d="M-36 30c4-34 20-46 38-48v-20l38 34-38 34v-20c-16 0-28 6-38 20z"/>`
const dot = (y, r = 40) => `<circle cx="1000" cy="${y}" r="${r}"/>`
const thumb = (y, turn = "") => `<path transform="translate(1000 ${y}) ${turn}" d="M-34-4h16v36h-16zM-12 30V-6L4-38c10 0 12 8 10 16l-3 14h22c6 0 8 6 7 10l-8 26c-2 6-6 6-10 6H0c-6 0-8-4-12-6z"/>`
const wide = text => {
  const pen = document.createElement("canvas").getContext("2d")
  pen.font = "700 40px system-ui, sans-serif"
  return pen.measureText(text).width
}
const faces = {
  tiktok: t => `<text x="540" y="150" text-anchor="middle"><tspan opacity=".7">Following&#160;&#160;&#160;</tspan><tspan font-weight="700">For You</tspan></text>
    ${dot(900, 58)}${heart(1075)}${chat(1235)}<path d="M974 1355h52v84l-26-22-26 22z"/>${send(1560)}${dot(1740, 52)}
    <text x="36" y="1590" font-weight="700">${safe(t.handle)}</text>${lines(t.text, 36, 1650, 40, 2)}<text x="36" y="1770">♫ original sound</text>`,
  reels: t => `<text x="40" y="150" font-weight="700" font-size="52">Reels</text>
    ${heart(1180)}${chat(1340)}${send(1500)}<path d="M976 1640h48v10h-48zm0-16h48v10h-48zm0 32h48v10h-48z"/><rect x="964" y="1720" width="72" height="72" rx="12"/>
    <circle cx="76" cy="1640" r="38"/><text x="134" y="1654" font-weight="700">${safe(t.handle)}</text>${lines(t.text, 40, 1732, 42, 1)}<text x="40" y="1796">♫ Original audio</text>`,
  shorts: t => { const at = `@${t.handle.replace(/^@/, "")}`, pill = 164 + wide(at); return `<circle cx="920" cy="136" r="22" fill="none" stroke="#fff" stroke-width="7"/><path d="M934 152l22 22" stroke="#fff" stroke-width="8"/><circle cx="1020" cy="122" r="6"/><circle cx="1020" cy="142" r="6"/><circle cx="1020" cy="162" r="6"/>
    ${thumb(1010)}${thumb(1170, "rotate(180)")}${chat(1330)}${send(1490)}<rect x="964" y="1720" width="72" height="72" rx="12"/>
    <circle cx="76" cy="1650" r="38"/><text x="134" y="1664" font-weight="700">${safe(at)}</text>
    <rect x="${pill}" y="1616" width="210" height="68" rx="34"/><text x="${pill + 26}" y="1663" fill="#000" font-size="34">Subscribe</text>${lines(t.title, 40, 1756, 42, 2)}` },
}
export const face = (app, told) => faces[app]?.({ handle: "yourname", ...told, title: told.title ?? "", text: told.text ?? "" }) ?? ""
