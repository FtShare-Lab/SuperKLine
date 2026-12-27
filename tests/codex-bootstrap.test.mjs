import { test } from 'node:test'
import assert from 'node:assert/strict'
import { PassThrough } from 'node:stream'
import { EventEmitter } from 'node:events'
import { setTimeout as delay } from 'node:timers/promises'
import { clientMode, serve, chartResource } from '../scripts/codex-bootstrap.mjs'
import { readFileSync } from 'node:fs'

const desktop = { capabilities: { extensions: { 'io.modelcontextprotocol/ui': { mimeTypes: ['text/html;profile=mcp-app'] } } } }
test('the preloaded Codex settings use the installed version instead of a source placeholder', () => {
  const version=JSON.parse(readFileSync(new URL('../package.json',import.meta.url),'utf8')).version
  const html=chartResource()
  assert.doesNotMatch(html,/__DSH_KLINE_VERSION__/)
  assert.ok(html.includes(`const DSH_KLINE_VERSION = "${version}"`))
})
function fixture(options = {}) {
  const input = new PassThrough(), output = new PassThrough(), error = new PassThrough()
  const replies = [], forwarded = []
  output.on('data', data => replies.push(...String(data).trim().split('\n').map(JSON.parse)))
  const child = Object.assign(new EventEmitter(), { stdin: new PassThrough(), stdout: new PassThrough(), stderr: new PassThrough(), kill() { this.killed = true } })
  child.stdin.on('data', data => forwarded.push(...String(data).trim().split('\n').map(JSON.parse)))
  const server = serve({ input, output, error, args: ['fake-server'], env: { FT_KLINE_CLIENT: 'auto' }, spawnServer() { return child }, ...options })
  const send = message => input.write(`${JSON.stringify({ jsonrpc: '2.0', ...message })}\n`)
  const initialize = (params = desktop) => send({ id: 1, method: 'initialize', params: { protocolVersion: '2025-11-25', ...params } })
  const ready = () => child.stdout.write(`${JSON.stringify({ jsonrpc: '2.0', id: 'ft-kline-bootstrap-initialize', result: { capabilities: {} } })}\n`)
  return { child, replies, forwarded, send, initialize, ready, close: server.shutdown }
}

test('host capability selects desktop; explicit mode still overrides it', () => {
  assert.equal(clientMode(desktop), 'desktop')
  assert.equal(clientMode({ clientInfo: { name: 'codex-cli' } }), 'cli')
  assert.equal(clientMode({ clientInfo: { name: 'unknown-desktop' } }), 'cli')
  assert.equal(clientMode(desktop, 'cli'), 'cli')
  assert.equal(clientMode({}, 'desktop'), 'desktop')
  assert.throws(() => clientMode({}, 'typo'))
})

test('a client caching its first catalog can call analyze_kline without refreshing tools', () => {
  const f = fixture()
  try {
    f.initialize()
    assert.equal(f.replies[0].result.capabilities.tools.listChanged, false)
    assert.match(f.replies[0].result.instructions, /pass its current context_ref to analyze_kline/)
    f.send({ id: 2, method: 'tools/list' })
    const initial = f.replies.at(-1).result.tools
    assert.ok(initial.some(t => t.name === 'analyze_kline'))
    assert.equal(initial.find(t => t.name === 'analyze_kline')._meta.ui.resourceUri, 'ui://ft-kline/chart-v8')
    assert.ok(initial.some(t => t.name === 'prepare_chart_edit'))
    assert.deepEqual(initial.find(t => t.name === 'ft_kline_app_action')._meta.ui.visibility, ['app'])
    f.send({ id: 3, method: 'tools/call', params: { name: 'analyze_kline', arguments: { symbol: '600036.XSHG' } } })
    assert.equal(f.forwarded.length, 1, 'no premature provider call')
    f.ready()
    assert.equal(f.forwarded.at(-1).id, 3, 'dispatch the original call once ready')
    assert.ok(!f.replies.some(r => r.method === 'notifications/tools/list_changed'))
    f.send({id:5, method:'tools/call', params:{name:'ft_kline_runtime_status', arguments:{}}})
    assert.equal(f.replies.at(-1).result.structuredContent.request_ready, true)
    assert.equal(f.replies.at(-1).result.structuredContent.phase, 'ready')
    assert.equal(f.replies.at(-1).result.structuredContent.plugin_version, f.replies[0].result.serverInfo.version)
    f.send({ id: 4, method: 'tools/list' })
    assert.deepEqual(f.replies.at(-1).result.tools, initial)
  } finally { f.close() }
  assert.equal(f.child.killed, true)
})

