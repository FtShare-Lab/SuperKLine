import test from 'node:test'
import assert from 'node:assert/strict'
import { runtimeProgress, runtimeGuidance } from '../scripts/runtime-progress.mjs'

const frame = value => '[dsh_kline:runtime] ' + JSON.stringify(value) + '\n'
test('fragmented progress frames preserve detected versions, failures and genuine readiness', () => {
  const p = runtimeProgress()
  const failed = frame({event:'failed',code:'PYTHON_VERSION_TOO_OLD',version:'3.9'})
  assert.equal(p.consume(failed.slice(0, 18)), false)
  assert.equal(p.consume(failed.slice(18)), true)
  assert.equal(p.snapshot().stage, 'blocked')
  assert.equal(p.snapshot().python.version, '3.9')
  p.recovering()
  assert.equal(p.snapshot().stage, 'blocked')
  assert.match(runtimeGuidance(p.snapshot(), 'zh'), /安装标准 Python/)
  for (const language of ['zh', 'en']) {
    assert.match(runtimeGuidance(p.snapshot(), language), /uv python find 3.12/)
    assert.match(runtimeGuidance(p.snapshot(), language), /DSH_KLINE_PYTHON/)
  }
  p.reset()
  p.consume(frame({event:'python_available',version:'3.12'}))
  p.consume(frame({event:'installing'}))
  assert.equal(p.snapshot().dependencies, 'installing')
  p.consume(frame({event:'dependencies_ready'}))
  assert.equal(p.snapshot().stage, 'starting', 'pip completion does not prove service readiness')
  p.ready()
  assert.equal(p.snapshot().stage, 'ready')
  assert.equal(p.snapshot().python.status, 'available')
  assert.equal(p.snapshot().failure_code, undefined)
})

test('unstructured installer output and unexpected properties never reach public diagnostics', () => {
  const p = runtimeProgress()
  p.consume('password=secret /private/user-config\n' + 'x'.repeat(100000) + '\n')
  p.consume(frame({event:'python_available',version:'3.12',api_key:'secret',path:'/private/user-config'}))
  assert.equal(JSON.stringify(p.snapshot()).includes('secret'), false)
  assert.equal(JSON.stringify(p.snapshot()).includes('/private'), false)
  p.consume(frame({event:'python_available',version:'<script>secret</script>'}))
  assert.equal(p.snapshot().python.version, '3.12')
  p.consume(frame({event:'failed',code:'CUSTOM secret message'}))
  assert.equal(p.snapshot().failure_code, 'BOOTSTRAP_FAILED')
  assert.equal(JSON.stringify(p.snapshot()).includes('secret'), false)
})

test('dependency failures retain the valid Python and point to network/install troubleshooting', () => {
  const p = runtimeProgress()
  p.consume(frame({event:'python_available',version:'3.13'}))
  p.consume(frame({event:'failed',code:'PYTHON_DEPENDENCY_INSTALL_FAILED'}))
  assert.equal(p.snapshot().python.status, 'available')
  assert.equal(p.snapshot().dependencies, 'failed')
  assert.match(runtimeGuidance(p.snapshot()), /network/)
  assert.doesNotMatch(runtimeGuidance(p.snapshot()), /was not found/)
})
