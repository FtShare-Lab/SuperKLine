import type { Context } from 'cordis'
import { Remote, TypertRemoteService, defineTool } from '@ftai/plugin-sdk/host'
import { randomUUID } from 'node:crypto'
import { createWorker } from './worker.js'

declare module 'cordis' {
  interface Context {
    superkline: Superkline
  }
}
type Job = { id: string; args: unknown; claimed: boolean; finish: (reply: string) => void }
export class Superkline extends TypertRemoteService {
  static inject = ['tools', 'ftshare']
  private jobs = new Map<string, Job>()
  private request: (name: string, args: string) => Promise<string>
  constructor(ctx: Context) {
    super(ctx, 'superkline')
    this.request = createWorker(ctx)
    ctx.effect(
      () => () => {
        for (const job of this.jobs.values()) job.finish('插件已停用')
      },
      'superkline: cancel',
    )
    ctx.effect(
      () =>
        ctx.tools.register(
          defineTool({
            name: 'superkline_chart',
            description:
              'Super K-Line 超级K线助手。在当前对话右栏打开股票或指数日K、读取当前图、画水平线或趋势线、撤销或重做。Use open for a symbol, then horizontal or trend for drawings. For undo/redo do not reopen. Only report the returned chart result.',
            parameters: {
              action: {
                type: 'string',
                required: true,
                description: 'open, inspect, horizontal, trend, undo, redo',
              },
              symbol: {
                type: 'string',
                description:
                  'open 必填，例如 600519.XSHG、000001.XSHG、000001.XSHE、AAPL.US。其他操作可传入以核对当前图',
              },
              price: { type: 'number', description: '水平线价格，省略使用最后收盘价' },
              label: { type: 'string', description: '画线名称' },
              from: { type: 'integer', description: '趋势线起点距最后一根K线的根数，默认 10' },
              to: { type: 'integer', description: '趋势线终点距最后一根K线的根数，默认 0' },
              startPrice: { type: 'number', description: '趋势线起点价格，默认对应收盘价' },
              endPrice: { type: 'number', description: '趋势线终点价格，默认对应收盘价' },
            },
            output: { schema: { type: 'string' }, render: (_args, value) => [{ type: 'text', text: value }] },
            timeoutMs: 90000,
            execute: (args, exec) => this.submit(exec.agent.id, args, exec.signal),
          }),
        ),
      'superkline: chart tool',
    )
  }
  private async submit(session: string, args: unknown, signal: AbortSignal): Promise<string> {
    signal.throwIfAborted()
    if (!session || this.jobs.has(session)) return '当前图表操作尚未结束'
    return new Promise((resolve) => {
      const finish = (result: string) => {
        clearTimeout(timer)
        signal.removeEventListener('abort', abort)
        this.jobs.delete(session)
        resolve(result)
      }
      const abort = () => finish('操作中断，结果未知。请先 inspect，不要重复提交画线')
      const timer = setTimeout(abort, 82000)
      signal.addEventListener('abort', abort, { once: true })
      this.jobs.set(session, { id: randomUUID(), args, claimed: false, finish })
    })
  }
  /** The composer and the model share the same queue and renderer. */
  @Remote
  async shortcut(session: string, action: string): Promise<string> {
    if (!['open', 'horizontal', 'undo', 'redo'].includes(action)) return '不支持此操作'
    return this.submit(
      session,
      { action, ...(action === 'open' ? { symbol: '000001.XSHG' } : { label: '收盘价' }) },
      new AbortController().signal,
    )
  }
  /** Only the foreground conversation can claim its next operation. */
  @Remote
  async take(session: string): Promise<string> {
    const job = this.jobs.get(session)
    if (!job || job.claimed) return ''
    job.claimed = true
    return JSON.stringify({ id: job.id, args: job.args })
  }
  /** A late result cannot resolve the next operation. */
  @Remote
  async receipt(session: string, id: string, result: string): Promise<boolean> {
    const job = this.jobs.get(session)
    if (!job?.claimed || job.id !== id) return false
    job.finish(result.slice(0, 1500))
    return true
  }
  /** Invoke a chart service route. */
  @Remote
  async invoke(name: string, args: string): Promise<string> {
    return this.request(name, args)
  }
}
export default Superkline
