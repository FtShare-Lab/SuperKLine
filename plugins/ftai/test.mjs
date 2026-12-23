import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Superkline } from './lib/index.js'
import { selectPython } from './lib/python-runtime.js'
import { execFileSync } from 'node:child_process'
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

test('a slow first bridge import can finish and its interpreter is saved', async (t) => {
  const python = execFileSync(process.env.DSH_KLINE_TEST_PYTHON || (process.platform === 'win32' ? 'python' : 'python3'),
    ['-c', 'import sys; print(sys.executable)'], { encoding: 'utf8' }).trim()
  const profile = await mkdtemp(join(tmpdir(), 'ftai-bridge-test-'))
  t.after(() => rm(profile, { recursive: true, force: true }))
  await writeFile(join(profile, 'bridge.py'), 'import time\ntime.sleep(16)\n')
  assert.equal(await selectPython(profile, profile, python), python)
  assert.equal(await readFile(join(profile, 'python-path.txt'), 'utf8'), python)
})

// Exercise the installed service methods without starting FtAi or a paid query.
function service() {
  return Object.assign(Object.create(Superkline.prototype), { jobs: new Map() })
}
test('composer and tool share a single in-flight command per conversation', async () => {
  const app = service()
  const a = app.shortcut('a', 'open')
  const b = app.submit('b', { action: 'trend' }, new AbortController().signal)
  assert.match(await app.shortcut('a', 'horizontal'), /尚未结束/)
  const first = JSON.parse(await app.take('a'))
  const second = JSON.parse(await app.take('b'))
  assert.deepEqual(first.args, { action: 'open', symbol: '000001.XSHG' })
  assert.equal(second.args.action, 'trend')
  assert.equal(await app.take('a'), '')
  assert.equal(await app.receipt('a', second.id, 'wrong'), false)
  await app.receipt('b', second.id, 'trend received')
  await app.receipt('a', first.id, 'opened')
  assert.deepEqual(await Promise.all([a, b]), ['opened', 'trend received'])
})
test('aborting a drawing does not allow its late result to acknowledge another edit', async () => {
  const app = service()
  const ac = new AbortController()
  const job = app.submit('s', { action: 'horizontal' }, ac.signal)
  const old = JSON.parse(await app.take('s'))
  ac.abort()
  assert.match(await job, /结果未知/)
  const next = app.shortcut('s', 'undo')
  const current = JSON.parse(await app.take('s'))
  assert.equal(await app.receipt('s', old.id, 'late'), false)
  assert.equal(await app.receipt('s', current.id, 'undone'), true)
  assert.equal(await next, 'undone')
})

test('desktop builds include both localized names and the original chart logo', async () => {
  const { readFile } = await import('node:fs/promises')
  const asset = (path) => readFile(new URL(path, import.meta.url))
  for (const [locale, title] of [
    ['zh-CN', '超级K线助手'],
    ['en', 'Super K-Line'],
  ]) {
    const messages = JSON.parse(await asset('./locale/' + locale + '.json'))
    assert.equal(messages.meta.title, title)
  }
  const logo = await asset('../../assets/superkline-market.png')
  const bundle = await asset('./lib/client.js')
  assert.ok(bundle.includes('data:image/png;base64,' + logo.toString('base64')))
})

test('invalid trend ends never open a tab or block a subsequent inspect', async () => {
  const app = service()
  for (const args of [{ from: -5, to: 0 }, { from: 5, to: -1 }, { from: 1.1 }, { from: 1, to: 1 }]) {
    const result = JSON.parse(
      await app.submit('s', { action: 'trend', ...args }, new AbortController().signal),
    )
    assert.equal(result.code, 'invalid_argument')
    assert.equal(await app.take('s'), '')
  }
  const job = app.submit('s', { action: 'inspect' }, new AbortController().signal)
  const { id } = JSON.parse(await app.take('s'))
  const receipt = JSON.stringify({ latest: [{ label: '测'.repeat(1800) }] })
  await app.receipt('s', id, receipt)
  assert.equal(await job, receipt)
})
test('timeout before panel activation is unambiguous and releases the session', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] })
  const app = service()
  const job = app.shortcut('s', 'open')
  t.mock.timers.tick(12001)
  const result = JSON.parse(await job)
  assert.equal(result.claimed, false)
  assert.equal(result.code, 'panel_unavailable')
  assert.equal(app.jobs.size, 0)
})
