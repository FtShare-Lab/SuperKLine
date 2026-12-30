import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { bridgeEnvironment, selectPython } from '../plugins/ftai/src/python-runtime.ts'

test('Python environment preparation honors the chosen executable and can recover after pip fails', async (t) => {
  const python = execFileSync(process.env.DSH_KLINE_TEST_PYTHON || (process.platform === 'win32' ? 'python' : 'python3'),
    ['-c', 'import sys; print(sys.executable)'], { encoding: 'utf8' }).trim()
  const profile = await mkdtemp(join(tmpdir(), 'FtAi 环境 test-'))
  t.after(() => rm(profile, { recursive: true, force: true }))
  const selected = '"' + python + '"'
  // Simulate a bridge dependency that is ready only in our new test venv.
  await writeFile(join(profile, 'bridge.py'), [
    'from pathlib import Path',
    'import sys',
    'profile = Path(__file__).resolve().parent',
    'assert Path.home().resolve() == profile',
    'if Path(sys.prefix).resolve().parent != profile:',
    '    import superkline_test_missing_dependency',
  ].join('\n'))
  await assert.rejects(selectPython(profile, profile, selected), /缺少 superkline_test_missing_dependency/)
  const requirements = join(profile, 'requirements.txt')
  await writeFile(requirements, '--no-index\nsuperkline-test-missing-wheel==0.0.1\n')
  await assert.rejects(selectPython(profile, profile, selected, true), /安装 Python 依赖失败.*匹配/)
  assert.deepEqual((await readdir(profile)).sort(), ['bridge.py', 'requirements.txt'])
  await writeFile(requirements, '--no-index\n')
  const installed = await selectPython(profile, profile, selected, true)
  assert.ok(installed.startsWith(join(profile, 'venv-')))
  assert.equal((await readFile(join(profile, 'python-path.txt'), 'utf8')), installed)
  // A bad explicit path must never fall back to the saved working environment.
  await assert.rejects(selectPython(profile, profile, join(profile, 'missing', 'python.exe'), true), /找不到所选解释器/)
  assert.equal(await selectPython(profile, profile), installed)
})

test('release dependencies load in the selected interpreter and the bridge answers requests', {
  skip: !process.env.FTAI_TEST_RUNTIME,
}, async t => {
  const cwd = process.env.FTAI_TEST_RUNTIME
  const base = execFileSync(process.env.DSH_KLINE_TEST_PYTHON || 'python',
    ['-c', 'import sys; print(sys.executable)'], { encoding: 'utf8' }).trim()
  const profile = await mkdtemp(join(tmpdir(), 'FtAi 安装 test-'))
  t.after(() => rm(profile, { recursive: true, force: true }))
  const python = await selectPython(profile, cwd, base, true)
  const requests = [{ name: 'runtime_status', args: {} }, { name: '测试', args: {} }]
  const output = execFileSync(python, ['-I', '-X', 'utf8', '-B', '-u', 'bridge.py'], {
    env: bridgeEnvironment(profile), cwd, timeout: 60000, encoding: 'utf8',
    input: requests.map(request => JSON.stringify(request)).join('\n') + '\n',
  })
  const [status, unsupported] = output.trim().split(/\r?\n/).map(line => JSON.parse(line))
  assert.equal(status.runtime.dependencies, 'ready')
  assert.equal(unsupported.message, 'FtAi 暂不支持此操作')
})
