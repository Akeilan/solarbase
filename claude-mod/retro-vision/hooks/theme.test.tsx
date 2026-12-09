import { expect, test } from 'claude-code/testing'

import { makeColors } from './make-colors.js'

test('colors pass the desktop paint check', async () => {
  const { problems } = makeColors({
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
  expect(problems.filter(p => p.startsWith("Desktop won't paint"))).toEqual([])
})

test('the desktop backdrop draws the scene', async $ => {
  const ui = await $.ui.mount({ plugin: 'retro-vision', surface: 'desktop', component: 'Backdrop', props: { scene: 'retro-grid', plugin: 'retro-vision', glass: { blur: 18, opacity: 0.7 } } })
  const svg = await ui.find({ type: 'Svg' })
  expect(svg).toBeDefined()
  const src = String(svg?.props.source ?? '')
  expect(src.length).toBeLessThan(55000)
  await ui.unmount()
})
