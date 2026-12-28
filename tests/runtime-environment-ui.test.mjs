import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import { JSDOM } from 'jsdom'
const html = readFileSync(new URL('../view/kline.html', import.meta.url), 'utf8')
function fixture(fetchImpl = async () => ({ok:false,status:503,json:async()=>({ok:false})})) {
  const dom = new JSDOM(html, {url:'http://localhost/'})
  const copy = html.slice(html.indexOf('const UI_COPY ='), html.indexOf('const COMPANY_LABELS'))
  const source = html.slice(html.indexOf('/* ---------- environment status'), html.indexOf('/* ---------- end environment status'))
  const recovery = html.slice(html.indexOf('function openKeySettings('), html.indexOf('function interfaceCurrentText(')) + html.slice(html.indexOf('function ftshareRecoveryPlan('), html.indexOf('function ftshareResultMessage('))
  const ctx = {activeSecurityTab:"chart",lastFtshareSourceData:null,window:dom.window,document:dom.window.document,AbortController,embedded:false,viewLanguage:'zh',fetch:fetchImpl,
    FTSHARE_DOCS_URL:'https://ftai.chat/ftshare-gateway/doc/p/pb8eizu3',ftshareReferralUrl:url=>url,
    setSettingsOpen() {dom.window.document.getElementById("settingsPopover").removeAttribute("inert")},showSettingsSection(section) {dom.window.document.getElementById('settingsSection'+section[0].toUpperCase()+section.slice(1)).hidden=false}}
  const api = runInNewContext(copy+'\n'+source+'\n'+recovery+`;({monitorRuntimeEnvironment,runtimePresentation,checkRuntimeEnvironment,ftshareRecoveryPlan,renderFtshareRecovery,
    render(data,lang='zh'){runtimeHealth=data;viewLanguage=lang;renderRuntimeEnvironment()},pending:()=>runtimeRequest})`,ctx)
  return {api,ctx,doc:dom.window.document,close:()=>dom.window.close()}
}

test('old Python exposes version, install action and restart guidance in both languages', () => {
  const f=fixture()
  try {
    const data={ok:false,runtime:{stage:'blocked',failure_code:'PYTHON_VERSION_TOO_OLD',python:{status:'too_old',version:'3.9'},dependencies:'pending'}}
    f.api.render(data)
    assert.match(f.doc.getElementById('runtimePythonState').textContent,/Python 3.9.*版本过低/)
    assert.equal(f.doc.getElementById('runtimeInstallLink').hidden,false)
    assert.equal(f.doc.getElementById('runtimeNotice').hidden,false)
    assert.match(f.doc.getElementById('runtimeEnvironmentHint').textContent,/重新打开 Desktop/)
    f.api.render(data,'en')
    assert.match(f.doc.getElementById('runtimePythonState').textContent,/Python 3.9.*too old/)
    assert.match(f.doc.getElementById('runtimeHelpLink').href,/troubleshooting.en.md$/)
    f.api.render({ok:false})
    assert.equal(f.doc.getElementById('runtimeInstallLink').hidden,true,'unknown status must not claim Python is missing')
  }finally{f.close()}
})

test('checking reads health once, keeps mutations out and recovers from blocked to ready', async()=>{
  let calls=0, release
  const first=new Promise(resolve=>{release=resolve})
  const f=fixture(async(path,options)=>{
    calls++;assert.equal(path,'/dsh-kline/healthz');assert.equal(options.body,undefined);assert.equal(options.method,undefined)
    if(calls===1){await first;return {ok:false,status:503,json:async()=>({ok:false,runtime:{stage:'blocked',failure_code:'PYTHON_NOT_FOUND',python:{status:'missing'},dependencies:'pending'}})}}
    return {ok:true,status:200,json:async()=>({ok:true,runtime:{stage:'ready',python:{status:'available',version:'3.12'},dependencies:'ready'}})}
  })
  try{
    const a=f.api.checkRuntimeEnvironment(),b=f.api.checkRuntimeEnvironment()
    assert.equal(calls,1);assert.equal(f.doc.getElementById('runtimeCheckBtn').disabled,true)
    release();await Promise.all([a,b]);assert.equal(f.doc.getElementById('runtimeCheckBtn').disabled,false)
    assert.equal(f.doc.getElementById('runtimeInstallLink').hidden,false)
    await f.api.checkRuntimeEnvironment()
    assert.equal(calls,2);assert.equal(f.doc.getElementById('runtimeInstallLink').hidden,true)
    assert.equal(f.doc.getElementById('runtimeNotice').hidden,true)
    assert.match(f.doc.getElementById('runtimePythonState').textContent,/3.12.*可用/)
  }finally{f.close()}
})

