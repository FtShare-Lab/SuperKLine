import { chartFeatureId, type ChartTabData } from '../types.js'
import type { Context } from 'cordis'
import type { ChatOverlayProps, FeatureTab } from '@ftai/plugin-sdk/features'
import type {} from '@ftai/plugin-sdk/remote'
import type {} from 'superkline/remote'
import { useSidePanel, useChat, useShellNotice } from '@ftai/plugin-sdk/app'
import logo from '../../../../assets/superkline-market.png?inline'
import zh from '../../locale/zh-CN.json'
import en from '../../locale/en.json'
import { useEffect, useRef, useState } from 'react'
import * as klinecharts from 'klinecharts'
// @ts-ignore generated at build time from the shared chart
import { mountKlineView } from '../../shared/client/generated-view.js'

export const name = 'superkline'
export const inject = ['ftaiFeatures', 'remote']
type Panel = { restored: boolean; command: (args: unknown, entry?: 'auto') => Promise<unknown> }
type Bridge = Context['remote']['superkline']
function ChartIcon({ className }: { className?: string | undefined }) {
  return <img className={className} src={logo} width={18} height={18} alt="" aria-hidden="true" />
}
const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

export function apply(ctx: Context) {
  const messages = ctx.ftaiFeatures.createMessageScope({ 'zh-CN': zh, 'en-US': en })
  const label = () => messages.t('meta.title')
  const panels = new Map<string, Panel>()
  let remote: Bridge | undefined
  ctx.inject(['remote.superkline'], (c) => {
    remote = c.remote.superkline
    c.effect(
      () => () => {
        remote = undefined
      },
      'superkline: remote',
    )
  })
  // Activate the existing singleton without submitting a new chart command.
  function OpenChartButton() {
    const panel = useSidePanel()
    const { showNotice } = useShellNotice()
    const title = messages.t('openPanel')
    return (
      <button
        type="button"
        title={title}
        aria-label={title}
        className="focus-ring inline-flex shrink-0 items-center justify-center rounded-md hover:bg-muted"
        style={{ width: 28, height: 28, padding: 3, cursor: 'pointer' }}
        onClick={(event) => {
          event.stopPropagation()
          if (!panel.openFeatureTab(chartFeatureId, 'side'))
            showNotice('error', messages.t('panelUnavailable'))
        }}
      >
        <ChartIcon className="size-5" />
      </button>
    )
  }
  function Workspace({ tab }: { tab: FeatureTab<ChartTabData> }) {
    const chat = useChat()
    const session = tab.data.session || chat.sessionId || tab.id
    const [issue,setIssue] = useState('')
    const [path,setPath] = useState('')
    const [working,setWorking] = useState(false)
    const [revision,reload] = useState(0)
    async function choose(prepare: boolean) {
      setWorking(true)
      try {
        const reply = await remote?.invoke('choose_python', JSON.stringify({ path: path.trim(), prepare }))
        const result = reply?.ok && JSON.parse(reply.value)
        if (result?.ok) {setIssue('');reload(n=>n+1)}
        else setIssue(result?.message || '图表服务未就绪，请重试')
      } catch {
        setIssue('无法连接插件服务，请重新打开超级K线助手后重试。')
      } finally {setWorking(false)}
    }
    const ref = useRef<HTMLDivElement>(null)
    useEffect(() => {
      const el = ref.current!
      const root = el.shadowRoot || el.attachShadow({ mode: 'open' })
      let instance: Panel | undefined
      let active = true
      const request = async (route: string, args: unknown = {}) => {
        const result = await remote?.invoke(route, JSON.stringify(args))
        if (!result?.ok) throw Error('FtAi 图表服务未就绪')
        const value = JSON.parse(result.value)
        if (active && value.code === 'python_environment_required') setIssue(value.message)
        return value
      }
      const dispose = mountKlineView(
        root,
        {
          ok: true,
          workspace_mode: 'launcher',
          default_symbol: '000001.XSHG',
          default_name: '上证指数',
          symbol: '',
          name: '',
          interval: 'day',
          range_key: '1y',
          chartCommands: [],
        },
        {
          request,
          klinecharts,
          conversationId: 'ftai:' + session,
          resumeSession: Boolean(tab.data.session || chat.sessionId),
          ownerConversationId: '',
          chartSession: crypto.randomUUID(),
          embedded: true,
          interfaceMode: 'classic',
          onReady: (api: Panel) => {
            if (!active) return
            instance = api
            panels.set(session, api)
            if (!tab.data.session && !api.restored)
              void api.command({ action: 'open', symbol: '000001.XSHG' }, 'auto').catch(() => {})
          },
        },
      )
      return () => {
        active = false
        if (panels.get(session) === instance) panels.delete(session)
        dispose()
      }
    }, [session, tab.id, revision])
    return <>{issue && <section style={{padding:16}}><strong>选择图表 Python 环境</strong><pre style={{whiteSpace:'pre-wrap',maxHeight:120,overflow:'auto'}}>{issue}</pre>
      <div style={{display:"flex", flexWrap:"wrap", gap:6, alignItems:"center"}}>
      <input style={{flex:"1 1 220px", minWidth:0}} disabled={working} aria-label="Python 路径" placeholder="已有 Python 的完整路径" value={path} onChange={e=>setPath(e.target.value)}/>
      <button disabled={working} onClick={()=>void choose(false)}>{path.trim()?'使用此环境':'重新检测'}</button>
      <button disabled={working} onClick={()=>void choose(true)}>{working?'处理中…':'创建专用环境并安装依赖'}</button></div></section>}
      <div data-embedded="" style={{ width: '100%', height: '100%', overflow: 'hidden' }} ref={ref} /></>
  }
  function Listener({ sessionId, blocked }: ChatOverlayProps) {
    const panel = useSidePanel()
    const current = useRef(panel)
    current.current = panel
    useEffect(() => {
      if (blocked || !sessionId) return
      let active = true
      const pump = async () => {
        while (active) {
          const bridge = remote
          if (bridge && !document.hidden) {
            const reply = await bridge.take(sessionId).catch(() => null)
            if (reply?.ok && reply.value) {
              const { id, args } = JSON.parse(reply.value)
              let result: string
              try {
                if (
                  !active ||
                  !current.current.openFeatureTab(chartFeatureId, 'side', { session: sessionId })
                )
                  throw Object.assign(new Error('右栏未打开'), { code: 'panel_unavailable' })
                for (let i = 0; i < 120 && active && !panels.has(sessionId); i++) await pause(75)
                const view = panels.get(sessionId)
                if (!active || !view) throw Object.assign(new Error('当前会话图表未就绪'), { code: 'chart_not_ready' })
                result = JSON.stringify(await view.command(args))
              } catch (error) {
                result = JSON.stringify({
                  ok: false,
                  code: error instanceof Error && 'code' in error && typeof error.code === 'string' ? error.code : 'chart_error',
                  message: error instanceof Error ? error.message : '请检查右栏',
                })
              }
              // Retry only the idempotent acknowledgment, never the drawing.
              const ack = await bridge.receipt(sessionId, id, result).catch(() => null)
              if (!ack?.ok && active && bridge === remote) {
                await pause(200)
                await bridge.receipt(sessionId, id, result).catch(() => {})
              }
            }
          }
          await pause(650)
        }
      }
      void pump()
      return () => {
        active = false
      }
    }, [sessionId, blocked])
    return null
  }
  ctx.ftaiFeatures.register({
    id: chartFeatureId,
    name: label,
    description: () => messages.t('meta.description'),
    chatHeader: OpenChartButton,
    chatOverlay: Listener,
    slashCommands: (
      [
        ['open', '/kline'],
        ['horizontal', '/kline-line'],
        ['undo', '/kline-undo'],
        ['redo', '/kline-redo'],
      ] as const
    ).map(([id, name]) => ({
      id,
      name,
      title: () => messages.t(id),
      description: label,
      available: (s) => !s.isSideChat && !!s.sessionId,
      async run(s, ui) {
        const reply = await remote?.shortcut(s.sessionId, id).catch(() => null)
        const text = reply?.ok ? reply.value : '未连接图表服务'
        try {
          const r = JSON.parse(text)
          if (r.visible)
            ui.showNotice('success', r.symbol + ' · ' + r.bars + ' 根 K 线 · ' + r.overlays + ' 条画线')
          else ui.showNotice('error', r.message || '请检查右栏')
        } catch {
          ui.showNotice('error', text)
        }
        return true
      },
    })),
    sidePanelTab: {
      singleton: true,
      component: Workspace,
      icon: ChartIcon,
      title: label,
      surfaces: ['side'],
      create: { label, available: () => true, data: () => ({}) },
    },
  })
}
