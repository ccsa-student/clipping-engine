import { ask, button, copy, h, notice, put, sheet } from "./kit.js"

const NAME = "clipping-engine"
const link = (to, text) => h("a", { href: to, target: "_blank", rel: "noreferrer" }, text)
const line = (text, what) => h("div", { className: "command" }, h("code", {}, text), button("Copy", () => copy(text, what)))

export default async function agents() {
  let on = "Claude"
  const { command, script } = await ask("/api/agent").catch(e => { notice(e.message); throw e }), run = `"${command}" "${script}"`, settings = JSON.stringify({ mcpServers: { [NAME]: { command, args: [script] } } }, null, 2)
  const parts = {
    Claude: () => [h("h3", {}, "Claude Code"), line(`claude mcp add --transport stdio --scope user ${NAME} -- ${run}`, "Command"), h("h3", {}, "Claude desktop app"), h("p", {}, "Open Settings, Developer, Edit Config. Add this, then quit and reopen Claude."), line(settings, "Settings")],
    ChatGPT: () => [h("h3", {}, "ChatGPT desktop app and Codex"), line(`codex mcp add ${NAME} -- ${run}`, "Command"), h("p", {}, "Without the codex command, add this to .codex/config.toml in your user folder:"), line(`[mcp_servers.${NAME}]\ncommand = '${command}'\nargs = ['${script}']`, "Settings"), h("h3", {}, "ChatGPT in the browser"), h("p", {}, "It cannot reach a program on your computer by itself. OpenAI's ", link("https://developers.openai.com/api/docs/guides/secure-mcp-tunnels", "Secure MCP Tunnel"), " bridges that on Business, Enterprise and Edu plans. Give it this as the MCP command:"), line(run, "Command")],
    Gemini: () => [h("h3", {}, "Gemini CLI"), line(`gemini mcp add -s user ${NAME} ${run}`, "Command"), h("h3", {}, "Antigravity"), line(`agy mcp add ${NAME} -- ${run}`, "Command"), h("p", {}, "The Gemini website and phone app are not covered.")],
    Others: () => [h("p", {}, "Most agents that take MCP servers read settings like these."), line(settings, "Settings")],
  }
  const body = h("div", { className: "stack" }), draw = () => put(body, h("div", { className: "tabs" }, Object.keys(parts).map(n => button(n, () => { on = n; draw() }, { ariaPressed: String(on === n) }))), parts[on]())
  draw()
  sheet("Connect an AI agent", h("p", {}, "Run the command once in a terminal. After that you can ask for “a reel from my last stream” or “a yellow background on those captions”. It cannot post anything."), body)
}
