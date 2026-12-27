import type { EngineInterface, Register } from 'claude-code'

type Api = EngineInterface

// Dev copies point this at a checkout; the plugin leaves it empty and finds
// board.py under its own root.
const BOARD_OVERRIDE = ''

type Pane = {
  state: string
  doing: { title: string; step: string } | null
  cards?: { title: string; step: string; column?: string }[]
  limit?: number
  column?: string
  blocked: unknown[]
  backlog: unknown[]
  shipped: unknown[]
}

const WORD: Record<string, string> = {
  running: 'Running',
  pausing: 'Pausing',
  paused: 'Paused',
}

let cwd = ''
let board = BOARD_OVERRIDE
let raw = ''
let data: Pane | null = null
let isShown = true
let isStarting = false
let busy = false
const me = Math.random().toString(36).slice(2) + Date.now().toString(36)

let inflight: Promise<void> | null = null
let sig = ''
let isBoard = false

// A real board: backlog.md whose top part (before the first "## " line) has a Board: line.
async function hasBoard($: Api) {
  const file = `${cwd}/backlog.md`
  if (!(await $.fs.exists(file))) { sig = ''; return false }
  let now = ''
  try {
    const st = await $.fs.stat(file)
    now = `${st.mtimeMs}:${st.size}`
  } catch {}
  if (now && now === sig) return isBoard
  const text = await $.fs.read(file)
  const top = text.split(/^## /m)[0] ?? ''
  isBoard = /^Board: (running|pausing|paused)\b/im.test(top)
  sig = now
  return isBoard
}

function refresh($: Api): Promise<void> {
  if (!inflight) inflight = doRefresh($).finally(() => { inflight = null })
  return inflight
}

async function doRefresh($: Api) {
  try {
    if (!(await hasBoard($))) {
      if (!raw && !data) return
      raw = ''
      data = null
    } else {
      if (!board) {
        const env = await $.process.hookEnv()
        board = `${env.CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py`
      }
      const r = await $.process.run(['python3', board, 'json'], {
        cwd: cwd || undefined,
        timeoutMs: 10000,
      })
      const text = r.exitCode === 0 ? r.stdout : ''
      if (text === raw) return
      raw = text
      data = text ? (JSON.parse(text) as Pane) : null
    }
  } catch {
    raw = ''
    data = null
  }
  void $.ui.invalidate('ui.render')
}

// The board's git dir (a plain checkout only): board.py reads kanban-session.json (heartbeat) and writes kanban-start.json (web Start).
async function gitDir($: Api) {
  const dir = `${cwd}/.git`
  try { return (await $.fs.stat(dir)).kind === 'dir' ? dir : '' } catch { return '' }
}

// Beat so the web board knows a session listens; submit a fresh web Start once, when this session is idle on an idle board.
// Sessions race for the start file: each claims it with its own id, waits, and submits only if the claim is still its own.
async function listen($: Api) {
  try {
    if (!data) return
    const dir = await gitDir($)
    if (!dir) return
    await $.fs.write(`${dir}/kanban-session.json`, JSON.stringify({ ts: Date.now(), busy }))
    const file = `${dir}/kanban-start.json`
    if (!(await $.fs.exists(file))) return
    const ev = JSON.parse(await $.fs.read(file)) as { id?: string; ts?: number; claimed?: string }
    if (!ev.id || ev.claimed || ev.id === (await $.store.get('startSeen'))) return
    if (Date.now() - (ev.ts ?? 0) > 600000) { await $.store.set('startSeen', ev.id); return }
    // Not decided yet: a paused board, a card in Doing or a busy turn may change by the next poll.
    if (inFlight(data).length >= (data.limit ?? 1) || data.state !== 'running' || busy) return
    await $.fs.write(file, JSON.stringify({ ...ev, claimed: me }))
    await $.clock.sleep(300)
    const now = JSON.parse(await $.fs.read(file)) as { id?: string; claimed?: string }
    if (now.id !== ev.id || now.claimed !== me) return
    await $.store.set('startSeen', ev.id)
    // The kanban skill is the user's to run (disable-model-invocation), so run the command, as if typed; a prompt asking Claude to run it is refused.
    const command = 'openkanban:kanban'
    if ((await $.command.list()).some(c => c.name === command)) void $.command.run({ command, args: 'start' }).catch(() => {})
    else void $.prompt.submit({ text: 'The user pressed Start on the web board, but this session has no /openkanban:kanban command. Ask the user to run /reload-plugins, then type /openkanban:kanban start.' }).catch(() => {})
  } catch {}
}

// Is there a web Start this session has not decided on? Then the board data stays fresh even with the band hidden.
async function unseenStart($: Api) {
  try {
    const dir = await gitDir($)
    const file = `${dir}/kanban-start.json`
    if (!dir || !(await $.fs.exists(file))) return false
    const ev = JSON.parse(await $.fs.read(file)) as { id?: string; claimed?: string }
    return !!ev.id && !ev.claimed && ev.id !== (await $.store.get('startSeen'))
  } catch { return false }
}

async function tick($: Api) {
  if (isShown || (await unseenStart($))) await refresh($)
  await listen($)
}

// Every in-flight card; an older board.py without `cards` still shows its one `doing`.
function inFlight(d: Pane) {
  return d.cards ?? (d.doing ? [{ ...d.doing, column: d.column }] : [])
}

function line(d: Pane) {
  const cards = inFlight(d)
  const shown = cards.map((c) => `${c.column || 'Doing'}: ${c.title}${c.step ? ` (${c.step})` : ''}`).join('; ')
  return (
  `${WORD[d.state] ?? d.state}. ${cards.length ? shown : 'Nothing in Doing'}. ` +
  `Backlog ${d.backlog.length}, Doing ${cards.length}, Blocked ${d.blocked.length}, Shipped ${d.shipped.length}.`
  )
}

async function open($: Api) {
  if (isStarting) return
  isStarting = true
  try {
    if (!board) {
      const env = await $.process.hookEnv()
      board = `${env.CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py`
    }
    // A running board server keeps its URL in a file; web-url --open opens it in the browser.
    const live = await $.process.run(['python3', board, 'web-url', '--open'], { cwd: cwd || undefined, timeoutMs: 10000 })
    if (live.exitCode === 0) {
      const url = live.stdout.trim()
      $.ui.toast(`Opened the board.${url ? ` ${url}` : ''}`, { timeoutMs: 10000 })
      isStarting = false
      return
    }
    // serve lives as long as this child: the loop is never left.
    void (async () => {
      let said = false
      let err = ''
      try {
        for await (const { stream, text } of $.process.spawn({
          argv: ['python3', board, 'serve'],
          cwd: cwd || undefined,
        })) {
          if (!said && text.includes('http')) {
            said = true
            $.ui.toast(`Board: ${text.trim().split('\n')[0]}`, { timeoutMs: 10000 })
          } else if (!said && !err && stream === 'stderr' && text.trim()) {
            err = text.trim().split('\n')[0] ?? ''
          }
        }
      } catch {}
      if (!said && err) $.ui.toast(err, { timeoutMs: 10000 })
      isStarting = false
    })()
    $.clock.after(3000, () => { isStarting = false })
  } catch (err) {
    isStarting = false
    $.ui.toast(`Could not start the board: ${String(err)}`)
  }
}


export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    cwd = e.cwd
    await $.command.register({
      name: 'kanban-board',
      description: 'Toggle the kanban board band above the prompt; shows a compact status',
    })
    // Setup counts tokens in a short-lived session of its own (skillsets.py): it must not take a web Start.
    if ((await $.env.get('KANBAN_COUNTING')) !== '1') {
      void refresh($).then(() => listen($))
      $.clock.every(5000, () => { void tick($) })
    }

    return next(e)
  })

  // Only the main loop counts: a subagent's turn leaves the session free for a submit.
  on('turn.start', async ($, e, next) => {
    if (!e.agentId) busy = true
    return next(e)
  })

  on('turn.complete', async ($, e, next) => {
    if (!e.agentId) busy = false
    return next(e)
  })

  on('prompt.submit', async ($, e, next) => {
    if (isShown) void refresh($)

    return next(e)
  })

  on('command.run', { command: 'kanban-board' }, async $ => {
    isShown = !isShown
    await refresh($)
    void $.ui.invalidate('ui.render')

    return {
      text: `Board band ${isShown ? 'on' : 'off'}. ${data ? line(data) : 'No board in this project.'}`,
    }
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (!isShown || !data || e.props.hasSurvey) return next(e)
    const d = data
    const { Box, Text, Button } = $.ui.resolve(e)
    const cards = inFlight(d)
    const text = (c: { title: string; step: string; column?: string }) => {
      const short = c.title.length > 40 ? `${c.title.slice(0, 39)}…` : c.title
      return `${c.column || 'Doing'}: ${short}${c.step ? ` · ${c.step.slice(0, 30)}` : ''}`
    }

    if (cards.length > 1) {
      return (
        <Box flexDirection="column">
          <Box>
            <Text bold>{WORD[d.state] ?? d.state} </Text>
            <Text dimColor>
              B{d.backlog.length} D{cards.length} Bl{d.blocked.length} S{d.shipped.length}{' '}
            </Text>
            <Button key="open" label="Open board" onPress={() => open($)} />
          </Box>
          {cards.map((c, i) => <Text key={`card${i}`}>{text(c)}</Text>)}
        </Box>
      )
    }

    return (
      <Box>
        <Text bold>{WORD[d.state] ?? d.state} </Text>
        <Text>{cards.length ? text(cards[0]) : 'Doing: none'} </Text>
        <Text dimColor>
          B{d.backlog.length} D{cards.length} Bl{d.blocked.length} S{d.shipped.length}{' '}
        </Text>
        <Button key="open" label="Open board" onPress={() => open($)} />
      </Box>
    )
  })
}
