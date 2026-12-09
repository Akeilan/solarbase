import type { Register, ThemeSetArgs } from 'claude-code'

import { makeColors } from './make-colors.js'

// Retro Vision: deep navy-purple surfaces, C64 blue bubbles, neon accents.
// Made for dark mode, to match the Mint Vision desktop.
const { theme, problems } = makeColors({
  label: 'Retro Vision',
  only: 'dark',
  roles: { accent: '#b46bff', danger: '#ff4f6d', success: '#39ff14', warning: '#ffb547', pro: '#4fd8ff' },
  dark: {
    gray: {
      anchors: {
        'surface-0': '#0b0820',
        'surface-1': '#120e2c',
        'surface-2': '#181337',
        'surface-3': '#1d1740',
        'text-primary': '#f5f3ff',
        'text-secondary': '#d0caf5',
        'text-muted': '#a69ee0',
      },
    },
  },
})

// ---- Backdrop scene: solarpunk dawn over the neon grid, golden crystal holding a flaring sun ----
const W = 1600
const H = 900
const HZ = 560 // horizon

function rng(seed: number): () => number {
  let s = seed
  return () => {
    s = (s * 16807) % 2147483647
    return s / 2147483647
  }
}

function stars(): string {
  const rnd = rng(64)
  let out = ''
  for (let i = 0; i < 70; i++) {
    const x = (rnd() * W).toFixed(0)
    const y = (rnd() * HZ * 0.45).toFixed(0)
    const r = (0.6 + rnd() * 1.2).toFixed(1)
    out += `<circle class="s${i % 3}" cx="${x}" cy="${y}" r="${r}"/>`
  }
  return out
}

function hills(): string {
  let d = `M0 ${HZ}`
  for (let x = 0; x <= W; x += 20) {
    const y = HZ - 20 - 15 * Math.sin(x / 175) - 10 * Math.sin(x / 64 + 1)
    d += `L${x} ${y.toFixed(1)}`
  }
  return `<path d="${d}L${W} ${HZ}Z" class="hill"/>`
}

function turbines(): string {
  const list: [number, number, number][] = [[215, 0.55, 26], [390, 0.8, 18], [1200, 0.7, 22], [1375, 0.5, 30], [1465, 0.9, 16]]
  let out = ''
  for (const [x, s, secs] of list) {
    const hy = HZ - 125 * s
    const r = 58 * s
    let blades = ''
    for (let k = 0; k < 3; k++) {
      const a = (Math.PI * 2 * k) / 3 - Math.PI / 2
      blades += `M${x} ${hy.toFixed(1)}L${(x + Math.cos(a) * r).toFixed(1)} ${(hy + Math.sin(a) * r).toFixed(1)}`
    }
    out += `<path class="mast" d="M${x - 2.5 * s} ${HZ}L${x} ${hy.toFixed(1)}L${x + 2.5 * s} ${HZ}"/>`
    out += `<path class="blade" d="${blades}" style="transform-origin:${x}px ${hy.toFixed(1)}px;animation-duration:${secs}s"/>`
  }
  return out
}

function gridColumns(): string {
  let d = ''
  for (let i = -24; i <= 24; i++) {
    d += `M${W / 2 + i * 14} ${HZ}L${W / 2 + i * 260} ${H + 400}`
  }
  return `<path d="${d}" class="grid"/>`
}

function gridRows(): string {
  let out = ''
  const n = 8
  for (let i = 0; i < n; i++) {
    out += `<line class="row" x1="0" y1="${HZ}" x2="${W}" y2="${HZ}" style="animation-delay:-${(i * 12) / n}s"/>`
  }
  return out
}

// Crystal edges split by depth, so the sun sits inside the wireframe
const CRYSTAL_BACK = 'M-44.3 -63.0L50.4 -95.6 M-44.3 -63.0L36.2 -13.2 M-44.3 -63.0L-54.2 -106.0 M-44.3 -63.0L-115.7 -2.7 M-44.3 -63.0L-45.2 34.6 M50.4 -95.6L36.2 -13.2 M50.4 -95.6L112.2 2.6 M-55.2 104.7L40.8 79.9 M-55.2 104.7L-45.2 34.6 M40.8 79.9L36.2 -13.2 M40.8 79.9L112.2 2.6 M40.8 79.9L-45.2 34.6 M36.2 -13.2L112.2 2.6 M36.2 -13.2L-45.2 34.6 M-115.7 -2.7L-45.2 34.6'
const CRYSTAL_FRONT = 'M50.4 -95.6L-54.2 -106.0 M50.4 -95.6L75.1 -57.4 M-55.2 104.7L64.9 92.4 M-55.2 104.7L-65.2 23.8 M-55.2 104.7L-115.7 -2.7 M64.9 92.4L40.8 79.9 M64.9 92.4L-65.2 23.8 M64.9 92.4L75.1 -57.4 M64.9 92.4L112.2 2.6 M-65.2 23.8L-54.2 -106.0 M-65.2 23.8L75.1 -57.4 M-65.2 23.8L-115.7 -2.7 M-54.2 -106.0L75.1 -57.4 M-54.2 -106.0L-115.7 -2.7 M75.1 -57.4L112.2 2.6'

