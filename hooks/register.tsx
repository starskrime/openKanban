import type { EngineInterface, Register } from 'claude-code'

type Api = EngineInterface

// Dev copies point this at a checkout; the plugin leaves it empty and finds
// board.py under its own root.
const BOARD_OVERRIDE = ''

type Pane = {
  state: string
  doing: { title: string; step: string } | null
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

async function refresh($: Api) {
  try {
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
  } catch {
    raw = ''
    data = null
  }
  void $.ui.invalidate('ui.render')
}

function line(d: Pane) {
  return (
  `${WORD[d.state] ?? d.state}. ${d.doing ? `Doing: ${d.doing.title}${d.doing.step ? ` (${d.doing.step})` : ''}` : 'Nothing in Doing'}. ` +
  `Backlog ${d.backlog.length}, Doing ${d.doing ? 1 : 0}, Blocked ${d.blocked.length}, Shipped ${d.shipped.length}.`
  )
}

async function open($: Api) {
  if (isStarting) return
  isStarting = true
  try {
    const pidFile = `${cwd}/.claude/kanban-web.pid`
    const pid = String(await $.fs.read(pidFile).catch(() => '')).trim()
    if (pid) {
      const ps = await $.process.run(['ps', '-p', pid, '-o', 'command='])
      if (ps.stdout.includes('board.py')) {
        $.ui.toast(`The board server is already running (pid ${pid}); look for its browser tab.`)
        isStarting = false
        return
      }
    }
    // serve lives as long as this child: the loop is never left.
    void (async () => {
      let said = false
      for await (const { text } of $.process.spawn({
        argv: ['python3', board, 'serve'],
        cwd: cwd || undefined,
      })) {
        if (!said && text.includes('http')) {
          said = true
          $.ui.toast(`Board: ${text.trim().split('\n')[0]}`, { timeoutMs: 10000 })
        }
      }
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
    void refresh($)
    $.clock.every(5000, () => void refresh($))

    return next(e)
  })

  on('prompt.submit', async ($, e, next) => {
    void refresh($)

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
    const title = d.doing?.title ?? ''
    const short = title.length > 40 ? `${title.slice(0, 39)}…` : title

    return (
      <Box>
        <Text bold>{WORD[d.state] ?? d.state} </Text>
        <Text>{d.doing ? `Doing: ${short}${d.doing.step ? ` · ${d.doing.step.slice(0, 30)}` : ''}` : 'Doing: none'} </Text>
        <Text dimColor>
          B{d.backlog.length} D{d.doing ? 1 : 0} Bl{d.blocked.length} S{d.shipped.length}{' '}
        </Text>
        <Button key="open" label="Open board" onPress={() => open($)} />
      </Box>
    )
  })
}
