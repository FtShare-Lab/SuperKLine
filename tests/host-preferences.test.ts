import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'

const html = readFileSync(new URL('../view/kline.html', import.meta.url), 'utf8')

test('Codex host locale and theme take precedence over document and browser defaults', () => {
  const source = html.slice(html.indexOf('function hostDocumentElement()'),html.indexOf('function currentTheme()'))
  const host = {lang:'en-US',dataset:{theme:'dark'},getAttribute:()=>null}
  const context = {window:{__FT_KLINE_APP__:{hostElement:host}},document:{documentElement:{lang:'zh-CN'}},navigator:{language:'zh-CN'}}
  const api = runInNewContext(source+';({hostLanguage,hostTheme})',context)
  assert.equal(api.hostLanguage(),'en')
  assert.equal(api.hostTheme(),'dark')
  host.lang='zh-CN';host.dataset.theme='light'
  assert.equal(api.hostLanguage(),'zh')
  assert.equal(api.hostTheme(),'light')
})

test('settings default theme and language to following the host', () => {
  assert.match(html, /id="themeToggle"[\s\S]*?<option value="host"/)
  assert.match(html, /id="languageToggle"[\s\S]*?<option value="host"/)
  assert.match(html, /version: 12/)
  assert.match(html, /language: languagePreference/)
  assert.match(html, /theme: userThemeOverride \|\| "host"/)
  assert.match(html, /function hostLanguage\(\)/)
  assert.match(html, /function hostTheme\(\)/)
  assert.match(html, /observeHostPreferences\(\)/)
})

test('FtShare setup explains automatic credential sources without rendering secrets', () => {
  assert.match(html, /id="ftshareAdapterHint"/)
  assert.doesNotMatch(html, /id="settingsSectionFtshare"|data-settings-section="ftshare"/)
  assert.match(html, /id="ftshareKeyDetails"/)
  assert.match(html, /showSettingsSection\("source"\)/)
  assert.match(html, /data-i18n="sourceAutoload"/)
  assert.match(html, /data-i18n="checkAvailability"/)
  assert.match(html, /data-i18n="sourceIntro"/)
  assert.match(html, /sourceCapabilities: "接口可用性检测"/)
  assert.match(html, /credentialSource = provider\.credential_source/)
  assert.match(html, /ftshareStatusEnvironment/)
  assert.match(html, /ftshareStatusExternalFile/)
  assert.match(html, /ftshareHintEnvironment/)
  assert.match(html, /clearButton\.disabled = !canClear/)
  assert.doesNotMatch(html, /ftshareApiKeyInput\.value\s*=/)
})
