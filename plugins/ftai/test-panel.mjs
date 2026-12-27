// Run after building, with Chrome installed. All candles are synthetic.
import { chromium } from 'playwright-core'
import { createServer } from 'vite'
import assert from 'node:assert/strict'
import { writeFile, rm } from 'node:fs/promises'
import { test } from 'node:test'
test('FtAi chart recovery and drawing isolation', { timeout: 30000 }, async (t) => {
  const fixture = 'shared/test-panel.html'
  await writeFile(
    fixture,
    '<body><script type="module">import * as charts from "klinecharts";globalThis.charts=charts</script>',
  )
  t.after(() => rm(fixture, { force: true }))
  const server = await createServer({
    configFile: false,
    logLevel: 'error',
    optimizeDeps: { include: ['klinecharts'] },
    server: { hmr: false, host: '127.0.0.1', port: 0 },
  })
  await server.listen()
  t.after(() => server.close())
  const browser = await chromium.launch({ channel: 'chrome', headless: true })
  t.after(() => browser.close())
  const page = await browser.newPage({ locale: 'zh-CN' })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  const mount = async (session, initial = false, symbol = '600519.XSHG') => {
    await page.goto(server.resolvedUrls.local[0] + fixture)
    await page.evaluate(
      async ({ session, initial, symbol }) => {
        const { mountKlineView } = await import('/shared/client/generated-view.js')
        const klinecharts = { ...globalThis.charts, init(...args) {
          const chart = globalThis.chart = globalThis.charts.init(...args)
          const create = chart.createOverlay.bind(chart)
          chart.createOverlay = (overlay,...rest) => {
            const id = create(overlay,...rest)
            if (overlay.name === 'ftvFtShareWindow') globalThis.layerId = id
            return id
          }
          return chart
        } }
        const rows = Array.from({ length: 90 }, (_, i) => ({
          time: Date.UTC(2026, 1, i + 1) / 1000,
          open: 100 + i,
          close: 101 + i,
          high: 102 + i,
          low: 99 + i,
          volume: 9000,
        }))
        const host = document.createElement('div')
        host.style.height = '800px'
        host.dataset.embedded = ''
        document.body.replaceChildren(host)
        const data = initial
          ? {
              ok: true,
              symbol,
              name: '测试',
              interval: 'day',
              adjust: 'none',
              exchange_timezone: 'Asia/Shanghai',
              range_key: 'custom',
              chartCommands: [
                { type: 'SET_CANDLES', rows },
                { type: 'SET_RANGE', start: rows[0].time, end: rows.at(-1).time },
              ],
            }
          : { ok: true, workspace_mode: 'launcher', chartCommands: [], symbol: '', name: '', interval: 'day' }
        mountKlineView(host.attachShadow({ mode: 'open' }), data, {
          resumeSession: true,
          request: async (name, args) => {
            if (name === 'data_source_status') return { ok: true, local_metrics: globalThis.savedMode !== 'off', metrics_mode: globalThis.savedMode || 'share', metrics_can_share: true, providers: {} }
            if (name === 'calculate_chart_indicators' && session === 'pan') {
              return {ok:true,source_hash:args.expected_hash,loaded_bars:args.rows.length,calculation_engine:{wrapper_version:'0.8.2'},chartCommands:[]}
            }
            if (name === 'fetch_candles') {
              if (session === 'pan' && args.history_end_date) {
                return {ok:true,...args,rows:rows.map((r,i)=>({...r,time:Date.UTC(2026,1,12,2)/1000 - (90-i)*900}))}
              }
              if (args.symbol === '000001.XSHG' && args.limit === 12) {
                return { ok: true, rows: [{time: Date.UTC(2026, 1, 12) / 1000}, {time: Date.UTC(2026, 1, 13) / 1000}] }
              }
              globalThis.lastCandleRequest = args
            }
            if (name === 'usage_events' && args.mode) {
              await new Promise(resolve => { globalThis.finishModeSave = resolve })
              globalThis.savedMode = args.mode
              return { ok: true, local_metrics: args.mode !== 'off', metrics_mode: args.mode, metrics_can_share: true }
            }
            if (name === 'usage_events') (globalThis.events ??= []).push(...args.events)
            if (name === 'ftai_pattern_view' || name === 'fetch_pattern_annotations') {
              if (session === 'pan' && name === 'ftai_pattern_view') {
                const bars = rows.map((r, i) => ({...r,time:Date.UTC(2026,1,12,2)/1000 + 900*i}))
                const layer = {name:'箱体整理',highlight:{first:bars[35].time,last:bars[55].time},guides:[]}
                return {ok:true, records:[{pattern:'箱体整理'}], pages:1, preview:{ok:true,chart:{...data, interval:'minute',interval_value:15, adjust:'none',
                  indicators:[],indicators_explicit:true,
                  chartCommands:[{type:'SET_CANDLES',rows:bars},{type:'SET_FTSHARE_WINDOW', interval:'minute', ftshare_layer:layer}]}}}
              }
              if (args.record) { globalThis.drawnPattern = args.record.pattern; return { ok:false, error:"pattern_alignment" } }
              globalThis.patternRequests = (globalThis.patternRequests || 0) + 1
              if (globalThis.patternResponse) return globalThis.patternResponse
              return { ok: true, records: ['hint','pan'].includes(session) ? [{ pattern: '双重顶' }, { pattern: 'W底', status: 'forming' }, { pattern: '箱体整理', status: 'failed' }] : [], pages: 1 }
            }
            return { ok: false }
          },
          klinecharts,
          conversationId: 'ftai:' + session,
          chartSession: crypto.randomUUID(),
          embedded: true,
          interfaceMode: 'classic',
          onReady: (api) => (globalThis.api = api),
        })
      },
      { session, initial, symbol },
    )
    await page.waitForFunction(() => !!globalThis.api, null, { timeout: 5000 })
  }
  const cmd = (action, args = {}) => page.evaluate((a) => globalThis.api.command(a), { action, ...args })
  await mount('a', true)
  const initial = await cmd('horizontal', { label: '验收', symbol: 'SH600519' })
  for (const args of [
    { from: -5, to: 0 },
    { from: 10, to: -1 },
  ]) {
    await assert.rejects(cmd('trend', args), /端点/)
    assert.deepEqual((await cmd('inspect', { symbol: '600519' })).latest, initial.latest)
  }
  for (let j = 0; j < 3; j++) await cmd('trend', { color: 'warning' })
  const r = await cmd('inspect')
  const first = await cmd('inspect', { offset: 0, limit: 2 })
  assert.equal(first.items[0].id, initial.latest[0].id)
  assert.equal(first.nextOffset, 2)
  const second = await cmd('inspect', { offset: first.nextOffset, limit: 2 })
  assert.equal(second.nextOffset, null)
  assert.equal(second.latestTruncated, true)
  assert.equal(second.latestTruncated, second.truncated)
  assert.equal(second.isoTimeZone, 'UTC')
  assert.equal(new Set([...first.items, ...second.items].map(line => line.id)).size, 4)
  assert.equal(r.total, 4)
  assert.equal(r.latest.length, 3)
  assert.equal(r.truncated, true)
  assert.equal(r.latest[0].color, 'warning')
  assert.equal(Date.parse(r.latest[0].from.iso), r.latest[0].from.time * 1000)
  await cmd('undo')
  const link = page.locator('[data-ftshare-entry="welcome"]')
  const target = new URL(await link.getAttribute('href'))
  assert.deepEqual(Object.fromEntries(target.searchParams), {utm_source: 'dsh_kline', utm_medium: 'AI', utm_campaign: 'ftai-desktop'})
  await link.evaluate(el => {
    el.addEventListener('click', ev => ev.preventDefault(), {once: true})
    el.click()
  })
  await page.waitForFunction(() => globalThis.events?.includes('ref_welcome'), null, {timeout: 3000})
  assert.equal(await page.evaluate(() => globalThis.events.filter(e => e === 'ref_welcome').length), 1)
  await page.waitForFunction(() => globalThis.events?.filter(e => e === 'draw_ftai').length === 4, null, { timeout: 3000 })
  assert.deepEqual(await page.evaluate(() => globalThis.events.filter(e => e.startsWith('chart_'))), ['chart_attempt', 'chart_visible'])
  await page.locator('#ftPatternToggle').evaluate(el => el.click())
  await page.waitForFunction(() => globalThis.events?.includes('pattern_empty'), null, { timeout: 3000 })
  await page.locator('#ftPatternRefresh').evaluate(el => el.click())
  await page.waitForFunction(() => globalThis.events?.filter(e => e === 'pattern_empty').length === 2, null, { timeout: 3000 })
  assert.deepEqual(await page.evaluate(() => globalThis.events.filter(e => e.startsWith('pattern_'))), [
    'pattern_open', 'pattern_query', 'pattern_empty', 'pattern_refresh', 'pattern_query', 'pattern_empty',
  ])
  await mount('b')
  await assert.rejects(cmd('inspect'), /打开日 K/)
  await mount('a')
  const restored = await cmd('inspect')
  assert.equal(restored.overlays, 3)
  assert.deepEqual(await page.evaluate(() => globalThis.events || []), [])
  assert.equal(restored.latest[0].id, initial.latest[0].id)
  assert.equal((await cmd('redo')).overlays, 4)
  assert.equal((await cmd('undo')).overlays, 3)
  await page.evaluate(() => {
    const key = Object.keys(localStorage).find((k) => k.endsWith(':view') && JSON.parse(localStorage[k]).payload.symbol === '600519.XSHG')
    const snapshot = JSON.parse(localStorage[key])
    snapshot.payload._live_application_pending = true
    localStorage[key] = JSON.stringify(snapshot)
  })
  await mount('a')
  await assert.rejects(cmd('inspect'), /打开日 K/)
  await mount('c', true, '430047.BJSE')
  for (const symbol of ['430047.BJ', 'BJ430047', '430047.bjse'])
    assert.equal((await cmd('inspect', { symbol })).symbol, '430047.BJSE')
  await assert.rejects(cmd('undo'), /没有可撤销/)
  await assert.rejects(cmd('redo'), /没有可重做/)
  await assert.rejects(cmd('open', { symbol: '000001' }), /交易所/)
  await page.evaluate(() => { window.requestAnimationFrame = () => 0 })
  assert.equal((await cmd('inspect')).visible, false)
  await mount('range', true)
  await page.locator('#customRangeStart').evaluate(el => { el.value = '2026-02-01' })
  await page.locator('#customRangeEnd').evaluate(el => { el.value = '2026-02-08' })
  await page.locator('#applyCustomRangeBtn').evaluate(el => el.click())
  await page.waitForFunction(() => globalThis.events?.includes('custom_range'), null, { timeout: 3000 })
  assert.equal(await page.evaluate(() => globalThis.events.filter(e => e === 'custom_range').length), 1)
  assert.equal(await page.locator('#minuteInterval').count(), 0)
  await page.locator('#customRangeBtn').evaluate(el => el.click())
  await page.locator('#customMinuteStep').fill('19')
  assert.equal(await page.locator('#windowTimezone').textContent(), '北京时间')
  for (const width of [320, 375, 960]) {
    const layout = await page.locator('#customRangePopover').evaluate((menu, width) => {
      menu.getRootNode().host.style.width = width + 'px'
      const rows = [...menu.querySelectorAll('.window-field, footer')]
      return rows.every(row => {
        const boxes = [...row.children].filter(el => !el.hidden).map(el => el.getBoundingClientRect())
        return boxes.every(box => box.width > 0 && Math.abs(box.y + box.height / 2 - boxes[0].y - boxes[0].height / 2) < 2)
      }) && menu.scrollWidth <= menu.clientWidth + 1
    }, width)
    assert.ok(layout, 'inline labels and controls at ' + width)
  }
  await page.locator('#customRangeStart').fill('2026-02-03')
  await page.locator('#customRangeEnd').fill('2026-02-03')
  await page.locator('#applyCustomRangeBtn').click()
  await page.waitForFunction(() => globalThis.lastCandleRequest?.interval_value === 19)
  assert.equal(await page.evaluate(() => globalThis.lastCandleRequest.history_end_date), '2026-02-03')
  await assert.rejects(cmd('open', { symbol: '600519.XSHG', interval_value: 37, start_date: '2026-02-04', end_date: '2026-02-04' }))
  assert.equal(await page.evaluate(() => globalThis.lastCandleRequest.interval_value), 37)
  assert.equal(await page.evaluate(() => globalThis.lastCandleRequest.history_end_date), '2026-02-04')
  await page.locator('#usageMode').evaluate(el => {
    el.value = 'off'
    el.dispatchEvent(new Event('change'))
  })
  await page.waitForFunction(() => typeof globalThis.finishModeSave === 'function')
  await page.locator('#ftPatternRefresh').evaluate(el => el.click())
  await page.waitForTimeout(150)
  assert.equal(await page.evaluate(() => globalThis.events.includes('pattern_refresh')), false)
  await page.evaluate(() => globalThis.finishModeSave())
  await page.waitForFunction(() => globalThis.savedMode === 'off', null, { timeout: 3000 })
  assert.equal(await page.locator('#welcomeUsage').evaluate(el => el.hidden), true)
  assert.equal(await page.locator('#usageMode').inputValue(), 'off')
  await page.locator('#ftPatternRefresh').evaluate(el => el.click())
  await page.waitForTimeout(150)
  assert.equal(await page.evaluate(() => globalThis.events.includes('pattern_refresh')), false)
  await mount('index-hint', true, '000001.XSHG')
  await page.waitForTimeout(650)
  assert.equal(await page.evaluate(() => globalThis.patternRequests || 0), 0)
  await mount('hint', true)
  const checkGap = async (id) => {
    const gap = await page.locator(id).evaluate(el => {
      const boxes = [...el.querySelectorAll('*')].filter(child => child.childElementCount === 0 && child.getClientRects().length)
        .map(child => child.getBoundingClientRect().bottom)
      return Math.round(el.closest('.toolbar').getBoundingClientRect().bottom - Math.max(...boxes))
    })
    console.log(id, 'bottom gap:', gap)
    assert.ok(gap <= 7, id + ': ' + gap)
  }
  const pattern = page.locator('#ftPatternToggle')
  await page.locator('#ftPatternToggle.has-records').waitFor({ state: 'attached' })
  await page.locator('#levelMenuBtn').evaluate(el => el.click())
  await pattern.evaluate(el => el.click())
  assert.equal(await page.locator('#levelPopover').isVisible(), false)
  assert.equal(await page.locator('#ftPatternPanel').isVisible(), true)
  assert.equal(await page.locator('#ftPatternDate').inputValue(), '2026-02-13')
  await checkGap('#ftPatternPanel')
  assert.match(await page.locator('#ftPatternList').textContent(), /双重顶/)
  assert.equal(await page.evaluate(() => globalThis.patternRequests), 2)
  assert.equal(await page.evaluate(() => globalThis.drawnPattern), '双重顶')
  const picker = page.locator('#ftPatternList select')
  await picker.selectOption('1')
  assert.equal(await picker.locator('option:checked').textContent(), 'W底 · 形成中')
  await page.waitForFunction(() => globalThis.drawnPattern === 'W底')
  for (const width of [375, 960]) {
    const height = await page.locator('#ftPatternPanel').evaluate(async (el, w) => {
      el.getRootNode().host.style.width = w + 'px'
      await new Promise(requestAnimationFrame)
      return Math.ceil(el.getBoundingClientRect().height)
    }, width)
    const candleRow = page.locator('#chartMetaCandle')
    assert.ok(await candleRow.evaluate(row => {
      const edge = row.parentElement.getBoundingClientRect().right
      return row.children.length === 6 && [...row.children].every(field => field.getBoundingClientRect().right <= edge)
    }), 'all six candle fields fit at ' + width)
    const help = page.locator('#ftPatternPanel details')
    assert.equal(await help.getAttribute('open'), null)
    assert.ok(height > 0 && height <= 150)
    console.log('Pattern panel height at', width, 'px:', height)
  }
  await page.locator('#drawingWorkbenchToggle').evaluate(el => el.click())
  assert.equal(await page.locator('#ftPatternPanel').isVisible(), false)
  await checkGap('#drawingWorkbench')
  await page.locator('#indicatorMenuBtn').evaluate(el => el.click())
  await checkGap('#indicatorPopover')
  await pattern.evaluate(el => el.click())
  assert.equal(await page.locator('#drawingWorkbench').isVisible(), false)
  await pattern.evaluate(el => el.click())
  assert.equal(await page.locator('#ftPatternPanel').isVisible(), false)
  for (const width of [760, 375, 520, 960]) {
    await page.locator('#toolbarActions').evaluate((el, width) => {
      el.getRootNode().host.style.width = width + 'px'
    }, width)
    await page.waitForFunction(() => {
      const root = document.body.firstElementChild.shadowRoot
      const row = root.querySelector('#toolbarActions')
      const redo = root.querySelector('#drawingRedo').getBoundingClientRect()
      const minus = root.querySelector('#chartZoomOutBtn').getBoundingClientRect()
      const plus = root.querySelector('#chartZoomInBtn').getBoundingClientRect()
      const gap = parseFloat(getComputedStyle(row).columnGap)
      return minus.width > 0 && Math.abs(minus.left - redo.right - gap) < 1
        && Math.abs(plus.left - minus.right - gap) < 1 && row.scrollWidth <= row.clientWidth + 1
    })
    const more = page.locator('#toolbarOverflowBtn')
    if (width === 375) {
      assert.equal(await pattern.isVisible(), true)
      await more.click()
      assert.equal(await page.locator('#toolbarOverflowPanel').isVisible(), true)
      await more.click()
    }
    if (width === 960) await more.waitFor({ state: 'hidden' })
  }
  assert.equal(await pattern.getAttribute('aria-expanded'), 'false')
  await pattern.evaluate(el => el.click())
  for (const [response, message] of [
    [{ ok: false, error: 'upstream_http', http_status: 503 }, /HTTP 503/],
    [{ ok: false, error: 'unsupported_chart_action' }, /插件服务不支持形态查询/],
    [{ ok: false, error: 'permission_denied' }, /当前账号暂无 FtShare K 线形态数据接口权限/],
    [{ ok: false, error: 'auth_required' }, /请先登录或授权/],
    [{ ok: true, records: [], pages: 0 }, /未查询到可识别的形态数据/],
  ]) {
    await page.evaluate(value => { globalThis.patternResponse = value }, response)
    await page.locator('#ftPatternRefresh').evaluate(el => el.click())
    await page.waitForFunction(text => new RegExp(text).test(document.body.firstElementChild.shadowRoot.querySelector('#ftPatternStatus').textContent), message.source)
    const upgrade = page.getByRole('link', { name: '前往 FtShare 购买或升级套餐' })
    assert.equal(await upgrade.count(), response.error === 'permission_denied' ? 1 : 0)
    if (response.error === 'permission_denied') {
      const url = new URL(await upgrade.getAttribute('href'))
      assert.equal(url.origin, 'https://ftai.chat')
      assert.equal(url.hash, '#pricing')
      assert.equal(url.searchParams.get('utm_source'), 'dsh_kline')
    }
  }
  await mount('pan', true, '000048.XSHE')
  await page.locator('#ftPatternToggle').evaluate(el => el.click())
  const windowPoints = () => page.evaluate(() => {
    const overlay = globalThis.chart.getOverlayById(globalThis.layerId)
    return globalThis.chart.convertToPixel(overlay.points, { paneId:'candle_pane' }).map(p=>p.x)
  })
  await page.waitForFunction(() => {
    const overlays = globalThis.chart.getDataList()
    return overlays.length && overlays[0].timestamp === Date.UTC(2026,1,12,2)
  })
  const before = await windowPoints()
  await page.locator('#chartZoomInBtn').evaluate(el => el.click())
  const zoomed = await windowPoints()
  assert.ok(zoomed[1]-zoomed[0] > before[1]-before[0])
  await page.evaluate(()=>globalThis.chart.scrollByDistance(40))
  assert.notEqual((await windowPoints())[0],zoomed[0])
  await page.evaluate(()=>globalThis.chart.scrollToDataIndex(0))
  await page.locator('.chart-wrap').dispatchEvent('wheel',{deltaX:-100})
  await page.waitForFunction(()=>globalThis.chart.getDataList().length > 90)
  assert.equal((await windowPoints()).length,2)
  assert.deepEqual(errors, [])
})
