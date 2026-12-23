import { spawn } from 'node:child_process'
import { existsSync, mkdirSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { createInterface } from 'node:readline'
import { fileURLToPath } from 'node:url'
import type { Context } from 'cordis'

const unavailable = JSON.stringify({
  ok: false,
  message: '图表服务不可用，请检查 Super K-Line Python 运行环境',
})
export function createWorker(ctx: Context) {
  const profile = join(homedir(), '.config', 'superkline-ftai', 'profile')
  mkdirSync(profile, { recursive: true, mode: 0o700 })
  const cwd = fileURLToPath(new URL('../runtime/', import.meta.url))
  const python =
    process.env.SUPERKLINE_FTAI_PYTHON || join(homedir(), '.cache', 'dsh_kline', 'venv', 'bin', 'python')
  const child = spawn(existsSync(python) ? python : 'python3', ['-I', '-B', '-u', 'bridge.py'], {
    cwd,
    env: { HOME: profile, PATH: process.env.PATH, LANG: 'en_US.UTF-8', FT_KLINE_HOST: 'ftai-desktop' },
    stdio: ['pipe', 'pipe', 'ignore'],
  })
  let stopped = false,
    connected = false,
    retryAt = 0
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
        if (Date.now() >= retryAt) {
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
    if (name === 'test_ftshare_connection') retryAt = 0
    const input = JSON.stringify({ name, args: JSON.parse(args) })
    tail = tail.then(
      () =>
        new Promise<string>((resolve) => {
          if (stopped) {
            resolve(unavailable)
            return
          }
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
