import { carry, marked, merge, records, settle, shown } from "./records.js"
import { sample } from "./sample.js"

const KEY = "studio-1"
const read = raw => ({ ...structuredClone(marked(sample)), ...carry(JSON.parse(raw ?? "{}"), sample) })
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
  settle(state, JSON.parse(was))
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

const called = e => e.ariaLabel || e.closest("label")?.textContent || e.textContent
const alike = (box, e) => [...box.querySelectorAll(e.tagName)].filter(x => called(x) === called(e))
export function put(into, ...kids) {
  const was = document.activeElement, held = was !== into && into.contains(was), place = held && alike(into, was).indexOf(was)
  into.replaceChildren(...kids.flat(9).filter(Boolean))
  if (held) (was.isConnected ? was : alike(into, was)[place])?.focus({ preventScroll: true })
}
export const button = (label, onclick, props = {}) => h("button", { type: "button", onclick, ...props }, label)
export const head = (title, lead, ...actions) => h("header", { className: "head" }, h("div", {}, h("h1", {}, title), h("p", {}, lead)), h("div", { className: "actions" }, actions))
export const icon = (path, size = 16) => s("svg", { viewBox: "0 0 16 16", width: size, height: size, fill: "currentColor", "aria-hidden": "true" }, s("path", { d: path }))
export const tabs = (options, on, choose, label) => h("div", { className: "tabs", role: "group", ariaLabel: label }, options.map(([v, name]) => button(name, () => choose(v), { ariaPressed: String(v === on) })))
export const at = (...parts) => "/" + parts.map(encodeURIComponent).join("/")
export const field = (label, control) => h("label", { className: "field" }, h("span", {}, label), control)
export const select = (options, value, onchange, props = {}) => h("select", { onchange: e => onchange(e.target.value), ...props },
  options.map(o => Array.isArray(o) ? o : [o, o]).map(([v, label]) => h("option", { value: v, selected: v === value }, label)))
export const clock = v => `${Math.floor(v / 60)}:${String(Math.floor(v % 60)).padStart(2, "0")}`
export const money = v => `£${Math.round(v).toLocaleString("en-GB")}`
export const short = v => v >= 1e6 ? `${(v / 1e6).toFixed(1)}m` : v >= 1e4 ? `${Math.round(v / 1e3)}k` : v >= 1e3 ? `${(v / 1e3).toFixed(1)}k` : String(Math.round(v))
export const day = d => new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "short" })

export const mine = list => shown(state[list])
export const examples = list => mine(list).some(x => x.example === true) && h("span", { className: "sample" }, "These are examples. They go once you add your own.")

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

export const upload = (path, file, told) => new Promise((done, fail) => {
  const link = new XMLHttpRequest()
  link.open("PUT", path)
  link.setRequestHeader("X-Studio", "1")
  link.upload.onprogress = e => e.lengthComputable && told(e.loaded / e.total)
  link.onerror = () => fail(Error("The studio is not running. Start studio.cmd again."))
  link.onload = () => {
    const said = JSON.parse(link.responseText)
    link.status < 400 ? done(said) : fail(Error(said.error))
  }
  link.send(file)
})
