// Runs in mountKlineView's lexical scope. Use the same overlay renderer and
// history buttons as the DSH chart, without inventing a DSH broker session.
const snapshots = new Map()
function ftaiLines() {
  return lastChartPayload.chartCommands.filter((c) => Object.hasOwn(DRAWING_EDIT_KINDS, c.type))
}
function ftaiCommit(lines, event) {
  const id = crypto.randomUUID()
  const candidate = {
    symbol: currentSymbol,
    interval: currentInterval,
    interval_value: sourceCandleIntervalValue,
    chartCommands: lines,
    drawing_history_event: event,
  }
  applyLiveDrawingCommands(candidate, id)
  confirmLiveDrawingApplication(id)
  return id
}
function ftaiHistory(direction) {
  const entry = drawingHistory()[direction].at(-1)
  const record = entry && snapshots.get(entry.session)
  if (!record || record.key !== drawingInteractionKey()) throw Error('当前图没有可用的绘图历史')
  const undo = direction === 'undo'
  if (JSON.stringify(ftaiLines()) !== JSON.stringify(undo ? record.after : record.before))
    throw Error('画线已变化，请先检查当前图')
  ftaiCommit(undo ? record.before : record.after, { direction, session: entry.session })
}
function ftaiPrice(p) {
  if (!Number.isFinite(p) || p <= 0) throw Error('请指定有效价格')
  return p
}
async function ftaiCommand(args) {
  const { action } = args
  let symbol = String(args.symbol || '')
    .trim()
    .toUpperCase()
    .replace(/\.SH$/, '.XSHG')
    .replace(/\.SZ$/, '.XSHE')
  if (!host.isConnected || window.__DSH_KLINE_DISPOSED__) throw Error('图表已经关闭')
  if (action === 'open') {
    if (!/^[A-Z0-9._-]{1,32}$/.test(symbol)) throw Error('请指定证券代码和交易所')
    setSecurityTab('chart')
    const ok = await openSymbol(symbol, symbol, {
      rangeKey: '1y',
      minuteStep: null,
      interval: 'day',
      refresh: true,
    })
    if (!ok) throw Error('日 K 加载失败，请查看右栏行情提示')
  }
  if (
    !currentCandles.length ||
    !lastChartPayload ||
    openingSymbol ||
    drawingInteraction.busy ||
    workbenchMutationActive
  )
    throw Error('请先打开日 K 并等待行情加载')
  if (symbol && symbol !== currentSymbol) throw Error('当前图标的与请求不一致：' + currentSymbol)
  setSecurityTab('chart')
  const key = drawingInteractionKey()
  const bar = currentCandles.at(-1)
  if (action === 'horizontal' || action === 'trend') {
    const before = ftaiLines()
    const base = {
      id: crypto.randomUUID(),
      label: String(args.label || '').slice(0, 32),
      color: 'info',
      interval: currentInterval,
    }
    let line
    if (action === 'horizontal') {
      line = { ...base, type: 'DRAW_HORIZONTAL_LINE', price: ftaiPrice(args.price ?? bar.close) }
    } else {
      const anchor = (offset, price) => {
        if (!Number.isInteger(offset) || offset < 0 || offset >= currentCandles.length)
          throw Error('趋势线端点超出当前图')
        const row = currentCandles.at(-1 - offset)
        return { time: row.time, price: ftaiPrice(price ?? row.close) }
      }
      const from = anchor(args.from ?? 10, args.startPrice),
        to = anchor(args.to ?? 0, args.endPrice)
      if (from.time >= to.time) throw Error('起点必须早于终点')
      line = { ...base, type: 'DRAW_AGENT_TREND_LINE', from, to }
    }
    const after = [...before, line]
    const id = ftaiCommit(after)
    snapshots.set(id, { before, after, key })
    if (snapshots.size > 800) snapshots.delete(snapshots.keys().next().value)
  } else if (action === 'undo' || action === 'redo') ftaiHistory(action)
  else if (!['inspect', 'open'].includes(action)) throw Error('未知图表操作')
  await new Promise((resolve) => window.requestAnimationFrame(() => window.requestAnimationFrame(resolve)))
  if (!host.isConnected || drawingInteractionKey() !== key) throw Error('当前图发生变化，请重新检查')
  const lines = ftaiLines()
  const overlays = lines.filter((c) => kchart.getOverlayById(c.id))
  return {
    action,
    symbol: currentSymbol,
    interval: currentInterval,
    bars: currentCandles.length,
    close: bar.close,
    visible:
      host.getBoundingClientRect().width > 0 &&
      host.getBoundingClientRect().height > 0 &&
      !globalThis.document.hidden,
    drawings: lines.length,
    overlays: overlays.length,
    latest: overlays.slice(-3),
  }
}