test('dependency errors, permission errors and transport failures give different next actions', async()=>{
  const f=fixture(async()=>{throw Error('network dropped')})
  try{
    f.api.render({ok:false,runtime:{stage:'blocked',failure_code:'PYTHON_DEPENDENCY_INSTALL_FAILED',python:{status:'available',version:'3.12'},dependencies:'failed'}})
    assert.equal(f.doc.getElementById('runtimeInstallLink').hidden,true)
    assert.match(f.doc.getElementById('runtimeEnvironmentHint').textContent,/检查网络/)
    await f.api.checkRuntimeEnvironment()
    assert.match(f.doc.getElementById('runtimeEnvironmentTitle').textContent,/无法确认/)
    for(const [error,action] of [['key_required','key'],['invalid_key','key'],['capability_limited','docs'],['rate_limited','test'],['upstream_error','test']])
      assert.equal(f.api.ftshareRecoveryPlan({error}).action,action)
    f.api.renderFtshareRecovery('ftshareConfig','error',{error:'key_required'})
    assert.match(f.doc.getElementById('ftshareConfigNextStep').textContent,/免费注册.*获取 (?:API )?Key/)
    assert.doesNotMatch(f.doc.getElementById('ftshareConfigNextStep').textContent,/排障/)
    assert.match(html,/setFtshareConfigStatus\(t\("ftshareConfigInvalid"\), "error", \{ok:false,error:"key_required"\}\)/)
    const input=f.doc.getElementById('ftshareApiKeyInput');input.value='test-only-key'
    f.doc.getElementById('settingsPopover').removeAttribute('inert')
    f.api.renderFtshareRecovery('ftshareConfig','error',{error:'invalid_key'})
    f.doc.getElementById('ftshareConfigRecoveryActions').querySelector('button').click()
    assert.equal(input.value,'test-only-key','errors retain the entered key')
    assert.equal(f.doc.activeElement,input)
    let tests=0;f.doc.getElementById('ftshareTestBtn').addEventListener('click',()=>tests++)
    f.api.renderFtshareRecovery('ftshareConfig','error',{error:'upstream_error'})
    f.doc.getElementById('ftshareConfigRecoveryActions').querySelector('button').click()
    assert.equal(tests,1)
    f.api.renderFtshareRecovery('ftshareConfig','success',{ok:true})
    assert.equal(f.doc.getElementById('ftshareConfigRecoveryActions').hidden,true)
  }finally{f.close()}
})

test('sharing requires confirmation and refreshes both DSH and MCP App responses', async () => {
  const source = html.slice(html.indexOf('function renderKeySharing('), html.indexOf('function renderDataSourceStatus('))
  for (const result of [{structuredContent:{ok:true}}, {ok:true}]) {
    const dom = new JSDOM('<div id="ftshareSharing"></div>')
    try {
      const calls = []
      let refreshed = 0
      const {document} = dom.window
      const render = runInNewContext(source + ';renderKeySharing', {
        document, viewLanguage:'en',
        callTool:async (name,args)=>{calls.push([name,{...args}]);return result},
        refreshDataSourceStatus:async ()=>{refreshed++},
      })
      const button = label => [...document.querySelectorAll('button')].find(b=>b.textContent===label)
      render({sharing:{from_host:'',available_hosts:['codex']}},'none')
      button('Codex').click()
      button('Cancel').click()
      assert.equal(calls.length,0)
      button('Codex').click()
      await button('Confirm').onclick()
      assert.deepEqual(calls,[['share_ftshare',{previous:'',from_host:'codex',confirmed:true}]])
      render({sharing:{from_host:'codex',available_hosts:[]}},'shared')
      button('Revoke').click()
      await button('Confirm').onclick()
      assert.equal(refreshed,2)
      assert.deepEqual(calls[1],['share_ftshare',{previous:'codex',from_host:'',confirmed:true}])
    } finally { dom.window.close() }
  }
})

