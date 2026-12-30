import { ask, button, copy, field, h, notice, put, sheet } from "./kit.js"

export const APPS = [["tiktok", "TikTok", "#0b7fab"], ["reels", "Reels", "#c2410c"], ["shorts", "Shorts", "#7a3fbf"]]
export const named = app => APPS.find(([k]) => k === app)[1]
const link = (to, text) => h("a", { href: to, target: "_blank", rel: "noreferrer" }, text)
const BACK = `http://127.0.0.1:${location.port}/connected/tiktok`
const HOW = {
  tiktok: { from: "TikTok", ask: ["Client key", "Client secret"], note: "TikTok gives totals only, so views per day are counted from the day you connect.", steps: () => [
    ["Make an app on ", link("https://developers.tiktok.com/apps", "TikTok for Developers"), ", switch it to Sandbox and create one."],
    ["Add Login Kit for Desktop with the scopes user.info.basic and video.list, and this redirect address: ", h("code", {}, BACK), " ", button("Copy", () => copy(BACK, "Address"), { className: "plain" })],
    ["In the sandbox settings, add your own TikTok account as a target user."]] },
  reels: { from: "Instagram", ask: ["Access token"], note: "Needs a creator or business account. The token is renewed for you as long as the studio is opened now and then.", steps: () => [
    ["Make a Business app on ", link("https://developers.facebook.com/apps", "Meta for Developers"), " and add Instagram to it."],
    ["Open Instagram, API setup with Instagram login, and add your account."],
    ["Press Generate token next to your account and paste it here."]] },
  shorts: { from: "Google", ask: ["Client ID", "Client secret"], note: "While the Google project is marked as testing, Google asks you to sign in again every 7 days.", steps: () => [
    ["In ", link("https://console.cloud.google.com/apis/library", "Google Cloud"), ", make a project and turn on YouTube Data API v3 and YouTube Analytics API."],
    ["Under ", link("https://console.cloud.google.com/auth/audience", "Audience"), ", add your own Google account as a test user."],
    ["Under ", link("https://console.cloud.google.com/auth/clients", "Clients"), ", create one of the type Desktop app and paste both values here."]] },
}

export function connect(app, then) {
  const body = h("div", { className: "stack" }), box = sheet("Connect an account", body)
  function draw() {
    const how = HOW[app], inputs = how.ask.map((name, i) => h("input", { type: i === how.ask.length - 1 ? "password" : "text", autocomplete: "off", required: true, ariaLabel: name }))
    const form = h("form", { className: "stack", onsubmit: async e => {
      e.preventDefault()
      try {
        const { go } = await ask(`/api/accounts/${app}/connect`, { id: inputs[0].value, secret: inputs.at(-1).value })
        if (go) return location.href = go
        box.close()
        then()
      } catch (wrong) { notice(wrong.message) }
    } }, how.ask.map((name, i) => field(name, inputs[i])), h("button", { className: "main" }, `Connect ${named(app)}`))
    put(body, h("div", { className: "tabs" }, APPS.map(([k, name]) => button(name, () => { app = k; draw() }, { ariaPressed: String(k === app) }))), h("ol", {}, how.steps().map(s => h("li", {}, s))), form,
      h("p", { className: "soft" }, how.note), h("p", { className: "soft" }, `It only reads your numbers and cannot post. The keys stay in a file on this computer and go to nobody but ${how.from}.`))
  }
  draw()
}

export async function leave(app, then) {
  if (!confirm(`Disconnect ${named(app)}? Its keys and the numbers read so far are deleted from this computer.`)) return
  await ask(`/api/accounts/${app}/leave`, {}).then(then, e => notice(e.message))
}
