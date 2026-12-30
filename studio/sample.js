const from = days => new Date(Date.now() + days * 864e5).toISOString().slice(0, 10)

export const sample = {
  area: "clips",
  ideas: [
    { id: "amp", title: "I bought the cheapest broken amplifier on eBay", asks: 214, hours: 9, fit: 5, why: ["214 comments ask for audio gear, most of them under the turntable video", "Your last three “cheapest broken” videos did better than your usual", "Nobody else has done one this month"], titles: ["I bought the cheapest broken amplifier on eBay", "£4 amplifier. Can it be saved?", "This amp was thrown away twice"], hook: "This cost me four pounds, and the listing said “smoke came out”.", thumb: "£4" },
    { id: "solder", title: "Soldering: the five mistakes I still see", asks: 168, hours: 5, fit: 4, why: ["The most asked beginner question for a year", "Search interest rises every January", "Works as five separate clips"], titles: ["Soldering: the five mistakes I still see", "You are holding it wrong", "Your joints look like this. Fix it."], hook: "If your solder looks like a ball, you have already lost.", thumb: "Stop" },
    { id: "camera", title: "Fixing a camera nobody makes parts for", asks: 91, hours: 16, fit: 5, why: ["The 1980s cassette video still brings new subscribers", "91 comments ask what happened to the camera on the shelf"], titles: ["Fixing a camera nobody makes parts for", "I had to make the part myself"], hook: "The last factory that made this part closed in 1994.", thumb: "1994" },
    { id: "kit", title: "What is actually in my repair kit", asks: 133, hours: 3, fit: 3, why: ["Asked for in every live stream", "Every tool can carry an affiliate link", "Half a day to film"], titles: ["What is actually in my repair kit", "12 tools, no nonsense"], hook: "I own two hundred tools. I use twelve.", thumb: "12" },
    { id: "charity", title: "A day at the tip shop with £20", asks: 47, hours: 12, fit: 4, why: ["Outdoor videos keep people watching longer", "Gives you four repairs to film afterwards"], titles: ["A day at the tip shop with £20", "£20, one skip, four repairs"], hook: "Everything on this table was going in a hole.", thumb: "£20" },
  ],
  idea: "amp",
  scripts: [{ id: "turntable", title: "The turntable that ate belts", rows: [
    { say: "This turntable has eaten four belts in two weeks. The owner gave up on it. I think I know why.", show: "Turntable on the bench, belt snaps", done: true },
    { say: "First, the obvious suspect. The belt. It is the right one, and it is new.", show: "Close: belt against the ruler", done: true },
    { say: "So I looked at the pulley. Run your fingernail along it, and you can feel a burr the size of a hair.", show: "Close: fingernail on the pulley", done: false },
    { say: "That is all it takes. Every turn, it shaves a little off.", show: "Slow motion: belt running", done: false },
    { say: "Two minutes with fine sandpaper, and it is smooth again.", show: "Top down: sanding", done: false },
    { say: "One week later, it is still on the same belt. If yours eats belts, check the pulley before you buy another one.", show: "Turntable playing, owner smiling", done: false },
  ] }],
  script: "turntable",
  pieces: [
    { id: "news", name: "Newsletter", state: "ready", day: 1, title: "Four belts in two weeks", text: "A reader sent me a turntable that had eaten four belts in two weeks.\n\nThe belts were fine. The pulley had a burr on it about as thick as a hair, and every turn shaved off a little more rubber.\n\nTwo minutes with 1000-grit paper fixed it.\n\nBefore you buy a part, run a fingernail along whatever it touches." },
    { id: "thread", name: "Thread", state: "draft", day: 2, title: "", text: "This turntable ate four belts in two weeks. The belts were never the problem.\n---\nRun a fingernail along the pulley. If it catches, that burr is shaving your belt on every turn.\n---\nFine sandpaper, two minutes, same belt a week later. Check what a part touches before you replace it." },
    { id: "cards", name: "Carousel", state: "draft", day: 3, title: "", text: "Your turntable eats belts?\n---\nIt is probably not the belt\n---\nFeel the pulley with a fingernail\n---\nA burr? Sand it with 1000 grit\n---\nSame belt, one week later" },
    { id: "work", name: "LinkedIn", state: "draft", day: null, title: "", text: "A customer replaced the same part four times before anyone asked why it kept failing.\n\nThe part was fine. What it touched was not.\n\nI see this in repairs every week, and I suspect you see it at work too." },
    { id: "blog", name: "Blog post", state: "draft", day: 4, title: "Why your turntable keeps breaking belts", text: "If a new belt snaps within days, the belt is rarely the cause.\n\nCheck the pulley first. Turn it slowly and run a fingernail along the groove. Any catch means a burr.\n\nSand it lightly with 1000-grit paper, wipe it clean, and fit the belt again." },
    { id: "dub", name: "Spanish version", state: "draft", day: null, title: "", text: "Este tocadiscos ha roto cuatro correas en dos semanas. El dueño se rindió. Creo que sé por qué.\n\nPrimero, el sospechoso habitual. La correa. Es la correcta, y es nueva." },
  ],
  piece: "news",
  deals: [
    { id: "d1", who: "Harrow Flux", what: "60-second mention in the amplifier video", fee: 1400, stage: "Agreed", due: from(9), flags: ["They may reuse your footage in ads for as long as they like. Ask for 90 days, or charge for it."] },
    { id: "d2", who: "Pinwheel Boards", what: "Full video, two short clips", fee: 3200, stage: "Making", due: from(16), flags: [] },
    { id: "d3", who: "Oddment Tools", what: "Repair kit video, affiliate links", fee: 900, stage: "Invoiced", due: from(-12), flags: ["Payment is due 60 days after the invoice. Most deals this size pay in 30."] },
    { id: "d4", who: "Cinder Audio", what: "Three clips a month until spring", fee: 2100, stage: "Talking", due: from(30), flags: ["You could not work with any other audio brand for a year. That blocks two deals you have now."] },
    { id: "d5", who: "Low Tide Coffee", what: "Mention in the live stream", fee: 450, stage: "Paid", due: from(-40), flags: [] },
  ],
  campaigns: [
    { id: "c1", who: "Night Shift podcast", clip: "The boss who cried", rate: 1.5, least: 5, most: 350, views: 81200, until: from(4), sent: true },
    { id: "c2", who: "Night Shift podcast", clip: "“I quit on a Tuesday”", rate: 1.5, least: 5, most: 350, views: 2900, until: from(4), sent: true },
    { id: "c3", who: "Rally Kitchen", clip: "Burnt rice rescue", rate: 2, least: 10, most: 500, views: 46400, until: from(1), sent: false },
  ],
  income: [1850, 900, 2600, 1400, 3100, 2350].map((v, i) => ({ back: 5 - i, sponsors: v, ads: [610, 585, 700, 820, 765, 910][i], campaigns: [0, 120, 260, 180, 420, 390][i] })),
}

