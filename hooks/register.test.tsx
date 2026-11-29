import { expect, test } from 'claude-code/testing'

const BOARD = JSON.stringify({
  state: 'running',
  doing: { title: 'Board pane mod', step: '6 Build' },
  blocked: [{}],
  backlog: [{}, {}, {}],
  shipped: [{}, {}],
})

const BAND = {
  plugin: 'kanban-board',
  component: 'AbovePrompt',
  requestId: 'band',
  props: { hasSurvey: false },
  surface: 'terminal',
} as const

function stub(on: any, json: string | null) {
  on('command.register', () => ({ value: { command: 'kanban-board' } }))
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
  on('process.hookEnv', () => ({ value: { CLAUDE_PLUGIN_ROOT: '/p' } }))
  on('process.run', () => ({
    value: json === null ? { exitCode: 1, stdout: '', stderr: 'no board' } : { exitCode: 0, stdout: json, stderr: '' },
  }))
  on('ui.invalidate', () => ({ value: undefined }))
  on('clock.every', () => ({ value: undefined }))
}

test('the band shows the Doing title and counts', async ($, on) => {
  stub(on, BOARD)
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  for (let i = 0; i < 20; i++) await Promise.resolve()
  const ui = await $.ui.mount(BAND as any)
  expect((await ui.find({ type: 'Text', text: /Board pane mod/ }))?.text).toMatch(/Doing: Board pane mod/)
  expect((await ui.find({ type: 'Text', text: /B3 D1 Bl1 S2/ }))?.text).toMatch(/B3 D1 Bl1 S2/)
  expect(await ui.find({ type: 'Button', key: 'open' })).toBeTruthy()
  await ui.unmount()
})

test('the band is hidden with no board', async ($, on) => {
  stub(on, null)
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  for (let i = 0; i < 20; i++) await Promise.resolve()
  const ui = await $.ui.mount(BAND as any)
  expect(await ui.find({ type: 'Button', key: 'open' })).toBeFalsy()
  await ui.unmount()
})

test('/kanban-board toggles the band and reports', async ($, on) => {
  stub(on, BOARD)
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  const a = await $.command.run({ command: 'kanban-board', args: '' } as any)
  expect(a.text).toMatch(/off.*Running\. Doing: Board pane mod/)
  const b = await $.command.run({ command: 'kanban-board', args: '' } as any)
  expect(b.text).toMatch(/band on/)
  const ui = await $.ui.mount(BAND as any)
  expect(await ui.find({ type: 'Button', key: 'open' })).toBeTruthy()
  await ui.unmount()
})
