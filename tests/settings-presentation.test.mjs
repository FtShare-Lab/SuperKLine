import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import { JSDOM } from 'jsdom'

const html = readFileSync(new URL('../view/kline.html', import.meta.url), 'utf8')
const copy = html.slice(html.indexOf('const UI_COPY ='), html.indexOf('const COMPANY_LABELS ='))
const functions = html.slice(html.indexOf('function settingsText('), html.indexOf('function mountSettingsRail('))
function fixture(app = false, url = 'http://localhost/') {
  const dom = new JSDOM(html, {url})
  const {window} = dom
  if (app) window.__FT_KLINE_APP__ = {runtimeStatus:async()=>({phase:"ready"})}
  const UI_COPY = runInNewContext(copy + '\nUI_COPY')
  const ctx = {window, document:window.document, UI_COPY, viewLanguage:'zh',
    escapeHtml:value=>String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;'),
    ftshareWebsiteUrl:()=>`https://ftai.chat/?utm_source=dsh_kline&utm_medium=AI&utm_campaign=${app?'codex':'dsh'}`,
    refreshDataSourceStatus:()=>Promise.resolve(), checkRuntimeEnvironment:()=>{},
  }
  ctx.t = key=>UI_COPY[ctx.viewLanguage][key] || key
  const api = runInNewContext(functions+'\n({renderSettingsPresentation,renderHelpPopover,showSettingsSection})',ctx)
  const translate = lang => {
    ctx.viewLanguage = lang
    window.document.querySelectorAll('[data-i18n]').forEach(node=>{node.textContent=ctx.t(node.dataset.i18n)})
    api.renderHelpPopover()
    api.renderSettingsPresentation()
  }
  return {dom,window,doc:window.document,api,ctx,translate}
}

test('Codex settings keep the save choice through Chinese/English switching without changing an entered key',()=>{
  const f=fixture(true)
  try {
    const input=f.doc.getElementById('ftshareApiKeyInput')
    const option=f.doc.getElementById('ftsharePersistInput')
    assert.equal(option.checked,true)
    option.checked=false
    input.value='test-only-unsaved-input'
    for (const lang of ['zh','en','zh']) {
      f.translate(lang)
      assert.equal(input.value,'test-only-unsaved-input')
      assert.equal(option.closest('label').hidden,false)
      assert.equal(f.doc.getElementById('ftsharePersistInput').checked,false)
      assert.equal(f.doc.getElementById('runtimeMenuBtn').hidden,false)
      assert.notEqual(f.window.getComputedStyle(f.doc.getElementById('runtimeMenuBtn')).display,'none')
      assert.notEqual(f.window.getComputedStyle(option.closest('label')).display,'none')
      assert.equal(f.doc.getElementById('settingsCodexHost').getAttribute('aria-current'),'true')
      const setup=f.doc.querySelector('[data-settings-copy="ftshareConnectSteps"]').textContent
      assert.match(setup,lang==='zh'?/本机 Codex 各对话/:/all Codex chats/)
      assert.match(f.doc.getElementById('settingsSectionUpdates').textContent,/Codex/)
      assert.match(f.doc.getElementById('helpPopover').textContent,/CLI/)
      assert.doesNotMatch(f.doc.getElementById('settingsPopover').textContent,/\b(?:DSH|dsh)\b/)
      assert.match(f.doc.getElementById('settingsGuideLink').href,lang==='zh'?/guide\.md$/:/guide\.en\.md$/)
    }
  } finally {f.window.close()}
})

