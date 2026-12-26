// The shared view already saves its confirmed chart. An FtAi relaunch uses
// a fresh renderer ID, so match the conversation rather than the renderer.
// Never hydrate a blank/new conversation or an unconfirmed chart.
let ftaiCheckpoint
if (
  dependencies.resumeSession &&
  dependencies.conversationId?.startsWith('ftai:') &&
  payload?.workspace_mode === 'launcher'
) {
  try {
    const saved = JSON.parse(globalThis.localStorage.getItem(viewKey) || 'null')
    const chart = saved?.payload
    const rows = chart?.chartCommands?.find((c) => c.type === 'SET_CANDLES')?.rows
    if (
      chart?.symbol &&
      chart.workspace_mode !== 'launcher' &&
      !chart.view_source_guard &&
      !chart.drawing_guard &&
      !chart._live_application_pending &&
      !chart.drawing_only &&
      Array.isArray(rows) &&
      rows.length &&
      rows.every((r) => Number.isFinite(r.time) && Number.isFinite(r.close))
    ) {
      payload = chart
      restored = true
      ftaiCheckpoint = saved.history
    }
  } catch {
    /* Missing or invalid storage leaves a fresh launcher. */
  }
}
