// Reuse the compiled sidebar verbatim except at the host boundaries. Refuse a
// stale adapter if the shared view changes a seam rather than ship a partial UI.
import { cpSync, mkdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import { resolve, dirname, sep } from 'node:path'
for (const dir of ['shared', 'runtime']) rmSync(dir, { recursive: true, force: true })
mkdirSync('runtime/config', { recursive: true })
for (const path of [
  'core',
  'tools',
  'requirements.txt',
  'chart_service.py',
  'server.py',
  'config/basic-symbols.json',
  'package.json',
]) {
  cpSync('../../' + path, 'runtime/' + path, {
    recursive: true,
    filter: (p) => !p.includes('__pycache__') && !p.endsWith('.pyc'),
  })
}
cpSync('bridge.py', 'runtime/bridge.py')
const lib = resolve('../../lib')
const seen = new Set()
function copy(file) {
  if (seen.has(file)) return
  if (!file.startsWith(lib + sep)) throw Error(file)
  seen.add(file)
  const dest = 'shared/' + file.slice(lib.length + 1)
  mkdirSync(dirname(dest), { recursive: true })
  const content = readFileSync(file, 'utf8')
  writeFileSync(dest, content)
  for (const [, path] of content.matchAll(/^import .* from ['"](\.[^'"]+)['"]/gm))
    copy(resolve(dirname(file), path.endsWith('.js') ? path : path + '.js'))
}
copy(resolve(lib, 'client/generated-view.js'))
const target = 'shared/client/generated-view.js'
let source = readFileSync(target, 'utf8').replace(/\r\n/g, '\n')
function replace(needle, value) {
  const found = typeof needle === 'string' ? source.includes(needle) : needle.test(source)
  if (!found) throw Error('Check FtAi adapter: ' + needle)
  source = source.replace(needle, () => value)
}
replace(
  /const fetch = \(input, init\) => \{[\s\S]*?\n    \};/,
  `const fetch = async () => new Response('{}',{status:503});`,
)
replace(
  /const toolArgs = sanitizeToolArguments\(args\);[\s\S]*?\n    }/,
  `const response=await dependencies.request(name,sanitizeToolArguments(args));
    if(name==='fetch_candles'||name==='ftai_pattern_view') void refreshDataSourceStatus();
    return response;
    }`,
)
replace(
  'if (window.__FT_KLINE_APP__)\n            refreshIndexCompareCapability();',
  'refreshIndexCompareCapability();',
)
replace(
  /const login = document.getElementById\("ftaiLogin"\);[\s\S]*?document.querySelector\('\[data-settings-section="source"\]'\)/,
  `refreshDataSourceStatus();
        document.querySelector('[data-settings-section="source"]')`,
)
replace(
  'header.setAttribute("aria-label", header.title);',
  `if(provider?.credential_source==='ftai_host')
        header.title=viewLanguage==='zh'?'已连接 · 使用 FtAi 当前账号':'Connected via FtAi Desktop';
        header.setAttribute("aria-label",header.title);`,
)
replace(
  'const clearButton = document.getElementById("ftshareClearBtn");',
  `if(credentialSource==='ftai_host'){
            status.textContent=viewLanguage==='zh'?'已连接 · 使用 FtAi 当前账号':'Connected via FtAi Desktop';
            if(hint) hint.textContent=viewLanguage==='zh'?'行情权限和额度随当前账号。也可以单独登录或使用 API Key。':'Uses your FtAi subscription. You can also sign in separately or use an API key.';
        }
        const clearButton = document.getElementById("ftshareClearBtn");`,
)
// The foreground query and its first chart share one host permission decision.
replace(
  'const data = await loadPatternPage(symbol, date.replaceAll("-", ""), page, refresh);',
  `const data = await callMarketTool("ftai_pattern_view", {
      symbol, date:date.replaceAll("-", ""), page,
      indicator_settings:{indicators:activeIndicators(), ...chartIndicatorSettings()}
    }, 1);
    if (id === ftPatternRequest && symbol === currentSymbol) setPatternHint(Boolean(data.records?.length));`,
)
// No speculative paid queries or background permission prompts.
for (const method of [
  'scheduleSymbolPrefetch',
  'scheduleCommonIndexPrefetch',
  'scheduleSymbolDirectoryRefresh',
  'startWatchlistQuoteRefresh',
]) {
  replace(
    new RegExp('function ' + method + '\\([^)]*\\) \\{'),
    source.match(new RegExp('function ' + method + '\\([^)]*\\) \\{'))[0] + ' return;',
  )
}
replace(
  'async function drawingUndoRedo(direction) {',
  `async function drawingUndoRedo(direction) {
      if (embedded) return ftaiHistory(direction);`,
)
replace('let restored = false;', 'let restored = false;\n' + readFileSync('restore.js', 'utf8'))
replace(
  'session: dependencies.chartSession, payload: next',
  'session: dependencies.chartSession, payload: next, history: ftaiHistorySnapshot(next)',
)
replace('dependencies.onReady(embed);', '{ ftaiResumeHistory(); dependencies.onReady(embed); }')
replace(
  'if (!isLauncher)\n            startMarketTickerRefresh();',
  'if (!isLauncher && !restored) startMarketTickerRefresh();',
)
replace('window.__DSH_KLINE_EMBED__ = hostApi;', 'window.__DSH_KLINE_EMBED__ = { ...hostApi, command:ftaiCommand, restored };')
replace(
  'const embed = window.__DSH_KLINE_EMBED__;',
  readFileSync('panel.js', 'utf8') + '\nconst embed = window.__DSH_KLINE_EMBED__;',
)
// Offer a first chart only while this panel has no instrument.
replace(
  'setChartStatus(isLauncher ? "搜索股票名称或代码开始查看 K 线" : "");',
  'if (isLauncher && !currentSymbol) showFtaiFirstChart(); else setChartStatus("");',
)
replace(
  'symbolEl.textContent = normalizedSymbol || "—";',
  'if (normalizedSymbol && rows?.length) document.getElementById("ftaiFirstChart")?.remove();\n        symbolEl.textContent = normalizedSymbol || "—";',
)
// Local desktop builds have their own version and update channel.
const version = JSON.parse(readFileSync('package.json', 'utf8')).version
replace(/const DSH_KLINE_VERSION = "[^"]+";/, 'const DSH_KLINE_VERSION = ' + JSON.stringify(version) + ';')
replace(
  /const updateHost = \(\) => window\.__FT_KLINE_APP__[\s\S]*?function renderReleaseStatus\(\) \{[\s\S]*?const RELEASE_CACHE =/,
  `
    const updateHost=()=> 'FtAi Desktop';
    const installationCopy=()=>viewLanguage==='zh'?'FtAi Desktop · 本地测试版':'FtAi Desktop · Local build';
    function renderReleaseStatus(){
        for(const selector of ['#autoReleaseCheck','[data-i18n="autoReleaseHint"]','#checkReleaseBtn','#latestReleaseLink','#requestUpgrade','#updateHostLink']){
          const node=document.querySelector(selector)
          if(node)(node.closest('label')||node).style.display='none'
        }
        document.getElementById('updateInstallation').textContent=installationCopy()
    }
    const RELEASE_CACHE =`,
)
replace(
  /function startReleaseChecks\(\) \{[\s\S]*?\n    }/,
  'function startReleaseChecks(){renderReleaseStatus()}',
)
replace(
  'button.hidden = false;\n        document.getElementById("interfaceFallbackBanner")',
  'button.hidden = true;\n        document.getElementById("interfaceFallbackBanner")',
)
replace(
  'String(!app));\n        const buddy',
  `'false');
        document.getElementById('settingsFtAiHost')?.setAttribute('aria-current','true')
        for(const id of ['ftaiLogin','welcomeFtaiLogin'])document.getElementById(id)?.classList.remove('primary')
        document.getElementById('welcomeLaterBtn')?.classList.add('btn','primary')
        const buddy`,
)
replace(
  /url.searchParams.set\("utm_campaign", window.*?\);/,
  'url.searchParams.set("utm_campaign", "ftai-desktop");',
)
replace('dsh-kline-data-${', 'superkline-ftai-data-${')
replace(
  /const response = await fetch\("\/dsh-kline\/healthz"[\s\S]*?runtime: data\?\.runtime };/,
  `runtimeHealth=await dependencies.request('runtime_status',{});`,
)
replace('function settingsText(key) {', 'function settingsText(key) { if(ftaiCopy[key])return t(key);')
const labels = JSON.parse(readFileSync('settings.json', 'utf8'))
replace(
  'function t(key) { return UI_COPY',
  `const ftaiCopy=${JSON.stringify(labels)};
    function t(key) { if(Object.hasOwn(ftaiCopy,key))return ftaiCopy[key][viewLanguage==='zh'?0:1]; return UI_COPY`,
)
replace(
  "if(credentialSource==='ftai_host'){",
  `if(credentialSource==='none'){
          status.textContent=t('hostPending')
          if(hint)hint.textContent=t('sourceAutoload')
        }
        if(credentialSource==='ftai_host'){`,
)
replace(
  "if(provider?.credential_source==='ftai_host')",
  `if(provider?.credential_source==='none')header.title=t('hostPending')
        if(provider?.credential_source==='ftai_host')`,
)
replace('当前 DeepSeek Harness 尚未启用配置功能', '当前 FtAi Desktop 尚未启用配置功能')
replace('in this DeepSeek Harness instance', 'in this FtAi Desktop instance')
replace(
  'const header = document.getElementById("ftshareHeaderLink");',
  `const header = document.getElementById("ftshareHeaderLink");
        if(header&&!provider){header.title=t('hostPending');header.setAttribute('aria-label',header.title);return}`,
)
writeFileSync(target, source)
