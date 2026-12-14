// Test-only adapter around an independently loaded public consumer plugin.
// Its command/results are isolated fixture files, never provider storage.
import assert from 'node:assert/strict'
import {readFile,writeFile} from 'node:fs/promises'
import {join} from 'node:path'

export async function prepareWatchlistConsumer(profile, project, scratch) {
  const command = join(scratch,'consumer-command.json')
  const result = join(scratch,'consumer-result.json')
  await writeFile(join(profile,'watchlist-reader-example.mjs'),await readFile(join(project,'examples/watchlist-reader.mjs')))
  await writeFile(join(profile,'watchlist-consumer-probe.mjs'),`
import {readFile,writeFile,rename} from 'node:fs/promises'
export const name='superkline-watchlist-consumer-probe'
export const inject=['superkline.watchlist.v1','example.superklineWatchlistReader']
export function apply(ctx) {
  const service=ctx['superkline.watchlist.v1'], reader=ctx['example.superklineWatchlistReader']
  let last, busy=false
  ctx.effect(()=>{
    const timer=setInterval(async()=>{
      if(busy)return
      busy=true
      try {
        const task=JSON.parse(await readFile(${JSON.stringify(command)},'utf8'))
        if(task.id===last)return
        const operations={capabilities:()=>service.capabilities(),snapshot:()=>service.get_snapshot(),
          groups:()=>service.list_groups(),items:()=>service.list_items(task.args),refresh:()=>reader.refresh(task.args?.group_id)}
        const data=await operations[task.operation]()
        await writeFile(${JSON.stringify(result+'.tmp')},JSON.stringify({id:task.id,data}))
        await rename(${JSON.stringify(result+'.tmp')},${JSON.stringify(result)})
        last=task.id
      }catch{}finally{busy=false}
    },40)
    return ()=>clearInterval(timer)
  },'test consumer commands')
}
`)
  const patch=join(profile,'cordis.patch.yml')
  let previous=''
  try{previous=await readFile(patch,'utf8')}catch(error){if(error.code!=='ENOENT')throw error}
  previous=previous.replace(/^[ \t]*\[\][ \t]*$/gm,'')
  await writeFile(patch,previous+`\n- id: dsh-kline-sidebar
  config:
    watchlistSharing:
      enabled: true
      groupIds: [default, long]
- insert:
    - id: watchlist-reader-example
      name: './watchlist-reader-example.mjs'
    - id: watchlist-consumer-probe
      name: './watchlist-consumer-probe.mjs'
`)
  let sequence=0
  return async function call(operation,args) {
    const id=++sequence
    await writeFile(command,JSON.stringify({id,operation,args}))
    const deadline=Date.now()+15000
    while(Date.now()<deadline) {
      try {
        const response=JSON.parse(await readFile(result,'utf8'))
        if(response.id===id)return response.data
      }catch{}
      await new Promise(done=>setTimeout(done,50))
    }
    throw Error('independent watchlist consumer did not respond')
  }
}

export async function exerciseWatchlistConsumer(call,post,origin,headers) {
  const caps=await call('capabilities')
  assert.equal(caps.ok,true)
  assert.equal(caps.schema_version,1)
  assert.equal(caps.read,true)
  assert.equal(caps.write,false)
  assert.equal(caps.scope.kind,'configured_storage')
  const seeded=await post('watchlist_save',{watchlist:{groups:[{id:'default',name:'Default'},
    {id:'long',name:'Long'},{id:'private',name:'Not shared'}],items:[
      {symbol:'600036.XSHG',name:'招商银行',groupId:'default'},
      {symbol:'600036.XSHG',name:'招商银行',groupId:'long'},
      {symbol:'600519.XSHG',name:'贵州茅台',groupId:'long'},
      {symbol:'000001.XSHE',name:'平安银行',groupId:'private'},
    ]}})
  assert.equal(seeded.ok,true)
  const shared=await call('refresh')
  assert.equal(shared.ok,true)
  assert.deepEqual(shared.groups.map(g=>g.id),['default','long'])
  assert.deepEqual(shared.items.map(item=>[item.symbol,item.group_id]),[
    ['600036.XSHG','default'],['600036.XSHG','long'],['600519.XSHG','long']])
  assert.equal(shared.revision,seeded.watchlist.revision)
  assert.ok(!JSON.stringify(shared).includes('private'))
  const first=await call('items',{group_id:'long',limit:1})
  assert.ok(first.ok && first.next_cursor)
  const second=await call('items',{group_id:'long',limit:1,cursor:first.next_cursor})
  assert.ok(second.ok && !second.has_more)
  assert.equal(second.items[0].symbol,'600519.XSHG')
  assert.equal((await call('items',{group_id:'private'})).error,'watchlist_permission_denied')
  assert.equal((await call('items',{plugin_id:'owner'})).error,'watchlist_invalid_request')
  const updated=await post('watchlist_save',{watchlist:{...seeded.watchlist,items:seeded.watchlist.items.slice(0,2)}})
  assert.equal(updated.ok,true)
  const conflict=await call('items',{group_id:'long',cursor:first.next_cursor})
  assert.equal(conflict.error,'watchlist_revision_conflict')
  assert.equal('items' in conflict,false)
  const refreshed=await call('refresh',{group_id:'long'})
  assert.ok(refreshed.ok && refreshed.items.length===1)
  assert.equal(refreshed.revision,updated.watchlist.revision)
  // The new private bridge must not become another browser/remote entry point.
  const exposed=await fetch(new URL('/dsh-kline/api/tools/watchlist_read_v1',origin),{
    method:'POST',headers:{...headers,'Content-Type':'application/json'},body:'{}'})
  assert.equal(exposed.status,404)
  const final=await post('watchlist_get',{})
  assert.deepEqual(final.watchlist,updated.watchlist,'consumer reads must not mutate the collection')
  console.log('PASS independent host plugin reads shared groups/snapshot/pages; grants, revision conflict, refresh and read-only boundaries verified')
  const current = await call('snapshot')
  const cursor = await call('items',{limit:1})
  assert.ok(cursor.ok && cursor.next_cursor)
  return {snapshot:current,cursor:cursor.next_cursor,state:final.watchlist}
}
