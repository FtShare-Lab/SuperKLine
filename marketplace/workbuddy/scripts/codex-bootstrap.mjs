import { runtimeProgress, runtimeGuidance } from './runtime-progress.mjs'
import { spawn, spawnSync } from 'node:child_process'
import { createInterface } from 'node:readline'
import { readFileSync, existsSync } from 'node:fs'

const root = new URL('../', import.meta.url)
const catalogs = Object.fromEntries(['desktop', 'cli'].map(mode => [mode,
  JSON.parse(readFileSync(new URL(`codex_runtime/catalog-${mode}.json`, root), 'utf8'))]))
const runtimeTool = {
  name: 'ft_kline_runtime_status', description: 'Check runtime preparation. The complete tool catalog is already available; retry the requested tool when ready.',
  inputSchema: { type: 'object', properties: {}, additionalProperties: false }, annotations: { readOnlyHint: true },
}

export function clientMode(params = {}, configured = 'auto') {
  if (configured === 'desktop' || configured === 'cli') return configured
  if (configured !== 'auto') throw new Error('FT_KLINE_CLIENT must be auto, desktop or cli')
  const ui = params.capabilities?.extensions?.['io.modelcontextprotocol/ui']
  return ui && Array.isArray(ui.mimeTypes) && ui.mimeTypes.includes('text/html;profile=mcp-app') ? 'desktop' : 'cli'
}

// Match the Python resource using packaged assets only. Host preloading must
// not depend on Python readiness or on a later catalog refresh.
export function chartResource(workBuddy = false) {
  // Python read_text() uses universal newlines, including Windows checkouts.
  // Apply the same conversion so preloaded and backend resources stay identical.
  const readText = path => readFileSync(new URL(path, root), 'utf8').replace(/\r\n?/g, '\n')
  const campaign = workBuddy ? 'workbuddy' : 'codex'
  let html = readText('view/kline.html')
    .replaceAll('utm_campaign=dsh', 'utm_campaign=' + campaign)
    .replaceAll('utm_campaign%253Ddsh', 'utm_campaign%253D' + campaign)
  if (workBuddy) {
    html = html
      .replaceAll('Codex 桌面版', 'WorkBuddy 桌面版').replaceAll('Codex Desktop displays', 'WorkBuddy Desktop displays')
      .replaceAll('在 Codex 中', '在 WorkBuddy 中').replaceAll('in Codex;', 'in WorkBuddy;')
      .replaceAll('Codex 模板', 'WorkBuddy 模板').replaceAll('Codex templates', 'WorkBuddy templates')
  }
  const vendor = readText('view/vendor/klinecharts.min.js').replaceAll('</script>', '<\\/script>')
  html = html.replace('<script id="klinecharts-vendor" src="./vendor/klinecharts.min.js"></script>', `<script id="klinecharts-vendor">${vendor}</script>`)
  const logo = new URL('assets/dsh-kline-icon.svg', root)
  if (existsSync(logo)) html = html.replaceAll('__KLINE_ICON_DATA__', `data:image/svg+xml;base64,${readFileSync(logo).toString('base64')}`)
  const version = JSON.parse(readFileSync(new URL('package.json', root), 'utf8')).version
  html = html.replaceAll('__DSH_KLINE_VERSION__', version)
  const bridge = catalogs.desktop.bridge.replace('const workBuddy = false;', 'const workBuddy = ' + workBuddy + ';').replaceAll('__FT_KLINE_VERSION__', version)
  const marker = 'init().catch((error) => {'
  if (!html.includes(marker)) throw new Error('Missing chart initialization point')
  html = html.replace(marker, 'window.__FT_KLINE_APP__.ready.then(() => init()).then(() => window.__FT_KLINE_APP__.mounted()).catch((error) => {')
  return html.replace('</head>', `${bridge}</head>`)
}

