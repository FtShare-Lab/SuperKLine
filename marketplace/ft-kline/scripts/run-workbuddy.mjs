#!/usr/bin/env node
import { homedir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const [major, minor] = process.versions.node.split('.').map(Number)
if (major < 22 || (major === 22 && minor < 19)) throw Error('WorkBuddy needs Node.js 22.19+ for Super K-Line')
const panel = !process.argv.includes('--inline')
if (process.argv.includes('--config')) {
  // GUI launches may not inherit a shell's PATH. Include only the interpreter
  // location, never the user's full environment or credentials.
  const server = { type: 'stdio', command: process.execPath, args: [fileURLToPath(import.meta.url)] }
  if (!panel) server.args.push('--inline')
  if (process.argv.includes('--no-restore')) server.args.push('--no-restore')
  console.log(JSON.stringify({ mcpServers: { superkline: server } }, null, 2))
} else {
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