test('DeepSeek Harness settings preserve persistence controls and always use the full host name',()=>{
  const f=fixture()
  try {
    for (const lang of ['en','zh']) {
      f.translate(lang)
      assert.equal(f.doc.getElementById('ftsharePersistInput').closest('label').hidden,false)
      assert.equal(f.doc.getElementById('ftsharePersistInput').checked,true)
      assert.equal(f.doc.getElementById('runtimeMenuBtn').hidden,false)
      assert.equal(f.doc.querySelectorAll('#settingsHosts span').length, 4)
      assert.equal(f.doc.getElementById('settingsFtAiHost').textContent, 'FtAi Desktop')
      assert.equal(f.doc.querySelectorAll('#settingsHosts [aria-current="true"]').length, 1)
      assert.equal(f.doc.getElementById('settingsHarnessHost').getAttribute('aria-current'),'true')
      assert.match(f.doc.querySelector('[data-settings-copy="sourceAutoload"]').textContent,/DeepSeek Harness/)
      assert.match(f.doc.getElementById('settingsSectionUpdates').textContent,/DeepSeek Harness/)
      assert.doesNotMatch(f.doc.getElementById('settingsPopover').textContent,/\b(?:DSH|dsh)\b/)
    }
  } finally {f.window.close()}
})

test('grouped settings keep the expanded section next to its trigger and only one section open',()=>{
  const f=fixture()
  try {
    assert.equal(f.doc.querySelectorAll('.settings-menu-group').length,3)
    for (const locale of ['en','zh']) {
      f.translate(locale)
      const headings=f.doc.querySelectorAll('.settings-group-title[role="heading"]')
      assert.equal(headings.length,3)
      for (const heading of headings) {
        assert.ok(heading.querySelector('svg[aria-hidden="true"]'))
        assert.ok(heading.textContent.trim())
        assert.equal(heading.nextElementSibling.tagName,'BUTTON')
      }
    }
    f.api.showSettingsSection('overview')
    const trigger=f.doc.querySelector('[data-settings-section="overview"]')
    const panel=f.doc.getElementById('settingsSectionOverview')
    assert.equal(trigger.nextElementSibling,panel)
    assert.equal(trigger.getAttribute('aria-expanded'),'true')
    f.api.showSettingsSection('language')
    assert.equal(panel.hidden,true)
    assert.equal(trigger.getAttribute('aria-expanded'),'false')
    assert.equal(f.doc.querySelectorAll('.settings-section:not([hidden])').length,1)
    f.api.showSettingsSection('language')
    assert.equal(f.doc.querySelectorAll('.settings-section:not([hidden])').length,0)
  } finally {f.window.close()}
})

test('Codex connection failures point to reopening the chart instead of an unavailable local health panel',()=>{
  const code=html.slice(html.indexOf('function ftshareRecoveryPlan('),html.indexOf('function renderFtshareRecovery('))
  for (const app of [false,true]) {
    const plan=runInNewContext(code+';ftshareRecoveryPlan',{window:app?{__FT_KLINE_APP__:{}}:{}})
    const recovery=plan({error:'chart_session_unavailable'})
    assert.equal(recovery.action,app?'help':'runtime')
    assert.equal(recovery.hint,app?'settingsCodexRuntimeHint':'runtimeUnknownHint')
  }
})

test('each host explains manual drawing storage in both languages',()=>{
  for (const [url,app,words] of [
    ['dsh-app://desktop/',false,[/桌面应用/,/desktop app/]],
    ['https://example.test/',false,[/此浏览器/,/this browser/]],
    ['https://example.test/',true,[/当前图表会话/,/session-only/]],
  ]) {
    const f=fixture(app,url)
    try {
      for (const [i,lang] of ['zh','en'].entries()) {
        f.translate(lang)
        const note=f.doc.querySelector('[data-settings-copy="localDataDescription"]').textContent
        assert.match(note,words[i])
        assert.match(note,lang==='zh'?/不含工作台或 AI 绘图/:/exclude workbench and AI drawings/)
        const select=f.doc.getElementById('languageToggle')
        const label=f.doc.getElementById(select.getAttribute('aria-labelledby'))
        assert.equal(label?.dataset.settingsSection,'language')
        assert.ok(label.textContent.trim())
      }
    } finally { f.window.close() }
  }
})

test('WorkBuddy defaults to shared settings and preserves session-only choice across languages',()=>{
  const f=fixture(true)
  try {
    f.window.__FT_KLINE_APP__.workBuddy=true
    const option=f.doc.getElementById('ftsharePersistInput')
    f.translate('zh')
    assert.equal(option.checked,true)
    assert.equal(option.closest('label').hidden,false)
    assert.match(option.closest('label').textContent,/跨对话共享，重启后保留/)
    option.checked=false
    f.translate('en')
    assert.equal(option.checked,false)
    assert.match(f.doc.querySelector('[data-settings-copy="ftshareConnectSteps"]').textContent,/all WorkBuddy chats/)
    f.translate('zh')
    assert.equal(option.checked,false)
  }finally{f.window.close()}
})

