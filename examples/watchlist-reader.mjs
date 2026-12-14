// Independent Cordis consumer: no provider files, private routes or credentials.
export const name = 'superkline-watchlist-reader-example'
export const inject = ['superkline.watchlist.v1']

export function apply(ctx) {
  const source = ctx['superkline.watchlist.v1']
  ctx.provide('example.superklineWatchlistReader', {
    async refresh(groupId) {
      const capabilities = await source.capabilities()
      if (!capabilities.ok) return capabilities
      if (capabilities.schema_version !== 1 || !capabilities.read) {
        return {ok:false,error:'watchlist_sharing_not_enabled',message:'请让本机用户启用所需分组的只读共享。'}
      }
      if (groupId === undefined) return source.get_snapshot()
      const items = []
      let cursor
      let revision
      do {
        const page = await source.list_items({group_id:groupId,limit:50,...(cursor?{cursor}:{})})
        if (!page.ok) return page // Discard partial rows; refresh from page 1 on conflict.
        revision = page.revision
        items.push(...page.items)
        cursor = page.next_cursor
      } while (cursor)
      return {ok:true,schema_version:1,revision,items}
    },
  })
}
