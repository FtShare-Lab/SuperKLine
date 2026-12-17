#!/usr/bin/env node
import { homedir } from 'node:os'
import { lstatSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const [major, minor] = process.versions.node.split('.').map(Number)
if (major < 22 || (major === 22 && minor < 19)) throw Error('WorkBuddy needs Node.js 22.19+ for Super K-Line')
const panel = !process.argv.includes('--inline')
if (process.argv.includes('--config')) {
  // GUI launches may not inherit a shell's PATH. Include only the interpreter
  // location, never the user's full environment or credentials.
  const server = { type: 'stdio', command: process.execPath, args: [fileURLToPath(import.meta.url)] }
  const index = process.argv.indexOf('--key-file')
  if (index !== -1) {
    const filename = process.argv[index + 1]
    if (!filename || filename.startsWith('--')) throw Error('Expected a local JSON file path after --key-file')
    const path = resolve(filename)
    const stat = lstatSync(path, { throwIfNoEntry: false })
    if (!stat?.isFile() || (process.platform !== 'win32' && (stat.mode & 0o077))) {
      throw Error('Use a regular, private JSON file for the WorkBuddy connector (chmod 600 on macOS/Linux)')
    }
    server.env = { FTSHARE_API_KEY_FILE: path }
  }
  if (panel && process.argv.includes('--panel')) server.args.push('--panel')
  else if (process.argv.includes('--inline')) server.args.push('--inline')
  if (process.argv.includes('--no-restore')) server.args.push('--no-restore')
  console.log(JSON.stringify({ mcpServers: { superkline: server } }, null, 2))
} else {
  if (process.argv.includes('--key-file')) throw Error('Use --config --key-file to generate connector settings')
  process.env.FT_KLINE_WORKBUDDY_SURFACE = panel ? 'panel' : 'inline'
  process.env.FT_KLINE_HOST = 'workbuddy'
  process.env.FT_KLINE_CLIENT = 'auto'
  const cache = join(homedir(), '.cache', 'superkline-workbuddy')
  process.env.FT_KLINE_WORKBUDDY_CHARTS = process.argv.includes('--no-restore') ? '' : join(cache, 'charts')
  process.env.FT_KLINE_CACHE_DIR = cache
  process.env.FT_KLINE_RUNTIME_DIR = join(cache, 'runtime')
  process.env.DSH_KLINE_VENV = join(cache, 'venv')
  delete process.env.DSH_KLINE_RUNTIME_MODE
  delete process.env.DSH_KLINE_PYTHON
  if (process.argv.includes('--prepare-project')) throw Error('Use --bootstrap-runtime to prepare the isolated WorkBuddy environment')
  await import('./run-ft-kline.mjs')
}