for (const source of ['codex_store','workbuddy_store']) test(source+' clear disables the button when no shared key remains',async()=>{
  const f=fixture(true)
  try {
    f.window.__FT_KLINE_APP__.workBuddy=source==="workbuddy_store"
    const clear=runInNewContext(html.slice(html.indexOf('async function clearFtshareFromSettings()'),html.indexOf('function marketDataStatusLabel()'))+'\nclearFtshareFromSettings',{
      ...f.ctx,currentSymbol:'',lastFtshareSourceData:{providers:{ftshare:{credential_source:source}}},
      setFtshareConfigStatus(){},setFtshareTestStatus(){},
      callTool:async(name,args)=>{
        assert.equal(name,'configure_ftshare')
        assert.equal(args.clear_source,source)
        return {ok:true,configured:false}
      }
    })
    await clear()
    assert.equal(f.doc.getElementById('ftshareClearBtn').disabled,true)
  }finally{f.window.close()}
})

test('WorkBuddy settings distinguish direct access, imports and stable release availability', async () => {
  const f = fixture(true)
  try {
    const app = f.window.__FT_KLINE_APP__
    app.workBuddy = true
    const calls = []
    app.action = async name => { calls.push(name); return {ok:true, tag_name:'v0.10.0'} }
    f.doc.getElementById('settingsVersionValue').textContent = '0.9.9'
    f.translate('zh')
    assert.equal(f.doc.querySelector('#settingsHosts [aria-current="true"]').id, 'settingsWorkBuddyHost')
    assert.match(f.doc.getElementById('settingsSectionSource').textContent, /FtShare MCP/)
    assert.doesNotMatch(f.doc.getElementById('settingsSectionUpdates').textContent, /Codex|DeepSeek/)
    const status = f.doc.getElementById('releaseStatus')
    const check = f.doc.getElementById('checkReleaseBtn')
    await Promise.all([check.onclick(),check.onclick()])
    assert.deepEqual(calls, ['check_release'])
    assert.match(status.textContent, /0\.10\.0/)
    assert.match(status.textContent, /0\.9\.9.*检查于/)
    assert.match(f.doc.getElementById('updateHostLink').href,/workbuddy\.cn/)
    f.translate('en')
    assert.match(status.textContent, /Update available/)
    app.action = async () => ({ok:true, tag_name:'v0.9.9'})
    await check.onclick()
    assert.match(status.textContent, /No newer.*Checked/)
    app.action = async () => ({ok:true, tag_name:'v1.0.0-rc.1'})
    await check.onclick()
    assert.match(status.textContent, /failed/)
    assert.equal(check.disabled,false)
  } finally { f.window.close() }
})

test('one click stages only a managed release and never changes the running version label', async () => {
  const f = fixture(true)
  try {
    const app = f.window.__FT_KLINE_APP__
    const calls = []
    const el = id => f.doc.getElementById(id)
    app.workBuddy = true
    app.action = async (name, args) => {
      calls.push([name, JSON.stringify(args)])
      if (name === 'check_release') return {ok:true, tag_name:'v1.0.0', update_source:'managed'}
      return {ok:true, phase:'staged', version:'1.0.0'}
    }
    el('settingsVersionValue').textContent = '0.8.2'
    f.translate('zh')
    await el('checkReleaseBtn').onclick()
    assert.equal(el('requestUpgrade').textContent, '升级')
    assert.equal(f.doc.querySelector('[data-settings-copy="updateDescription"]').hidden,true)
    await Promise.all([el('requestUpgrade').onclick(),el('requestUpgrade').onclick()])
    assert.deepEqual(calls, [['check_release','{"mode":"manual"}'],['install_update','{"target_version":"1.0.0"}']])
    assert.match(el('updateCopyStatus').textContent,/重.*连接/)
    assert.equal(el('settingsVersionValue').textContent,'0.8.2')
    assert.equal(el('requestUpgrade').hidden,true)
  } finally {f.window.close()}
})

