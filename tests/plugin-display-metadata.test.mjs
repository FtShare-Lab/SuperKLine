import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'

test('DSH can resolve localized names and a self-contained K-line avatar from the installed package',()=>{
  const pkg=JSON.parse(readFileSync(new URL('../package.json',import.meta.url)))
  assert.equal(pkg.name,'superkline')
  for(const [lang,title] of [['zh','超级K线助手'],['en','Super K-Line']]) {
    const url=import.meta.resolve(`superkline/locale/${lang}.json`)
    const meta=JSON.parse(readFileSync(new URL(url))).meta
    assert.equal(meta.title,title)
    assert.match(meta.description,lang==='zh'?/^免费行情数据/:/^Free market data/)
    assert.match(meta.description,lang==='zh'?/权限/:/account access/)
    assert.equal(meta.detail,lang==='zh'?'README.md':'README.en.md')
    assert.ok(pkg.files.includes(meta.detail))
  }
  const icon=readFileSync(new URL('../'+pkg.icon,import.meta.url))
  assert.equal(icon.subarray(0,8).toString('hex'),'89504e470d0a1a0a')
  assert.ok(pkg.files.includes(pkg.icon.replace(/^\.\//,'')))
  assert.ok(pkg.files.includes('locale'))
})

test('shipped header and welcome embed the same packaged icon without a new HTTP route',()=>{
  const generated=readFileSync(new URL('../src/client/generated-view.ts',import.meta.url),'utf8')
  const markup=JSON.parse(generated.match(/const VIEW_MARKUP = (.+)\n/)[1])
  const images=[...markup.matchAll(/class="(?:brand|welcome)-logo" src="data:image\/png;base64,([^"]+)"/g)]
  assert.equal(images.length,2)
  const icon=readFileSync(new URL('../assets/superkline-market.png',import.meta.url))
  for(const image of images)assert.ok(Buffer.from(image[1],'base64').equals(icon))
})

test('single-name catalog entries use the same brand and use the Super K-Line installation name',()=>{
  const read=path=>JSON.parse(readFileSync(new URL(path,import.meta.url),'utf8'))
  const market=read('../docs/market-listing.json')
  assert.equal(market.name,'Super K-Line')
  assert.equal(market.npm,'superkline')
  assert.deepEqual(market.previousNpm,['@ftshare-lab/dsh-kline'])
  assert.match(market.description.zh,/超级K线助手/)
  const codex=read('../plugins/ft-kline/.codex-plugin/plugin.json')
  const plugin=read('../plugins/ft-kline/plugin.json')
  assert.equal(codex.interface.displayName,'Super K-Line')
  assert.equal(plugin.extensions['com.openai'].interface.displayName,codex.interface.displayName)
  assert.deepEqual(plugin.extensions['com.openai'].interface,codex.interface)
  assert.equal(plugin.description,codex.description)
  const pkg=read('../package.json')
  assert.equal('./'+market.iconAsset,pkg.icon)
  assert.equal(codex.interface.logo,pkg.icon)
  assert.equal(codex.interface.composerIcon,pkg.icon)
  const workbuddy=read('../plugins/workbuddy/.codebuddy-plugin/plugin.json')
  const workbuddyDisplay=workbuddy.extensions['ai.workbuddy'].display
  assert.equal(workbuddyDisplay.icon,pkg.icon)
  assert.equal(workbuddyDisplay.name_en,codex.interface.displayName)
  assert.equal(workbuddyDisplay.name_zh,read('../locale/zh.json').meta.title)
  const workbuddyMarket=read('../.codebuddy-plugin/marketplace.json').plugins[0]
  assert.equal(workbuddyMarket.description,workbuddyDisplay.description_zh)
  assert.equal(workbuddyMarket.description_en,workbuddyDisplay.description_en)
  for (const readme of ['../README.md','../README.en.md']) {
    assert.ok(readFileSync(new URL(readme,import.meta.url),'utf8').includes(`src="${pkg.icon.slice(2)}"`))
  }
  assert.equal(codex.name,'superkline')
  assert.equal(plugin.name,codex.name)
  for (const [path, name] of [['../.agents/plugins/marketplace.json','ftshare'],['../plugins/ft-kline/.agents/plugins/marketplace.json','ftshare-local']]) {
    const catalog=read(path)
    assert.equal(catalog.name,name)
    assert.deepEqual(catalog.plugins.map(entry=>entry.name),['superkline'])
  }
  // Changing the installation name must not create a second runtime identity.
  for (const path of ['../plugins/ft-kline/mcp.json','../plugins/ft-kline/.mcp.json']) {
    assert.deepEqual(Object.keys(read(path).mcpServers),['ft-kline'])
  }
})
