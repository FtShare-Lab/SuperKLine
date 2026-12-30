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
    openSymbol(symbol: string, name?: string): boolean;
}
type SymbolOpener = (symbol: string, name?: string) => unknown;
/** Ask the chart for `ownerId` to open a symbol, queueing until its bridge is ready. */
export declare function requestSymbolNavigation(ownerId: string, symbol: string, name?: string): boolean;
/**
 * Publish a conversation chart's opener and deliver any queued request.
 * @returns disposer that removes only this registration.
 */
export declare function registerSymbolNavigator(ownerId: string, opener: SymbolOpener): () => void;
/** Drop a queued request when the chart could not be opened. */
export declare function clearPendingSymbolNavigation(ownerId: string): void;
/** Drop every queued request and live opener when the plugin scope is disposed. */
export declare function disposeSymbolNavigation(): void;
export {};
