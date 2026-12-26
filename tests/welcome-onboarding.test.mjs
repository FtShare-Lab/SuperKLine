import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {runInNewContext} from 'node:vm'
import {JSDOM} from 'jsdom'

const html = readFileSync(new URL('../view/kline.html', import.meta.url), 'utf8')
function fixture() {
  const dom = new JSDOM(html, {url:'http://localhost/'})
  const {window} = dom, calls = []
  const ctx = {window,document:window.document,runtimeHealth:{ok:true},WELCOME_STORAGE_KEY:'dsh_kline_welcome_seen_v1',
    acknowledgeInterface:()=>calls.push('acknowledge'),interfaceCurrentText:()=>'',
    setSettingsOpen(open) {
      window.document.getElementById('settingsPopover').toggleAttribute('inert', !open)
      calls.push(['settings',open])
    },
    showSettingsSection(section) {
      if (section === 'source') window.document.getElementById('settingsSectionSource').hidden=false
      calls.push(['section',section])
    },
    showRuntimeEnvironment:()=>calls.push('runtime')}
  const functions = html.slice(html.indexOf('function closeWelcome()'), html.indexOf('function interfaceCurrentText()'))
  const events = html.slice(html.indexOf('document.getElementById("welcomeTourBtn").addEventListener'), html.indexOf('document.getElementById("welcomeDialog").addEventListener'))
  const api = runInNewContext(functions+'\n'+events+'\n({showWelcomeIfFirstRun,closeWelcome})',ctx)
  return {dom,window,doc:window.document,ctx,calls,api}
}

test('returning users can reopen the welcome page without losing data or changing the automatic gate',()=>{
  const f=fixture()
  try {
    const saved={'dsh_kline_welcome_seen_v1':'1','dsh-kline.workspace.v1':'saved drawings','credential':'test-only'}
    for(const [key,value] of Object.entries(saved))f.window.localStorage.setItem(key,value)
    f.window.__DSH_KLINE_INTERFACE__={onboardingKind:()=> 'none'}
    f.api.showWelcomeIfFirstRun()
    assert.equal(f.doc.getElementById('welcomeDialog').hidden,true)
    f.doc.getElementById('welcomeTourBtn').click()
    assert.equal(f.doc.getElementById('welcomeDialog').hidden,false)
    assert.equal(f.doc.activeElement,f.doc.getElementById('welcomeLaterBtn'))
    f.doc.getElementById('welcomeConfigureBtn').click()
    assert.equal(f.doc.getElementById('welcomeDialog').hidden,true)
    assert.deepEqual(f.calls.slice(-2),[['settings',true],['section','source']])
    assert.equal(f.doc.getElementById('ftshareKeyDetails').open,true)
    assert.equal(f.doc.activeElement.id,'ftshareApiKeyInput')
    for(const [key,value] of Object.entries(saved))assert.equal(f.window.localStorage.getItem(key),value)
  }finally{f.window.close()}
})

test('manual welcome entry respects a blocked runtime and preserves upgrade onboarding',()=>{
  const f=fixture()
  try {
    f.ctx.runtimeHealth={ok:false}
    f.doc.getElementById('welcomeTourBtn').click()
    assert.equal(f.doc.getElementById('welcomeDialog').hidden,true)
    assert.equal(f.calls.at(-1),'runtime')
    assert.equal(f.window.localStorage.getItem('dsh_kline_welcome_seen_v1'),null)
    f.ctx.runtimeHealth={ok:true}
    f.window.__DSH_KLINE_INTERFACE__={onboardingKind:()=> 'upgrade'}
    f.api.showWelcomeIfFirstRun()
    assert.equal(f.doc.getElementById('uiUpgradeDialog').hidden,true)
    f.doc.getElementById('welcomeHintOpen').click()
    assert.equal(f.doc.getElementById('uiUpgradeDialog').hidden,false)
    assert.equal(f.doc.getElementById('welcomeDialog').hidden,true)
  }finally{f.window.close()}
})

test('first launch in Harness stays inline and does not steal focus',()=>{
  const f=fixture()
  try {
    f.window.__DSH_KLINE_INTERFACE__={onboardingKind:()=> 'first'}
    const search=f.doc.getElementById('symbolSearchInput')
    search.focus()
    f.api.showWelcomeIfFirstRun()
    const hint=f.doc.getElementById('welcomeHint')
    assert.equal(hint.hidden,false)
    assert.equal(f.doc.activeElement,search)
    assert.equal(f.doc.getElementById('welcomeDialog').hidden,true)
    f.doc.getElementById('welcomeHintOpen').click()
    assert.equal(hint.hidden,true)
    assert.equal(f.doc.getElementById('welcomeDialog').hidden,false)
    f.doc.getElementById('welcomeCloseBtn').click()
    assert.equal(f.calls.at(-1),'acknowledge')
  }finally{f.window.close()}
})

test('FtShare stays compact and starts OAuth only when not already signed in',()=>{
  const f=fixture()
  try {
    const render=html.slice(html.indexOf('function renderFtshareHeader('),html.indexOf('function renderDataSourceStatus('))
    const entry=html.slice(html.indexOf('document.getElementById("ftshareHeaderLink").addEventListener'),html.indexOf('document.getElementById("ftshareConfigureBtn").addEventListener'))
    const ctx={...f.ctx,t:k=>k,lastFtshareSourceData:null,ftaiAction:async op=>f.calls.push(op)}
    const update=runInNewContext(render+'\n'+entry+'\nrenderFtshareHeader',ctx)
    const header=f.doc.getElementById('ftshareHeaderLink')
    for(const [provider,state] of [[{},'headerLogin'],[{configured:true},'headerKey'],[{oauth:{connected:true}},'headerConnected']]){
      update(provider)
      assert.equal(header.textContent,'FtShare')
      assert.ok(header.title.includes(state))
      assert.equal(header.dataset.connected,String(state!=='headerLogin'))
    }
    f.doc.querySelector('[data-settings-section="source"]').scrollIntoView=()=>{}
    ctx.lastFtshareSourceData={providers:{ftshare:{oauth:{connected:true}}}}
    header.click()
    assert.deepEqual(f.calls,[['settings',true],['section','source']])
    assert.equal(f.doc.getElementById('ftshareKeyDetails').open,false)
    ctx.lastFtshareSourceData={providers:{ftshare:{configured:true}}}
    header.click()
    assert.equal(f.calls.at(-1),'login')
  }finally{f.window.close()}
})
