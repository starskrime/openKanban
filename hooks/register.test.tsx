import { expect, mock, test } from 'claude-code/testing'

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

const URL_ = 'http://127.0.0.1:5555/?token=abc'

// process.run answers `json` for board.py json and `web` ({exitCode, stdout}) for board.py web-url.
function stub(on: any, json: string | null, web: { exitCode: number; stdout: string } = { exitCode: 1, stdout: '' }) {
  on('command.register', () => ({ value: { command: 'kanban-board' } }))
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
  on('env.get', () => ({ value: undefined }))
  on('process.hookEnv', () => ({ value: { CLAUDE_PLUGIN_ROOT: '/p' } }))
  on('process.run', (_: any, e: any) => ({
    value: e.argv.includes('web-url')
      ? { ...web, stderr: '' }
      : json === null ? { exitCode: 1, stdout: '', stderr: 'no board' } : { exitCode: 0, stdout: json, stderr: '' },
  }))
  on('fs.exists', () => ({ value: json !== null }))
  on('fs.read', () => ({ value: '# P\n\nBoard: running\n\n## Doing\n' }))
  on('ui.invalidate', () => ({ value: undefined }))
  on('clock.every', () => ({ value: undefined }))
}

test('the band shows the Doing title and counts', async ($, on) => {
  stub(on, BOARD)
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  for (let i = 0; i < 200; i++) await Promise.resolve()
  const ui = await $.ui.mount(BAND as any)
  expect((await ui.find({ type: 'Text', text: /Board pane mod/ }))?.text).toMatch(/Doing: Board pane mod/)
  expect((await ui.find({ type: 'Text', text: /B3 D1 Bl1 S2/ }))?.text).toMatch(/B3 D1 Bl1 S2/)
  expect(await ui.find({ type: 'Button', key: 'open' })).toBeTruthy()
  await ui.unmount()
})

