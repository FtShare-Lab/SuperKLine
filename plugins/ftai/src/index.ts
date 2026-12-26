import type { Context } from 'cordis'
import { Remote, TypertRemoteService, defineTool } from '@ftai/plugin-sdk/host'
import { randomUUID } from 'node:crypto'
import { createWorker } from './worker.js'

declare module 'cordis' {
  interface Context {
    superkline: Superkline
  }
}
function validate(args: unknown) {
  if (!args || typeof args !== 'object') return '缺少图表参数'
  const a = args as Record<string, unknown>
  if (!['open', 'inspect', 'horizontal', 'trend', 'undo', 'redo'].includes(String(a.action)))
    return '支持 open、inspect、horizontal、trend、undo、redo。收起右栏请点击 FtAi 的「隐藏标签页」。'
  if (a.interval_value !== undefined && (a.action !== 'open' || typeof a.interval_value !== 'number' || !Number.isInteger(a.interval_value) || a.interval_value < 1 || a.interval_value > 240))
    return 'open 的分钟周期须为 1 到 240 的整数'
  if (a.offset !== undefined || a.limit !== undefined) {
    if (a.action !== 'inspect') return '分页参数仅用于 inspect'
    if (a.offset !== undefined && (typeof a.offset !== 'number' || !Number.isSafeInteger(a.offset) || a.offset < 0))
      return 'offset 必须是非负整数'
    if (a.limit !== undefined && (typeof a.limit !== 'number' || !Number.isInteger(a.limit) || a.limit < 1 || a.limit > 50))
      return 'limit 必须为 1 至 50 的整数'
  }
  if (a.action === 'trend') {
    for (const key of ['from', 'to']) {
      const v = a[key]
      if (v !== undefined && (typeof v !== 'number' || !Number.isSafeInteger(v) || v < 0))
        return key + ' 必须是非负整数，0 表示最新一根 K 线'
    }
    if (Number(a.from ?? 10) <= Number(a.to ?? 0)) return '趋势线起点必须早于终点（from > to）'
  }
  if (a.action === 'horizontal' || a.action === 'trend') {
    if (a.color !== undefined && !['info', 'success', 'warning', 'danger'].includes(String(a.color)))
      return 'color 仅支持 info、success、warning、danger'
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
        for (const job of this.jobs.values())
          job.finish(JSON.stringify({ ok: false, code: 'plugin_stopped', message: '插件已停用。重新启用后请回到原对话，点击 K 线图标恢复；若图为空请重新 open。' }))
      },
      'superkline: cancel',
    )
    ctx.effect(
      () =>
        ctx.tools.register(
          defineTool({
            name: 'superkline_chart',
            description:
              'Super K-Line 超级K线助手。在当前对话右栏打开股票或指数K线、读取当前图、画水平线或趋势线、撤销或重做。Use open for a symbol, then horizontal or trend for drawings. For undo/redo do not reopen. Only report the returned chart result. inspect 会打开右栏。收起时请点击 FtAi 标题栏的「隐藏标签页」。端点 iso 使用 UTC，timeZone 表示交易所时区。latestTruncated 仅说明最近画线摘要有省略，分页读到 nextOffset=null 即结束。',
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
              interval_value: { type: 'integer', description: 'open 每根 K 线的分钟数，如 19。省略为日线。' },
              start_date: { type: 'string', description: 'open 可选起始日期 YYYY-MM-DD，与 end_date 配对' },
              end_date: { type: 'string', description: 'open 截止日期 YYYY-MM-DD' },
              start_time: { type: 'string', description: '分钟窗口可选开始时间 HH:MM，交易所本地时间' },
              end_time: { type: 'string', description: '分钟窗口可选截止时间 HH:MM，交易所本地时间' },
              offset: { type: 'integer', description: 'inspect 从第几条开始，0 为最早。读 items，再用 nextOffset 翻页直到 null。' },
              limit: { type: 'integer', description: 'inspect 每页 1 至 50 条，传 offset 时默认 20 条。' },
              price: { type: 'number', description: '水平线价格，省略使用最后收盘价' },
              color: { type: 'string', description: '画线配色 info、success、warning 或 danger' },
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
    const reason = validate(args)
    if (reason) return JSON.stringify({ ok: false, code: 'invalid_argument', message: reason })
    if (!session || this.jobs.has(session)) return JSON.stringify({ ok: false, code: 'chart_busy', message: '当前图表操作尚未结束' })
    return new Promise((resolve) => {
      const finish = (result: string) => {
        clearTimeout(timer)
        clearTimeout(waiting)
        signal.removeEventListener('abort', abort)
        this.jobs.delete(session)
        resolve(result)
      }
      const fail = (cause: string) => {
        const claimed = !!this.jobs.get(session)?.claimed
        const message = claimed
          ? '操作中断，结果未知。回到原对话展开 K 线侧栏，核对图表后再继续，勿重复提交画线。'
          : '右栏尚未接收请求，未执行操作。请回到原对话，点击标题栏的 K 线图标重新打开。'
        finish(JSON.stringify({ ok: false, code: cause, claimed, message }))
      }
      const abort = () => fail('cancelled')
      const timer = setTimeout(() => fail('timeout'), 82000)
      const waiting = setTimeout(() => {
        if (!this.jobs.get(session)?.claimed) fail('panel_unavailable')
      }, 12000)
      signal.addEventListener('abort', abort, { once: true })
      this.jobs.set(session, { id: randomUUID(), args, claimed: false, finish })
    })
  }
  /** The composer and the model share the same queue and renderer. */
  @Remote
  async shortcut(session: string, action: string): Promise<string> {
    if (!['open', 'horizontal', 'undo', 'redo'].includes(action)) return JSON.stringify({ ok: false, code: 'invalid_argument', message: '不支持此操作' })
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
    // Never truncate a JSON document in the middle of an object or string.
    job.finish(
      result.length <= 65536
        ? result
        : JSON.stringify({
            ok: false,
            code: 'receipt_too_large',
            message: '回执过大，请先核对右栏，勿重复提交。',
          }),
    )
    return true
  }
  /** Invoke a chart service route. */
  @Remote
  async invoke(name: string, args: string): Promise<string> {
    return this.request(name, args)
  }
}
export default Superkline
