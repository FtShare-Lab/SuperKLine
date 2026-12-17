// Exercise the packaged App in a real canvas. Only the MCP parent is simulated.
import assert from 'node:assert/strict'
import { chartResource } from './codex-bootstrap.mjs'

const { chromium } = await import(process.env.SUPERKLINE_TEST_PLAYWRIGHT || 'playwright-core')
const browser = await chromium.launch({ executablePath: process.env.SUPERKLINE_TEST_CHROME })
try {
  const page = await browser.newPage()
  page.setDefaultTimeout(8500)
  page.on('pageerror', err => console.error(err.message.slice(0,180)))
  await page.route('**/*', route => route.request().url() === 'http://localhost/' ?
    route.fulfill({ contentType:'text/html', body:'<iframe width="960" height="690"></iframe>' }) : route.abort())
  await page.goto('http://localhost/')
  await page.evaluate(html => {
    const frame = document.querySelector('iframe')
    const rows = Array.from({length:40}, (_, i) => ({
      time:1700000000+i*86400, open:100+i, high:102+i, low:99+i, close:101+i, volume:1000+i,
    }))
    const chart = { context_ref:'only-this-task', chart_session:'initial', revision:1,
      symbol:'TEST.X', interval:'day', adjust:'none', chartCommands:[{type:'SET_CANDLES', rows},
        {type:'SET_COMPARISON_SERIES',series:['ONE.X','TWO.X'].map((symbol, i) =>
          ({symbol,interval:'day',rows:rows.slice(i+1)}))}] }
    window.rebuild = () => {
      window.deferResult = true
      window.coldReads = 0
      frame.srcdoc = html
    }
    window.deliver = () => frame.contentWindow.postMessage({
      jsonrpc:'2.0', method:'ui/notifications/tool-result', params:{structuredContent:{chart_payload:chart}},
    }, '*')
    window.checks = []
    window.writes = []
    window.requests = []
    window.upgrades = []
    window.updateSource = "host_market"
    window.grants = []
    window.addEventListener('message', ({source, data}) => {
      if (source !== frame.contentWindow || !data.id || !data.method) return
      const {action, arguments: args} = data.params?.arguments || {}
      const result = data.method === 'ui/initialize' ?
        {hostCapabilities:{message:{text:{}}},hostContext:{displayMode:'fullscreen', locale:'zh-CN'},toolResult:window.deferResult ? null : {structuredContent:{chart_payload:chart}}} :
        {structuredContent:{ok:true,context_ref:chart.context_ref,chart_session:chart.chart_session,revision:1}}
      if (data.method === 'ui/message') window.requests.push(data.params)
      if (action === 'install_update') {
        window.upgrades.push(args)
        result.structuredContent = {ok:true,phase:'staged',version:args.target_version}
      }
      if (action === 'share_ftshare') window.grants.push(args)
      if (action === 'data_source_status') {
        const shared = window.grants.length > 0
        result.structuredContent = {ok:true,sharing:{from_host:shared?'codex':'',available_hosts:['codex']},
          providers:{ftshare:{configured:shared,credential_source:shared?'shared':'none'}}}
      }
      if (action === 'check_release') {
        result.structuredContent = {ok:true,enabled:true,tag_name:'v99.1.0',update_source:window.updateSource,checked:Math.floor(Date.now()/1000)}
      }
      if (window.deferResult && args?.check_edit) {
        if (args.panel_rendered === undefined && ++window.coldReads === 1) {
          source.postMessage({jsonrpc:'2.0',id:data.id,
            result:{isError:true,structuredContent:{ok:false,error:'runtime_preparing'}}}, '*')
          return
        }
        const restored = {...chart,revision:2,chart_session:'saved'}
        Object.assign(result.structuredContent, {chart_session:'saved',revision:2})
        if (args.session !== 'saved') Object.assign(result.structuredContent, {panel_snapshot:true,chart_payload:restored})
      }
      if (args?.check_edit && args?.panel_rendered !== undefined) {
        window.checks.push(args)
        // Lose the first reply as a task switch can do. Resume must not
        // wait for the original RPC timeout or silently stop polling.
        if (window.checks.length === 1) return
      }
      if (/prepare|apply|ack_render/.test(action)) window.writes.push(action)
      source.postMessage({jsonrpc:'2.0',id:data.id,result}, '*')
    })
    frame.srcdoc = html
  }, chartResource(true))
  const frame = page.frames()[1]
  const pixels = () => [...document.querySelectorAll('#klineChart canvas')].some(canvas => {
    if (!canvas.clientWidth || !canvas.clientHeight || !canvas.width || !canvas.height) return false
    const ctx = canvas.getContext('2d')
    const px = new Uint32Array(ctx.getImageData(0,0,canvas.width,canvas.height).data.buffer)
    return px.some(color => color !== px[0])
  })
  await page.waitForFunction(() => checks.length > 0)
  await frame.waitForFunction(pixels)
  for (const kind of ['visibilitychange','pagehide','manual']) {
    const before = await page.evaluate(() => checks.length)
    await frame.evaluate(kind => {
      if (kind === 'visibilitychange') {
        Object.defineProperty(document, 'hidden', {configurable:true,value:true})
        document.dispatchEvent(new Event(kind))
      } else if (kind === 'pagehide') window.dispatchEvent(new PageTransitionEvent(kind,{persisted:true}))
      for (const c of document.querySelectorAll('#klineChart canvas')) c.width = c.width
    }, kind)
    assert.equal(await frame.evaluate(pixels), false, 'canvas must be empty before recovery')
    await frame.evaluate(kind => {
      if (kind === 'visibilitychange') {
        delete document.hidden
        document.dispatchEvent(new Event(kind))
      } else if (kind === 'pagehide') window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))
      else document.querySelector('[aria-label="恢复图表"]').click()
    }, kind)
    await page.waitForFunction(n => checks.length > n, before)
    await frame.waitForFunction(pixels)
    const read = await page.evaluate(n => checks[n], before)
    assert.equal(read.context_ref, 'only-this-task')
    assert.equal(read.include_history, true)
    assert.equal(read.panel, true)
    assert.equal(await frame.evaluate(() => window.__DSH_KLINE_RENDERED__(window.__DSH_CHART_SESSION__)), true)
  }
  // Simulate a fresh document whose original tool result arrives late.
  const nav = frame.waitForNavigation()
  await page.evaluate(() => rebuild())
  await nav
  await frame.waitForFunction(() => window.__FT_KLINE_APP__?.lifecycle().some(item => item.event === 'waiting-for-result'), null, {timeout:15000})
  assert.equal(await frame.evaluate(pixels), false)
  const last = await page.evaluate(() => checks.length)
  await page.evaluate(() => deliver())
  await page.waitForFunction(n => checks.length > n, last)
  await frame.waitForFunction(pixels)
  assert.ok(await page.evaluate(() => coldReads >= 2), 'cold restore automatically retried the pending runtime')
  assert.equal(await page.evaluate(() => checks.at(-1).context_ref), 'only-this-task')
  assert.equal(await frame.evaluate(() => window.__DSH_CHART_SESSION__.revision), 2)
  assert.equal(await frame.locator('#comparisonLegend .comparison-legend-item').count(), 2)
  assert.match(await frame.locator('#comparisonLegend .comparison-primary').innerText(), /TEST.X .*%/)
  const events = await frame.evaluate(() => window.__FT_KLINE_APP__.lifecycle().map(item=>item.event))
  assert.ok(events.includes('rehydrated') && events.indexOf('rehydrated') < events.indexOf('mount'))
  assert.deepEqual(await page.evaluate(() => writes), [])
  // Discover another plugin's saved settings without reading or sending a Key.
  await frame.locator('#reviewKey').click()
  await frame.locator('#ftshareSharing button').filter({hasText:'Codex'}).click()
  assert.deepEqual(await page.evaluate(() => grants), [])
  await frame.locator('#ftshareSharing button').filter({hasText:'确认'}).click()
  await frame.locator('#ftshareSharing button').filter({hasText:'撤销授权'}).waitFor()
  const [grant] = await page.evaluate(() => grants)
  assert.equal(grant.from_host,'codex')
  assert.equal(grant.confirmed,true)
  assert.ok(!('api_key' in grant))
  assert.equal(await frame.locator('#reuseKeyNotice').isVisible(),false)
  await frame.locator('#settingsCloseBtn').click()
  console.log('Simulated saved Key discovery, explicit consent and source status passed')
  // A host install shows the documented update path. A managed
  // install stages one release without generating a chat message.
  await frame.waitForFunction(() => document.querySelector('#settingsBtn[data-upgrade]'))
  await frame.locator('#settingsBtn').click()
  await frame.locator('[data-settings-section="updates"]').click()
  assert.match(await frame.locator('#releaseStatus').innerText(), /99\.1\.0/)
  assert.equal(await frame.locator('#requestUpgrade').isVisible(), false)
  assert.match(await frame.locator('#updateHostLink').getAttribute('href'), /workbuddy\.cn/)
  assert.deepEqual(await page.evaluate(() => upgrades), [])
  await page.evaluate(() => {updateSource = 'managed'})
  await frame.locator('#checkReleaseBtn').click()
  await frame.locator('#requestUpgrade').filter({hasText:/^升级$/}).click()
  await page.waitForFunction(() => upgrades.length === 1)
  assert.deepEqual(await page.evaluate(() => upgrades), [{target_version:'99.1.0',context_ref:'only-this-task'}])
  assert.match(await frame.locator('#updateCopyStatus').innerText(), /重新连接/)
  assert.deepEqual(await page.evaluate(() => requests), [])
  await frame.locator('[data-settings-section="feedback"]').click()
  await frame.locator('#previewFeedback').click()
  const draft = await frame.locator('#feedbackDraft').inputValue()
  assert.match(draft, /WorkBuddy/)
  assert.doesNotMatch(draft, /only-this-task|TEST.X/)
  console.log('WorkBuddy market guidance, one-click managed staging and private feedback draft passed')
  console.log('WorkBuddy simulated host: chart pixels restored after hide/show, pageshow, manual repair and delayed remount')
} finally {
  await browser.close()
}