const wave = (i, a, b, c) => a * (1 + 0.22 * Math.sin(i / 7 * 2 * Math.PI) + 0.12 * Math.sin(i * b) + c * i / 90)
const burst = (i, at, high) => i < at ? 0 : high * Math.exp(-(i - at) / 5)
const views = Array.from({ length: 90 }, (_, i) => ({
  date: from(i - 89), tiktok: Math.round(wave(i, 9200, 1.7, 0.5) + burst(i, 31, 46000) + burst(i, 74, 21000)), reels: Math.round(wave(i, 5400, 2.3, 0.35) + burst(i, 52, 17000)), shorts: Math.round(wave(i, 6900, 1.1, 0.8) + burst(i, 33, 19000) + burst(i, 76, 26000)),
}))
const videos = [
  { title: "The turntable that ate belts", topic: "Audio", views: 412000, watched: 0.61, follows: 3900, sales: 46 }, { title: "£3 radio, 40 years of dust", topic: "Audio", views: 288000, watched: 0.54, follows: 2100, sales: 31 },
  { title: "Never buy this soldering iron", topic: "Tools", views: 361000, watched: 0.47, follows: 1500, sales: 118 }, { title: "Twelve tools I kept", topic: "Tools", views: 94000, watched: 0.58, follows: 800, sales: 141 },
  { title: "Cassette deck, no parts left", topic: "Rescues", views: 173000, watched: 0.66, follows: 2700, sales: 12 }, { title: "Tip shop haul, all of it dead", topic: "Rescues", views: 139000, watched: 0.52, follows: 1200, sales: 9 }, { title: "Answering your questions, badly", topic: "Questions", views: 38000, watched: 0.33, follows: 140, sales: 4 },
]
const kept = [100, 89, 83, 80, 78, 77, 75, 74, 73, 71, 70, 69, 68, 61, 54, 49, 47, 46, 46, 45, 45, 44, 44, 43, 43, 42, 42, 41, 41, 40, 40, 39, 39, 38, 38, 37, 36, 33, 28]

const SHARE = { tiktok: [0.5, 0.31, 0.62, 0.2, 0.44, 0.5, 0.3], reels: [0.14, 0.24, 0.13, 0.42, 0.2, 0.33, 0.25], shorts: [0.36, 0.45, 0.25, 0.38, 0.36, 0.17, 0.45] }
const seen = (total, age) => Array.from({ length: age + 1 }, (_, i) => Math.exp(-i / 4) + 0.012).map((v, _, all) => v / all.reduce((a, b) => a + b, 0) * total)
export const channels = Object.fromEntries(Object.entries(SHARE).map(([app, share]) => {
  const posts = videos.map((v, i) => {
    const total = Math.round(v.views * share[i]), age = 9 + i * 11
    return { ...v, app, id: `${app}-${i}`, posted: from(-age), seconds: 34 + i * 5, views: total, likes: Math.round(total * (0.04 + 0.009 * i)), comments: Math.round(total * 0.0021 * (i + 1)), shares: Math.round(total * 0.004 * (7 - i)), follows: app === "shorts" ? Math.round(v.follows * share[i]) : null,
      watched: app === "shorts" ? v.watched : null, held: app === "reels" ? Math.round(v.watched * 22 * 10) / 10 : null, days: seen(total, age).map((n, d) => [from(d - age), Math.round(n)]), kept: app === "shorts" ? kept.map(k => Math.round(100 - (100 - k) * (1.4 - v.watched / 1.5))) : null, script: i === 0 && "turntable" }
  }).sort((a, b) => b.views - a.views), usual = posts[3].views
  return [app, { connected: false, account: "", at: "", error: "", videos: posts.map(v => ({ ...v, times: Math.round(v.views / usual * 10) / 10 })), days: views.map(d => [d.date, d[app]]) }]
}))
