import { iso } from "./records.js"

const ago = days => Date.now() - days * 864e5, from = days => iso(ago(-days))

export const sample = {
  area: "clips",
  videos: [
    { id: "amp", status: "Idea", series: "Cheapest broken", date: from(9), edited: ago(1), moved: ago(1), title: "I bought the cheapest broken amplifier on eBay", asks: 214, hours: 9, why: ["214 comments ask for audio gear, most of them under the turntable video", "Your last three “cheapest broken” videos did better than your usual", "Nobody else has done one this month"], titles: ["I bought the cheapest broken amplifier on eBay", "£4 amplifier. Can it be saved?", "This amp was thrown away twice"], hook: "This cost me four pounds, and the listing said “smoke came out”.", thumb: "£4" },
    { id: "solder", status: "Idea", series: "Beginner lessons", date: "", edited: ago(3), moved: ago(3), title: "Soldering: the five mistakes I still see", asks: 168, hours: 5, why: ["The most asked beginner question for a year", "Search interest rises every January", "Works as five separate clips"], titles: ["Soldering: the five mistakes I still see", "You are holding it wrong", "Your joints look like this. Fix it."], hook: "If your solder looks like a ball, you have already lost.", thumb: "Stop" },
    { id: "camera", status: "Idea", series: "No parts left", date: "", edited: ago(12), moved: ago(12), title: "Fixing a camera nobody makes parts for", asks: 91, hours: 16, why: ["The 1980s cassette video still brings new subscribers", "91 comments ask what happened to the camera on the shelf"], titles: ["Fixing a camera nobody makes parts for", "I had to make the part myself"], hook: "The last factory that made this part closed in 1994.", thumb: "1994" },
    { id: "kit", status: "Idea", series: "Beginner lessons", date: "", edited: ago(20), moved: ago(20), title: "What is actually in my repair kit", asks: 133, hours: 3, why: ["Asked for in every live stream", "Every tool can carry an affiliate link", "Half a day to film"], titles: ["What is actually in my repair kit", "12 tools, no nonsense"], hook: "I own two hundred tools. I use twelve.", thumb: "12" },
    { id: "charity", status: "Idea", series: "Cheapest broken", date: "", edited: ago(26), moved: ago(26), title: "A day at the tip shop with £20", asks: 47, hours: 12, why: ["Outdoor videos keep people watching longer", "Gives you four repairs to film afterwards"], titles: ["A day at the tip shop with £20", "£20, one skip, four repairs"], hook: "Everything on this table was going in a hole.", thumb: "£20" },
    { id: "turntable", status: "Scripted", series: "Viewer repairs", date: from(5), edited: ago(1), moved: ago(4), title: "The turntable that ate belts", asks: 0, hours: 6, why: ["A viewer sent it in, so the story comes with it"], titles: ["The turntable that ate belts", "Four belts in two weeks"], hook: "This turntable has eaten four belts in two weeks.", thumb: "4 belts", rows: [
      { say: "This turntable has eaten four belts in two weeks. The owner gave up on it. I think I know why.", show: "Turntable on the bench, belt snaps", done: true },
      { say: "First, the obvious suspect. The belt. It is the right one, and it is new.", show: "Close: belt against the ruler", done: true },
      { say: "So I looked at the pulley. Run your fingernail along it, and you can feel a burr the size of a hair.", show: "Close: fingernail on the pulley", done: false },
      { say: "That is all it takes. Every turn, it shaves a little off.", show: "Slow motion: belt running", done: false },
      { say: "Two minutes with fine sandpaper, and it is smooth again.", show: "Top down: sanding", done: false },
      { say: "One week later, it is still on the same belt. If yours eats belts, check the pulley before you buy another one.", show: "Turntable playing, owner smiling", done: false },
    ] },
    { id: "mixer", status: "Filmed", series: "Cheapest broken", date: "", edited: ago(23), moved: ago(23), title: "The £9 mixer that hums", asks: 38, hours: 4, why: ["Follows on from the tape deck video"], titles: ["The £9 mixer that hums"], hook: "Hear that? That is one bad joint out of two hundred.", thumb: "£9", rows: [
      { say: "Hear that? That is one bad joint out of two hundred.", show: "Mixer on, hum up loud", done: true },
      { say: "Tap each one with a wooden stick. When the hum changes, you have found it.", show: "Close: stick on the board", done: true },
    ] },
    { id: "cassette", status: "Published", series: "No parts left", date: from(-9), edited: ago(9), moved: ago(9), title: "Bringing back a 1984 cassette deck", asks: 0, hours: 14, why: [], titles: ["Bringing back a 1984 cassette deck"], hook: "Nobody has made this belt since 1991.", thumb: "1984", rows: [{ say: "Nobody has made this belt since 1991. So I made one.", show: "Deck on the bench", done: true }] },
  ],
  posts: [
    { id: "news", kind: "news", video: "turntable", status: "Ready", date: from(1), edited: ago(1), title: "Four belts in two weeks", text: "A reader sent me a turntable that had eaten four belts in two weeks.\n\nThe belts were fine. The pulley had a burr on it about as thick as a hair, and every turn shaved off a little more rubber.\n\nTwo minutes with 1000-grit paper fixed it.\n\nBefore you buy a part, run a fingernail along whatever it touches." },
    { id: "thread", kind: "thread", video: "turntable", status: "Draft", date: from(2), edited: ago(1), title: "", text: "This turntable ate four belts in two weeks. The belts were never the problem.\n---\nRun a fingernail along the pulley. If it catches, that burr is shaving your belt on every turn.\n---\nFine sandpaper, two minutes, same belt a week later. Check what a part touches before you replace it." },
    { id: "cards", kind: "cards", video: "turntable", status: "Draft", date: from(3), edited: ago(1), title: "", text: "Your turntable eats belts?\n---\nIt is probably not the belt\n---\nFeel the pulley with a fingernail\n---\nA burr? Sand it with 1000 grit\n---\nSame belt, one week later" },
    { id: "work", kind: "work", video: "turntable", status: "Draft", date: "", edited: ago(1), title: "", text: "A customer replaced the same part four times before anyone asked why it kept failing.\n\nThe part was fine. What it touched was not.\n\nI see this in repairs every week, and I suspect you see it at work too." },
    { id: "blog", kind: "blog", video: "turntable", status: "Draft", date: from(6), edited: ago(1), title: "Why your turntable keeps breaking belts", text: "If a new belt snaps within days, the belt is rarely the cause.\n\nCheck the pulley first. Turn it slowly and run a fingernail along the groove. Any catch means a burr.\n\nSand it lightly with 1000-grit paper, wipe it clean, and fit the belt again." },
    { id: "dub", kind: "dub", video: "turntable", status: "Draft", date: "", edited: ago(1), title: "", text: "Este tocadiscos ha roto cuatro correas en dos semanas. El dueño se rindió. Creo que sé por qué.\n\nPrimero, el sospechoso habitual. La correa. Es la correcta, y es nueva." },
    { id: "deckwork", kind: "work", video: "cassette", status: "Published", date: from(-8), edited: ago(8), title: "", text: "The part I needed was last made in 1991.\n\nSo I measured the old one, cut a new one, and wrote down how." },
  ],
  companies: [
    { name: "Harrow Flux", people: [{ name: "Ines Marlow", role: "Partnerships", email: "ines@harrowflux.example" }, { name: "Tom Reddy", role: "Pays the invoices", email: "accounts@harrowflux.example" }] },
    { name: "Pinwheel Boards", people: [{ name: "Sal Okoro", role: "Founder", email: "sal@pinwheel.example" }] },
    { name: "Oddment Tools", people: [{ name: "Bea Lindqvist", role: "Marketing", email: "bea@oddment.example" }] },
    { name: "Cinder Audio", people: [{ name: "Remy Vance", role: "Creator manager", email: "remy@cinder.example" }] },
    { name: "Low Tide Coffee", people: [{ name: "Jo Abara", role: "Owner", email: "jo@lowtide.example" }] },
    { name: "Fennel & Rook", people: [] },
  ],
  deals: [
    { id: "d1", company: "Harrow Flux", person: "Ines Marlow", source: "They wrote first", what: "60-second mention", video: "amp", fee: 1400, status: "Agreed", due: from(9), payBy: "", rights: "", moved: ago(6), step: { text: "Send the script for approval", date: from(1) }, flags: ["They may reuse your footage in ads for as long as they like. Ask for 90 days, or charge for it."], log: [{ at: from(-6), kind: "Email", text: "Agreed the fee. Contract arrived the same day." }, { at: from(-14), kind: "Call", text: "They want the amplifier shown working at the end." }] },
    { id: "d2", company: "Pinwheel Boards", person: "Sal Okoro", source: "Sponsored you before", what: "Full video, two short clips", video: "mixer", fee: 3200, status: "Agreed", due: from(16), payBy: "", rights: from(180), moved: ago(11), step: { text: "Share the first cut", date: from(7) }, flags: [], log: [{ at: from(-3), kind: "Email", text: "Sent photos from filming. Sal is happy." }] },
    { id: "d3", company: "Oddment Tools", person: "Bea Lindqvist", source: "You wrote first", what: "Repair kit video, affiliate links", video: "", fee: 900, status: "Invoiced", due: from(-60), payBy: from(-12), rights: "", moved: ago(40), step: { text: "Ask when it will be paid", date: from(0) }, flags: ["Payment is due 60 days after the invoice. Most deals this size pay in 30."], log: [{ at: from(-13), kind: "Email", text: "Reminded them the invoice is due tomorrow." }] },
    { id: "d4", company: "Cinder Audio", person: "Remy Vance", source: "They wrote first", what: "Three clips a month until spring", video: "", fee: 2100, status: "Talking", due: "", payBy: "", rights: "", moved: ago(15), step: null, flags: ["You could not work with any other audio brand for a year. That blocks two deals you have now."], log: [{ at: from(-15), kind: "Call", text: "Good call. They want no other audio brands for a year." }] },
    { id: "d6", company: "Fennel & Rook", person: "", source: "A friend put you in touch", what: "", video: "", fee: 0, status: "New", due: "", payBy: "", rights: "", moved: ago(2), step: { text: "Find out who runs their videos", date: from(3) }, flags: [], log: [] },
    { id: "d5", company: "Low Tide Coffee", person: "Jo Abara", source: "They wrote first", what: "Mention in the live stream", video: "", fee: 450, status: "Paid", due: from(-60), payBy: from(-40), rights: "", moved: ago(41), step: null, flags: [], log: [{ at: from(-41), kind: "Email", text: "Paid a day early. Wants to do another in spring." }] },
  ],
  campaigns: [
    { id: "c1", who: "Night Shift podcast", clip: "The boss who cried", rate: 1.5, least: 5, most: 350, views: 81200, until: from(4), sent: true },
    { id: "c2", who: "Night Shift podcast", clip: "“I quit on a Tuesday”", rate: 1.5, least: 5, most: 350, views: 2900, until: from(4), sent: true },
    { id: "c3", who: "Rally Kitchen", clip: "Burnt rice rescue", rate: 2, least: 10, most: 500, views: 46400, until: from(1), sent: false },
  ],
  income: [1850, 900, 2600, 1400, 3100, 2350].map((v, i) => ({ back: 5 - i, sponsors: v, ads: [610, 585, 700, 820, 765, 910][i], campaigns: [0, 120, 260, 180, 420, 390][i] })),
}
