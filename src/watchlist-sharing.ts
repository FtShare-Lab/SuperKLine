import { createHash, createHmac, randomBytes, timingSafeEqual } from 'node:crypto'

export const WATCHLIST_SERVICE = 'superkline.watchlist.v1'
export interface WatchlistSharingConfig {
  /** Explicit local-owner opt-in. Installed in-process plugins are trusted code. */
  enabled?: boolean
  /** Omit to share all groups; [] shares no groups. IDs and membership stay intact. */
  groupIds?: string[]
}
export interface WatchlistScope { kind: 'local_user' | 'configured_storage'; id: string }
export interface SharedWatchlistGroup { id: string; name: string; order: number }
export interface SharedWatchlistItem { symbol: string; name: string; group_id: string; order: number }
interface Snapshot {
  scope: WatchlistScope
  revision: number
  updated_at: number
  groups: SharedWatchlistGroup[]
  items: SharedWatchlistItem[]
}
export interface WatchlistFailure {
  ok: false
  schema_version: 1
  error: string
  message: string
  revision?: number
}
export type WatchlistResult<T> = ({ok: true; schema_version: 1} & T) | WatchlistFailure
export interface WatchlistItemsQuery { group_id?: string; limit?: number; cursor?: string }
export interface WatchlistCapabilities {
  provider: 'superkline'
  read: boolean
  write: false
  authorization: 'local_owner_opt_in_trusted_host_plugins'
  scope?: WatchlistScope
  max_items: 200
  max_page_size: 100
  operations: readonly string[]
}
export interface WatchlistServiceV1 {
  capabilities(): Promise<WatchlistResult<WatchlistCapabilities>>
  get_snapshot(): Promise<WatchlistResult<Snapshot>>
  list_groups(): Promise<WatchlistResult<Omit<Snapshot,'items'>>>
  list_items(query?: WatchlistItemsQuery): Promise<WatchlistResult<Omit<Snapshot,'groups'> & {
    total: number; has_more: boolean; next_cursor: string | null
  }>>
}
const messages: Record<string,string> = {
  watchlist_permission_denied:'本机用户尚未允许此范围的只读自选共享，请在宿主插件配置中开启或调整分组。',
  watchlist_service_unavailable:'自选共享服务已停止，请等待插件重新启用并重新读取。',
  watchlist_backend_unavailable:'自选服务尚未就绪，请检查插件运行环境后重试。',
  watchlist_storage_unreadable:'无法读取自选，请检查原插件的存储权限。',
  watchlist_storage_invalid:'自选存储格式无效，请在原插件中检查或恢复；未改动文件。',
  watchlist_schema_unsupported:'自选存储版本不受支持，请更新插件后重试。',
  watchlist_invalid_response:'自选服务返回格式无效，请检查插件版本。',
  watchlist_invalid_request:'请求参数无效，请使用 v1 契约中的 group_id、limit、cursor。',
  watchlist_group_not_found:'自选分组已不存在，请重新读取分组列表。',
  watchlist_cursor_invalid:'分页引用无效或服务已重启，请从第一页重新读取。',
  watchlist_revision_conflict:'自选已发生变化，请从第一页重新读取，避免漏项或重复。',
  watchlist_configuration_invalid:'自选共享配置无效，请由本机用户检查 enabled 和 groupIds。',
}
const failure = (error: string, revision?: number): WatchlistFailure => ({ok:false,schema_version:1,error,
  message:messages[error] || messages.watchlist_backend_unavailable,...(revision === undefined ? {} : {revision})})
const characters = (value: string) => Array.from(value).length
const hash = (value: unknown) => createHash('sha256').update(JSON.stringify(value)).digest('hex')
const record = (value: unknown): value is Record<string,unknown> => !!value && typeof value === 'object' && !Array.isArray(value)
const integer = (value: unknown): value is number => Number.isSafeInteger(value) && (value as number) >= 0

