import test from 'node:test'
import assert from 'node:assert/strict'
import {createWatchlistService} from '../src/watchlist-sharing.ts'

function sample() {
  return {ok:true,schema_version:1,scope:{kind:'configured_storage',id:'a'.repeat(32)},watchlist:{version:1,revision:3,updated_at:1700000000000,
    groups:[{id:'default',name:'Default'},{id:'long',name:'Long term'}],items:[
      {symbol:'600036.XSHG',name:'招商银行',groupId:'default'},
      {symbol:'600036.XSHG',name:'招商银行',groupId:'long'},
      {symbol:'600519.XSHG',name:'贵州茅台',groupId:'long'},
    ]}}
}
test('sharing requires explicit local-owner opt-in and does not probe storage while disabled',async()=>{
  let calls=0
  const {service}=createWatchlistService(async()=>{calls++;return sample()})
  const caps=await service.capabilities()
  assert.equal(caps.ok && caps.read,false)
  assert.equal(caps.ok && caps.write,false)
  for (const result of [await service.get_snapshot(),await service.list_groups(),await service.list_items()]) {
    assert.equal(!result.ok && result.error,'watchlist_permission_denied')
    assert.equal('items' in result,false)
  }
  assert.equal(calls,0)
  assert.deepEqual(Object.keys(service).sort(),['capabilities','get_snapshot','list_groups','list_items'].sort())
})
test('snapshots preserve group membership and order, expose no paths or arbitrary backend fields',async()=>{
  const data={...sample(),private_path:'/private/example',service_token:'do-not-expose'}
  const {service}=createWatchlistService(async()=>data,{enabled:true})
  const state=await service.get_snapshot()
  assert.ok(state.ok)
  assert.deepEqual(state.items.map(item=>[item.symbol,item.group_id,item.order]),[
    ['600036.XSHG','default',0],['600036.XSHG','long',1],['600519.XSHG','long',2]])
  assert.equal(JSON.stringify(state).includes('do-not-expose'),false)
  assert.equal(JSON.stringify(state).includes('/private/'),false)
  const groups=await service.list_groups()
  assert.ok(groups.ok)
  assert.equal('items' in groups,false)
  assert.deepEqual(groups.groups.map(group=>group.order),[0,1])
})
test('owner group grants constrain every read; empty grant is different from all groups',async()=>{
  for(const groupIds of [[],['long']]) {
    const {service}=createWatchlistService(async()=>sample(),{enabled:true,groupIds})
    const result=await service.get_snapshot()
    assert.ok(result.ok)
    assert.deepEqual(result.groups.map(g=>g.id),groupIds)
    assert.equal(result.items.length,groupIds.length?2:0)
    const denied=await service.list_items({group_id:'default'})
    assert.equal(!denied.ok && denied.error,'watchlist_permission_denied')
    const forged=await service.list_items({plugin_id:'owner'} as never)
    assert.equal(!forged.ok && forged.error,'watchlist_invalid_request')
  }
})
test('pagination is bounded, signed, query-bound and invalidated by source revision changes',async()=>{
  const data=sample()
  const {service}=createWatchlistService(async()=>data,{enabled:true})
  const first=await service.list_items({group_id:'long',limit:1})
  assert.ok(first.ok && first.has_more && first.next_cursor)
  const second=await service.list_items({group_id:'long',limit:1,cursor:first.next_cursor})
  assert.ok(second.ok)
  assert.equal(second.items[0].symbol,'600519.XSHG')
  assert.equal(second.has_more,false)
  const changedQuery=await service.list_items({cursor:first.next_cursor})
  assert.equal(!changedQuery.ok && changedQuery.error,'watchlist_cursor_invalid')
  const forged=await service.list_items({group_id:'long',cursor:'x'+first.next_cursor})
  assert.equal(!forged.ok && forged.error,'watchlist_cursor_invalid')
  data.watchlist.revision++
  const stale=await service.list_items({group_id:'long',cursor:first.next_cursor})
  assert.equal(!stale.ok && stale.error,'watchlist_revision_conflict')
  assert.equal('items' in stale,false)
})
test('same revision with changed content also invalidates a page, and a restart invalidates its cursor',async()=>{
  const data=sample()
  const current=createWatchlistService(async()=>data,{enabled:true})
  const first=await current.service.list_items({limit:1})
  assert.ok(first.ok && first.next_cursor)
  data.watchlist.items[0].name='Changed'
  const stale=await current.service.list_items({cursor:first.next_cursor})
  assert.equal(!stale.ok && stale.error,'watchlist_revision_conflict')
  const restarted=createWatchlistService(async()=>data,{enabled:true})
  const result=await restarted.service.list_items({cursor:first.next_cursor})
  assert.equal(!result.ok && result.error,'watchlist_cursor_invalid')
})
test('revocation rejects both an old handle and an in-flight read without leaking rows',async()=>{
  let resolve!:(value:unknown)=>void
  const pending=new Promise(done=>{resolve=done})
  const {service,dispose}=createWatchlistService(()=>pending,{enabled:true})
  const read=service.get_snapshot()
  dispose()
  resolve(sample())
  for(const result of [await read,await service.capabilities(),await service.list_items()]) {
    assert.equal(!result.ok && result.error,'watchlist_service_unavailable')
    assert.equal('items' in result,false)
  }
})
test('corruption, permission errors, not-ready services and invalid requests never become empty watchlists',async()=>{
  for(const error of ['watchlist_storage_invalid','watchlist_storage_unreadable','watchlist_schema_unsupported']) {
    const {service}=createWatchlistService(async()=>({ok:false,error,message:'private-path-or-credential'}),{enabled:true})
    const result=await service.get_snapshot()
    assert.equal(!result.ok && result.error,error)
    assert.equal(JSON.stringify(result).includes('private-path'),false)
  }
  const failed=createWatchlistService(async()=>{throw Error('private exception')},{enabled:true})
  assert.equal((await failed.service.get_snapshot()).ok,false)
  const {service}=createWatchlistService(async()=>sample(),{enabled:true})
  for(const query of [{limit:0},{limit:101},{limit:1.1},{cursor:''},{group_id:''},null,{write:true}]) {
    const result=await service.list_items(query as never)
    assert.equal(!result.ok && result.error,'watchlist_invalid_request')
  }
  const missing=await service.list_items({group_id:'gone'})
  assert.equal(!missing.ok && missing.error,'watchlist_group_not_found')
})
test('invalid owner configuration and malformed backend replies fail closed',async()=>{
  for(const config of [null,{enabled:'yes'},{enabled:true,groupIds:'all'}]) {
    const {service}=createWatchlistService(async()=>sample(),config as never)
    const result=await service.get_snapshot()
    assert.equal(!result.ok && result.error,'watchlist_configuration_invalid')
  }
  for(const value of [{ok:true,watchlist:sample().watchlist},{...sample(),scope:{kind:'profile',id:'/private/path'}}]) {
    const {service}=createWatchlistService(async()=>value,{enabled:true})
    const result=await service.get_snapshot()
    assert.equal(!result.ok && result.error,'watchlist_invalid_response')
  }
})
