/**
 * Optional cross-plugin symbol navigation for the regular right-sidebar chart.
 *
 * A host plugin calls `klineNavigation.openSymbol(symbol, name)`. The request
 * is remembered until the chart for that conversation is mounted and ready,
 * then handed to the chart's own `openSymbol` bridge.
 */

export interface KlineNavigationService {
  /**
   * Reveal the native chart and select a symbol.
   * Returns true when the host accepted the tab open (the chart then opens
   * immediately or after it becomes ready). Asynchronous chart errors are
   * surfaced by the chart itself, not by this boolean.
   */
  openSymbol(symbol: string, name?: string): boolean
}

type SymbolOpener = (symbol: string, name?: string) => unknown
interface PendingSymbol {
  readonly symbol: string
  readonly name?: string
}

const openers = new Map<string, SymbolOpener>()
const pending = new Map<string, { request: PendingSymbol; timer: ReturnType<typeof setTimeout> }>()
/** Queued navigation only applies to a tab that is still being opened. */
const PENDING_TTL_MS = 15_000

function normalize(symbol: string, name?: string): PendingSymbol | undefined {
  const cleanSymbol = String(symbol ?? '').trim()
  if (cleanSymbol === '') return undefined
  const cleanName = typeof name === 'string' && name.trim() !== '' ? name.trim() : undefined
  return cleanName === undefined ? { symbol: cleanSymbol } : { symbol: cleanSymbol, name: cleanName }
}

/** Ask the chart for `ownerId` to open a symbol, queueing until its bridge is ready. */
export function requestSymbolNavigation(ownerId: string, symbol: string, name?: string): boolean {
  const request = normalize(symbol, name)
  if (ownerId === '' || request === undefined) return false
  const opener = openers.get(ownerId)
  if (opener === undefined) {
    clearPendingSymbolNavigation(ownerId)
    const timer = setTimeout(() => {
      if (pending.get(ownerId)?.timer === timer) pending.delete(ownerId)
    }, PENDING_TTL_MS)
    pending.set(ownerId, { request, timer })
    return true
  }
  Promise.resolve(opener(request.symbol, request.name)).catch(() => {})
  return true
}

/**
 * Publish a conversation chart's opener and deliver any queued request.
 * @returns disposer that removes only this registration.
 */
export function registerSymbolNavigator(ownerId: string, opener: SymbolOpener): () => void {
  openers.set(ownerId, opener)
  const queued = pending.get(ownerId)
  if (queued !== undefined) {
    clearPendingSymbolNavigation(ownerId)
    Promise.resolve(opener(queued.request.symbol, queued.request.name)).catch(() => {})
  }
  return () => {
    if (openers.get(ownerId) === opener) openers.delete(ownerId)
  }
}

/** Drop a queued request when the chart could not be opened. */
export function clearPendingSymbolNavigation(ownerId: string): void {
  const queued = pending.get(ownerId)
  if (queued === undefined) return
  clearTimeout(queued.timer)
  pending.delete(ownerId)
}

/** Drop every queued request and live opener when the plugin scope is disposed. */
export function disposeSymbolNavigation(): void {
  for (const queued of pending.values()) clearTimeout(queued.timer)
  pending.clear()
  openers.clear()
}