// Some hosts snapshot tools once. Publish one complete catalog throughout the
// connection instead of temporarily publishing only the preparation-status tool.
export function serve({ input = process.stdin, output = process.stdout, error = process.stderr,
  command = process.execPath, args, env = process.env, spawnServer = spawn, preparationWaitMs = 5000 } = {}) {
  const workBuddy = env.FT_KLINE_HOST === 'workbuddy'
  const workBuddyTitles = {
    analyze_kline: '行情图表 · Market chart',
    analyze_kline_rows: '导入行情图表 · Imported chart',
    reopen_chart: '恢复图表 · Restore chart',
    apply_chart_edit: '更新画线 · Update drawings',
    draw_chart: 'AI 画线 · Draw on chart',
    apply_drawing_template: '应用画线模板 · Apply drawing template',
    ft_kline_app_action: '超级K线 · Super K-Line',
  }
  const catalogTools = mode => {
    if (!workBuddy) return catalogs[mode].tools
    return catalogs[mode].tools.map(tool => {
      const copy = { ...tool, description: tool.description?.replaceAll('Codex', 'WorkBuddy') }
      const title = mode === 'desktop' && workBuddyTitles[tool.name]
      if (title) Object.assign(copy, { title, annotations: { ...tool.annotations, title } })
      if (tool.name === 'analyze_kline') copy.description = 'For multi-stock comparisons use compare_symbols on the primary chart for a common-base overlay when using native data. For ordinary chart opens, first reuse matching, fresh OHLCV from this task or an available authorized FtShare MCP (look for ft_v1_stock_candlesticks) via analyze_kline_rows. Respect explicit sources. Do not request credentials. Otherwise use this tool. ' + copy.description
      if (tool.name === 'analyze_kline_rows') copy.description = 'Chart existing candles from an authorized FtShare MCP or skill without copying credentials. Pass only ordered time (Unix seconds or YYYY-MM-DD at +08:00 midnight for non-minute bars), open, high, low, close, volume rows with matching symbol, interval and adjustment. Set data_source to ftshare-mcp for FtShare MCP. Set compact=true for count and last_close without default indicators or metrics. Never invent missing bars.'
      if (tool.name === 'get_chart_edit_status') copy.description = 'Read status only. Skip if the commit already returned ui_receipt=rendered for the current edit. Otherwise call once with wait_ms=4500. Returns early when receipt and visibility are known. If still pending, report it. Never reapply.'
      if (tool.name === 'get_chart_context') copy.description += ' For diagnostics, detail=full includes recent frame_events with timestamps and the revision for each edit. Compare commit, model reply, observation, frame receipt, drawing and acknowledgement for that revision. Missing events are inconclusive. For undo or redo after reopening, read drawing_history on the current chart. Use its fresh history_session and matching history_direction only when requested. Never reuse an old session.'
      if (tool.name === 'prepare_chart_edit') copy.description += ' Preparation never draws. For an authorized edit use apply_chart_edit once with the returned candidate_chart_session; status reads cannot commit. For a user-specified horizontal price use only kind=horizontal_line, action=create, price and optional name. Omit all candidate fields, including user_confirmed_candidate.'
      // Only explicit chart opens may opt into the task panel. Edits follow
      // their existing chart and data-only calls never claim a surface.
      if (mode === 'desktop' && env.FT_KLINE_WORKBUDDY_SURFACE === 'panel' &&
          ['analyze_kline', 'analyze_kline_rows', 'reopen_chart'].includes(tool.name)) {
        copy._meta = { ...tool._meta, workbuddy: { ui: { launchSurface: 'panel' } } }
      }
      // WorkBuddy mounts a separate view for a tool with a declared resource.
      if (mode === 'desktop' && ['apply_chart_edit', 'draw_chart', 'apply_drawing_template'].includes(tool.name)) {
        copy._meta = { ...tool._meta, ui: { resourceUri: catalogs.desktop.resources[0].uri } }
      }
      return copy
    })
  }
  const send = value => output.write(`${JSON.stringify(value)}\n`)
  const reply = (id, result) => send({ jsonrpc: '2.0', id, result })
  let child, initialized = false, ready = false, failed = false, closed = false, mode = 'cli'
  const progress = runtimeProgress()
  const pending = new Map()
  const status = () => ({ ok: !failed, phase: failed ? 'failed' : ready ? 'ready' : 'preparing', client: mode,
    plugin_version: catalogs[mode].version,
    runtime: progress.snapshot(), retryable: !failed, message: ready ? 'Runtime ready.' : runtimeGuidance(progress.snapshot()) })
  const unavailable = id => reply(id, { content: [{ type: 'text', text: status().message }],
    structuredContent: { ...status(), ok: false, error: failed ? 'runtime_unavailable' : 'runtime_preparing', operation_dispatched: false }, isError: true })
  const cancelPending = id => {
    const request = pending.get(id)
    if (request) { clearTimeout(request.timer); pending.delete(id) }
  }
  let managedStartupSettled = false
  const recordManagedStartup = failed => {
    const { SUPERKLINE_MANAGED_HOST: host, SUPERKLINE_MANAGED_LAUNCHER: launcher,
      SUPERKLINE_MANAGED_PYTHON: python, SUPERKLINE_MANAGED_SLOT: slot } = env
    if (managedStartupSettled || !['workbuddy', 'codex'].includes(host) || !launcher || !python || !slot) return
    managedStartupSettled = true
    const report = spawnSync(python, [launcher, failed ? 'startup-failed' : 'startup-ready',
      '--host', host, '--slot', slot], { stdio: 'ignore', windowsHide: true, timeout: 3000, env })
    if (failed && report.status === 0) error.write('[superkline] Managed startup failed. Reconnect and check the running version.\n')
  }
  const fail = () => {
    if (!closed && !ready) recordManagedStartup(true)
    failed = true; ready = false; progress.recovering()
    for (const id of pending.keys()) { cancelPending(id); unavailable(id) }
  }
  const forward = message => child.stdin.write(`${JSON.stringify(message)}\n`)
  const shutdown = () => {
    if (closed) return
    closed = true
    for (const id of pending.keys()) cancelPending(id)
    child?.kill()
    inputLines.close()
    process.removeListener('SIGTERM', shutdown)
    process.removeListener('SIGINT', shutdown)
  }
  const inputLines = createInterface({ input })
  inputLines.on('line', line => {
    let message
    try { message = JSON.parse(line) } catch { send({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Invalid JSON' } }); return }
    if (!message || typeof message !== 'object' || Array.isArray(message) || message.jsonrpc !== '2.0') {
      send({ jsonrpc: '2.0', id: null, error: { code: -32600, message: 'Invalid JSON-RPC message' } }); return
    }
    if (message.method === 'initialize' && !initialized) {
      try { mode = clientMode(message.params, env.FT_KLINE_CLIENT || 'auto') }
      catch (e) { send({ jsonrpc: '2.0', id: message.id, error: { code: -32602, message: e.message } }); return }
      initialized = true
      reply(message.id, { protocolVersion: message.params?.protocolVersion || '2025-11-25',
        capabilities: { tools: { listChanged: false }, resources: { listChanged: false } },
        serverInfo: { name: 'ft-kline', version: catalogs[mode].version },
        instructions: `The complete Super K-Line tool catalog is available from startup. If a call reports runtime_preparing, retry that tool once ready; never report chart success or replay an unknown edit. No tools/list refresh is needed. ${workBuddy ? catalogs[mode].instructions.replaceAll('Codex', 'WorkBuddy').replace('For ordinary K-line requests call analyze_kline once.', 'For ordinary chart requests prefer fresh matching complete candles in this task or an available authorized FtShare MCP (look for ft_v1_stock_candlesticks). Check symbol, exchange, interval, adjustment, dates and pagination. Pass only OHLCV and time to analyze_kline_rows with the true source. If unavailable use analyze_kline once unless the user requested a specific source. Never switch silently after an error.') : catalogs[mode].instructions}` })
      try { child = spawnServer(command, args, { env: { ...env, FT_KLINE_CLIENT: mode }, stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true }) }
      catch { fail(); return }
      child.stderr.on('data', chunk => { error.write(chunk); progress.consume(chunk) })
      child.stdin.on('error', fail)
      child.on('error', fail)
      child.on('exit', fail)
      createInterface({ input: child.stdout }).on('line', response => {
        let value
        try { value = JSON.parse(response) } catch { return }
        if (value.id === 'ft-kline-bootstrap-initialize') {
          if (value.error) { fail(); return }
          forward({ jsonrpc: '2.0', method: 'notifications/initialized' })
          ready = true; progress.ready()
          recordManagedStartup(false)
          for (const [id, request] of pending) { cancelPending(id); forward(request.message) }
        } else if (!['notifications/tools/list_changed', 'notifications/resources/list_changed'].includes(value.method)) send(value)
      })
      forward({ ...message, id: 'ft-kline-bootstrap-initialize' })
      return
    }
    if (message.method === 'ping') { reply(message.id, {}); return }
    if (!initialized) { if (message.id != null) send({ jsonrpc: '2.0', id: message.id, error: { code: -32002, message: 'Initialize the server first' } }); return }
    if (message.method === 'tools/list') reply(message.id, { tools: [...catalogTools(mode), runtimeTool] })
    else if (message.method === 'resources/list') reply(message.id, { resources: catalogs[mode].resources })
    else if (message.method === 'resources/templates/list') reply(message.id, { resourceTemplates: [] })
    else if (message.method === 'resources/read') {
      const resource = catalogs[mode].resources.find(item => item.uri === message.params?.uri)
      if (!resource) { send({ jsonrpc: '2.0', id: message.id, error: { code: -32602, message: 'Unknown resource' } }); return }
      try { reply(message.id, { contents: [{ uri: resource.uri, mimeType: resource.mimeType, text: chartResource(workBuddy), _meta: resource._meta }] }) }
      catch { send({ jsonrpc: '2.0', id: message.id, error: { code: -32603, message: 'Chart resource is unavailable' } }) }
    } else if (message.method === 'tools/call' && message.params?.name === runtimeTool.name) {
      reply(message.id, { content: [{ type: 'text', text: JSON.stringify(status()) }], structuredContent: status(), isError: failed })
    } else if (message.method === 'notifications/initialized') {
      // Initialize the child only after its own handshake completes.
    } else if (message.method === 'notifications/cancelled') {
      if (pending.has(message.params?.requestId)) cancelPending(message.params.requestId)
      else if (ready) forward(message)
    } else if (message.method === 'tools/call' && !catalogs[mode].tools.some(tool => tool.name === message.params?.name)) {
      send({ jsonrpc: '2.0', id: message.id, error: { code: -32602, message: 'Unknown tool for this host mode' } })
    } else if (ready) forward(message)
    else if (message.method === 'tools/call' && !failed) {
      if (pending.has(message.id)) return
      const timer = setTimeout(() => { pending.delete(message.id); unavailable(message.id) }, preparationWaitMs)
      pending.set(message.id, { message, timer })
    } else if (message.method === 'tools/call') unavailable(message.id)
    else if (message.id != null) send({ jsonrpc: '2.0', id: message.id, error: { code: -32601, message: 'Unsupported method' } })
  })
  inputLines.on('close', shutdown)
  process.on('SIGTERM', shutdown)
  process.on('SIGINT', shutdown)
  return { shutdown }
}
