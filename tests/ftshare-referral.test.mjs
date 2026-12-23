import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import { checkFtshareLinks, referralLinkIssues } from '../scripts/check-ftshare-links.mjs'

const html = await readFile(new URL('../view/kline.html', import.meta.url), 'utf8')
const runtime = html.slice(html.indexOf('const FTSHARE_SDK_URL'), html.indexOf('const DSH_KLINE_VERSION'))

function api(host, links = []) {
  return runInNewContext(runtime + ';({ftshareReferralUrl,ftshareWebsiteUrl,ftshareAccountUrl,syncFtshareReferralLink,FTSHARE_SDK_URL,FTSHARE_MCP_URL,FTSHARE_DOCS_URL})', {
    URL, window: { __FT_KLINE_APP__: host === 'workbuddy' ? { workBuddy:true } : host === 'codex' }, document: { querySelectorAll: () => links },
  })
}
function verify(raw, host) {
  const u = new URL(raw)
  assert.deepEqual(u.searchParams.getAll('utm_source'), ['dsh_kline'])
  assert.equal(u.searchParams.get('utm_medium'), 'AI')
  assert.equal(u.searchParams.get('utm_campaign'), host)
  assert.deepEqual([...u.searchParams.keys()].filter(k => /^utm_/i.test(k)).sort(), ['utm_campaign', 'utm_medium', 'utm_source'])
  return u
}

test('all three hosts tag website, login return, docs, SDK/MCP and static fallback entries', () => {
  for (const host of ['dsh', 'codex', 'workbuddy']) {
    const links = [...html.matchAll(/<a\b[^>]*data-ftshare-entry="([^"]+)"[^>]*data-ftshare-destination="([^"]+)"[^>]*>/g)]
      .map(m => ({ dataset: { ftshareEntry: m[1], ftshareDestination: m[2] }, href: '' }))
    assert.ok(links.some(l => l.dataset.ftshareDestination === 'docs'))
    const a = api(host, links)
    a.syncFtshareReferralLink()
    for (const l of links) {
      const u = verify(l.href, host)
      assert.equal(l.dataset.referral, l.dataset.ftshareEntry === 'welcome' ? 'welcome' : 'settings_' + l.dataset.ftshareDestination)
      if (u.pathname === '/login') verify(decodeURIComponent(u.searchParams.get('redirect_uri')), host)
    }
    assert.equal(verify(a.ftshareWebsiteUrl(), host).pathname, '/')
    const login = verify(a.ftshareAccountUrl(), host)
    const profile = verify(decodeURIComponent(login.searchParams.get('redirect_uri')), host)
    assert.equal(profile.pathname, '/api-keys')
    for (const u of [a.FTSHARE_SDK_URL, a.FTSHARE_MCP_URL, a.FTSHARE_DOCS_URL]) verify(u, host)
    const replaced = verify(a.ftshareReferralUrl('https://ftai.chat/?utm_source=github&utm_source=old&utm_content=old&keep=1#plans'), host)
    assert.equal(replaced.searchParams.get('keep'), '1'); assert.equal(replaced.hash, '#plans')
  }
})

test('new and legacy human destinations share canonical URLs without touching data requests', () => {
  const a = api('dsh')
  for (const [input, expected] of [
    ['https://ftai.chat/', 'https://ftai.chat/'],
    ['https://ftai.chat/ftshare/', 'https://ftai.chat/'],
    ['https://ftai.chat/api-keys', 'https://ftai.chat/api-keys'],
    ['https://ftai.chat/me/profile', 'https://ftai.chat/api-keys'],
    ['https://ftai.chat/ftshare-gateway/doc/p/pb8eizu3', 'https://ftai.chat/ftshare-gateway/doc/p/pb8eizu3'],
    ['https://market.ft.tech/gateway/doc/p/pb8eizu3', 'https://ftai.chat/ftshare-gateway/doc/p/pb8eizu3'],
  ]) {
    const result = verify(a.ftshareReferralUrl(`${input}?keep=1#section`), 'dsh')
    assert.equal(result.origin + result.pathname, expected)
    assert.equal(result.searchParams.get('keep'), '1')
    assert.equal(result.hash, '#section')
  }
})

test('static onboarding links preserve UTM and return to API keys before runtime sync', () => {
  for (const match of html.matchAll(/<a\b[^>]*data-ftshare-entry="[^"]+"[^>]*>/g)) {
    const href = match[0].match(/href="([^"]+)"/)[1].replaceAll('&amp;', '&')
    const u = verify(href, 'dsh')
    assert.equal(u.hostname, 'ftai.chat')
    if (u.pathname === '/login') {
      assert.equal(verify(decodeURIComponent(u.searchParams.get('redirect_uri')), 'dsh').pathname, '/api-keys')
    }
  }
})