test('resource preloading works even when Python has not started', () => {
  const f = fixture()
  try {
    f.initialize()
    f.send({ id: 2, method: 'resources/list' })
    const resource = f.replies.at(-1).result.resources[0]
    f.send({ id: 3, method: 'resources/read', params: { uri: resource.uri } })
    assert.ok(f.replies.at(-1).result.contents[0].text.includes('ui/initialize'))
    assert.equal(f.forwarded.length, 1)
  } finally { f.close() }
})

test('a timed-out preparation call is rejected and never dispatches later', async () => {
  const f = fixture({ preparationWaitMs: 10 })
  try {
    f.initialize()
    f.send({ id: 2, method: 'tools/call', params: { name: 'apply_chart_edit', arguments: {} } })
    await delay(30)
    assert.equal(f.replies.at(-1).result.structuredContent.operation_dispatched, false)
    assert.equal(f.replies.at(-1).result.structuredContent.error, 'runtime_preparing')
    f.ready()
    assert.ok(!f.forwarded.some(r => r.id === 2))
  } finally { f.close() }
})

test('cancellation and disconnect remove queued calls before the backend becomes ready', () => {
  const f = fixture()
  try {
    f.initialize()
    f.send({ id: 2, method: 'tools/call', params: { name: 'analyze_kline', arguments: {} } })
    f.send({ method: 'notifications/cancelled', params: { requestId: 2 } })
    f.ready()
    assert.ok(!f.forwarded.some(r => r.id === 2))
  } finally { f.close() }
})

test('CLI has no drawing descriptors/resources and rejects drawing calls', () => {
  const f = fixture()
  try {
    f.initialize({})
    f.send({ id: 2, method: 'tools/list' })
    assert.ok(!f.replies.at(-1).result.tools.some(t => t.name === 'prepare_chart_edit'))
    assert.equal(f.replies.at(-1).result.tools.find(t => t.name === 'analyze_kline')._meta, undefined)
    f.send({ id: 3, method: 'resources/list' })
    assert.deepEqual(f.replies.at(-1).result.resources, [])
    f.send({ id: 4, method: 'tools/call', params: { name: 'prepare_chart_edit', arguments: {} } })
    assert.equal(f.replies.at(-1).error.code, -32602)
  } finally { f.close() }
})

test('spawn failure leaves a stable catalog and a clear failure status', () => {
  const f = fixture({ spawnServer() { throw new Error('missing runtime') } })
  try {
    f.initialize()
    f.send({ id: 2, method: 'tools/list' })
    assert.ok(f.replies.at(-1).result.tools.some(t => t.name === 'analyze_kline'))
    f.send({ id: 3, method: 'tools/call', params: { name: 'ft_kline_runtime_status' } })
    assert.equal(f.replies.at(-1).result.structuredContent.phase, 'failed')
    f.send({ id: 4, method: 'tools/call', params: { name: 'analyze_kline', arguments: {} } })
    assert.equal(f.replies.at(-1).result.structuredContent.error, 'runtime_unavailable')
  } finally { f.close() }
})

