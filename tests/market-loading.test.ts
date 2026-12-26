import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'

const html = readFileSync(new URL('../view/kline.html', import.meta.url), 'utf8')
function source(start: string, end: string) {
  const i = html.indexOf(start), j = html.indexOf(end, i)
  assert.ok(i >= 0 && j > i)
  return html.slice(i, j)
}

function pulseFixture(callMarketTool: Function) {
  const panel = {innerHTML: ''}
  const context = {
    activeSecurityTab: 'market', marketPulseData: null as any, marketPulseLoading: false,
    marketPulseRequestId: 0, marketPulsePendingSections: new Set<string>(), callMarketTool,
    document: {getElementById: () => panel}, t: String, escapeHtml: String,
    dragonNetMarkup: () => ({}), marketLeaderboardMarkup: (rows: any[]) => rows[0].title,
    workspaceSourceFooter: () => '', renderMarketWorkspace() {}, reportSize() {}, syncMarketRefreshButton() {},
  }
  const api = runInNewContext(
    source('function renderDragonWorkspace()', 'function renderSecurityIntelligence()') +
    source('async function loadMarketPulse(', 'async function loadMarketBoardDetail(') +
    source('function scheduleMarketPulseLoad()', 'function colorFor(') +
    ';({loadMarketPulse, scheduleMarketPulseLoad, renderDragonWorkspace})', context)
  return {api, context, panel}
}

test('start boards immediately, skip hidden groups and finish the dragon tab when switched mid-flight', async () => {
  const groups: string[] = []
  let finish!: (result: any) => void
  const events = new Promise(resolve => { finish = resolve })
  const {api, context, panel} = pulseFixture((name: string, args: any) => {
    assert.equal(name, 'fetch_market_pulse')
    groups.push(args.sections.join(','))
    if (groups.length === 1) return {ok: true, market_pulse: {hot_sectors: [{title: 'A'}]},
      sections: {sectors: {state: 'available'}, events: {state: 'deferred'}}}
    return events
  })
  api.scheduleMarketPulseLoad()
  api.scheduleMarketPulseLoad()
  assert.deepEqual(groups, ['sectors,concepts'])
  await new Promise(resolve => setImmediate(resolve))
  assert.deepEqual(groups, ['sectors,concepts', 'events'])
  assert.deepEqual([...context.marketPulsePendingSections], ['events'])
  context.activeSecurityTab = 'dragon'
  api.renderDragonWorkspace()
  assert.match(panel.innerHTML, /dragonLoading/)
  finish({ok: true, market_pulse: {abnormal_trading: [{title: 'event row'}]},
    sections: {sectors: {state: 'deferred'}, events: {state: 'available'}}})
  await new Promise(resolve => setImmediate(resolve))
  assert.match(panel.innerHTML, /event row/)
  assert.equal(context.marketPulseLoading, false)
  assert.equal(context.marketPulseData.sections.sectors.state, 'available')
  assert.equal(context.marketPulseData.market_pulse.hot_sectors[0].title, 'A')
  assert.deepEqual(groups, ['sectors,concepts', 'events'])
})

test('missing access and empty events end the loading state without extra requests', async () => {
  for (const limited of [true, false]) {
    let calls = 0
    const {api, context, panel} = pulseFixture(() => {
      calls++
      return {ok: true, market_pulse: {}, sections: {sectors: {errors: limited ? [{code: 'rate_limited'}] : []}}}
    })
    context.activeSecurityTab = 'dragon'
    await api.loadMarketPulse()
    assert.equal(calls, limited ? 1 : 2)
    assert.equal(context.marketPulsePendingSections.size, 0)
    assert.match(panel.innerHTML, /dragonUnavailable/)
  }
})

test('manual market and dragon refresh leave the selected chart and company data untouched', async () => {
  for (const activeSecurityTab of ['market', 'dragon']) {
    const calls: string[] = []
    const state = {
      activeSecurityTab, currentSymbol: 'A', chartDataRefreshInFlight: false,
      renderMarketDataStatus() {}, renderMarketTicker() {}, setChartStatus() {}, t: String, window: {setTimeout() {}},
      loadMarketTicker() { calls.push('ticker') }, loadMarketPulse(refresh: boolean) { calls.push('pulse-' + refresh) },
      openSymbol() { assert.fail('hidden chart') }, loadSecurityWorkspace() { assert.fail('hidden company') },
    }
    const refresh = runInNewContext(source('async function refreshMarketData(', 'function syncMarketRefreshButton(') + ';refreshMarketData', state)
    await refresh()
    assert.deepEqual(calls, ['ticker', 'pulse-true'])
    assert.equal(state.chartDataRefreshInFlight, false)
  }
})

test('a successful final batch cannot mask a stale index from an earlier batch', async () => {
  const quotes = ['A','B'].map(symbol => ({symbol, close: 100, change_pct: 0}))
  let failed = true
  const state = {
    activeSecurityTab: 'market', marketTickerRefreshInFlight: false, marketTickerInitialized: false,
    marketTickerItems: quotes, marketTickerMissing: [], marketTickerPendingSymbols: new Set(),
    marketTickerStatus: '', marketTickerSource: '', marketTickerUpdatedAt: 0, marketTickerStale: false,
    MARKET_INDEX_SLOTS: quotes, MARKET_TICKER_BATCHES: [['A'], ['B']],
    renderMarketTicker() {}, renderMarketWorkspace() {},
    async callTool(_name: string, {symbols}: any) {
      if (failed && symbols[0] === 'A') throw Error('offline')
      return {items: quotes.filter(row => symbols.includes(row.symbol))}
    },
  }
  const load = runInNewContext(source('async function loadMarketTicker()', 'function startMarketTickerRefresh()') + ';loadMarketTicker', state)
  await load()
  assert.equal(state.marketTickerItems.length, 2)
  assert.equal(state.marketTickerStale, true)
  failed = false
  await load()
  assert.equal(state.marketTickerStale, false)
})
