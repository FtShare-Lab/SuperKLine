import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { access, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import { constants, existsSync } from 'node:fs'
import { homedir } from 'node:os'
import { basename, delimiter, isAbsolute, join } from 'node:path'

const run = promisify(execFile)
// A first import of freshly installed native libraries can take tens of seconds on macOS.
const bridgeStartupTimeout = 60_000
const names = ['python3', 'python3.14', 'python3.13', 'python3.12', 'python3.11', 'python']
const interpreter = (root: string) => process.platform === 'win32' ? join(root, 'Scripts', 'python.exe') : join(root, 'bin', 'python')
const probe = 'import sys; assert sys.version_info >= (3,11), "Python 3.11+ required"; import runpy; sys.path.insert(0, "."); runpy.run_path("bridge.py"); print("ready", file=sys.__stdout__)'

export async function selectPython(profile: string, cwd: string, choice?: string, prepare = false): Promise<string> {
  const file = join(profile, 'python-path.txt')
  const saved = await readFile(file, 'utf8').catch(() => '')
  const dirs = [...(process.env.PATH || '').split(delimiter), '/opt/homebrew/bin', '/usr/local/bin', '/usr/bin']
  const paths = choice ? [choice.trim()] : [
    process.env.SUPERKLINE_FTAI_PYTHON, saved,
    ...[process.env.VIRTUAL_ENV, process.env.CONDA_PREFIX, join(homedir(), '.cache/dsh_kline/venv')].filter(Boolean).map(root => interpreter(root!)),
    ...dirs.filter(isAbsolute).flatMap(dir => names.map(name => join(dir, name + (process.platform === 'win32' ? '.exe' : '')))),
  ]
  const issues: string[] = []
  let base = ''
  for (const path of new Set(paths)) {
    if (!path || !isAbsolute(path) || !/^python(?:3(?:\.\d+)?)?(?:\.exe)?$/i.test(basename(path)) || !existsSync(path)) continue
    try {
      await access(path, constants.X_OK)
      const { stdout } = await run(path, ['-I','-B','-c',probe], { cwd, timeout: bridgeStartupTimeout, env: { HOME: profile, PATH: process.env.PATH, LANG:'en_US.UTF-8', FT_KLINE_HOST:'ftai-desktop' } })
      if (stdout.trim() !== 'ready') throw Error('启动检查失败')
      await writeFile(file, path, {mode:0o600})
      return path
    } catch (err) {
      const failure = err as {stderr?:string, killed?:boolean}
      const stderr = String(failure.stderr || '')
      const missing = stderr.match(/No module named '([\w.]+)'/)
      const reason = failure.killed ? '启动检查超时（60 秒）' : missing ? '缺少 ' + missing[1] : stderr.includes('3.11+ required') ? '需要 Python 3.11+' : '启动检查失败'
      issues.push(path + ' — ' + reason)
      if (!base && missing) base = path
    }
  }
  if (prepare && base) {
    const root = await mkdtemp(join(profile,'venv-'))
    await run(base, ['-I','-m','venv',root], {timeout:120000})
    const path = interpreter(root)
    await run(path, ['-I','-m','pip','install','--disable-pip-version-check','-r',join(cwd,'requirements.txt')], {timeout:600000})
    return selectPython(profile,cwd,path)
  }
  throw Error(issues.join('\n') || '请指定已有 Python 3.11+ 解释器的完整路径，或安装后重试。')
}