test('WorkBuddy mounts chart opens inline before the optional frame-driven panel request', () => {
  for (const [host, surface, params, enabled] of [
    ['workbuddy', 'panel', desktop, true], ['workbuddy', 'inline', desktop, true],
    ['workbuddy', 'panel', {}, false], ['codex', 'panel', desktop, false],
  ]) {
    const f = fixture({ env: { FT_KLINE_HOST:host, FT_KLINE_WORKBUDDY_SURFACE:surface } })
    try {
      f.initialize(params)
      f.send({id:2, method:'tools/list'})
      const tools = f.replies.at(-1).result.tools
      if (enabled) {
        const background = tools.find(tool => tool.name === 'ft_kline_view_action')
        assert.deepEqual(background._meta.ui, { visibility: ['app'] })
        assert.equal(tools.find(tool => tool.name === 'ft_kline_app_action')._meta.ui.resourceUri, 'ui://ft-kline/chart-v8')
      }
      const launches = tools.filter(t => t._meta?.workbuddy?.ui?.launchSurface)
      assert.deepEqual(launches.map(t=>t.name).sort(), enabled ? ['analyze_kline','analyze_kline_rows','reopen_chart'] : [])
      for (const t of launches) {
        assert.equal(t._meta.workbuddy.ui.launchSurface, 'inline')
        assert.equal(t._meta.ui.resourceUri, 'ui://ft-kline/chart-v8')
      }
      const chart = tools.find(t => t.name === 'analyze_kline')
      const title = host === 'workbuddy' && params === desktop ? '行情图表 · Market chart' : undefined
      assert.equal(chart.title, title)
      assert.equal(chart.annotations?.title, title)
    } finally { f.close() }
  }
})

test('WorkBuddy optionally shares only an explicit key file path', async t => {
  const { spawnSync } = await import('node:child_process')
  const { mkdtempSync, writeFileSync, chmodSync, rmSync } = await import('node:fs')
  const { tmpdir } = await import('node:os')
  const { join } = await import('node:path')
  const dir = mkdtempSync(join(tmpdir(), 'wb-test-'))
  t.after(()=>rmSync(dir,{recursive:true,force:true}))
  const file = join(dir, 'test key.json')
  const config = (...args)=>spawnSync(process.execPath, ['scripts/run-workbuddy.mjs','--config', ...args], {encoding:'utf8'})
  assert.equal(JSON.parse(config().stdout).mcpServers.superkline.env,undefined)
  assert.deepEqual(JSON.parse(config().stdout).mcpServers.superkline.args.slice(1), [])
  assert.deepEqual(JSON.parse(config('--panel').stdout).mcpServers.superkline.args.slice(1), ['--panel'])
  assert.notEqual(config('--key-file',file).status,0)
  writeFileSync(file, JSON.stringify({version:1,api_key:'fake-only'}), {mode:0o600})
  const out = config('--inline','--no-restore','--key-file',file)
  assert.equal(out.status,0)
  assert.ok(!out.stdout.includes('fake-only'))
  const server = JSON.parse(out.stdout).mcpServers.superkline
  assert.deepEqual(server.env,{FTSHARE_API_KEY_FILE:file})
  assert.deepEqual(server.args.slice(1),['--inline','--no-restore'])
  if(process.platform!=='win32'){
    chmodSync(file,0o644)
    assert.notEqual(config('--key-file',file).status,0)
  }
})

test('only WorkBuddy prioritizes matching FtShare MCP bars in ordinary requests', () => {
  for (const host of ['codex','workbuddy']) {
    const f = fixture({env:{FT_KLINE_HOST:host}})
    try {
      f.initialize()
      assert.equal(f.replies[0].result.instructions.includes('prefer fresh matching complete candles'),host==='workbuddy')
      f.send({id:2,method:'tools/list'})
      const {tools}=f.replies.at(-1).result
      assert.equal(tools.some(t=>t.name==='share_ftshare'),false)
      assert.equal(tools.find(t=>t.name==='analyze_kline').description.includes('first reuse matching'),host==='workbuddy')
    } finally { f.close() }
  }
})
