/**
 * Optional cross-plugin symbol navigation for the regular right-sidebar chart.
 *
 * A host plugin calls `klineNavigation.openSymbol(symbol, name)`. The request
 * is remembered until the chart for that conversation is mounted and ready,
 * then handed to the chart's own `openSymbol` bridge.
 */

export interface KlineNavigationService {
  openSymbol(symbol: string, name?: string): boolean
}

type SymbolOpener = (symbol: string, name?: string) => unknown
interface PendingSymbol {
  readonly symbol: string
  readonly name?: string
}

const openers = new Map<string, SymbolOpener>()
const pending = new Map<string, PendingSymbol>()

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
    pending.set(ownerId, request)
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
    pending.delete(ownerId)
    Promise.resolve(opener(queued.symbol, queued.name)).catch(() => {})
  }
  return () => {
    if (openers.get(ownerId) === opener) openers.delete(ownerId)
  }
}

/** Drop a queued request when the chart could not be opened. */
export function clearPendingSymbolNavigation(ownerId: string): void {
  pending.delete(ownerId)
}
