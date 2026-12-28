export const HUES = { Red: 0, Orange: 30, Yellow: 60, Green: 120, Aqua: 180, Blue: 220, Purple: 270, Pink: 320 }
export const TONES = ["exposure", "highlights", "shadows", "whites", "blacks", "fade", "tint", "sharpen", "vignette", "grain"]
const LINES = ["all", "red", "green", "blue"]

const VERTEX = `#version 300 es
in vec2 p; out vec2 uv;
void main() { uv = p * vec2(.5, -.5) + .5; gl_Position = vec4(p, 0, 1); }`
const PIXEL = `#version 300 es
precision highp float; precision highp sampler3D;
in vec2 uv; out vec4 colour;
uniform sampler2D picture, table; uniform sampler3D lut; uniform vec3 key, hsl[8]; uniform float hues[8], reach, soft, keyed, looked, amount, tint, sharpen, vignette, grain, time; uniform vec2 size;
vec3 toHsv(vec3 c) { vec4 k = vec4(0, -1. / 3., 2. / 3., -1), p = mix(vec4(c.bg, k.wz), vec4(c.gb, k.xy), step(c.b, c.g)), q = mix(vec4(p.xyw, c.r), vec4(c.r, p.yzx), step(p.x, c.r)); float d = q.x - min(q.w, q.y); return vec3(abs(q.z + (q.w - q.y) / (6. * d + 1e-9)), d / (q.x + 1e-9), q.x); }
vec3 toRgb(vec3 c) { vec3 p = abs(fract(c.xxx + vec3(1, 2. / 3., 1. / 3.)) * 6. - 3.); return c.z * mix(vec3(1), clamp(p - 1., 0., 1.), c.y); }
vec2 chroma(vec3 c) { return vec2(-.169 * c.r - .331 * c.g + .5 * c.b, .5 * c.r - .419 * c.g - .081 * c.b); }
void main() {
  vec4 seen = texture(picture, uv); vec3 c = seen.rgb; float a = seen.a; vec2 d = 1. / size;
  if (sharpen > 0.) c = clamp(c + sharpen * (c * 4. - texture(picture, uv + vec2(d.x, 0)).rgb - texture(picture, uv - vec2(d.x, 0)).rgb - texture(picture, uv + vec2(0, d.y)).rgb - texture(picture, uv - vec2(0, d.y)).rgb), 0., 1.);
  if (keyed > 0.) { vec2 k = chroma(key), own = chroma(seen.rgb); float far = distance(own, k); a *= smoothstep(reach, reach + soft + .001, far); float spill = max(0., dot(own, normalize(k))) * (1. - smoothstep(reach, reach + .25, far)); c -= spill * (key - dot(key, vec3(.333))); c = clamp(c, 0., 1.); }
  c = vec3(texture(table, vec2(c.r * .996 + .002, .5)).r, texture(table, vec2(c.g * .996 + .002, .5)).g, texture(table, vec2(c.b * .996 + .002, .5)).b);
  c += vec3(tint, -tint, tint) * .12;
  vec3 h = toHsv(clamp(c, 0., 1.)), by = vec3(0);
  for (int i = 0; i < 8; i++) { float off = abs(fract(h.x - hues[i] + .5) - .5); by += hsl[i] * smoothstep(.115, .02, off) * smoothstep(.02, .2, h.y); }
  c = toRgb(vec3(fract(h.x + by.x), clamp(h.y * (1. + by.y), 0., 1.), clamp(h.z * (1. + by.z), 0., 1.)));
  if (looked > 0.) c = mix(c, texture(lut, clamp(c, 0., 1.) * (looked - 1.) / looked + .5 / looked).rgb, amount);
  c *= 1. - vignette * smoothstep(.35, .95, distance(uv, vec2(.5)) * 1.25);
  c += (fract(sin(dot(floor(uv * size) + time, vec2(12.9898, 78.233))) * 43758.5453) - .5) * grain;
  colour = vec4(clamp(c, 0., 1.) * a, a);
}`

let gl, at, sheet
const cache = { table: "", lut: "" }

function begin() {
  sheet = document.createElement("canvas")
  gl = sheet.getContext("webgl2", { premultipliedAlpha: true, preserveDrawingBuffer: true })
  if (!gl) return
  const program = gl.createProgram()
  for (const [kind, text] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, PIXEL]]) {
    const shader = gl.createShader(kind)
    gl.shaderSource(shader, text)
    gl.compileShader(shader)
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader))
    gl.attachShader(program, shader)
  }
  gl.linkProgram(program)
  gl.useProgram(program)
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
  gl.enableVertexAttribArray(0)
  gl.vertexAttribPointer(gl.getAttribLocation(program, "p"), 2, gl.FLOAT, false, 0, 0)
  at = name => gl.getUniformLocation(program, name)
  for (const [i, [kind, name]] of [[gl.TEXTURE_2D, "picture"], [gl.TEXTURE_2D, "table"], [gl.TEXTURE_3D, "lut"]].entries()) {
    gl.activeTexture(gl.TEXTURE0 + i)
    gl.bindTexture(kind, gl.createTexture())
    for (const side of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(kind, side, gl.CLAMP_TO_EDGE)
    gl.texParameteri(kind, gl.TEXTURE_MIN_FILTER, gl.LINEAR)
    gl.texParameteri(kind, gl.TEXTURE_MAG_FILTER, gl.LINEAR)
    gl.uniform1i(at(name), i)
  }
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1)
  gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGB8, 1, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array(3))
  gl.uniform1fv(at("hues"), Object.values(HUES).map(v => v / 360))
}

