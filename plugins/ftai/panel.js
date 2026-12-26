function showFtaiFirstChart() {
  const button = document.createElement('button')
  button.id = 'ftaiFirstChart'
  button.type = 'button'
  button.className = 'btn primary'
  button.dataset.i18n = 'firstChart'
  button.textContent = t('firstChart')
  Object.assign(button.style, { position: 'absolute', top: '40%', left: '50%', transform: 'translate(-50%, -50%)', zIndex: '10' })
  button.addEventListener('click', async () => {
    if (openingSymbol) return
    button.disabled = true
    try {
      await ftaiCommand({ action: 'open', symbol: '000001.XSHG' })
    } catch (error) {
      setChartStatus(error.message)
    } finally {
      button.disabled = false
    }
  })
  document.getElementById('chartStatus').before(button)
}

// Runs in mountKlineView's lexical scope. Use the same overlay renderer and
// history buttons as the DSH chart, without inventing a DSH broker session.
// Only store the added line for each edit, not a quadratic list of all
// before/after snapshots. History is bound to the exact candles and provider.
const snapshots = new Map()
let restoredKey
function ftaiHistorySnapshot(next) {
  if (!lastChartPayload || !currentCandles.length || next.symbol !== currentSymbol) return
  const key = drawingInteractionKey()
  const history = drawingInteraction.histories.get(key)
  if (!history) return ftaiCheckpoint?.key === key ? ftaiCheckpoint : undefined
  const rows = (stack) => stack.map((entry) => snapshots.get(entry.session)?.after.at(-1))
  return { key, undo: rows(history.undo), redo: rows(history.redo) }
}
function ftaiResumeHistory() {
  if (restored && lastChartPayload && currentCandles.length) restoredKey = drawingInteractionKey()
  const saved = ftaiCheckpoint
  ftaiCheckpoint = undefined
  if (!saved || !lastChartPayload || !currentCandles.length || saved.key !== drawingInteractionKey()) return
  if (
    ![saved.undo, saved.redo].every(
      (stack) =>
        Array.isArray(stack) &&
        stack.length <= 40 &&
        stack.every((c) => c?.id && ['DRAW_HORIZONTAL_LINE', 'DRAW_AGENT_TREND_LINE'].includes(c.type)),
    )
  )
    return
  const current = ftaiLines()
  if (saved.undo.length && JSON.stringify(current.slice(-saved.undo.length)) !== JSON.stringify(saved.undo))
    return
  const history = drawingHistory()
  if (history.undo.length || history.redo.length) return
  const entry = (before, line) => {
    const session = crypto.randomUUID(),
      after = [...before, line]
    snapshots.set(session, { before, after, key: saved.key })
    return { session, targets: drawingChangeTargets(before, after) }
  }
  let lines = current.slice(0, current.length - saved.undo.length)
  for (const line of saved.undo) {
    history.undo.push(entry(lines, line))
    lines = [...lines, line]
  }
  for (const line of [...saved.redo].reverse()) {
    history.redo.unshift(entry(lines, line))
    lines = [...lines, line]
  }
  renderDrawingInteraction()
}
function ftaiSaveHistory() {
  window.__DSH_KLINE_SAVE_VIEW__?.({ ...lastChartPayload, local_render: false, indicators_explicit: false })
}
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
  if (!record || record.key !== drawingInteractionKey())
    throw chartError('history_empty', direction === 'undo' ? '没有可撤销的操作' : '没有可重做的操作')
  const undo = direction === 'undo'
  if (JSON.stringify(ftaiLines()) !== JSON.stringify(undo ? record.after : record.before))
    throw chartError('chart_changed', '画线已变化，请先检查当前图')
  ftaiCommit(undo ? record.before : record.after, { direction, session: entry.session })
  ftaiSaveHistory()
}
function chartError(code, message) {
  return Object.assign(new Error(message), { code })
}
function nextDrawingLabel(action, lines) {
  const prefix = action === 'trend' ? '趋势线 ' : '水平线 '
  let highest = 0
  for (const line of lines) {
    const label = String(line.label || '')
    if (!label.startsWith(prefix)) continue
    const n = Number(label.slice(prefix.length))
    if (Number.isSafeInteger(n)) highest = Math.max(highest, n)
  }
  return prefix + (highest + 1)
}
function ftaiPrice(p) {
  if (!Number.isFinite(p) || p <= 0) throw chartError('invalid_argument', '请指定有效价格')
  return p
}
async function ftaiCommand(args, entry = 'host') {
  const { action } = args
  const raw = String(args.symbol ?? '')
    .trim()
    .toUpperCase()
  if (raw && !/^[A-Z0-9._-]{1,32}$/.test(raw)) throw chartError('invalid_argument', '请使用证券代码，例如 600519.XSHG')
  // A bare numeric code can be ambiguous. Do not silently choose between
  // the Shanghai Composite index and Shenzhen-listed Ping An Bank.
  if (/^\d{6}$/.test(raw) && !/^[56]/.test(raw))
    throw chartError('invalid_argument', '请注明交易所，例如 000001.SH、000001.SZ 或 430047.BJ')
  const symbol = /^5\d{5}$/.test(raw) ? raw + '.XSHG' : normalizeSymbolInput(raw)
  if (!host.isConnected || window.__DSH_KLINE_DISPOSED__) throw chartError('panel_unavailable', '图表已经关闭')
  if (action === 'open') {
    if (!/^[A-Z0-9._-]{1,32}$/.test(symbol)) throw chartError('invalid_argument', '请指定证券代码和交易所')
    window.__DSH_KLINE_USAGE__?.count('chart_attempt', 'open_' + entry)
    setSecurityTab('chart')
    const hasWindow = ['start_date','end_date','start_time','end_time'].some(k => args[k] !== undefined)
    const displayWindow = hasWindow ? normalizeCustomWindow(args) : null
    if (hasWindow && (!displayWindow || (!args.interval_value && (args.start_time || args.end_time)) || !customWindowBounds(displayWindow, Boolean(args.interval_value))))
      throw chartError('invalid_argument', '请检查起止日期、时间和分钟周期')
    const ok = await openSymbol(symbol, symbol, {
      rangeKey: displayWindow ? 'custom' : args.interval_value ? '5d' : '1y',
      displayWindow,
      minuteStep: args.interval_value ?? null,
      interval: 'day',
      refresh: true,
    })
    if (!ok) {
      const message = document.querySelector('#errorBox .err-message')?.textContent || ''
      window.__DSH_KLINE_USAGE__?.count('chart_failed')
      const detail = /超时|timeout|timed out/i.test(message)
        ? '请求超时，请稍后重试'
        : /无法连接|网络|network|connection/i.test(message)
          ? '无法连接行情服务'
          : /权限|额度|登录|授权|access|quota/i.test(message)
            ? '请检查 FtShare 授权、权限与额度'
            : /无数据|没有可用|未返回|不足|no data|empty|not found|invalid symbol|不存在/i.test(message)
              ? '未取得足够行情，请检查代码和交易所'
              : '未加载，请核对代码、交易所及右栏行情提示'
      throw chartError('market_data_unavailable', symbol + '：' + detail)
    }
    restoredKey = undefined
  }
  if (
    !currentCandles.length ||
    !lastChartPayload ||
    openingSymbol ||
    drawingInteraction.busy ||
    workbenchMutationActive
  )
    throw chartError('chart_not_ready', '请先打开日 K 并等待行情加载')
  if (symbol && symbol !== currentSymbol) throw chartError('symbol_mismatch', '当前标的与请求不一致：' + currentSymbol)
  setSecurityTab('chart')
  const key = drawingInteractionKey()
  const bar = currentCandles.at(-1)
  if (action === 'horizontal' || action === 'trend') {
    const before = ftaiLines()
    const base = {
      id: crypto.randomUUID(),
      label:
        String(args.label || '')
          .trim()
          .slice(0, 32) || nextDrawingLabel(action, before),
      color: allowedLevelColor(args.color),
      interval: currentInterval,
    }
    let line
    if (action === 'horizontal') {
      line = { ...base, type: 'DRAW_HORIZONTAL_LINE', price: ftaiPrice(args.price ?? bar.close) }
    } else {
      const anchor = (offset, price) => {
        if (!Number.isInteger(offset) || offset < 0 || offset >= currentCandles.length)
          throw chartError('invalid_argument', '趋势线端点超出当前图')
        const row = currentCandles.at(-1 - offset)
        return { time: row.time, price: ftaiPrice(price ?? row.close) }
      }
      const from = anchor(args.from ?? 10, args.startPrice),
        to = anchor(args.to ?? 0, args.endPrice)
      if (from.time >= to.time) throw chartError('invalid_argument', '起点必须早于终点')
      line = { ...base, type: 'DRAW_AGENT_TREND_LINE', from, to }
    }
    const after = [...before, line]
    const id = ftaiCommit(after)
    snapshots.set(id, { before, after, key })
    ftaiSaveHistory()
    if (snapshots.size > 800) snapshots.delete(snapshots.keys().next().value)
  } else if (action === 'undo' || action === 'redo') ftaiHistory(action)
  else if (!['inspect', 'open'].includes(action)) throw chartError('invalid_argument', '未知图表操作')
  // Background tabs can suspend animation frames indefinitely.
  const frameReady = await new Promise((resolve) => {
    let frame
    const timer = window.setTimeout(() => {
      window.cancelAnimationFrame(frame)
      resolve(false)
    }, 1500)
    frame = window.requestAnimationFrame(() => {
      frame = window.requestAnimationFrame(() => {
        window.clearTimeout(timer)
        resolve(true)
      })
    })
  })
  if (!host.isConnected || drawingInteractionKey() !== key) throw chartError('chart_changed', '当前图发生变化，请重新检查')
  const lines = ftaiLines()
  const overlays = lines.filter((c) => kchart.getOverlayById(c.id))
  if (action === 'open' && frameReady) window.__DSH_KLINE_USAGE__?.visible(entry, symbol)
  if (['horizontal', 'trend'].includes(action) && overlays.includes(lines.at(-1)))
    window.__DSH_KLINE_USAGE__?.count('draw_ftai')
  const timeZone = lastChartPayload.exchange_timezone || exchangeTimezone || 'UTC'
  const endpoint = (point) => ({ ...point, iso: new Date(point.time * 1000).toISOString() })
  const describe = (line) => line.type === 'DRAW_AGENT_TREND_LINE'
    ? { ...line, from: endpoint(line.from), to: endpoint(line.to) }
    : line
  const latest = overlays.slice(-3).map(describe)
  const page = {}
  if (action === 'inspect' && (args.offset !== undefined || args.limit !== undefined)) {
    const offset = args.offset ?? 0
    const items = lines.slice(offset, offset + (args.limit ?? 20)).map(describe)
    const end = offset + items.length
    Object.assign(page, { items, nextOffset: end < lines.length ? end : null })
  }
  return {
    action,
    timeZone,
    isoTimeZone: 'UTC',
    restoredFromCache: key === restoredKey,
    symbol: currentSymbol,
    interval: currentInterval,
    interval_value: sourceCandleIntervalValue,
    display_window: activeCustomWindow(),
    bars: currentCandles.length,
    close: bar.close,
    visible:
      frameReady &&
      host.getBoundingClientRect().width > 0 &&
      host.getBoundingClientRect().height > 0 &&
      !globalThis.document.hidden,
    drawings: lines.length,
    overlays: overlays.length,
    total: lines.length,
    truncated: lines.length > latest.length,
    latestTruncated: lines.length > latest.length,
    latest,
    ...page,
  }
}