test('dynamic source links are tagged without altering other providers or data API endpoints', () => {
  const source = html.slice(html.indexOf('function safeSourceUrl('), html.indexOf('function renderSettingsSource('))
  const a = api('codex')
  const render = runInNewContext(source + ';marketDataSourceMarkup', {
    ...a, URL, viewLanguage: 'en', t: x => x, escapeHtml: x => String(x).replaceAll('&', '&amp;'),
  })
  const markup = render('user-feed', 'https://ftai.chat/?utm_source=wrong')
  verify(markup.match(/href="([^"]+)"/)[1].replaceAll('&amp;', '&'), 'codex')
  for (const raw of ['https://market.ft.tech/gateway/api/v4/market/data/stock-realtime-minute-kline',
    'https://ftai.chat/ftshare-gateway/api/v1/market/data/stock-candlesticks', 'https://ftai.chat/ftshare-gateway/mcp',
    'https://market.ft.tech/gateway/', 'https://gu.qq.com/', 'https://ftai.chat.evil.test/ftshare',
    'https://ftai.chat@evil.test/ftshare', 'https://github.com/FTShare-Lab/FTShare-MCP-other']) {
    assert.equal(a.ftshareReferralUrl(raw), raw)
  }
})

test('build guard rejects tagged retired destinations and nested old login returns', () => {
  const tags = 'utm_source=dsh_kline&utm_medium=AI&utm_campaign=dsh'
  for (const old of ['https://ftai.chat/ftshare', 'https://ftai.chat/me/profile', 'https://market.ft.tech/gateway/doc/p/pb8eizu3']) {
    assert.equal(referralLinkIssues(`[old](${old}?${tags})`).issues.length, 1)
  }
  const login = new URL(api('dsh').ftshareAccountUrl())
  for (const extra of ['utm_content=old', 'utm_medium=AI', 'utm_campaign=dsh']) {
    const target = `https://ftai.chat/api-keys?${tags}&${extra}`
    assert.equal(referralLinkIssues(`[Key](${target})`).issues.length, 1)
    login.searchParams.set('redirect_uri', encodeURIComponent(target))
    assert.equal(referralLinkIssues(`<a href="${login}">Key</a>`, 'html').issues.length, 1)
  }
  login.searchParams.set('redirect_uri', encodeURIComponent(`https://ftai.chat/me/profile?${tags}`))
  assert.equal(referralLinkIssues(`<a href="${login}">Key</a>`, 'html').issues.length, 1)
  assert.equal(referralLinkIssues(`<a href="${api('dsh').ftshareAccountUrl()}">Key</a>`, 'html').issues.length, 0)
})

test('build-time guard rejects missing, duplicate or foreign source labels across human-facing links', async () => {
  for (const raw of ['https://ftai.chat/', 'https://ftai.chat/ftshare-gateway/doc/p/pb8eizu3',
    'https://github.com/FTShare-Lab/FTShare-MCP?utm_source=other&utm_medium=AI&utm_campaign=dsh']) {
    assert.equal(referralLinkIssues(`[FtShare](${raw})`).issues.length, 1)
  }
  const valid = api('dsh').ftshareWebsiteUrl()
  assert.equal(referralLinkIssues(`[FtShare](${valid})`).issues.length, 0)
  assert.equal(referralLinkIssues(`<a href="${valid}&utm_source=other">Key</a>`, 'html').issues.length, 1)
  assert.equal(referralLinkIssues('<script>window.open("https://ftai.chat/")</script>', 'html').issues.length, 1)
  const result = await checkFtshareLinks()
  assert.ok(result.links >= 10)
})

test('packaged MCP links carry the host campaign even before scripts run', async () => {
  const {chartResource} = await import('../scripts/codex-bootstrap.mjs')
  for (const host of ['workbuddy', 'codex']) {
    const page = chartResource(host === 'workbuddy')
    const links = [...page.matchAll(/<a\b[^>]*data-ftshare-entry="[^"]+"[^>]*href="([^"]+)"/g)]
    assert.deepEqual(links.map(([tag]) => tag.match(/data-ftshare-destination="([^"]+)"/)[1]).sort(), ['account', 'docs', 'website', 'website'])
    assert.equal(links.filter(([tag]) => tag.includes('data-ftshare-entry="welcome"')).length, 1)
    for (const [, href] of links) {
      const url = verify(href.replaceAll('&amp;', '&'), host)
      const redirect = url.searchParams.get('redirect_uri')
      if (redirect) verify(decodeURIComponent(redirect), host)
    }
  }
})