test('a rolled back version is marked as retry and does not change the running version', async () => {
  const f = fixture(true)
  try {
    const el = id => f.doc.getElementById(id)
    const app = f.window.__FT_KLINE_APP__
    app.workBuddy = true
    app.action = async () => ({ok:true,tag_name:'v1.0.0',update_source:'managed',update_rolled_back_from:'1.0.0'})
    el('settingsVersionValue').textContent = '0.8.2'
    f.translate('zh')
    await el('checkReleaseBtn').onclick()
    assert.match(el('updateInstallation').textContent,/v1\.0\.0.*已恢复上一版/)
    assert.equal(el('settingsVersionValue').textContent,'0.8.2')
    assert.equal(el('requestUpgrade').textContent,'重试升级')
    el('previewFeedback').onclick()
    assert.match(el('feedbackDraft').value,/更新检查.*v1\.0\.0/)
    assert.match(el('feedbackDraft').value,/v1\.0\.0.*已恢复上一版/)
  } finally { f.window.close() }
})

test('market routes never install an archive and diagnostic drafts exclude app and chart data', async () => {
  for (const host of ['workbuddy','codex','dsh']) {
    const f = fixture(host !== 'dsh')
    try {
      const el = id => f.doc.getElementById(id)
      const calls = []
      if (host !== 'dsh') Object.assign(f.window.__FT_KLINE_APP__, {
        workBuddy: host === 'workbuddy',
        hostVersion:'5.13.2',
        action: async name => {calls.push(name);return {ok:true,tag_name:'v1.0.0',update_source:'host_market'}}
      })
      f.window.__DSH_CHART_SESSION__ = {symbol:'SENSITIVE_SYMBOL', context_ref:'internal-ref'}
      el('ftshareApiKeyInput').value = 'private-key'
      el('settingsVersionValue').textContent = '0.8.2'
      f.translate('en')
      if (host !== 'dsh') await el('checkReleaseBtn').onclick()
      assert.equal(el('requestUpgrade').hidden,true)
      await el('requestUpgrade').onclick()
      assert.ok(!calls.includes('install_update'))
      if (host === 'workbuddy') assert.deepEqual(calls,['check_release'])
      assert.match(el('updateHostLink').href, /https:/)
      el('previewFeedback').onclick()
      const field = el('feedbackDraft')
      assert.match(field.value,/Plugin version · 0\.8\.2/)
      assert.match(field.value,/Steps to reproduce/)
      assert.doesNotMatch(field.value,/SENSITIVE_SYMBOL|internal-ref|private-key/)
      field.value += 'User reproduction'
      await el('copyFeedback').onclick()
      assert.match(field.value,/User reproduction/)
      assert.equal(field.selectionEnd, field.value.length)
    } finally { f.window.close() }
  }
})

test('saved Key discovery asks before reuse and respects existing settings', () => {
  const f=fixture(true)
  try {
    const calls=[]
    const offer=runInNewContext(html.slice(html.indexOf('function offerSavedKey('),html.indexOf('async function refreshIndexCompareCapability('))+';offerSavedKey',
      {document:f.doc,window:f.window,setSettingsOpen:v=>calls.push(v),showSettingsSection:v=>calls.push(v)})
    const notice=f.doc.getElementById('reuseKeyNotice')
    const data={providers:{ftshare:{credential_source:'none',configured:false}},sharing:{available_hosts:['dsh']}}
    offer(data)
    assert.equal(notice.hidden,false)
    assert.deepEqual(calls,[])
    f.doc.getElementById('reviewKey').click()
    assert.deepEqual(calls,[true,'source'])
    offer({...data,providers:{ftshare:{credential_source:'environment',configured:true}}})
    assert.equal(notice.hidden,true)
    offer(data)
    f.doc.getElementById('dismissKey').click()
    offer(data)
    assert.equal(notice.hidden,true)
  } finally {f.window.close()}
})
