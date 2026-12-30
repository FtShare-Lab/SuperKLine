import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { access, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { constants, existsSync } from 'node:fs'
import { homedir } from 'node:os'
import { basename, delimiter, isAbsolute, join } from 'node:path'

const run = promisify(execFile)
// A first import of freshly installed native libraries can take tens of seconds on macOS.
const bridgeStartupTimeout = 60_000
const names = ['python3', 'python3.14', 'python3.13', 'python3.12', 'python3.11', 'python']
const interpreter = (root: string) => process.platform === 'win32' ? join(root, 'Scripts', 'python.exe') : join(root, 'bin', 'python')
const probe = 'import sys; assert sys.version_info >= (3,11), "Python 3.11+ required"; import runpy; sys.path.insert(0, "."); runpy.run_path("bridge.py"); print("ready", file=sys.__stdout__)'

export function bridgeEnvironment(profile: string): NodeJS.ProcessEnv {
  const env: NodeJS.ProcessEnv = { HOME: profile, PATH: process.env.PATH, LANG: 'en_US.UTF-8', FT_KLINE_HOST: 'ftai-desktop' }
  if (process.platform === 'win32') {
    env.USERPROFILE = profile
    for (const name of ['SystemRoot', 'WINDIR', 'TEMP', 'TMP']) env[name] = process.env[name]
  }
  return env
}

function preparationError(stage: string, error: unknown): Error {
  const failure = error as { killed?: boolean, stderr?: string, stdout?: string, code?: string }
  // Return actionable categories only: pip output may include private index URLs.
  const output = [failure.stderr, failure.stdout, failure.code].join(' ')
  let reason = '请检查所选 Python 是否完整，再重试。'
  if (failure.killed) reason = '操作超时，请重试。'
  else if (/permission denied|access is denied|winerror 5|EACCES|EPERM/i.test(output)) reason = '没有文件写入权限。'
  else if (/certificate_verify_failed|sslcertverificationerror/i.test(output)) reason = '下载时证书验证失败，请检查网络或代理。'
  else if (/connection|timed out|proxyerror|network is unreachable|name resolution/i.test(output)) reason = '无法连接依赖下载站点，请检查网络或代理。'
  else if (/no matching distribution|could not find a version/i.test(output)) reason = '当前下载源未提供与此 Python 版本和架构匹配的依赖包。'
  else if (/ensurepip|no module named ['"]?venv/i.test(output)) reason = '所选 Python 缺少可用的 venv 或 ensurepip。'
  return new Error(stage + '失败：' + reason)
}

export async function selectPython(profile: string, cwd: string, choice?: string, prepare = false): Promise<string> {
  const file = join(profile, 'python-path.txt')
  const saved = await readFile(file, 'utf8').catch(() => '')
  const dirs = [...(process.env.PATH || '').split(delimiter), '/opt/homebrew/bin', '/usr/local/bin', '/usr/bin']
  const selected = choice?.trim().replace(/^"(.*)"$/, '$1')
  const paths = selected ? [selected] : [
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
      const { stdout } = await run(path, ['-I','-B','-c',probe], { cwd, timeout: bridgeStartupTimeout, env: bridgeEnvironment(profile), windowsHide: true })
      if (stdout.trim() !== 'ready') throw Error('启动检查失败')
      await writeFile(file, path, {mode:0o600})
      return path
    } catch (err) {
      const failure = err as {stderr?:string, killed?:boolean}
      const stderr = String(failure.stderr || '')
      const missing = stderr.match(/No module named '([\w.]+)'/)
      const reason = failure.killed ? '启动检查超时（60 秒）' : missing ? '缺少 ' + missing[1] : stderr.includes('3.11+ required') ? '需要 Python 3.11+' : '启动检查失败'
      issues.push(path + ' — ' + reason)
      if (!base && (missing || /ImportError: DLL load failed/i.test(stderr))) base = path
    }
  }
  if (prepare && base) {
    let stage = '创建 Python 专用环境'
    let root: string | undefined
    try {
      root = await mkdtemp(join(profile, 'venv-'))
      await run(base, ['-I', '-m', 'venv', root], {timeout: 120000, windowsHide: true})
      const path = interpreter(root)
      stage = '安装 Python 依赖'
      await run(path, ['-I', '-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '-r', join(cwd, 'requirements.txt')],
        {timeout: 600000, windowsHide: true})
      stage = '验证新环境'
      return await selectPython(profile, cwd, path)
    } catch (error) {
      if (root) await rm(root, {recursive: true, force: true}).catch(() => {})
      if (stage === '验证新环境') throw new Error(stage + '失败：' + (error as Error).message)
      throw preparationError(stage, error)
    }
  }
  if (selected && !issues.length) throw Error('找不到所选解释器，请填写 Python 可执行文件的完整路径。')
  throw Error(issues.join('\n') || '请指定已有 Python 3.11+ 解释器的完整路径，或安装后重试。')
}
