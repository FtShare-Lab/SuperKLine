import { execFileSync } from 'node:child_process'
import { copyFile, cp, mkdir, mkdtemp, readFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { dirname, isAbsolute, join, relative, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import { validateNpmMetadata } from './npm-metadata.mjs'
import { checkFtshareLinks } from './check-ftshare-links.mjs'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const manifest = JSON.parse(await readFile(join(root, 'package.json'), 'utf8'))
validateNpmMetadata(manifest)
await checkFtshareLinks(root)
if (!Array.isArray(manifest.files) || manifest.files.length === 0) {
  throw new Error('package.json must declare a non-empty files allowlist')
}

const destination = resolve(process.argv[2] ?? join(root, 'release', 'dsh-kline.tgz'))
const scratch = await mkdtemp(join(tmpdir(), 'dsh-kline-release-'))
const packageDir = join(scratch, 'package')

function safeSource(entry) {
  if (typeof entry !== 'string' || entry === '' || isAbsolute(entry)) {
    throw new Error(`invalid package files entry: ${JSON.stringify(entry)}`)
  }
  const source = resolve(root, entry)
  if (source !== root && !source.startsWith(root + sep)) {
    throw new Error(`package files entry escapes the repository: ${entry}`)
  }
  return source
}

try {
  await mkdir(packageDir, { recursive: true })
  const includes = ['package.json', ...manifest.files.filter(entry => typeof entry === 'string' && !entry.startsWith('!'))]
  const excludes = manifest.files.filter(entry => typeof entry === 'string' && entry.startsWith('!')).map(entry => entry.slice(1))
  const isExcluded = relativePath => (
    // Python bytecode is a runtime cache, not distributable source. Keep this
    // explicit rather than trusting the current checkout to be cache-free.
    relativePath.split('/').includes('__pycache__') || /\.py[cod]$/.test(relativePath)
      || excludes.some(pattern => pattern === relativePath || relativePath.startsWith(pattern + '/'))
  )
  // The adapter is generated from its locked dependencies immediately before packing.
  const generatedDirs = ['plugins/ftai/lib', 'plugins/ftai/runtime']
  const trackedIncludes = includes.filter(entry => !generatedDirs.includes(entry))
  const tracked = execFileSync(
    'git',
    ['ls-files', '-z', '--cached', '--others', '--exclude-standard', '--', ...trackedIncludes],
    { cwd: root },
  )
    .toString('utf8')
    .split('\0')
    .filter(Boolean)
    .filter(entry => !isExcluded(entry))
  for (const entry of trackedIncludes) {
    if (!tracked.some(path => path === entry || path.startsWith(`${entry}/`))) {
      throw new Error(`package files entry contains no tracked files: ${entry}`)
    }
  }
  for (const entry of tracked) {
    const source = safeSource(entry)
    const target = join(packageDir, relative(root, source))
    await mkdir(dirname(target), { recursive: true })
    await cp(source, target, { preserveTimestamps: true })
  }

  const adapter = join(packageDir, 'plugins/ftai')
  await mkdir(join(adapter, 'lib'), { recursive: true })
  for (const file of ['index.js', 'index.d.ts', 'worker.js', 'python-runtime.js', 'types.js',
    'types.d.ts', 'remote.js', 'remote.d.ts', 'client.js', 'client.packages.json']) {
    await copyFile(join(root, 'plugins/ftai/lib', file), join(adapter, 'lib', file))
  }
  const runtime = join(adapter, 'runtime')
  await mkdir(join(runtime, 'config'), { recursive: true })
  for (const file of ['core', 'tools', 'requirements.txt', 'chart_service.py', 'server.py', 'config/basic-symbols.json', 'package.json']) {
    await cp(join(packageDir, file), join(runtime, file), { recursive: true })
  }
  await copyFile(join(root, 'plugins/ftai/bridge.py'), join(runtime, 'bridge.py'))

  const output = execFileSync(
    process.platform === 'win32' ? 'npm.cmd' : 'npm',
    ['pack', '--ignore-scripts', '--json', '--pack-destination', scratch],
    { cwd: packageDir, encoding: 'utf8', shell: process.platform === 'win32' },
  )
  const packed = JSON.parse(output)[0]
  if (typeof packed?.filename !== 'string') throw new Error('npm pack returned no archive filename')
  if (packed.size > 20 * 1024 * 1024) {
    throw new Error(`Release package is ${packed.size} bytes; the FtAi marketplace limit is 20 MiB`)
  }

  const paths = new Set(packed.files.map(file => file.path))
  for (const entry of [manifest.ftai.host, manifest.ftai.client.entry, manifest.exports['./remote'].default,
    'plugins/ftai/runtime/bridge.py', 'plugins/ftai/runtime/chart_service.py', 'lib/index.js', 'cordis.patch.yml']) {
    if (!paths.has(entry.replace(/^\.\//, ''))) throw new Error('Missing host entry in release package: ' + entry)
  }
  await mkdir(dirname(destination), { recursive: true })
  await rm(destination, { force: true })
  await copyFile(join(scratch, packed.filename), destination)
  console.log(`Release package ready: ${destination}`)
} finally {
  await rm(scratch, { recursive: true, force: true })
}
