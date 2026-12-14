import {after,test} from 'node:test'
import assert from 'node:assert/strict'
import {createServer} from 'node:http'
import {mkdtemp,mkdir,writeFile,rm} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import type {WatchlistServiceV1} from '../src/watchlist-sharing.ts'
const root=await mkdtemp(join(tmpdir(),'superkline-watchlist-bridge-'))
process.env.DSH_KLINE_RUNTIME_DIR=root
const {apply}=await import('../src/index.ts')
after(()=>rm(root,{recursive:true,force:true}))

test('native host registration uses private transport envelopes and retains the browser admission fence',async()=>{
  const token='synthetic-token-for-transport-test-only'
  let calls=0
  const backend=createServer((req,res)=>{
    assert.equal(req.url,'/api/tools/watchlist_read_v1')
    assert.equal(req.headers['x-dsh-kline-token'],token)
    calls++
    res.setHeader('Content-Type','application/json')
    res.end(JSON.stringify({structuredContent:{ok:true,schema_version:1,scope:{kind:'configured_storage',id:'a'.repeat(32)},
      watchlist:{version:1,revision:1,updated_at:1000,groups:[{id:'default',name:'Test'}],
        items:[{symbol:'TEST.X',name:'Test',groupId:'default'}]}},isError:false}))
  })
  await new Promise<void>(done=>backend.listen(0,'127.0.0.1',done))
  const origin=`http://127.0.0.1:${(backend.address() as {port:number}).port}`
  await mkdir(join(root,'services'),{recursive:true})
  await writeFile(join(root,'services',`${process.pid}.json`),JSON.stringify({ok:true,process_id:process.pid,
    host_process_id:process.pid,session:'x'.repeat(32),service_url:origin,service_token:token,published_at:Date.now()}))
  let shared!:WatchlistServiceV1
  let handler:any
  const disposers:Array<()=>void>=[]
  apply({effect:callback=>{disposers.push(callback())},provide:(name,service)=>{
    assert.equal(name,'superkline.watchlist.v1');shared=service as WatchlistServiceV1
  },connection:{requestRejection:()=>undefined},webServer:{register:route=>{handler=route.handler;return()=>{}}}},
  {watchlistSharing:{enabled:true}})
  const browser=createServer((req,res)=>{void handler(req,res)})
  await new Promise<void>(done=>browser.listen(0,'127.0.0.1',done))
  try {
    const result=await shared.get_snapshot()
    assert.ok(result.ok)
    assert.equal(result.items[0].symbol,'TEST.X')
    assert.equal(JSON.stringify(result).includes(token),false)
    assert.equal(calls,1)
    const response=await fetch(`http://127.0.0.1:${(browser.address() as {port:number}).port}/dsh-kline/api/tools/watchlist_read_v1`,{
      method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})
    assert.equal(response.status,404)
    assert.equal(calls,1)
    for(const dispose of disposers)dispose()
    const stopped=await shared.get_snapshot()
    assert.equal(!stopped.ok&&stopped.error,'watchlist_service_unavailable')
  }finally{
    backend.closeAllConnections();browser.closeAllConnections()
    await Promise.all([new Promise<void>(done=>backend.close(()=>done())),new Promise<void>(done=>browser.close(()=>done()))])
  }
})