function corona(): string {
  let d = ''
  const n = 18
  for (let k = 0; k < n; k++) {
    const a = (Math.PI * 2 * k) / n
    const ln = 62 + (k % 3) * 14
    const p = (r: number, da: number) => `${(Math.cos(a + da) * r).toFixed(1)} ${(Math.sin(a + da) * r).toFixed(1)}`
    d += `M${p(26, -0.07)}L${p(ln, 0)}L${p(26, 0.07)}Z`
  }
  return `<path class="rays" d="${d}"/>`
}

function flares(): string {
  // Prominence loops rooted on the core, each fading in, arching out and fading away.
  const rnd = rng(7)
  let out = ''
  for (let i = 0; i < 6; i++) {
    const a = rnd() * Math.PI * 2
    const span = 0.35 + rnd() * 0.3
    const h = 110 + rnd() * 110
    const r = 30
    const p1: [number, number] = [Math.cos(a) * r, Math.sin(a) * r]
    const p2: [number, number] = [Math.cos(a + span) * r, Math.sin(a + span) * r]
    const m = a + span / 2
    const c1: [number, number] = [Math.cos(m - span) * h, Math.sin(m - span) * h]
    const c2: [number, number] = [Math.cos(m + span) * h, Math.sin(m + span) * h]
    const f = (v: [number, number]) => `${v[0].toFixed(1)} ${v[1].toFixed(1)}`
    const dur = (7 + rnd() * 5).toFixed(1)
    const delay = (rnd() * 10).toFixed(1)
    out += `<path class="flare" d="M${f(p1)}C${f(c1)} ${f(c2)} ${f(p2)}" style="animation-duration:${dur}s;animation-delay:-${delay}s"/>`
  }
  return out
}

