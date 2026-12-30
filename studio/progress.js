export const STEPS = [["watch", "Hear the words", "Listening to what is said"], ["pick", "Choose moments", "Choosing the moments"], ["frame", "Fit to a phone", "Finding out where people sit in the picture"],
  ["render", "Make the videos", "Making the videos"], ["post", "Covers and checks", "Making covers and checking the result"]]

function hearing(lines) {
  const told = lines.map(l => l.match(/^ {2}(watching|hearing) (.+?)(?:, (\d+)%)?$/)).findLast(Boolean)
  if (!told) return null
  const slow = lines.some(l => l.startsWith("  the graphics card cannot be used"))
  return { say: `Listening to ${told[2]}${slow ? ". The graphics card cannot be used here, so this takes longer." : ""}`, share: told[1] === "hearing" ? told[3] / 100 : null }
}

function rendering(lines) {
  const told = lines.map(l => l.match(/^ {2}rendering (\S+), (\d+) of (\d+)(?:, (\d+)%)?$/)).findLast(Boolean)
  if (!told) return null
  const [, name, which, all, share] = told
  return { say: name === "reel" ? "Making the reel" : `Making clip ${which} of ${all}`, share: Math.round((which - 1 + (share ?? 0) / 100) / all * 100) / 100 }
}

export function reading({ lines }) {
  const begun = lines.findLastIndex(l => STEPS.some(([name]) => name === l))
  if (begun < 0) return { step: -1, say: "Starting the engine", share: null }
  const step = STEPS.findIndex(([name]) => name === lines[begun]), since = lines.slice(begun + 1)
  return { step, say: STEPS[step][2], share: null, ...{ watch: hearing, render: rendering }[lines[begun]]?.(since) }
}
