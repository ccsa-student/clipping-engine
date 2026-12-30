import { ask, at, button, copy, h, notice, put, tabs } from "./kit.js"
import captions from "./captions.js"
import { changed, momentOf, remember, sent } from "./edits.js"
import moments from "./moments.js"
import { phone } from "./phone.js"
import { hasDrafts, makeDrafts } from "./publish.js"
import transcript from "./transcript.js"

const APPS = { tiktok: "TikTok", reels: "Reels", shorts: "Shorts" }, VIEWS = ["Moments", "Everything said", "Captions", "Post"]

export function editor({ run, name, view, busy, making, make, undo, fonts, keep }) {
  const reel = run.shape === "reel", player = phone(() => player.going() || parts.Moments?.sync())
  const head = h("div", { className: "stack", style: { gap: "14px" } }), places = h("div", {}), ways = h("div", { className: "between" }), body = h("div", {}), parts = {}, tried = new Set(), thumbs = new Map()
  let plan, trying, said, unheard = "Reading what was said", wrong = "", turn = 0, timer, waiting, framing = false, gone = false, goal = null

  view.which = Math.min(view.which ?? (reel ? -1 : 0), run.picks.length - 1)
  if (!reel) view.which = Math.max(view.which, 0)

  const video = () => reel ? run.videos[0] : run.videos.find(v => v.moment === momentOf(run.picks[view.which]))
  const apps = () => Object.keys(APPS).filter(a => plan ? plan.apps[a] : run.videos[0]?.posts.some(p => p.file === a) ?? true)
  const app = () => apps().includes(view.app) ? view.app : apps()[0]
  const altered = () => run.restyled || (reel ? run.edited : !!run.picks[view.which].mine)
  const file = (video, name) => `${at("run", run.name, "04_render", video.name, name)}?${video.made}`
  const cover = (video, app) => `${at("run", run.name, "05_post", video.name, `${app}-cover.jpg`)}?${video.made}`
  const post = () => video()?.posts.find(p => p.file === app())

  const ed = {
    run, view, player, fonts, keep, plan: () => plan, framing: () => framing, lines: clip => said?.find(c => c.clip === clip)?.lines, unheard: () => unheard, tell: notice,
    sizes: () => said && Object.fromEntries(said.map(c => [c.clip, [c.width, c.height]])),
    thumb({ clip, start }) {
      const key = `${clip} ${start}`
      if (!thumbs.has(key)) thumbs.set(key, h("video", { muted: true, preload: "metadata", playsInline: true, tabIndex: -1, src: `${at("source", run.name, clip)}#t=${start}` }))
      return thumbs.get(key)
    },
    change(p, changes) {
      changed(p, changes)
      touched()
      if ("start" in changes || "end" in changes) parts.Moments?.hear()
      replan()
    },
    restyle() { run.restyled = true; touched(); replan() },
    reorder() { run.edited = true; touched(); page(); replan(0) },
    add(p) {
      run.picks.push(p)
      if (!reel) view.which = run.picks.length - 1
      touched()
      heading()
      replan(0)
      notice(reel ? "Added at the end of the reel" : `Added as clip ${run.picks.length}`, ["Show it", () => ed.open(run.picks.indexOf(p), "Moments")])
    },
    open(i, tab) {
      view.which = i
      if (tab) view.tab = tab
      trying = null
      page()
      if (reel) { goal = run.picks[i] ?? null; show(); jump() }
      else replan(0)
    },
    async trial(p) {
      const was = trying
      trying = p
      if (!p) return was && show()
      try {
        const found = await ask(at("api", "runs", run.name, "plan"), { picks: [sent(p)], style: run.style })
        if (gone || trying !== p) return
        trying = { ...p, plan: found }
        show()
        player.play(0)
      } catch (e) { trying = null; notice(e.message) }
    },
  }

  function jump() {
    if (goal && !trying && plan?.picks.length === run.picks.length && player.reach(run.picks.indexOf(goal), goal.start)) goal = null
  }

  function touched() {
    run.edited = true
    remember(run)
    heading()
  }

  function show() {
    const made = video(), film = made?.whole && { src: file(made, `${app()}.mp4`), poster: cover(made, app()) }
    const told = { handle: run.handle, title: post()?.title || run.picks[Math.max(view.which, 0)].title || "", text: post()?.text ?? "" }, common = { run: run.name, app: app(), told, sizes: ed.sizes() }
    if (trying?.plan) player.show({ ...common, told: { handle: run.handle }, key: `trial ${trying.start} ${trying.end}`, plan: ed.sizes() && trying.plan, note: "What you chose, before anything is made" })
    else {
      const old = !altered() && film
      player.show({ ...common, key: reel ? "reel" : momentOf(run.picks[view.which]), film: old, last: film, plan: ed.sizes() && plan, wrong: wrong || (said === null ? unheard : ""), note: wrong && plan ? wrong : old ? "The finished video" : !plan ? "" : run.edited || film ? "Preview of your changes, not made yet" : "Preview, not made yet" })
    }
    put(places, tabs(apps().map(a => [a, APPS[a]]), app(), v => { view.app = v; show(); if (parts.Captions) player.read(); if (view.tab === "Post") page() }, "App"))
  }

  function replan(wait = 200) {
    const mine = ++turn
    clearTimeout(timer)
    timer = setTimeout(async () => {
      try {
        const got = await ask(at("api", "runs", run.name, "plan"), { picks: run.picks.map(sent), style: run.style, ...reel ? {} : { only: view.which } })
        if (gone || mine !== turn) return
        plan = got
        wrong = ""
        got.picks.forEach(({ start, end, without, says, says_for }, i) => Object.assign(run.picks[i], { start, end, says, says_for }, without.length || run.picks[i].without ? { without } : {}))
        if (run.edited) remember(run)
        look()
      } catch (e) {
        if (gone || mine !== turn) return
        wrong = e.message
      }
      show()
      jump()
      if (parts.Captions) player.read()
      parts.Moments?.sync()
    }, wait)
  }

  function look() {
    clearTimeout(waiting)
    const i = plan.picks.findIndex((p, k) => !p.framed && (reel || k === view.which) && !tried.has(key(p)))
    if (i < 0 || framing || busy()) return
    waiting = setTimeout(async () => {
      const p = plan.picks[i]
      tried.add(key(p))
      framing = true
      parts.Moments?.sync()
      try { await ask(at("api", "runs", run.name, "frame"), { pick: sent(run.picks[i]) }) } catch (e) { if (!gone) notice(e.message) }
      framing = false
      if (!gone) replan(0)
    }, 900)
  }
  const key = p => [p.clip, p.start, p.end, p.layout].join(" ")

  function heading() {
    const whole = run.videos.length > 0 && run.videos.every(v => v.whole), made = video(), go = label => button(label, make, { className: "main", disabled: busy() || run.clash })
    put(head, h("div", { className: "between" }, h("h2", {}, name), h("div", { className: "actions" }, run.edited && button("Undo my changes", undo, { className: "plain" }),
        run.edited ? go("Make it again") : !whole ? !making && go("Finish it") : made && button(hasDrafts(run, made) ? "Open the drafts" : "Make drafts", () => makeDrafts(run, name, made, app()), { className: "main" }))),
      !whole && !making && h("p", { className: "soft", style: { margin: 0 } }, "This one stopped halfway, so its videos and their texts do not belong together yet."))
  }

  function result() {
    const made = video(), told = post()
    if (!made?.whole || !told) return h("p", { className: "soft" }, "Its text is written when the video is made.")
    const bad = made.checks.filter(([ok]) => !ok), eyes = run.by_hand.length, text = [told.title && `Title: ${told.title}`, told.text].filter(Boolean).join("\n\n")
    const get = (name, label) => h("a", { className: "button", href: file(made, name), download: `${run.name}-${made.name}-${name}` }, label)
    return h("div", { className: "stack" }, altered() && h("p", { className: "soft", style: { margin: 0 } }, "This is from the last time it was made. Make it again to bring your changes in."),
      h("div", { className: "stack", style: { gap: "8px" } }, h("div", { className: "between" }, h("h3", {}, "Post text"), button("Copy text", () => copy(text, "Post text"))), h("p", { className: "posttext" }, text || "No words in this one yet.")),
      h("div", { className: "actions" }, get(`${told.file}.mp4`, "Download video"), h("a", { className: "button", href: cover(made, told.file), download: `${run.name}-${made.name}-${told.file}-cover.jpg` }, "Download cover"), get("clean.mp4", "Without words"), get("captions.srt", "Subtitles"), get("cutlist.edl", "Cut list")),
      h("details", { className: "fold", open: bad.length > 0 }, h("summary", {}, bad.length ? "Fix before posting" : "Checks passed", eyes > 0 && `, ${eyes} to look at yourself`),
        h("ul", { className: "checks" }, bad.map(([, line]) => h("li", { className: "bad" }, line)), run.by_hand.map(line => h("li", {}, line)))))
  }

  function page() {
    view.tab = VIEWS.includes(view.tab) ? view.tab : VIEWS[0]
    for (const part of Object.keys(parts)) delete parts[part]
    if (view.tab === "Post") put(body, result())
    else {
      parts[view.tab] = { Moments: moments, "Everything said": transcript, Captions: captions }[view.tab](ed)
      put(body, parts[view.tab].box)
    }
    put(ways, tabs(VIEWS.map(v => [v, v]), view.tab, v => { view.tab = v; if (trying) ed.trial(null); page() }, "Show"),
      !reel && run.picks.length > 1 && ["Captions", "Post"].includes(view.tab) && tabs(run.picks.map((_, i) => [i, `Clip ${i + 1}`]), view.which, i => ed.open(i), "Clip"))
    heading()
  }

  const box = h("section", { className: "panel editor" }, h("div", { className: "viewer" }, places, player.box), h("div", { className: "stack" }, head, ways, body))
  page()
  show()
  replan(0)
  ask(at("api", "runs", run.name, "said")).then(told => { said = told }, e => { said = null; unheard = `${e.message}.`.replace("..", ".") }).then(() => { if (!gone) { parts.Moments ? parts.Moments.hear() : page(); show() } })
  return { box, stop() { gone = true; clearTimeout(timer); clearTimeout(waiting); player.stop() } }
}