test('the band is hidden with no board', async ($, on) => {
  stub(on, null)
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  for (let i = 0; i < 200; i++) await Promise.resolve()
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

test('Open board toasts the URL of a running board server and starts nothing', async ($, on) => {
  stub(on, BOARD, { exitCode: 0, stdout: URL_ + '\n' })
  const toasts: string[] = []
  const spawned: string[][] = []
  on('ui.toast', (_: any, e: any) => { toasts.push(e.text); return { value: undefined } })
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  for (let i = 0; i < 200; i++) await Promise.resolve()
  const ui = await $.ui.mount(BAND as any)
  await ui.press({ key: 'open', plugin: ((await ui.drawn()) as any).part.plugin })
  for (let i = 0; i < 200; i++) await Promise.resolve()
  expect(toasts).toEqual([`Opened the board. ${URL_}`])
  expect(spawned).toEqual([])
  await ui.unmount()
})

test('Open board starts board.py serve when no board server runs', async ($, on) => {
  stub(on, BOARD)
  const spawned: string[][] = []
  const toasts: string[] = []
  on('ui.toast', (_: any, e: any) => { toasts.push(e.text); return { value: undefined } })
  on('process.spawn', async function* (_: any, e: any) { spawned.push(e.argv); yield { stream: 'stdout', text: URL_ + '\n' }; return { value: { code: 0, signal: null } } })
  on('clock.after', () => ({ value: undefined }))
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  for (let i = 0; i < 200; i++) await Promise.resolve()
  const ui = await $.ui.mount(BAND as any)
  await ui.press({ key: 'open', plugin: ((await ui.drawn()) as any).part.plugin })
  for (let i = 0; i < 200; i++) await Promise.resolve()
  expect(spawned).toEqual([['python3', '/p/skills/kanban/board.py', 'serve']])
  expect(toasts).toEqual([`Board: ${URL_}`])
  await ui.unmount()
})

const ON_BOARD = '# Project\n\nBoard: running\n\n## Doing\n'
const ALREADY = 'A board server is already running (pid 1).'

// Records every spawn the module makes (process.hookEnv, process.run, process.spawn) into `calls`.
// `web` answers `board.py web-url` (with or without --open); `backlog` null means no backlog.md.
function stubBoardFs(on: any, calls: string[][], backlog: string | null, web: { exitCode: number; stdout: string; stderr: string } = { exitCode: 1, stdout: '', stderr: '' }, slow: Promise<void> | null = null) {
  on('command.register', () => ({ value: { command: 'kanban-board' } }))
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
  on('env.get', () => ({ value: undefined }))
  on('process.hookEnv', () => {
    calls.push(['hookEnv'])
    return { value: { CLAUDE_PLUGIN_ROOT: '/p' } }
  })
  on('process.run', async (_: any, e: any) => {
    calls.push(e.argv)
    if (slow) await slow
    if (e.argv.includes('web-url')) return { value: web }
    return { value: { exitCode: 0, stdout: BOARD, stderr: '' } }
  })
  on('fs.exists', (_: any, e: any) => ({ value: backlog !== null && String(e.path).endsWith('backlog.md') }))
  on('fs.read', (_: any, e: any) => {
    if (backlog === null || !String(e.path).endsWith('backlog.md')) throw new Error(`ENOENT: ${e.path}`)
    return { value: backlog }
  })
  on('ui.invalidate', () => ({ value: undefined }))
}

async function noBoardRefreshSpawns(on: any, $: any, backlog: string | null) {
  const clock = mock.clock(on)
  const calls: string[][] = []
  stubBoardFs(on, calls, backlog)
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await clock.advance(5000)
  return calls
}

test('no backlog.md: the refresh spawns no process', async ($, on) => {
  expect(await noBoardRefreshSpawns(on, $, null)).toEqual([])
})

test('a backlog.md with no Board line in its top part: the refresh spawns no process', async ($, on) => {
  expect(await noBoardRefreshSpawns(on, $, '# Notes\n\nNo board here.\n')).toEqual([])
})

test('a Board line under a heading does not count: the refresh spawns no process', async ($, on) => {
  expect(await noBoardRefreshSpawns(on, $, '# P\n\n## Backlog\n\nBoard: running\n')).toEqual([])
})

test('back-to-back refreshes spawn at most one process (in-flight guard)', async ($, on) => {
  const clock = mock.clock(on)
  const calls: string[][] = []
  let release!: () => void
  const gate = new Promise<void>(r => (release = r))
  stubBoardFs(on, calls, ON_BOARD, undefined, gate)
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  void $.command.run({ command: 'kanban-board', args: '' } as any)
  await clock.settle()
  const runs = calls.filter(c => c.includes('json'))
  release()
  await clock.settle()
  expect(runs.length).toBeLessThanOrEqual(1)
  expect(runs.length).toBe(1)
})

test('while the band is hidden via /kanban-board, ticks spawn nothing', async ($, on) => {
  const clock = mock.clock(on)
  const calls: string[][] = []
  stubBoardFs(on, calls, ON_BOARD)
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await clock.settle()
  await $.command.run({ command: 'kanban-board', args: '' } as any)
  calls.length = 0
  await clock.advance(5000)
  await clock.advance(5000)
  expect(calls).toEqual([])
})

test('Open board toasts the stderr of a server that is already running', async ($, on) => {
  const clock = mock.clock(on)
  const calls: string[][] = []
  const toasts: string[] = []
  stubBoardFs(on, calls, ON_BOARD, { exitCode: 1, stdout: '', stderr: '' })
  on('process.spawn', async function* (_: any, e: any) {
    calls.push(e.argv)
    yield { stream: 'stderr', text: ALREADY + '\n' }
    return { value: { code: 1, signal: null } }
  })
  on('ui.toast', (_: any, e: any) => {
    toasts.push(e.text)
    return { value: undefined }
  })
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await clock.settle()
  const ui = await $.ui.mount(BAND as any)
  await ui.press({ key: 'open', plugin: ((await ui.drawn()) as any).part.plugin })
  await clock.settle()
  expect(toasts.some(t => t.includes(ALREADY))).toBe(true)
  await ui.unmount()
})

test('Open board asks board.py web-url --open first', async ($, on) => {
  const clock = mock.clock(on)
  const calls: string[][] = []
  stubBoardFs(on, calls, ON_BOARD, { exitCode: 0, stdout: URL_ + '\n', stderr: '' })
  on('ui.toast', () => ({ value: undefined }))
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await clock.settle()
  const ui = await $.ui.mount(BAND as any)
  calls.length = 0
  await ui.press({ key: 'open', plugin: ((await ui.drawn()) as any).part.plugin })
  await clock.settle()
  expect(calls[0]).toEqual(['python3', '/p/skills/kanban/board.py', 'web-url', '--open'])
  await ui.unmount()
})

// Start on the web board: board.py writes <git dir>/kanban-start.json {id, ts}; the mod beats kanban-session.json and submits once.
const EMPTY = JSON.stringify({ state: 'running', doing: null, blocked: [], backlog: [{}], shipped: [] })

function stubStart(on: any, files: Record<string, string>, opts: { board?: string; backlog?: string; lead?: boolean; rival?: boolean; counting?: boolean } = {}) {
  const cur = { board: opts.board ?? EMPTY }
  const writes: Record<string, string> = {}
  const submits: any[] = []
  on('command.register', () => ({ value: { command: 'kanban-board' } }))
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
  on('env.get', (_: any, e: any) => ({ value: opts.counting && e.name === 'KANBAN_COUNTING' ? '1' : undefined }))
  on('process.hookEnv', () => ({ value: { CLAUDE_PLUGIN_ROOT: '/p' } }))
  on('process.run', () => ({ value: { exitCode: 0, stdout: cur.board, stderr: '' } }))
  on('fs.exists', (_: any, e: any) => ({ value: String(e.path).endsWith('kanban-lead') ? !!opts.lead : String(e.path) in files || String(e.path).endsWith('backlog.md') }))
  on('fs.stat', (_: any, e: any) => ({ value: { kind: String(e.path).endsWith('.git') ? 'dir' : 'file', size: 1, mtimeMs: 1, isLink: false } }))
  on('fs.read', (_: any, e: any) => {
    const p = String(e.path)
    if (p.endsWith('backlog.md')) return { value: opts.backlog ?? ON_BOARD }
    if (p in writes) return { value: writes[p] }
    if (p in files) return { value: files[p] }
    throw new Error(`ENOENT: ${p}`)
  })
  on('fs.write', (_: any, e: any) => {
    writes[String(e.path)] = e.text
    if (opts.rival && String(e.path) === START) writes[START] = JSON.stringify({ ...JSON.parse(e.text), claimed: 'other-session' }) // a rival session writes right after
    return { value: undefined }
  })
  on('turn.start', (_: any, e: any) => ({ turnId: e.turnId }))
  on('turn.complete', (_: any, e: any) => ({ text: e.text }))
  on('ui.invalidate', () => ({ value: undefined }))
  const kv: Record<string, unknown> = {}
  on('store.get', (_: any, e: any) => ({ value: kv[e.key] }))
  on('store.set', (_: any, e: any) => { kv[e.key] = e.value; return { value: undefined } })
  on('prompt.submit', (_: any, e: any) => { submits.push(e); return { text: e.text } })
  on('command.list', () => ({ value: opts.noCommand ? [] : [{ name: 'other:kanban', description: '', source: 'plugin' }, { name: 'openkanban:kanban', description: '', source: 'plugin' }] }))
  on('command.run', (_: any, e: any) => { submits.push({ text: `/${e.command} ${e.args}` }); return {} })
  return { writes, submits, cur }
}

const START = '/proj/.git/kanban-start.json'
const BEAT = '/proj/.git/kanban-session.json'
const fresh = (id: string) => JSON.stringify({ id, ts: Date.now() })

test('a new web start event, idle board: submits once and beats the heartbeat', async ($, on) => {
  const clock = mock.clock(on)
  const { writes, submits } = stubStart(on, { [START]: fresh('a1') })
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await clock.settle()
  await clock.advance(5000)
  await clock.settle()
  await clock.advance(300)
  await clock.settle()
  expect(submits.length).toBe(1)
  expect(submits[0].text).toBe('/openkanban:kanban start') // the command itself: Claude may not run that skill
  expect(JSON.parse(writes[BEAT]!).ts).toBeGreaterThan(0)
})

test('a session without the command asks the user to type it', async ($, on) => {
  const submits = await ignored($, on, { [START]: fresh('n1') }, { noCommand: true })
  expect(submits.length).toBe(1)
  expect(submits[0].text).toContain('/openkanban:kanban start')
  expect(submits[0].text).toContain('Ask the user')
})

test('the heartbeat carries busy while the main loop runs a turn, so the web board shows Pause, not Start', async ($, on) => {
  const clock = mock.clock(on)
  const { writes } = stubStart(on, {})
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await clock.advance(5000); await clock.settle()
  expect(JSON.parse(writes[BEAT]!).busy).toBe(false)
  await $.turn.start({ turnId: 't1' })
  await clock.advance(5000); await clock.settle()
  expect(JSON.parse(writes[BEAT]!).busy).toBe(true)
})

test('the same start event is never submitted twice', async ($, on) => {
  const clock = mock.clock(on)
  const { writes, submits } = stubStart(on, { [START]: fresh('a2') })
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await clock.advance(5000); await clock.settle(); await clock.advance(300); await clock.settle()
  expect(submits.length).toBe(1)
  delete writes[START] // the file reads as unclaimed again: only startSeen can stop a second submit
  for (let i = 0; i < 3; i++) { await clock.advance(5000); await clock.settle(); await clock.advance(300); await clock.settle() }
  expect(submits.length).toBe(1)
})

test('a start event already claimed by another session is not submitted', async ($, on) => {
  const clock = mock.clock(on)
  const { submits } = stubStart(on, { [START]: JSON.stringify({ id: 'a3', ts: Date.now(), claimed: 'other' }) })
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await clock.advance(5000); await clock.settle()
  expect(submits).toEqual([])
})

async function ignored($: any, on: any, files: Record<string, string>, opts: any = {}) {
  const clock = mock.clock(on)
  const { submits } = stubStart(on, files, opts)
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await clock.advance(5000)
  await clock.settle()
  await clock.advance(300)
  await clock.settle()
  return submits
}

test('a stale lead lock (its card shipped) does not block the start', async ($, on) => {
  expect((await ignored($, on, { [START]: fresh('d1') }, { lead: true })).length).toBe(1)
})

test('not submitted when a card is already in Doing', async ($, on) => {
  expect(await ignored($, on, { [START]: fresh('d2') }, { board: BOARD })).toEqual([])
})

test('not submitted for an old event (a restart never replays it)', async ($, on) => {
  expect(await ignored($, on, { [START]: JSON.stringify({ id: 'old', ts: Date.now() - 3600_000 }) })).toEqual([])
})

test('a folder with no board neither beats nor submits', async ($, on) => {
  const clock = mock.clock(on)
  const { writes, submits } = stubStart(on, { [START]: fresh('c1') }, { backlog: '# Notes\n' })
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await clock.advance(5000); await clock.settle()
  expect(submits).toEqual([])
  expect(writes[BEAT]).toBeUndefined()
})

test('a Start on a paused board is seen as running on the next poll, even with the band hidden', async ($, on) => {
  const clock = mock.clock(on)
  const PAUSED = JSON.stringify({ state: 'paused', doing: null, blocked: [], backlog: [{}], shipped: [] })
  const { submits, cur } = stubStart(on, { [START]: fresh('p1') }, { board: PAUSED })
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await $.command.run({ command: 'kanban-board', args: '' } as any) // hide the band
  await clock.advance(5000); await clock.settle(); await clock.advance(300); await clock.settle()
  expect(submits).toEqual([])
  cur.board = EMPTY // the web Start resumed the board
  await clock.advance(5000); await clock.settle(); await clock.advance(300); await clock.settle()
  expect(submits.length).toBe(1)
})

test('a busy session waits: submitted once its turn ends, not during it', async ($, on) => {
  const clock = mock.clock(on)
  const { submits } = stubStart(on, { [START]: fresh('b1') })
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await $.turn.start({ text: 'working', turnId: 't1' } as any)
  await clock.advance(5000); await clock.settle(); await clock.advance(300); await clock.settle()
  expect(submits).toEqual([])
  await $.turn.complete({ turnId: 't1', text: 'done', reason: 'end_turn' } as any)
  await clock.advance(5000); await clock.settle(); await clock.advance(300); await clock.settle()
  expect(submits.length).toBe(1)
})

test('two sessions: only the one whose claim survives submits', async ($, on) => {
  const clock = mock.clock(on)
  const { submits } = stubStart(on, { [START]: fresh('s1') }, { rival: true })
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  await clock.advance(5000); await clock.settle(); await clock.advance(300); await clock.settle()
  expect(submits).toEqual([])
})

test('the band labels the in-flight card with its column and still counts D1', async ($, on) => {
  stub(on, JSON.stringify({ state: 'running', doing: { title: 'T', step: '' }, column: 'QA', col: 'qa', blocked: [], backlog: [], shipped: [] }))
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  for (let i = 0; i < 200; i++) await Promise.resolve()
  const ui = await $.ui.mount(BAND as any)
  expect((await ui.find({ type: 'Text', text: /QA: T/ }))?.text).toMatch(/QA: T/)
  expect((await ui.find({ type: 'Text', text: /D1/ }))?.text).toMatch(/B0 D1 Bl0 S0/)
  await ui.unmount()
})

// The band for 0, 1 and 2 in-flight cards in every board state.
for (const state of ['running', 'pausing', 'paused', 'idle']) {
  const word = state === 'idle' ? 'Running' : state[0].toUpperCase() + state.slice(1)
  const pane = (cards: { title: string; step: string; column: string }[]) =>
    JSON.stringify({ state: state === 'idle' ? 'running' : state, doing: cards[0] ? { title: cards[0].title, step: cards[0].step } : null, cards, limit: 2, column: cards[0]?.column ?? '', blocked: [], backlog: [{}], shipped: [] })
  const A = { title: 'Card A', step: '3 Build', column: 'Doing' }
  const B = { title: 'Card B', step: '', column: 'QA' }

  test(`band with 0 cards (${state})`, async ($, on) => {
    stub(on, pane([]))
    await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
    for (let i = 0; i < 200; i++) await Promise.resolve()
    const ui = await $.ui.mount(BAND as any)
    expect((await ui.find({ type: 'Text', text: new RegExp(`^${word}`) }))?.text).toMatch(word)
    expect((await ui.find({ type: 'Text', text: /Doing: none/ }))?.text).toMatch(/Doing: none/)
    expect((await ui.find({ type: 'Text', text: /D0/ }))?.text).toMatch(/B1 D0 Bl0 S0/)
    await ui.unmount()
  })

  test(`band with 1 card (${state}) reads as before`, async ($, on) => {
    stub(on, pane([A]))
    await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
    for (let i = 0; i < 200; i++) await Promise.resolve()
    const ui = await $.ui.mount(BAND as any)
    expect((await ui.find({ type: 'Text', text: /Doing: Card A/ }))?.text).toBe('Doing: Card A · 3 Build ')
    expect((await ui.find({ type: 'Text', text: /D1/ }))?.text).toMatch(/B1 D1 Bl0 S0/)
    await ui.unmount()
  })

  test(`band with 2 cards (${state}) lists each`, async ($, on) => {
    stub(on, pane([A, B]))
    await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
    for (let i = 0; i < 200; i++) await Promise.resolve()
    const ui = await $.ui.mount(BAND as any)
    expect((await ui.find({ type: 'Text', text: /Doing: Card A/ }))?.text).toBe('Doing: Card A · 3 Build')
    expect((await ui.find({ type: 'Text', text: /QA: Card B/ }))?.text).toBe('QA: Card B')
    expect((await ui.find({ type: 'Text', text: /D2/ }))?.text).toMatch(/B1 D2 Bl0 S0/)
    expect(await ui.find({ type: 'Button', key: 'open' })).toBeTruthy()
    await ui.unmount()
  })
}

test('the report line names every card', async ($, on) => {
  stub(on, JSON.stringify({ state: 'running', doing: { title: 'A', step: '' }, cards: [{ title: 'A', step: '', column: 'Doing' }, { title: 'B', step: '', column: 'QA' }], blocked: [], backlog: [], shipped: [] }))
  await $.session.start({ cwd: '/proj', surface: 'terminal', isInteractive: true })
  const r: any = await $.command.run({ command: 'kanban-board', args: '' } as any)
  expect(JSON.stringify(r)).toMatch(/Doing: A; QA: B\. Backlog 0, Doing 2/)
})

test('the session setup starts to count tokens neither beats nor takes the web start', async ($, on) => {
  const clock = mock.clock(on)
  const { writes, submits } = stubStart(on, { [START]: fresh('c1') }, { counting: true })
  await $.session.start({ cwd: '/proj', surface: null, isInteractive: false })
  await clock.settle(); await clock.advance(5000); await clock.settle(); await clock.advance(300); await clock.settle()
  expect(submits).toEqual([])
  expect(writes).toEqual({})
})