export function bend(points, x) {
  const i = Math.max(1, points.findIndex(([k]) => k >= x)), [a, b] = [points[i - 1], points[i]], before = points[i - 2] ?? a, after = points[i + 1] ?? b
  if (x <= points[0][0]) return points[0][1]
  if (x >= points.at(-1)[0]) return points.at(-1)[1]
  const w = b[0] - a[0], t = (x - a[0]) / w, slope = (b[1] - a[1]) / w
  const lean = (p, q) => { const s = (q[1] - p[1]) / (q[0] - p[0] || 1); return s * slope <= 0 ? 0 : Math.sign(slope) * Math.min(Math.abs(s), 3 * Math.abs(slope)) }
  const m0 = lean(before, b) * w, m1 = lean(a, after) * w
  return (2 * t ** 3 - 3 * t ** 2 + 1) * a[1] + (t ** 3 - 2 * t ** 2 + t) * m0 + (3 * t ** 2 - 2 * t ** 3) * b[1] + (t ** 3 - t ** 2) * m1
}

export function table(g) {
  const v = k => (g[k] ?? 0) / 100, wheel = (k, i) => ((g[k]?.[i] ?? 128) - 128) / 128, out = new Uint8Array(1024)
  for (let i = 0; i < 256; i++) {
    let x = i / 255 * 2 ** (v("exposure") * 1.5)
    x += v("highlights") * 0.35 * Math.max(0, x - 0.4) * (x < 1 ? 1 : 0.6) + v("shadows") * 0.35 * Math.max(0, 0.6 - x) * Math.min(1, x * 5) + v("whites") * 0.3 * x ** 3 + v("blacks") * 0.25 * Math.max(0, 1 - x) ** 4
    x = x * (1 - v("fade") * 0.35) + v("fade") * 0.18
    for (let c = 0; c < 3; c++) {
      let y = Math.min(1, Math.max(0, x))
      if (g.curves?.all) y = bend(g.curves.all, y)
      if (g.curves?.[LINES[c + 1]]) y = bend(g.curves[LINES[c + 1]], y)
      y = Math.max(0, y * (1 + 0.5 * wheel("gain", c)) + 0.25 * wheel("lift", c) * (1 - y)) ** (1 / (1 + 0.6 * wheel("gamma", c)))
      out[i * 4 + c] = Math.min(255, Math.round(y * 255))
    }
    out[i * 4 + 3] = 255
  }
  return out
}

export const needed = g => !!g && Object.values(g).some(v => typeof v === "number" ? v : v)

export function grade(pane, source, g, time) {
  const w = source.videoWidth || source.naturalWidth, h = source.videoHeight || source.naturalHeight
  if (!w || source.readyState < 2) return
  if (!gl) begin()
  if (!gl) return pane.getContext("2d").drawImage(source, 0, 0, pane.width, pane.height)
  const k = Math.min(1, 1100 / Math.max(w, h)), wide = Math.round(w * k), high = Math.round(h * k)
  if (pane.width !== wide || pane.height !== high) Object.assign(pane, { width: wide, height: high })
  if (sheet.width !== wide || sheet.height !== high) Object.assign(sheet, { width: wide, height: high })
  gl.viewport(0, 0, wide, high)
  gl.activeTexture(gl.TEXTURE0)
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, source)
  const mix = JSON.stringify({ ...g, lut: 0, hsl: 0, key: 0 })
  if (mix !== cache.table) {
    gl.activeTexture(gl.TEXTURE1)
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 256, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, table(g))
    cache.table = mix
  }
  if (g.lut && g.lut.data !== cache.lut) {
    gl.activeTexture(gl.TEXTURE2)
    gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGB8, g.lut.size, g.lut.size, g.lut.size, 0, gl.RGB, gl.UNSIGNED_BYTE, Uint8Array.from(atob(g.lut.data), c => c.charCodeAt(0)))
    cache.lut = g.lut.data
  }
  const n = (name, v) => gl.uniform1f(at(name), v), hex = g.key?.color ?? "#00ff00"
  gl.uniform3fv(at("key"), [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255))
  gl.uniform3fv(at("hsl"), Object.keys(HUES).flatMap(k => { const [a, b, c] = g.hsl?.[k] ?? [0, 0, 0]; return [a / 100 / 12, b / 100, c / 200] }))
  gl.uniform2f(at("size"), wide, high)
  n("keyed", g.key ? 1 : 0); n("reach", (g.key?.reach ?? 30) / 200); n("soft", (g.key?.soft ?? 10) / 200); n("looked", g.lut?.size ?? 0); n("amount", (g.lut?.amount ?? 100) / 100)
  n("tint", (g.tint ?? 0) / 100); n("sharpen", (g.sharpen ?? 0) / 100); n("vignette", (g.vignette ?? 0) / 100); n("grain", (g.grain ?? 0) / 250); n("time", Math.floor(time * 24) % 97)
  gl.drawArrays(gl.TRIANGLES, 0, 3)
  const pen = pane.getContext("2d")
  pen.clearRect(0, 0, wide, high)
  pen.drawImage(sheet, 0, 0)
}

export function readCube(text, name) {
  const size = Number(text.match(/LUT_3D_SIZE\s+(\d+)/)?.[1]), rows = text.split("\n").filter(l => /^\s*-?[\d.]/.test(l)).map(l => l.trim().split(/\s+/).map(Number))
  if (!size || rows.length < size ** 3) throw Error("This is not a 3D .cube file")
  let data = ""
  for (const row of rows.slice(0, size ** 3)) for (const v of row.slice(0, 3)) data += String.fromCharCode(Math.round(Math.min(1, Math.max(0, v)) * 255))
  return { name, size, data: btoa(data), amount: 100 }
}