test('FtAi welcome and settings share sign-in, pending, switch and logout states', async () => {
  const dom = new JSDOM(html)
  const document = dom.window.document
  const byId = id => document.getElementById(id)
  let poll, connected = false
  const source = html.slice(html.indexOf('let ftaiPollTimer'), html.indexOf('function renderDataSourceStatus('))
  const action = runInNewContext(source+';ftaiAction', {
    document, t:key=>key, clearTimeout(){poll=undefined}, setTimeout(fn){poll=fn},
    lastFtshareSourceData:null, refreshDataSourceStatus(){}, setFtshareTestStatus(){},
    async callTool(name,{operation}) {
      assert.equal(name,'ftai_oauth')
      if (operation==='status') connected=true
      if (operation==='logout') connected=false
      return {ok:true, connected, persistent:false, phase:['login','switch'].includes(operation)?'pending':'idle'}
    }
  })
  try {
    await action('login')
    assert.equal(byId('welcomeFtaiLogin').dataset.operation,'cancel')
    await poll()
    assert.equal(byId('ftaiMessage').textContent,'ftaiTemporary')
    assert.equal(byId('ftaiLogin').dataset.operation,'switch')
    await action('switch')
    assert.equal(byId('ftaiLogout').hidden,true)
    await action('cancel')
    assert.equal(poll,undefined)
    assert.equal(byId('ftaiLogout').hidden,false)
    await action('logout')
    assert.equal(byId('welcomeFtaiLogin').dataset.operation,'login')
    assert.equal(byId('ftaiMessage').textContent,'ftaiDisconnected')
  } finally {dom.window.close()}
})

test('desktop reads the FtShare status after runtime preparation without overwriting a newer status', async()=>{
  let ready=false, reads=0
  const f=fixture(async()=>({ok:ready,status:ready?200:503,json:async()=>({ok:ready,runtime:{stage:ready?'ready':'preparing'}})}))
  f.ctx.refreshIndexCompareCapability=()=>{reads++}
  try {
    await f.api.monitorRuntimeEnvironment()
    assert.equal(reads,0)
    ready=true
    await f.api.monitorRuntimeEnvironment()
    assert.equal(reads,1)
    f.ctx.lastFtshareSourceData={ok:true}
    await f.api.monitorRuntimeEnvironment()
    assert.equal(reads,1)
  }finally{f.close()}
})

test('diagnostics separate access method and verified capabilities without guessing a plan',()=>{
  const f=fixture()
  try {
    const source=html.slice(html.indexOf('function setFtshareTestStatus('),html.indexOf('function ftshareRecoveryPlan('))
    const render=runInNewContext('let ftshareTestResultForLocale;'+source+';setFtshareTestStatus',{
      document:f.doc,viewLanguage:'zh',renderFtshareRecovery(){},
    })
    for (const [credential, label] of [['plugin_store','API Key'],['oauth','FtAi OAuth'],['none','免登录']]) {
      render('','success',{credential_source:credential,capabilities:{daily:'available',minute:'insufficient_quota'}})
      const output=f.doc.getElementById('ftshareTestStatus')
      assert.deepEqual([...output.querySelectorAll('strong')].map(el=>el.textContent),[label,'可用','权限或额度受限'])
      assert.equal(output.querySelectorAll('.verified').length,1)
      assert.doesNotMatch(output.textContent,/套餐/)
    }
    render('连接失败','error')
    assert.equal(f.doc.getElementById('ftshareTestStatus').textContent,'连接失败')
  } finally { f.close() }
})


test('first ready poll recovers an empty market once without discarding loaded quotes',async()=>{
  for (const loaded of [false,true]) {
    const f=fixture(async()=>({ok:true,status:200,json:async()=>({ok:true,runtime:{stage:'ready'}})}))
    let ticker=0,pulse=0
    Object.assign(f.ctx,{activeSecurityTab:'market',marketTickerInitialized:true,marketTickerItems:loaded?[{}]:[],
      marketPulseData:loaded?{}:null,marketTickerRefreshInFlight:false,marketPulseLoading:false,
      refreshIndexCompareCapability(){},loadMarketTicker:async()=>{ticker++},scheduleMarketPulseLoad(){pulse++}})
    try {
      await f.api.monitorRuntimeEnvironment()
      await f.api.monitorRuntimeEnvironment()
      assert.equal(ticker,loaded?0:1)
      assert.equal(pulse,loaded?0:1)
    } finally {f.close()}
  }
})

test('Codex settings read bootstrap status and keep preparing distinct from ready', async () => {
  let requests = 0
  const f = fixture(() => { throw Error('unexpected HTTP request') })
  try {
    let phase = 'preparing'
    f.ctx.window.__FT_KLINE_APP__ = {runtimeStatus: async () => {
      requests++
      return {ok:true, phase, runtime:{stage:phase === 'ready' ? 'ready' : 'installing'}}
    }}
    await f.api.checkRuntimeEnvironment()
    assert.match(f.doc.getElementById('runtimeEnvironmentTitle').textContent, /安装/)
    phase = 'ready'
    await f.api.checkRuntimeEnvironment()
    assert.match(f.doc.getElementById('runtimeEnvironmentTitle').textContent, /就绪/)
    assert.equal(requests, 2)
  } finally { f.close() }
})