const SCENE = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid slice">
<style>
.s0,.s1,.s2{fill:#f0f4ff;opacity:.6}
.s0{animation:tw 7s ease-in-out infinite}
.s1{animation:tw 11s ease-in-out infinite;animation-delay:-4s}
.s2{opacity:.4}
@keyframes tw{0%,100%{opacity:.7}50%{opacity:.25}}
.hill{fill:#0d3823;stroke:#8cffa0;stroke-width:1.5;stroke-opacity:.55}
.mast{fill:#f3efe0;opacity:.55}
.blade{fill:none;stroke:#fffbe6;stroke-width:2;stroke-linecap:round;opacity:.75;animation:spin linear infinite}
.grid{stroke:#33f2bf;stroke-width:1.6;fill:none;opacity:.7}
.row{stroke:#33f2bf;stroke-width:1.6;opacity:0;animation:row 12s cubic-bezier(.6,0,1,.6) infinite}
@keyframes row{0%{transform:translateY(0);opacity:0}8%{opacity:.8}100%{transform:translateY(${H - HZ + 20}px);opacity:.9}}
.hz{stroke:#ffe08a;stroke-width:2.5}
.crystal{fill:none;stroke:#ffd966;stroke-width:2.2;stroke-linecap:round}
.turn{animation:spin 90s linear infinite}
.back{stroke-opacity:.7;stroke-width:1.8}
.bob{animation:bob 14s ease-in-out infinite}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-10px)}}
@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}
.rays{fill:url(#ray);animation:spin 60s linear infinite}
.core{animation:pulse 5s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.85}}
.flare{fill:none;stroke:#ff9a3c;stroke-width:3;stroke-linecap:round;opacity:0;animation:flare ease-in-out infinite}
@keyframes flare{0%{opacity:0;transform:scale(.5)}35%{opacity:.9}75%{opacity:.5}100%{opacity:0;transform:scale(1.05)}}
</style>
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#050217"/><stop offset=".5" stop-color="#1a0a42"/><stop offset=".82" stop-color="#5c2661"/><stop offset="1" stop-color="#c76b66"/>
</linearGradient>
<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#14182e"/><stop offset="1" stop-color="#03020c"/>
</linearGradient>
<linearGradient id="haze" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#804d66" stop-opacity="1"/><stop offset="1" stop-color="#804d66" stop-opacity="0"/>
</linearGradient>
<radialGradient id="aura" cx=".5" cy=".5" r=".5">
<stop offset="0" stop-color="#ffd973" stop-opacity=".45"/><stop offset=".4" stop-color="#ff8c33" stop-opacity=".15"/><stop offset="1" stop-color="#ff6619" stop-opacity="0"/>
</radialGradient>
<radialGradient id="ray" cx=".5" cy=".5" r=".5">
<stop offset=".3" stop-color="#ffe699" stop-opacity=".55"/><stop offset="1" stop-color="#ff9933" stop-opacity="0"/>
</radialGradient>
<radialGradient id="corefill" cx=".4" cy=".4" r=".6">
<stop offset="0" stop-color="#ffffe6"/><stop offset=".5" stop-color="#ffd973"/><stop offset="1" stop-color="#ff8026"/>
</radialGradient>
</defs>
<rect width="${W}" height="${HZ}" fill="url(#sky)"/>
${stars()}
${hills()}
${turbines()}
<rect y="${HZ}" width="${W}" height="${H - HZ}" fill="url(#floor)"/>
<svg x="0" y="${HZ}" width="${W}" height="${H - HZ}" viewBox="0 ${HZ} ${W} ${H - HZ}" preserveAspectRatio="none">
${gridColumns()}
${gridRows()}
</svg>
<rect y="${HZ}" width="${W}" height="70" fill="url(#haze)"/>
<line class="hz" x1="0" y1="${HZ}" x2="${W}" y2="${HZ}"/>
<g transform="translate(1080 215) scale(.85)"><g class="bob">
<circle r="230" fill="url(#aura)"/>
<g class="turn"><path class="crystal back" d="${CRYSTAL_BACK}"/></g>
${corona()}
${flares()}
<circle class="core" r="32" fill="url(#corefill)"/>
<g class="turn"><path class="crystal" d="${CRYSTAL_FRONT}"/></g>
</g></g>
</svg>`

// ---- Chip-style cues: short, quiet square and triangle blips ----
const chip = { type: 'lowpass', hz: 3200 } as const

const SOUND: ThemeSetArgs['sound'] = {
  cues: {
    send: { layers: [{ wave: 'square', notes: ['C5', 'G5'], step: 0.06, gain: 0.22, release: 0.08, filter: chip }] },
    tool: { layers: [{ wave: 'square', notes: ['A5'], gain: 0.1, release: 0.04, filter: chip }] },
    done: { layers: [{ wave: 'square', notes: ['C5', 'E5', 'G5', 'C6'], step: 0.07, gain: 0.22, release: 0.12, filter: chip }] },
    ask: { layers: [{ wave: 'triangle', notes: ['G5', 'E6'], step: 0.09, gain: 0.3, release: 0.15 }] },
    error: { layers: [{ wave: 'square', notes: ['E4', 'C4'], step: 0.12, gain: 0.22, release: 0.15, filter: chip }] },
    compact: { layers: [{ wave: 'triangle', notes: ['C6', 'G5', 'E5', 'C5'], step: 0.05, gain: 0.25, release: 0.1 }] },
  },
}

const BASE: ThemeSetArgs = {
  colors: theme,
  overrideColorScheme: 'dark',
  backdrop: { scene: 'retro-grid', glass: { blur: 18, tint: '#0b0820', opacity: 0.7 } },
}

const STYLE: ThemeSetArgs['style'] = {
  Heading: { color: '#39ff14', fontFamily: ['mono'], fontWeight: 'bold' },
  UserMessage: {
    color: '#ffffff',
    backgroundColor: '#40318d',
    borderColor: '#8a7fff',
    borderWidth: 1,
    radius: 4,
    padding: 12,
    shadow: { y: 0, blur: 14, color: '#b46bff66' },
  },
  AssistantMessage: {
    color: '#f5f3ff',
    backgroundColor: '#120e2c',
    borderColor: '#2c2366',
    borderWidth: 1,
    radius: 6,
    padding: 12,
  },
  ToolUse: {
    color: '#6ff0ff',
    fontFamily: ['mono'],
    backgroundColor: '#120e2c',
    borderColor: '#2c2366',
    radius: 4,
    paddingX: 8,
  },
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const unpainted = problems.find(line => line.startsWith("Desktop won't paint"))
    if (unpainted !== undefined) {
      $.ui.toast(unpainted)
    }
    let set
    try {
      set = await $.theme.set({ ...BASE, style: STYLE, sound: SOUND })
    } catch (error) {
      $.ui.log(String(error))
      set = await $.theme.set(BASE)
    }
    if (!set.isDrawn) {
      $.ui.status(set.reason)
    }
    return next(e)
  })

  on('ui.render', { component: 'Backdrop' }, ($, e, next) => {
    if (e.surface !== 'desktop' && e.surface !== 'mobile') {
      return next(e)
    }
    const { Svg } = $.ui.resolve(e)
    return <Svg source={SCENE} alt="A gold dawn over green hills and wind turbines, a teal neon grid rolling toward the horizon, and a golden wireframe crystal holding a small flaring sun" />
  })
}
