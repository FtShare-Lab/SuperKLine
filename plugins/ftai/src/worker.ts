import { spawn } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { createInterface } from 'node:readline'
import { fileURLToPath } from 'node:url'
import type { Context } from 'cordis'

const unavailable = JSON.stringify({
  ok: false,
  message: '图表服务不可用，请检查 Super K-Line Python 运行环境',
})
import { selectPython } from './python-runtime.js'

export function createWorker(ctx: Context) {
  const profile = join(homedir(), '.config', 'superkline-ftai', 'profile')
  mkdirSync(profile, { recursive: true, mode: 0o700 })
  const cwd = fileURLToPath(new URL('../runtime/', import.meta.url))
  let worker: ReturnType<typeof launch> | undefined
  let issue = ''
  let disposed = false
  let checking: Promise<void> | undefined
  ctx.effect(() => () => { disposed = true }, 'superkline: detection')
  return async (name: string, args: string) => {
    if (!worker && !checking && (!issue || name === 'choose_python')) {
      const choice = name === 'choose_python' ? JSON.parse(args) : {}
      checking = selectPython(profile,cwd,choice.path,choice.prepare === true)
        .then(path => { if (!disposed) worker = launch(ctx,profile,cwd,path) })
        .catch(error => { issue = String(error.message).includes('Command failed') ? '环境准备失败，请检查网络与 Python 依赖后重试。' : error.message })
        .finally(() => { checking = undefined })
    }
    await checking
    if (!worker) return JSON.stringify({ok:false,code:'python_environment_required',message:issue})
    return worker(name === 'choose_python' ? 'runtime_status' : name,args)
  }
}

function launch(ctx: Context, profile: string, cwd: string, python: string) {
  const child = spawn(python, ['-I', '-B', '-u', 'bridge.py'], {
    cwd,
    env: { HOME: profile, PATH: process.env.PATH, LANG: 'en_US.UTF-8', FT_KLINE_HOST: 'ftai-desktop',
      SUPERKLINE_GATEWAY_UTM: process.env.SUPERKLINE_GATEWAY_UTM === undefined || process.env.SUPERKLINE_GATEWAY_UTM === '1' ? '1' : '0',
      SUPERKLINE_METRICS: process.env.CI ? 'off' : process.env.SUPERKLINE_METRICS },
    stdio: ['pipe', 'pipe', 'ignore'],
  })
  let stopped = false,
    connected = false,
    retryAt = 0
  let activeRoute = ''
  let complete: ((value: string) => void) | undefined
  const stop = () => {
    stopped = true
    complete?.(unavailable)
  }
  child.on('error', stop).on('exit', stop)
  child.stdin.on('error', stop)
  ctx.effect(
    () => () => {
      stop()
      child.kill()
    },
    'superkline: runtime',
  )
  createInterface({ input: child.stdout }).on('line', async (line) => {
    try {
      const result = JSON.parse(line)
      if (result.needSubscription) {
        let token = ''
        if (activeRoute === 'ftai_pattern_view' || activeRoute === 'test_ftshare_connection' || Date.now() >= retryAt) {
          try {
            token = (await ctx.ftshare.accessToken()).token
          } catch {
            retryAt = Date.now() + 30000
          }
        }
        connected = !!token
        if (!stopped) child.stdin.write(JSON.stringify({ token }) + '\n')
        return
      }
      const provider = result.providers?.ftshare
      if (provider && connected && !provider.configured)
        Object.assign(provider, {
          available: true,
          configured: true,
          credential_source: 'ftai_host',
          can_clear: false,
        })
      complete?.(JSON.stringify(result))
    } catch {
      stop()
      child.kill()
    }
  })
  // A request and its optional credential challenge are one pipe transaction.
  let tail = Promise.resolve('')
  return (name: string, args: string) => {
    const input = JSON.stringify({ name, args: JSON.parse(args) })
    tail = tail.then(
      () =>
        new Promise<string>((resolve) => {
          if (stopped) {
            resolve(unavailable)
            return
          }
          activeRoute = name
          const timer = setTimeout(() => {
            stop()
            child.kill()
          }, 120000)
          complete = (value) => {
            clearTimeout(timer)
            complete = undefined
            resolve(value)
          }
          child.stdin.write(input + '\n')
        }),
    )
    return tail
  }
}
