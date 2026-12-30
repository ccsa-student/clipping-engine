export function toHex([hue, strength, light]) {
  const s = strength / 100, l = light / 100, a = s * Math.min(l, 1 - l)
  return "#" + [0, 8, 4].map(n => { const k = (n + hue / 30) % 12; return Math.round((l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1))) * 255).toString(16).padStart(2, "0") }).join("")
}

export function toHsl(hex) {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255), high = Math.max(r, g, b), low = Math.min(r, g, b), l = (high + low) / 2, by = high - low
  const hue = !by ? 0 : high === r ? (g - b) / by + 6 : high === g ? (b - r) / by + 2 : (r - g) / by + 4
  return [hue * 60 % 360, by ? by / (1 - Math.abs(2 * l - 1)) * 100 : 0, l * 100]
}

export const readable = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255).map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4).reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0) > 0.179 ? "#000000" : "#ffffff"
