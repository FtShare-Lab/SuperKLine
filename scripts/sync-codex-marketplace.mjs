import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { codexPackageFiles } from './codex-package-files.mjs'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const check = process.argv.slice(2).includes('--check')
if (process.argv.slice(2).some(arg => arg !== '--check')) throw new Error('Usage: node scripts/sync-codex-marketplace.mjs [--check]')
const catalog = JSON.parse(await readFile(resolve(root, '.agents/plugins/marketplace.json'), 'utf8'))
const entry = catalog.plugins?.find(plugin => plugin.name === 'superkline')
if (catalog.name !== 'ftshare' || entry?.source?.source !== 'local' || entry.source.path !== './marketplace/ft-kline' ||
    entry.policy?.installation !== 'AVAILABLE' || !entry.category) throw new Error('Invalid public FtShare marketplace entry')

const [npmPackage, codexPlugin, ftaiAdapter, listing] = await Promise.all(
  ['package.json', 'plugins/ft-kline/plugin.json', 'plugins/ftai/package.json', 'docs/market-listing.json']
    .map(async path => JSON.parse(await readFile(resolve(root, path), 'utf8')))
)
if (npmPackage.name !== entry.name || listing.npm !== entry.name || codexPlugin.name !== entry.name ||
    codexPlugin.version !== npmPackage.version || ftaiAdapter.version !== npmPackage.version ||
    ftaiAdapter.name !== `@ftshare-lab/${entry.name}-ftai` || ftaiAdapter.private !== true) {
  throw new Error('Host manifests must match the superkline release identity and version; keep the FtAi adapter private')
}

async function files(directory, prefix = '') {
  let entries
  try { entries = await readdir(directory, { withFileTypes: true }) }
  catch (error) { if (error.code === 'ENOENT') return []; throw error }
  const result = []
  for (const entry of entries) {
    if (entry.name === '__pycache__' || /\.py[cod]$/.test(entry.name)) continue
    const name = prefix + entry.name
    if (entry.isDirectory()) result.push(...await files(resolve(directory, entry.name), `${name}/`))
    else result.push(name)
  }
  return result
}
async function synchronize(host, destination, records) {
  const expected = new Set(records.map(record => record.path))
  // Never silently delete an unknown file from a developer's checkout.
  const extra = (await files(destination)).filter(name => !expected.has(name))
  if (extra.length) throw new Error(`Unexpected marketplace snapshot files; review before removing: ${extra.join(', ')}`)
  const stale = []
  for (const record of records) {
    const target = resolve(destination, record.path)
    let current
    try { current = await readFile(target) }
    catch (error) { if (error.code !== 'ENOENT') throw error }
    if (current?.equals(record.data)) continue
    if (check) stale.push(record.path)
    else { await mkdir(dirname(target), { recursive: true }); await writeFile(target, record.data) }
  }
  if (stale.length) throw new Error(`Stale public plugin snapshot (${stale.join(', ')}). Run pnpm sync:codex-marketplace and commit the result.`)
  console.log(`FtShare ${host} marketplace ${check ? 'verified' : 'synchronized'}: ${records.length} standalone plugin files`)
}

const records = await codexPackageFiles(root)
await synchronize('Codex', resolve(root, entry.source.path), records)

// WorkBuddy auto-discovers .mcp.json even with an inline server declaration.
// Only ship its own launcher configuration, plus the same allowlisted runtime.
const wb = JSON.parse(await readFile(resolve(root, '.codebuddy-plugin/marketplace.json'), 'utf8'))
const plugin = wb.plugins?.find(p => p.name === entry.name)
if (wb.name !== catalog.name || plugin?.source !== './marketplace/workbuddy') throw new Error('Invalid WorkBuddy marketplace source')
const shared = records.filter(({path}) => /^(assets|codex_runtime|config|core|locale|scripts|tools|view)\//.test(path)
  || ['codex_server.py', 'LICENSE', 'PROVENANCE.md', 'requirements.txt', 'package.json'].includes(path))
for (const path of ['.codebuddy-plugin/plugin.json', '.mcp.json', 'skills/superkline/SKILL.md']) {
  shared.push({ path, data: await readFile(resolve(root, 'plugins/workbuddy', path)) })
}
const manifest = JSON.parse(shared.find(r => r.path === '.codebuddy-plugin/plugin.json').data)
const version = JSON.parse(shared.find(r => r.path === 'package.json').data).version
if (manifest.version !== version || ['name', 'version', 'description', 'description_en'].some(k => manifest[k] !== plugin[k])) {
  throw new Error('WorkBuddy marketplace metadata differs from plugin or package version')
}
const display = manifest.extensions?.['ai.workbuddy']?.display
const icon = shared.find(record => record.path === display?.icon?.replace(/^\.\//, ''))
if (!icon || display.description_zh !== plugin.description || display.description_en !== plugin.description_en) {
  throw new Error('WorkBuddy display metadata differs from the marketplace listing or references a missing icon')
}
shared.push({ path: 'ai.workbuddy/assets/icon.png', data: icon.data })
await synchronize('WorkBuddy', resolve(root, plugin.source), shared)