/** No filesystem or credential access in consumers. The injected transport stays private. */
export function createWatchlistService(read: () => Promise<unknown>, config: WatchlistSharingConfig = {}) {
  let active = true
  const key = randomBytes(32)
  const validConfig = record(config) && (config.enabled === undefined || typeof config.enabled === 'boolean') &&
    (config.groupIds === undefined || Array.isArray(config.groupIds) && config.groupIds.length <= 12 &&
      config.groupIds.every(id => typeof id === 'string' && !!id.trim() && characters(id) <= 48))
  const enabled = validConfig && config.enabled === true
  const allowed = validConfig && Array.isArray(config.groupIds) ? new Set<string>(config.groupIds) : undefined
  const denied = () => !active ? failure('watchlist_service_unavailable') : !validConfig ? failure('watchlist_configuration_invalid')
    : !enabled ? failure('watchlist_permission_denied') : undefined
  async function snapshot(): Promise<WatchlistResult<Snapshot>> {
    const blocked = denied()
    if (blocked) return blocked
    let raw: unknown
    try { raw = await read() } catch { return failure('watchlist_backend_unavailable') }
    // A revoked/disposed service cannot leak the reply to a read already in flight.
    const revoked = denied()
    if (revoked) return revoked
    if (record(raw) && raw.ok === false && typeof raw.error === 'string' &&
        ['watchlist_storage_unreadable','watchlist_storage_invalid','watchlist_schema_unsupported'].includes(raw.error)) return failure(raw.error)
    if (!record(raw) || raw.ok !== true || raw.schema_version !== 1 || !record(raw.scope) ||
        !['local_user','configured_storage'].includes(String(raw.scope.kind)) || typeof raw.scope.id !== 'string' ||
        !/^[a-f0-9]{32}$/.test(raw.scope.id) || !record(raw.watchlist)) return failure('watchlist_invalid_response')
    const state = raw.watchlist
    if (state.version !== 1 || !integer(state.revision) || !integer(state.updated_at) || !Array.isArray(state.groups) || state.groups.length > 12 ||
        !Array.isArray(state.items) || state.items.length > 200) return failure('watchlist_invalid_response')
    const groups: SharedWatchlistGroup[] = []
    const ids = new Set<string>()
    for (const [order,group] of state.groups.entries()) {
      if (!record(group) || typeof group.id !== 'string' || !group.id || characters(group.id) > 48 || ids.has(group.id) ||
          typeof group.name !== 'string' || !group.name || characters(group.name) > 24) return failure('watchlist_invalid_response')
      ids.add(group.id)
      if (!allowed || allowed.has(group.id)) groups.push({id:group.id,name:group.name,order})
    }
    const items: SharedWatchlistItem[] = []
    const memberships = new Set<string>()
    for (const [order,item] of state.items.entries()) {
      if (!record(item) || typeof item.symbol !== 'string' || !item.symbol || item.symbol.length > 64 ||
          typeof item.name !== 'string' || characters(item.name) > 80 || typeof item.groupId !== 'string' || !ids.has(item.groupId)) return failure('watchlist_invalid_response')
      const identity = JSON.stringify([item.symbol,item.groupId])
      if (memberships.has(identity)) return failure('watchlist_invalid_response')
      memberships.add(identity)
      if (!allowed || allowed.has(item.groupId)) items.push({symbol:item.symbol,name:item.name,group_id:item.groupId,order})
    }
    return {ok:true,schema_version:1,scope:{kind:raw.scope.kind as WatchlistScope['kind'],id:raw.scope.id},
      revision:state.revision,updated_at:state.updated_at,groups,items}
  }
  function cursorFor(fingerprint: string, group: string | null, offset: number) {
    const body = Buffer.from(JSON.stringify({v:1,fingerprint,group,offset})).toString('base64url')
    return body+'.'+createHmac('sha256',key).update(body).digest('base64url')
  }
  const service: WatchlistServiceV1 = {
    async capabilities() {
      if (!active) return failure('watchlist_service_unavailable')
      if (!validConfig) return failure('watchlist_configuration_invalid')
      const capabilities: WatchlistCapabilities = {provider:'superkline',read:enabled,write:false,
        authorization:'local_owner_opt_in_trusted_host_plugins',max_items:200,max_page_size:100,
        operations:['capabilities','list_groups','list_items','get_snapshot']}
      if (!enabled) return {ok:true,schema_version:1,...capabilities}
      const state = await snapshot()
      return state.ok ? {ok:true,schema_version:1,...capabilities,scope:state.scope} : state
    },
    get_snapshot: snapshot,
    async list_groups() {
      const state = await snapshot()
      if (!state.ok) return state
      const {items,...result} = state
      return result
    },
    async list_items(query = {}) {
      const blocked = denied()
      if (blocked) return blocked
      if (!record(query) || Object.keys(query).some(key => !['group_id','limit','cursor'].includes(key)) ||
          query.group_id !== undefined && (typeof query.group_id !== 'string' || !query.group_id || characters(query.group_id) > 48) ||
          query.limit !== undefined && (!integer(query.limit) || query.limit < 1 || query.limit > 100) ||
          query.cursor !== undefined && (typeof query.cursor !== 'string' || !query.cursor || query.cursor.length > 1024)) return failure('watchlist_invalid_request')
      const group = query.group_id ?? null
      if (group !== null && allowed && !allowed.has(group)) return failure('watchlist_permission_denied')
      const state = await snapshot()
      if (!state.ok) return state
      if (group !== null && !state.groups.some(item => item.id === group)) return failure('watchlist_group_not_found')
      const fingerprint = hash(state)
      let offset = 0
      if (query.cursor) {
        try {
          const parts = query.cursor.split('.')
          if (parts.length !== 2) throw Error()
          const expected = createHmac('sha256',key).update(parts[0]).digest()
          const supplied = Buffer.from(parts[1],'base64url')
          if (expected.length !== supplied.length || !timingSafeEqual(expected,supplied)) throw Error()
          const cursor = JSON.parse(Buffer.from(parts[0],'base64url').toString('utf8'))
          if (!record(cursor) || cursor.v !== 1 || cursor.group !== group || !integer(cursor.offset) || typeof cursor.fingerprint !== 'string') throw Error()
          if (cursor.fingerprint !== fingerprint) return failure('watchlist_revision_conflict',state.revision)
          offset = cursor.offset
        } catch { return failure('watchlist_cursor_invalid') }
      }
      const all = group === null ? state.items : state.items.filter(item => item.group_id === group)
      if (offset > all.length) return failure('watchlist_cursor_invalid')
      const items = all.slice(offset,offset+(query.limit ?? 50))
      const next = offset+items.length
      return {ok:true,schema_version:1,scope:state.scope,revision:state.revision,updated_at:state.updated_at,
        items,total:all.length,has_more:next<all.length,next_cursor:next<all.length?cursorFor(fingerprint,group,next):null}
    },
  }
  return {service:Object.freeze(service),dispose() {active=false;key.fill(0)}}
}
