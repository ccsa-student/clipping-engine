import { carry, merge, records } from "./records.js"
import { sample } from "./sample.js"

const KEY = "studio-1"
const read = raw => ({ ...structuredClone(sample), ...carry(JSON.parse(raw ?? "{}"), sample) })
let seen = localStorage.getItem(KEY)
export const state = read(seen)
let was = JSON.stringify(state)

function pull() {
  const raw = localStorage.getItem(KEY)
  if (raw === null || raw === seen) return false
  const before = JSON.stringify(records(state)), theirs = read(raw)
  merge(state, JSON.parse(was), structuredClone(theirs))
  seen = raw
  was = JSON.stringify(theirs)
  return JSON.stringify(records(state)) !== before
}
export function keep() {
  pull()
  was = JSON.stringify(state)
  if (was === seen) return
  seen = was
  localStorage.setItem(KEY, seen)
}
export const elsewhere = redraw => addEventListener("storage", e => { if (e.key === KEY && pull()) redraw() })

export function h(tag, props = {}, ...kids) {
  const e = document.createElement(tag)
  for (const [k, v] of Object.entries(props)) {
    if (v === null || v === undefined || v === false) continue
    if (k === "style") for (const [p, x] of Object.entries(v)) e.style.setProperty(p, x)
    else if (k === "data") Object.assign(e.dataset, v)
    else if (k in e && k !== "list" && k !== "form") e[k] = v
    else e.setAttribute(k, v)
  }
  e.append(...kids.flat(9).filter(k => k !== null && k !== undefined && k !== false))
  return e
}

const NS = "http://www.w3.org/2000/svg"
export function s(tag, props = {}, ...kids) {
  const e = document.createElementNS(NS, tag)
  for (const [k, v] of Object.entries(props)) k.startsWith("on") ? e.addEventListener(k.slice(2), v) : e.setAttribute(k, v)
  e.append(...kids.flat(9).filter(Boolean))
  return e
}

export const put = (into, ...kids) => into.replaceChildren(...kids.flat(9).filter(Boolean))
export const button = (label, onclick, props = {}) => h("button", { type: "button", onclick, ...props }, label)
export const head = (title, lead, ...actions) => h("header", { className: "head" }, h("div", {}, h("h1", {}, title), h("p", {}, lead)), h("div", { className: "actions" }, actions))
export const sampleNote = () => h("span", { className: "sample" }, "Sample data, not connected yet")
export const field = (label, control) => h("label", { className: "field" }, h("span", {}, label), control)
export const select = (options, value, onchange, props = {}) => h("select", { onchange: e => onchange(e.target.value), ...props },
  options.map(o => Array.isArray(o) ? o : [o, o]).map(([v, label]) => h("option", { value: v, selected: v === value }, label)))
export const clock = v => `${Math.floor(v / 60)}:${String(Math.floor(v % 60)).padStart(2, "0")}`
export const money = v => `£${Math.round(v).toLocaleString("en-GB")}`
export const short = v => v >= 1e6 ? `${(v / 1e6).toFixed(1)}m` : v >= 1e4 ? `${Math.round(v / 1e3)}k` : v >= 1e3 ? `${(v / 1e3).toFixed(1)}k` : String(Math.round(v))
export const day = d => new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "short" })

let hide
export function notice(text, act) {
  const box = document.getElementById("notice")
  put(box, h("span", {}, text), act && button(act[0], () => { box.className = ""; act[1]() }))
  box.className = "on"
  clearTimeout(hide)
  hide = setTimeout(() => box.className = "", act ? 8000 : 3500)
}

export function sheet(title, ...kids) {
  const box = h("dialog", { className: "form", onclose: () => box.remove(), onclick: e => { if (e.target === box) box.close() } }, h("div", { className: "between" }, h("h2", {}, title), button("✕", () => box.close(), { className: "plain", ariaLabel: "Close" })), ...kids)
  document.body.append(box)
  box.showModal()
  addEventListener("hashchange", () => box.close(), { once: true })
  return box
}

export const copy = (text, what) => navigator.clipboard.writeText(text).then(() => notice(`${what} copied`), () => notice("The browser did not allow copying"))

export async function ask(path, body, method = body ? "POST" : "GET") {
  const got = await fetch(path, { method, headers: { "X-Studio": "1" }, body: body && !(body instanceof Blob) ? JSON.stringify(body) : body })
    .catch(() => { throw Error("The studio is not running. Start studio.cmd again.") })
  const told = await got.json()
  if (!got.ok) throw Error(told.error)
  return told
}
