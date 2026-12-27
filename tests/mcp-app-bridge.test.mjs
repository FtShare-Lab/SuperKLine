import { test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'

import { PROJECT_ROOT, testPythonExecutable } from '../scripts/test-runtime.mjs'

function bridgeSource() {
  const result = spawnSync(testPythonExecutable(), ['-c', 'from codex_runtime.mcp_app import _bridge; print(_bridge())'], {
    cwd: PROJECT_ROOT,
    encoding: 'utf8',
    shell: false,
  })
  assert.equal(result.status, 0, result.stderr)
  const match = result.stdout.match(/<script>\s*([\s\S]*?)\s*<\/script>/)
  assert.ok(match, 'MCP App bridge should be a standalone script')
  return match[1]
}

test('MCP App uses the chart result included in ui/initialize before waiting for notifications', async () => {
  const listeners = new Map()
  const sent = []
  const firstPayload = {
    context_ref: 'current-dialogue-only-context',
    chart_session: 'initial-chart-session',
    chartCommands: [{ type: 'SET_CANDLES', rows: [] }],
  }
  let window
  const emit = data => listeners.get('message')({ source: parent, data })
  const parent = {
    postMessage(message) {
      sent.push(message)
      if (message.method === 'ui/initialize') {
        queueMicrotask(() => emit({
          jsonrpc: '2.0', id: message.id,
          result: {
            hostContext: { locale: 'zh-CN', theme: 'dark', styles: { variables: {
              '--color-background-primary': 'light-dark(#eeeeee, #202020)',
              '--color-text-primary': '#eeeeee',
              '--color-border-primary': 'url(https://example.test/)',
              '--up': '#fff',
            } } },
            toolResult: { structuredContent: firstPayload },
          },
        }))
      }
    },
  }
  const palette = new Map()
  const document = {
    readyState: 'complete',
    documentElement: { style: {
      getPropertyValue: name => palette.get(name) || '',
      setProperty: (name, value) => palette.set(name, value),
      removeProperty: name => palette.delete(name),
    } },
    createElement: () => ({ dataset: {} }),
    getElementById: () => null,
    querySelector: () => null,
    addEventListener: () => assert.fail('ready document must initialize immediately'),
  }
  window = {
    parent,
    CSS: { supports: (type, value) => type === 'color' && /^(#|light-dark\()/.test(value) },
    fetch: async () => ({ ok: true }),
    addEventListener(type, listener) { listeners.set(type, listener) },
  }
  const context = {
    window,
    document,
    navigator: { language: 'en-US' },
    crypto: { randomUUID: () => 'test-app-instance' },
    Response: class {},
    console,
    setTimeout: () => 1,
    clearTimeout: () => {},
    queueMicrotask,
  }
  await import('node:vm').then(({ runInNewContext }) => runInNewContext(bridgeSource(), context))
  const readiness = await window.__FT_KLINE_APP__.ready

  assert.equal(window.__DSH_CHART_SESSION__, firstPayload)
  assert.equal(readiness[1], firstPayload)
  assert.equal(window.__FT_KLINE_APP__.hostElement.lang, 'zh-CN')
  assert.equal(window.__FT_KLINE_APP__.hostElement.dataset.theme, 'dark')
  assert.deepEqual(Object.fromEntries(palette), {
    '--color-background-primary': 'light-dark(#eeeeee, #202020)',
    '--color-text-primary': '#eeeeee',
  })
  emit({jsonrpc:'2.0',method:'ui/notifications/host-context-changed',params:{locale:'en-US',theme:'light'}})
  assert.equal(window.__FT_KLINE_APP__.hostElement.lang, 'en-US')
  assert.equal(window.__FT_KLINE_APP__.hostElement.dataset.theme, 'light')
  assert.equal(palette.get('--color-text-primary'), '#eeeeee')
  emit({jsonrpc:'2.0',method:'ui/notifications/host-context-changed',params:{styles:{ variables:{'--color-text-primary':'#222222'} }}})
  assert.deepEqual(Object.fromEntries(palette), {'--color-text-primary':'#222222'})
  assert.equal(window.__FT_KLINE_APP__.hostElement.dataset.paletteRevision, '2')
  assert.ok(sent.some(message => message.method === 'ui/notifications/initialized'))
  for (const args of [{api_key:'fixture',persist:true},{api_key:'fixture',persist:false},{api_key:'',clear_source:'codex_store'}]) {
    const pending = window.fetch('/dsh-kline/api/tools/configure_ftshare',{body:JSON.stringify(args)})
    await Promise.resolve()
    const request = sent.at(-1)
    const config = request.params.arguments
    assert.equal(config.arguments.context_ref,firstPayload.context_ref)
    if (args.api_key) {
      assert.equal(config.arguments.persist,args.persist)
      assert.equal(config.arguments.test_connection,true)
    } else assert.equal(config.arguments.clear_source,'codex_store')
    emit({jsonrpc:'2.0',id:request.id,result:{structuredContent:{ok:true}}})
    await pending
  }
})

test('MCP App consumes the ChatGPT compatibility result when ui/initialize has no attached chart', async () => {
  const listeners = new Map()
  const sent = []
  const firstPayload = {
    context_ref: 'compatibility-context',
    chart_session: 'compatibility-session',
    chartCommands: [{ type: 'SET_CANDLES', rows: [] }],
  }
  let window
  const emit = data => listeners.get('message')({ source: parent, data })
  const parent = {
    postMessage(message) {
      sent.push(message)
      if (message.method === 'ui/initialize') {
        queueMicrotask(() => emit({
          jsonrpc: '2.0', id: message.id,
          result: { hostContext: { locale: 'zh-CN' } },
        }))
      }
    },
  }
  const document = {
    readyState: 'complete',
    createElement: () => ({ dataset: {} }),
    getElementById: () => null,
    querySelector: () => null,
    addEventListener: () => assert.fail('ready document must initialize immediately'),
  }
  window = {
    parent,
    fetch: async () => ({ ok: true }),
    openai: { toolOutput: {}, toolResponseMetadata: { mcp_tool_result: { structuredContent: firstPayload } } },
    addEventListener(type, listener) { listeners.set(type, listener) },
  }
  const context = {
    window,
    document,
    navigator: { language: 'en-US' },
    crypto: { randomUUID: () => 'compatibility-app-instance' },
    Response: class {},
    console,
    setTimeout: () => 1,
    clearTimeout: () => {},
    queueMicrotask,
  }
  await import('node:vm').then(({ runInNewContext }) => runInNewContext(bridgeSource(), context))
  const readiness = await window.__FT_KLINE_APP__.ready

  assert.equal(window.__DSH_CHART_SESSION__, firstPayload)
  assert.equal(readiness[1], firstPayload)
  assert.ok(sent.some(message => message.method === 'ui/notifications/initialized'))
})

test('updates received during the initial render are replayed on mount before acknowledging them', async () => {
  const listeners = new Map(), rendered = [], sent = [], history = []
  const initial = { context_ref: 'ctx', chart_session: 's1', revision: 1, chartCommands: [] }
  const parent = { postMessage(message) {
    sent.push(message)
    if (message.id) queueMicrotask(() => listeners.get('message')({ source: parent, data: {
      jsonrpc: '2.0', id: message.id, result: message.method === 'ui/initialize'
        ? { toolResult: { structuredContent: initial } }
        : { structuredContent: { ok: true, context_ref: 'ctx', chart_session: 's2', revision: 2, ...(message.params?.arguments?.action === 'ack_render' ? { ui_receipt: 'rendered' } : {}) } },
    } }))
  } }
  const window = { parent, fetch: async () => ({}), addEventListener(type, handler) { listeners.set(type, handler) },
    requestAnimationFrame:fn=>fn(), __DSH_KLINE_RENDERED__:()=>true,
    __DSH_KLINE_CHANGE_TARGETS__: () => { assert.deepEqual(rendered, []); return [{id:'P', label:'W-X-Y'}] },
    __DSH_KLINE_RECORD_DRAWING__: (token, _event, _ids, targets) => history.push({token, targets}),
    handleToolResult: async result => rendered.push(result.structuredContent.revision) }
  const document = { readyState: 'complete', createElement: () => ({ dataset: {} }), getElementById: () => null,
    querySelector: () => null, documentElement: { lang: 'en' } }
  const { runInNewContext } = await import('node:vm')
  runInNewContext(bridgeSource(), { window, document, navigator: { language: 'en' }, crypto: { randomUUID: () => 'buffered-view' },
    Response, console, setTimeout: () => 1, clearTimeout() {}, queueMicrotask })
  await window.__FT_KLINE_APP__.ready
  const update = { structuredContent: { ...initial, chart_session: 's2', revision: 2, apply_status:'applied', candidate_chart_session: 'candidate' } }
  const delivery = { source: parent, data: { jsonrpc: '2.0', method: 'ui/notifications/tool-result', params: update } }
  listeners.get('message')(delivery)
  assert.deepEqual(rendered, [])
  await window.__FT_KLINE_APP__.mounted()
  assert.deepEqual(rendered, [2])
  assert.equal(sent.filter(item => item.params?.arguments?.action === 'ack_render').length, 1)
  assert.deepEqual(history,[{token:'candidate',targets:[{id:'P',label:'W-X-Y'}]}])
  listeners.get('message')(delivery)
  assert.deepEqual(rendered, [2])
})

test('WorkBuddy fresh charts launch after rendering and only fold after the panel checks in', async () => {
  const { chartResource } = await import('../scripts/codex-bootstrap.mjs')
  const { runInNewContext } = await import('node:vm')
  const source = chartResource(true).match(/<script>\s*(\(\(\) => \{\s*const workBuddy = true;[\s\S]*?)<\/script>/)[1]
  for (const [applied, rendered, fullscreen, firstChart, delayedVisibility] of [
    [true,true,true,false], [true,false,false,false], [false,true,false,false],
    [true,true,true,true], [true,false,false,true], [true,true,false,true,true],
  ]) {
    const calls = [], history = []
    let live = {context_ref:"test",chart_session:"new",revision:2,launch_panel:applied}
    const payload = {context_ref:'test', chart_session:'new', revision:2, chartCommands:[]}
    const buttons = []
    let summary, folded
    let receive
    const observers = []
    const timers = []
    const parent = {postMessage(message) {
      calls.push(message)
      if (!message.id) return
      const result = message.method === 'ui/initialize'
        ? {hostContext:{availableDisplayModes:fullscreen ? ['inline','fullscreen'] : ['inline']},
           toolResult:{structuredContent:firstChart ? payload : {
             chart_payload:payload, candidate_chart_session:'edit', apply_status:applied?'applied':'prepared',
           }}}
        : message.method === 'ui/request-display-mode' ? {mode:message.params.mode}
        : {structuredContent:{ok:true, ui_receipt:'rendered', ...(message.params.arguments?.action==='observe'?live:{})}}
      queueMicrotask(()=>receive({source:parent,data:{jsonrpc:'2.0',id:message.id,result}}))
    }}
    const document = {readyState:'complete', createElement:()=>({style:{},dataset:{},children:[],
      append(...nodes){this.children.push(...nodes)},setAttribute(k,v){this[k]=v},getAttribute(k){return this[k]}}),
      querySelector:()=>({before(){}}), getElementById:()=>({scrollHeight:900})}
    document.body = {prepend(el){assert.equal(el.className,'wb-card-header'); this.header=el; summary=el.children[1]; buttons.push(el.children[2]);}}
    document.addEventListener = ()=>{}
    document.removeEventListener = ()=>{}
    document.documentElement = {classList:{toggle(name,value){if(name==='wb-folded') folded=value}}}
    const window = {parent, fetch(){}, addEventListener(name,fn){if (name==='message') receive=fn}, requestAnimationFrame:fn=>fn(),
      recalcChartHeight(){}, __DSH_KLINE_RENDERED__:()=>rendered, __DSH_KLINE_RECORD_DRAWING__:id=>history.push(id)}
    if (delayedVisibility) window.IntersectionObserver = class {
      constructor(callback) { observers.push(callback) }
      observe() {}
    }
    runInNewContext(source,{window,document,navigator:{language:'zh'},crypto:{randomUUID:()=> 'instance'},console,Response,
      setTimeout(fn, ms){if (ms === 3500) timers.push(fn); return 1},clearTimeout(){}})
    const app = window.__FT_KLINE_APP__
    await app.ready
    assert.equal(history.length,0)
    await app.mounted()
    if (delayedVisibility) {
      assert.equal(calls.some(m=>m.params?.arguments?.action==='open_panel'),false)
      observers[0]([{isIntersecting:true,intersectionRatio:1}])
    }
    await new Promise(setImmediate)
    const receipts = calls.filter(m=>m.params?.arguments?.action==='ack_render')
    assert.equal(receipts.length,Number(!firstChart && applied && rendered))
    assert.equal(history.length,receipts.length)
    if (receipts.length) assert.equal(receipts[0].params.arguments.arguments.rendered_session,'new')
    const settings = args => window.fetch('/dsh-kline/api/tools/configure_ftshare',{body:JSON.stringify(args)})
    for (const persist of [true,false]) {
      await settings({api_key:'fixture',persist})
      const config = calls.at(-1).params.arguments
      assert.equal(config.action,'configure_session_key')
      assert.equal(config.arguments.persist,persist)
      assert.equal(config.arguments.test_connection,true)
    }
    await settings({api_key:'',clear_source:'workbuddy_store'})
    assert.equal(calls.at(-1).params.arguments.action,'clear_session_key')
    assert.equal(calls.at(-1).params.arguments.arguments.clear_source,'workbuddy_store')
    const panel = buttons[0]
    const button = document.body.header.children[3]
    const opened = calls.filter(m=>m.params?.arguments?.action==='open_panel')
    assert.equal(opened.length, Number(applied && rendered))
    assert.equal(panel['aria-label'],'展开到右侧栏')
    assert.equal(panel.dataset.label,undefined)
    assert.match(panel.innerHTML, /<svg.*currentColor/)
    assert.equal(button.title,'聚焦内嵌图表')
    if (!opened.length) await panel.onclick()
    assert.equal(summary.hidden,true)
    assert.equal(folded === true,false)
    live = {...live, panel_visible:true}
    timers.at(-1)()
    await new Promise(setImmediate)
    assert.equal(folded,true)
    assert.equal(summary.hidden,false)
    assert.equal(calls.filter(m=>m.method==='ui/notifications/size-changed').at(-1).params.height,160)
    panel.focus = ()=>{}
    summary.onclick()
    assert.equal(folded,false)
    assert.equal(summary.hidden,true)
    assert.equal(calls.filter(m=>m.method==='ui/notifications/size-changed').at(-1).params.height,540)
    const open = calls.find(m=>m.params?.arguments?.action==='open_panel')
    assert.equal(open.params.name, 'ft_kline_app_action')
    for (const call of calls.filter(m => m.method === 'tools/call' && m.params.arguments.action !== 'open_panel')) {
      assert.equal(call.params.name, 'ft_kline_view_action', call.params.arguments.action)
    }
    assert.equal(open.params._meta.workbuddy.ui.launchSurface, 'panel')
    assert.equal(open.params.arguments.arguments.context_ref,'test')
    assert.equal(open.params.arguments.arguments.chart_session,'new')
    assert.equal(open.params.arguments.arguments.revision,2)
    assert.ok(calls.filter(m=>m!==open).every(m=>!m.params?._meta?.workbuddy))
    live = {context_ref:'test',chart_session:'recent',symbol:'OTHER',revision:3}
    await panel.onclick()
    assert.equal(panel.dataset.hint,'打开最新图表 · OTHER')
    const launches = () => calls.filter(m=>m.params?.arguments?.action==='open_panel')
    assert.equal(launches().length,1)
    await panel.onclick()
    assert.equal(launches().at(-1).params.arguments.arguments.chart_session,'recent')
    live = {ok:false}
    await panel.onclick()
    assert.equal(launches().length,2)
    assert.match(panel.dataset.hint,/已结束/)
    await button.onclick()
    assert.equal(button.title,'还原图表')
    await button.onclick()
    assert.equal(calls.filter(m=>m.method==='ui/request-display-mode').length,fullscreen?2:0)
  }
})

test('WorkBuddy native panel follows only committed revisions of its own chart and stops on teardown', async () => {
  const { chartResource } = await import('../scripts/codex-bootstrap.mjs')
  const { runInNewContext } = await import('node:vm')
  const source = chartResource(true).match(/<script>\s*(\(\(\) => \{\s*const workBuddy = true;[\s\S]*?)<\/script>/)[1]
  const listeners = {}, timers = new Map(), rendered = [], receipts = []
  const initial = {symbol:'TEST',interval:'day',context_ref:'ctx',chart_session:'s1',revision:1,chartCommands:[]}
  let next, serial = 0
  const parent = {postMessage(message) {
    if (!message.method || !message.id) return
    const args = message.params.arguments
    if (args?.action === 'ack_render') receipts.push(args.arguments.rendered_revision)
    const result = message.method === 'ui/initialize'
      ? {hostContext:{displayMode:'fullscreen'},toolResult:{structuredContent:{chart_payload:initial}}}
      : {structuredContent:{ok:true,context_ref:initial.context_ref,chart_session:initial.chart_session,revision:1,...(args?.arguments.check_edit ? next : {})}}
    queueMicrotask(()=>listeners.message({source:parent,data:{jsonrpc:'2.0',id:message.id,result}}))
  }}
  const window = {parent,fetch(){},addEventListener(name,fn){listeners[name]=fn},
    handleToolResult:async result=>{
      assert.equal(result.structuredContent.drawing_only,true)
      rendered.push(result.structuredContent.revision)
    },
    requestAnimationFrame:fn=>fn(),__DSH_KLINE_RENDERED__:()=>true}
  const header = []
  const document = {readyState:'complete',createElement:()=>({dataset:{}}),querySelector:()=>({before(...nodes){header.push(...nodes)}})}
  runInNewContext(source,{window,document,navigator:{language:'zh'},crypto:{randomUUID:()=> 'panel'},console,
    setInterval:()=>assert.fail('the chart owns this name'), setTimeout(fn){timers.set(++serial,fn);return serial},
    clearTimeout:id=>timers.delete(id)})
  await window.__FT_KLINE_APP__.ready
  await window.__FT_KLINE_APP__.mounted()
  await new Promise(resolve=>setImmediate(resolve))
  const status = header.find(node=>node.className==='wb-state')
  assert.equal(status.hidden,true)
  assert.equal(status.title,'')
  assert.ok(header.some(node=>node.title==='恢复图表'))
  async function tick() {
    assert.equal(timers.size,1)
    const [[id,fn]]=timers
    timers.delete(id)
    await fn()
  }
  next = {apply_status:'prepared',candidate_chart_session:'line',chart_payload:{...initial,revision:2,chart_session:'s2'}}
  await tick()
  next.apply_status='applied'
  next.chart_payload.context_ref='other'
  await tick()
  assert.deepEqual(rendered,[])
  next.chart_payload.context_ref='ctx'
  await tick()
  await tick()
  next = {...next,candidate_chart_session:'undo',chart_payload:{...initial,revision:3,chart_session:'s3'}}
  await tick()
  assert.deepEqual(rendered,[2,3])
  assert.deepEqual(receipts,[2,3])
  assert.equal(status.hidden,true)
  // The native panel can be remounted with a much older, different stock.
  // Only an explicit current snapshot of this very same context may replace it.
  const restored = [], recovered = []
  window.restoreWorkBuddyHistory = (hint, reset) => recovered.push([hint.history_direction, reset])
  window.restoreWorkBuddyTabs = tabs => restored.push(tabs)
  next = {context_ref:'ctx',drawing_history:{history_direction:'undo'},panel_snapshot:true,revision:6,chart_session:'s6',inactive_charts:[initial],
    chart_payload:{...initial,symbol:'OTHER',context_ref:'another-task',revision:6,chart_session:'s6'}}
  await tick()
  next.chart_payload.context_ref='ctx'
  next.chart_session='mismatch'
  await tick()
  assert.deepEqual(rendered,[2,3])
  next.chart_session='s6'
  await tick()
  assert.deepEqual(rendered,[2,3,6])
  assert.deepEqual(restored,[[initial]])
  assert.deepEqual(recovered,[["undo",false]])
  next = {...next, restored_snapshot_at:1234, chart_session:'rotated',
    drawing_history:{history_direction:'redo',history_session:'new-token'},
    chart_payload:{...next.chart_payload,chart_session:'rotated'}}
  await tick()
  assert.deepEqual(recovered.at(-1),['redo',true])
  assert.equal(status.hidden,false)
  assert.equal(status.textContent,'已恢复快照')
  assert.deepEqual(receipts,[2,3])
  listeners.message({source:parent,data:{jsonrpc:'2.0',method:'ui/notifications/tool-result',params:{chart_payload:initial}}})
  assert.equal(window.__DSH_CHART_SESSION__.symbol,'OTHER')
  listeners.message({source:parent,data:{jsonrpc:'2.0',id:42,method:'ui/resource-teardown'}})
  await new Promise(resolve=>setImmediate(resolve))
  assert.equal(timers.size,0)
})

test('WorkBuddy requires matching SDK trend and channel geometry, style and history direction', async () => {
  const { chartResource } = await import('../scripts/codex-bootstrap.mjs')
  const { runInNewContext } = await import('node:vm')
  const html = chartResource(true)
  const check = html.slice(html.indexOf('window.__DSH_KLINE_RENDERED__ = (payload, targets = []) =>'),
    html.indexOf('window.__DSH_KLINE_CHANGE_TARGETS__ = commands =>'))
  const from = {time:100,price:20}, to = {time:200,price:30}
  const trend = {type:'DRAW_AGENT_TREND_LINE',id:'t',from,to}
  const channel = {type:'DRAW_AGENT_CHANNEL',id:'c',upper:{from,to},
    lower:{from:{time:100,price:18},to:{time:200,price:28}},show_midline:false}
  const chart = {symbol:'TEST.X',context_ref:'test',revision:5,chartCommands:[trend,channel]}
  const window = {__FT_KLINE_APP__:{workBuddy:true}}
  const history = {undo:[],redo:[],seen:new Set()}
  const style = {label:'',colorName:'info'}
  const points = [{timestamp:100000,value:20},{timestamp:200000,value:30}]
  const overlays = {t:{points,extendData:style},c:{points:[...points,{timestamp:100000,value:18},{timestamp:200000,value:28}],
    extendData:{...style,showMidline:false,extendToLatest:false}}}
  runInNewContext(check,{window,currentCandles:[from,to],lastChartPayload:chart,currentSymbol:chart.symbol,
    document:{getElementById:()=>({clientWidth:800,clientHeight:600})},drawingHistory:()=>history,
    renderDrawingInteraction(){},kchart:{getOverlayById:id=>overlays[id]}})
  const rendered = () => window.__DSH_KLINE_RENDERED__(chart)
  assert.equal(rendered(),true)
  overlays.c.points[3].value++
  assert.equal(rendered(),false)
  overlays.c.points[3].value--
  overlays.c.extendData.showMidline = true
  assert.equal(rendered(),false)
  overlays.c.extendData.showMidline = false
  overlays.t.extendData.colorName = 'warning'
  assert.equal(rendered(),false)
  window.restoreWorkBuddyHistory({history_direction:'redo',history_session:'fresh'})
  window.restoreWorkBuddyHistory({history_direction:'undo',history_session:'stale'})
  assert.equal(history.redo[0].session,'fresh')
  assert.equal(history.undo.length,0)
  window.restoreWorkBuddyHistory({history_direction:'redo',history_session:'rotated'},true)
  assert.equal(history.redo.length,1)
  assert.equal(history.redo[0].session,'rotated')
  assert.equal(history.seen.has('fresh'),false)
  window.restoreWorkBuddyHistory(null,true)
  assert.equal(history.redo.length,0)
})

test('Codex initial commit confirms after visibility returns, never after the chart changes', async () => {
  const { runInNewContext } = await import('node:vm')
  const chart = { context_ref:'original', symbol:'TEST.X', interval:'day', revision:2, chart_session:'s2', chartCommands:[] }
  const commit = { ...chart, chart_payload:chart, candidate_chart_session:'edit', apply_status:'applied', ok:true }
  const receipts = []
  let receive, visible
  const parent = {postMessage(message) {
    if (!message.id) return
    const args = message.params.arguments
    if (args?.action === 'ack_render') receipts.push(args.arguments)
    const result = message.method === 'ui/initialize' ? {toolResult:{structuredContent:commit}}
      : {structuredContent: args?.arguments?.check_edit ? commit : {...chart,chartCommands:undefined,ok:true,ui_receipt:'rendered'}}
    queueMicrotask(()=>receive({source:parent,data:{jsonrpc:'2.0',id:message.id,result}}))
  }}
  const document = {readyState:'complete',hidden:true,createElement:()=>({dataset:{}}),
    addEventListener(name,fn){if(name==='visibilitychange')visible=fn}}
  const window = {parent,fetch(){},addEventListener(name,fn){if(name==='message')receive=fn},
    requestAnimationFrame:fn=>fn(),__DSH_KLINE_RENDERED__:p=>p===chart}
  runInNewContext(bridgeSource(),{window,document,navigator:{language:'zh'},crypto:{randomUUID:()=> 'instance'},console,Response,setTimeout:()=>1,clearTimeout(){}})
  await window.__FT_KLINE_APP__.ready
  await window.__FT_KLINE_APP__.mounted()
  assert.equal(receipts.length,0)
  document.hidden=false
  await visible()
  assert.equal(receipts.length,1)
  assert.equal(receipts[0].rendered_revision,2)
  assert.equal(receipts[0].rendered_session,'s2')
  window.__DSH_CHART_SESSION__={...chart,context_ref:'other'}
  await visible()
  assert.equal(receipts.length,1)
})

test('delayed workbench edits cannot follow a task, session or selection change', async () => {
  const { runInNewContext } = await import('node:vm')
  const { readFileSync } = await import('node:fs')
  const html = readFileSync(new URL('../view/kline.html',import.meta.url),'utf8')
  const script = html.slice(html.indexOf('let workbenchEditTimer'),html.indexOf('const WORKBENCH_KINDS'))
  let fire, count=0, key='A'
  const ctx = {window:{clearTimeout(){},setTimeout(fn){fire=fn}},document:{hidden:false,getElementById:()=>({value:'21'})},
    drawingInteractionKey:()=>key,lastChartPayload:{_live_chart_session:'one'},workbenchState:{selectedId:'line'},
    workbenchType:()=> 'horizontal',WORKBENCH_ANCHORS:{},WORKBENCH_KINDS:{horizontal:'horizontal_line'},workbenchConfirm:()=>count++}
  const schedule = runInNewContext(script+';scheduleWorkbenchEdit',ctx)
  schedule(); key='B'; fire()
  schedule(); ctx.lastChartPayload._live_chart_session='two'; fire()
  schedule(); ctx.workbenchState.selectedId='other'; fire()
  schedule(); ctx.document.hidden=true; fire()
  assert.equal(count,0)
  ctx.document.hidden=false
  schedule(); fire()
  assert.equal(count,1)
})

test('a late horizontal candidate cannot replace a price entered during lookup', async () => {
  const { runInNewContext } = await import('node:vm')
  const { readFileSync } = await import('node:fs')
  const html = readFileSync(new URL('../view/kline.html',import.meta.url),'utf8')
  const state = {manualRevision:0,mode:'drawing'}
  let resolve, selected=false, onInput
  const script = html.slice(html.indexOf('async function findWorkbenchCandidates('),html.indexOf('function selectWorkbenchCandidate('))
  const listener = html.slice(html.indexOf('for (const id of ["workbenchName"'),html.indexOf('document.getElementById("workbenchPick").addEventListener'))
  const ctx = {workbenchState:state,window:{},document:{getElementById:id=>({addEventListener(_name,fn){if(id==='workbenchPrice')onInput=fn}})},
    workbenchCurrentBinding:()=>({}),workbenchType:()=> 'horizontal',clearWorkbenchCandidate(){},workbenchInvalidate(){},
    syncWorkbenchPickUi(){},scheduleWorkbenchEdit(){},workbenchStatus(){},workbenchCopy(){},automaticDrawingRequest(){},
    workbenchDataKey(){selected=true},workbenchTool:()=>new Promise(done=>{resolve=done})}
  const find = runInNewContext(script+listener+';findWorkbenchCandidates',ctx)
  const lookup=find()
  onInput()
  resolve({summary:{candidates:[{anchors:[{price:24.12}]}]}})
  await lookup
  assert.equal(state.manualRevision,1)
  assert.equal(selected,false)
  assert.equal(state.busy,false)
})

test('Codex visible original chart receives a commit without a new tool card and stops on teardown', async () => {
  const { runInNewContext } = await import('node:vm')
  const initial = {context_ref:'chart', chart_session:'s1', symbol:'TEST.X', interval:'day', revision:1, chartCommands:[]}
  const edited = {...initial, chart_session:'s2', revision:2}
  const listeners = new Map(), timers = new Map(), renders = [], receipts = []
  let intersect, disconnected = false, serial = 0, checks = 0
  const parent = {postMessage(message) {
    if (!message.id || !message.method) return
    const args = message.params.arguments
    let result = {structuredContent:{...initial, ok:true}}
    if (message.method === 'ui/initialize') result = {toolResult:{structuredContent:initial}}
    if (args?.arguments?.check_edit) {
      checks++
      result = {structuredContent:{...edited, ok:true, chart_payload:edited, candidate_chart_session:'candidate',apply_status:'applied'}}
    }
    if (args?.action === 'ack_render') {
      receipts.push(args.arguments.rendered_revision)
      result = {structuredContent:{ok:true,ui_receipt:'rendered'}}
    }
    queueMicrotask(()=>listeners.get('message')({source:parent,data:{jsonrpc:'2.0',id:message.id,result}}))
  }}
  const document = {readyState:'complete',hidden:false,documentElement:{},createElement:()=>({dataset:{}}),
    addEventListener:(k,v)=>listeners.set(k,v),removeEventListener:k=>listeners.delete(k)}
  const window = {parent,fetch(){},addEventListener:(k,v)=>listeners.set(k,v),
    IntersectionObserver:class {constructor(fn){intersect=fn} observe(){} disconnect(){disconnected=true}},
    requestAnimationFrame:fn=>fn(),__DSH_KLINE_RENDERED__:p=>p===edited,
    handleToolResult:async result=>renders.push(result.structuredContent.revision)}
  runInNewContext(bridgeSource(),{window,document,navigator:{language:'zh'},crypto:{randomUUID:()=> 'instance'},console,Response,
    setTimeout(fn){timers.set(++serial,fn);return serial},clearTimeout:id=>timers.delete(id)})
  await window.__FT_KLINE_APP__.ready
  await window.__FT_KLINE_APP__.mounted()
  intersect([{isIntersecting:false}])
  assert.equal(checks,0)
  intersect([{isIntersecting:true}])
  await new Promise(setImmediate)
  assert.deepEqual(renders,[2])
  assert.deepEqual(receipts,[2])
  document.hidden=true
  listeners.get('visibilitychange')()
  assert.equal(timers.size,0)
  document.hidden=false
  listeners.get('visibilitychange')()
  await new Promise(setImmediate)
  assert.equal(checks,2)
  assert.deepEqual(receipts,[2])
  listeners.get('message')({source:parent,data:{jsonrpc:'2.0',id:99,method:'ui/resource-teardown'}})
  assert.ok(disconnected)
  assert.equal(timers.size,0)
})

test('Codex requests a supported panel only on a fresh mount and reports viewport independently', async () => {
  const {runInNewContext} = await import('node:vm')
  const source = bridgeSource()
  for (const [supported, launch, expected] of [[true,true,1],[false,true,0],[true,false,0]]) {
    const initial = {context_ref:'fixture',chart_session:'session',symbol:'TEST.X',revision:1,chartCommands:[]}
    const events = new Map(), reports = [], modes = []
    const chart = {getClientRects:()=>[{}]}
    let viewport
    const parent = {postMessage(message) {
      if (!message.id || !message.method) return
      const args = message.params.arguments?.arguments
      if (args?.display) reports.push(args.display)
      let result = {structuredContent:{...initial,ok:true,launch_panel:launch && args?.mount_session==='session'}}
      if (message.method==='ui/initialize') result = {
        hostContext:{availableDisplayModes:supported?['inline','fullscreen']:['inline']},
        toolResult:{structuredContent:initial}}
      if (message.method==='ui/request-display-mode') {
        modes.push(message.params.mode)
        result={mode:'inline'}
      }
      queueMicrotask(()=>events.get('message')({source:parent,data:{jsonrpc:'2.0',id:message.id,result}}))
    }}
    const document={readyState:'complete',hidden:false,documentElement:{},createElement:()=>({dataset:{}}),
      getElementById:id=>id==='klineChart'?chart:null,addEventListener(){},removeEventListener(){}}
    const window={parent,fetch(){},addEventListener:(k,v)=>events.set(k,v),__DSH_KLINE_RENDERED__:()=>true,
      IntersectionObserver:class {constructor(fn){this.fn=fn} observe(el){if(el===chart)viewport=this.fn} disconnect(){}}}
    runInNewContext(source,{window,document,navigator:{language:'en'},crypto:{randomUUID:()=> 'instance'},
      console,Response,setTimeout:()=>1,clearTimeout(){}})
    await window.__FT_KLINE_APP__.ready
    await window.__FT_KLINE_APP__.mounted()
    assert.equal(reports[0].visible,null)
    viewport([{isIntersecting:true,intersectionRatio:0.8}])
    await new Promise(setImmediate)
    assert.equal(reports.at(-1).visible,true)
    document.hidden=true
    viewport([{isIntersecting:true,intersectionRatio:0.8}])
    await new Promise(setImmediate)
    assert.equal(reports.at(-1).visible,false)
    assert.deepEqual(modes,expected?['fullscreen']:[])
  }
})
