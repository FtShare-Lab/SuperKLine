export declare const WATCHLIST_SERVICE = "superkline.watchlist.v1";
export interface WatchlistSharingConfig {
    /** Explicit local-owner opt-in. Installed in-process plugins are trusted code. */
    enabled?: boolean;
    /** Omit to share all groups; [] shares no groups. IDs and membership stay intact. */
    groupIds?: string[];
}
export interface WatchlistScope {
    kind: 'local_user' | 'configured_storage';
    id: string;
}
export interface SharedWatchlistGroup {
    id: string;
    name: string;
    order: number;
}
export interface SharedWatchlistItem {
    symbol: string;
    name: string;
    group_id: string;
    order: number;
}
interface Snapshot {
    scope: WatchlistScope;
    revision: number;
    updated_at: number;
    groups: SharedWatchlistGroup[];
    items: SharedWatchlistItem[];
}
export interface WatchlistFailure {
    ok: false;
    schema_version: 1;
    error: string;
    message: string;
    revision?: number;
}
export type WatchlistResult<T> = ({
    ok: true;
    schema_version: 1;
} & T) | WatchlistFailure;
export interface WatchlistItemsQuery {
    group_id?: string;
    limit?: number;
    cursor?: string;
}
export interface WatchlistCapabilities {
    provider: 'superkline';
    read: boolean;
    write: false;
    authorization: 'local_owner_opt_in_trusted_host_plugins';
    scope?: WatchlistScope;
    max_items: 200;
    max_page_size: 100;
    operations: readonly string[];
}
export interface WatchlistServiceV1 {
    capabilities(): Promise<WatchlistResult<WatchlistCapabilities>>;
    get_snapshot(): Promise<WatchlistResult<Snapshot>>;
    list_groups(): Promise<WatchlistResult<Omit<Snapshot, 'items'>>>;
    list_items(query?: WatchlistItemsQuery): Promise<WatchlistResult<Omit<Snapshot, 'groups'> & {
        total: number;
        has_more: boolean;
        next_cursor: string | null;
    }>>;
}
/** No filesystem or credential access in consumers. The injected transport stays private. */
export declare function createWatchlistService(read: () => Promise<unknown>, config?: WatchlistSharingConfig): {
    service: Readonly<WatchlistServiceV1>;
    dispose(): void;
};
export {};
