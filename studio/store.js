import { bring, carry, flatly, kept, marked, merge, settle } from "./records.js"

const PATH = "/api/records", OLD = "studio-1", VIEW = "studio-view", WAITING = "studio-unsaved/"
const flat = state => flatly(kept(state))

export function store({ ask, storage, sample, tell = () => {}, redraw = () => {}, saved = () => {}, later = setTimeout }) {
  const state = {}, mine = WAITING + Math.random().toString(36).slice(2)
  let version, base, wrong = "", away = false, sending = false, adopted = [], line = Promise.resolve()

  const queue = work => line = line.then(work, work)
  const read = told => ({ ...structuredClone(marked(sample)), ...told.records && carry(told.records, sample) })
  const stored = key => JSON.parse(storage.getItem(key) ?? "null")

  async function load() {
    const old = stored(OLD), { area, views } = stored(VIEW) ?? old ?? {}
    try {
      const told = await ask(PATH)
      Object.assign(state, read(told), { area, views })
      version = told.version
      wrong = ""
    } catch (e) {
      Object.assign(state, read({}), { area, views })
      return wrong = e.message
    }
    base = flat(state)
    if (old) bring(state, carry(old, sample))
    adopted = storage.keys().filter(k => k.startsWith(WAITING)).map(k => [k, storage.getItem(k)])
    for (const [, raw] of adopted) {
      const { was, now } = JSON.parse(raw)
      Object.assign(state, kept(merge(now, was, kept(state))))
    }
    flat(state) === base ? tidy() : send()
  }

  function tidy() {
    const old = storage.getItem(OLD)
    storage.removeItem(mine)
    for (const [k, raw] of adopted.splice(0)) if (storage.getItem(k) === raw) storage.removeItem(k)
    if (!old) return
    storage.removeItem(OLD)
    storage.setItem(`${OLD}-moved`, old)
  }

  function keep() {
    storage.setItem(VIEW, JSON.stringify({ area: state.area, views: state.views }))
    if (wrong) return
    settle(state, JSON.parse(base))
    if (flat(state) === base) return
    try { storage.setItem(mine, JSON.stringify({ was: JSON.parse(base), now: kept(state) })) } catch {}
    send()
  }

  async function renew() {
    const told = await ask(PATH)
    if (told.version === version) return
    const before = flat(state), theirs = read(told)
    version = told.version
    merge(state, JSON.parse(base), structuredClone(theirs))
    base = flat(theirs)
    if (flat(state) !== before) redraw()
  }

  function send() {
    if (sending) return
    sending = true
    queue(async () => {
      try {
        while (flat(state) !== base) {
          const going = flat(state)
          try {
            version = (await ask(PATH, { version, records: structuredClone(kept(state)) })).version
            base = going
            saved()
          } catch (e) {
            if (e.status !== 409) throw e
            await renew()
          }
        }
        if (away) tell("The studio is back, and your changes are saved.")
        away = false
        tidy()
      } catch (e) {
        if (!away) tell(`${e.message} Until then your changes are kept in this browser.`)
        away = true
        later(send, 4000)
      }
      sending = false
    })
  }

  const pull = () => wrong ? null : queue(async () => { await renew().catch(() => {}); if (flat(state) !== base) send() })

  return { state, load, keep, pull, wrong: () => wrong }
}
