#!/usr/bin/env node
// Offline, read-only diagnosis of one installer log. This does not validate the
// current profile, repair lockfiles, execute pnpm, or print the original log.
import { open, stat } from 'node:fs/promises'
import { realpathSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { parseArgs } from 'node:util'

export const MAX_LOG_BYTES = 2 * 1024 * 1024

export function diagnoseInstallLog(log) {
  const lockBroken = /ERR_PNPM_LOCKFILE_MISSING_DEPENDENCY|Broken lockfile[^\r\n]*no entry for/i.test(log)
  const policyError = /ERR_PNPM_RESOLUTION_POLICY_VIOLATIONS_UNHANDLED/.test(log)
  const missing = new Set()
  // Return only npm names and semantic versions, never a raw line, path, URL,
  // peer suffix, token, or registry configuration from potentially private logs.
  if (lockBroken) for (const match of log.matchAll(/no entry for\s+['"]((?:@[a-z0-9._-]+\/)?[a-z0-9._-]+)@(\d+\.\d+\.\d+(?:-[a-z0-9.-]+)?(?:\+[a-z0-9.-]+)?)(?=['"(])/gi)) {
    if (missing.size < 20 && match[1].length < 215 && match[2].length < 100) missing.add(`${match[1]}@${match[2]}`)
  }
  return {
    schema_version: 1,
    evidence: 'supplied_install_log',
    diagnosis: lockBroken ? 'profile_lockfile_broken' : policyError ? 'resolution_policy_handler_error' : 'unclassified',
    secondary: lockBroken && policyError ? ['resolution_policy_handler_error'] : [],
    missing_packages: [...missing],
    current_profile_verified: false,
    repair_performed: false,
  }
}

const messages = {
  zh: {
    profile_lockfile_broken: '安装日志显示共享 profile 的 pnpm 锁文件缺少依赖条目；后续策略错误不能覆盖这个故障。',
    resolution_policy_handler_error: '安装日志显示 pnpm 的安全策略处理异常；仅凭这个错误不能确定是哪项策略，也不能断定只需等待 24 小时。',
    unclassified: '未识别到本工具支持的两类错误；这不代表安装成功或当前 profile 健康。',
    lockAdvice: '先备份实际 profile 的 package.json、pnpm-lock.yaml 和 pnpm-workspace.yaml，再使用宿主同版 pnpm 修复并复核锁文件。参考安装排障指南；不要删除插件声明或整个 profile。',
    policyAdvice: '核查宿主完整日志和已有安全策略；不要自动关闭全局等待期或信任检查。',
    boundary: '本工具只读取指定日志，不修改 profile、不运行安装命令；历史日志不能证明当前状态。',
    inputError: '无法读取日志（文件不存在、不可读、不是普通文件或超过 2 MiB）。请指定本次失败操作的 pnpm 日志。',
    usage: '用法：dsh-kline-doctor --log <pnpm.log> [--language zh|en] [--json]。退出码：0 未分类，1 识别到安装错误，2 输入无效。',
  },
  en: {
    profile_lockfile_broken: 'The supplied log shows missing dependency entries in the shared profile lockfile. A later policy error must not mask this failure.',
    resolution_policy_handler_error: 'The log shows a pnpm policy-handler error. It does not identify the policy or prove that waiting 24 hours will fix it.',
    unclassified: 'Neither supported error was identified. This does not prove installation success or a healthy current profile.',
    lockAdvice: 'Back up package.json, pnpm-lock.yaml and pnpm-workspace.yaml in the affected profile. Use the host-matched pnpm to repair and verify the lockfile; see the installation troubleshooting guide. Do not delete plugin declarations or the entire profile.',
    policyAdvice: 'Inspect the complete host log and existing security policies. Do not automatically disable global release-age or trust checks.',
    boundary: 'Reads only the supplied log; does not modify profiles or run installers. Historical logs do not verify current state.',
    inputError: 'Cannot read the log: missing, unreadable, not a regular file, or larger than 2 MiB. Select the pnpm log for this failed operation.',
    usage: 'Usage: dsh-kline-doctor --log <pnpm.log> [--language zh|en] [--json]. Exit codes: 0 unclassified, 1 installation error identified, 2 invalid input.',
  },
}

async function readBoundedLog(filename) {
  if (!(await stat(filename)).isFile()) throw Error('invalid file')
  const file = await open(filename, 'r')
  try {
    if (!(await file.stat()).isFile()) throw Error('invalid file')
    const chunks = []
    let total = 0
    while (true) {
      const buffer = Buffer.alloc(64 * 1024)
      const { bytesRead } = await file.read(buffer, 0, buffer.length, null)
      if (!bytesRead) break
      total += bytesRead
      if (total > MAX_LOG_BYTES) throw Error('oversized file')
      chunks.push(buffer.subarray(0, bytesRead))
    }
    return Buffer.concat(chunks).toString('utf8')
  } finally { await file.close() }
}

export async function main(args = process.argv.slice(2), { out = console.log, error = console.error } = {}) {
  let values
  try {
    ({ values } = parseArgs({ args, strict: true, allowPositionals: false, options: {
      log: { type: 'string' }, language: { type: 'string', default: 'zh' },
      json: { type: 'boolean' }, help: { type: 'boolean', short: 'h' },
    } }))
  } catch { error(messages.zh.usage); return 2 }
  const text = Object.hasOwn(messages, values.language) ? messages[values.language] : undefined
  if (!text) { error(messages.zh.usage); return 2 }
  if (values.help) { out(text.usage); out(text.boundary); return 0 }
  if (!values.log) { error(text.usage); return 2 }
  let report
  try { report = diagnoseInstallLog(await readBoundedLog(values.log)) }
  catch { error(text.inputError); return 2 }
  if (values.json) out(JSON.stringify(report, null, 2))
  else {
    out(text[report.diagnosis])
    if (report.missing_packages.length) out(report.missing_packages.join(', '))
    if (report.diagnosis === 'profile_lockfile_broken') out(text.lockAdvice)
    if (report.diagnosis === 'resolution_policy_handler_error' || report.secondary.length) out(text.policyAdvice)
    out(text.boundary)
  }
  return report.diagnosis === 'unclassified' ? 0 : 1
}

let invokedDirectly = false
try { invokedDirectly = Boolean(process.argv[1]) && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url)) }
catch { /* An imported module need not have a filesystem argv entry. */ }
if (invokedDirectly) {
  main().then(code => { process.exitCode = code }).catch(() => { console.error(messages.zh.inputError); process.exitCode = 2 })
}
