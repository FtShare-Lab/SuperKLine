// Only explicitly emitted, bounded progress frames become public diagnostics.
// Installer output, paths, environment variables and credentials stay in logs.
const PREFIX = '[dsh_kline:runtime] '
const CODES = new Set(['PYTHON_NOT_FOUND', 'PYTHON_VERSION_TOO_OLD', 'PYTHON_VENV_UNAVAILABLE',
  'PYTHON_STORE_ALIAS', 'PYTHON_EXECUTION_FAILED', 'PYTHON_DEPENDENCY_INSTALL_FAILED',
  'PYTHON_IMPORT_CHECK_FAILED', 'BOOTSTRAP_FAILED'])
const initial = () => ({ stage: 'checking', python: { status: 'checking', minimum: '3.11' }, dependencies: 'pending' })

export function runtimeGuidance(runtime, language = 'en') {
  const zh = language === 'zh'
  const code = runtime?.failure_code
  if (['PYTHON_NOT_FOUND', 'PYTHON_VERSION_TOO_OLD', 'PYTHON_STORE_ALIAS', 'PYTHON_EXECUTION_FAILED'].includes(code))
    return zh ? '未找到可用的 Python 3.11+。已有 uv 可运行 uv python find 3.12，将 DSH_KLINE_PYTHON 指向返回的路径。请从 https://www.python.org/downloads/ 安装标准 Python 3.12 或 3.13，保留原来的 Python，安装后完全退出并重新打开 Desktop。'
      : 'A usable Python 3.11+ was not found. With uv, run uv python find 3.12 and set DSH_KLINE_PYTHON to that path. Install standard Python 3.12 or 3.13 from https://www.python.org/downloads/ alongside the existing Python, then fully restart the host.'
  if (code === 'PYTHON_VENV_UNAVAILABLE') return zh ? '当前 Python 缺少 venv/ensurepip。请安装标准 Python 3.11+，或补齐虚拟环境组件后重启宿主。'
    : 'Python lacks venv/ensurepip. Install standard Python 3.11+ or restore virtual-environment components, then restart the host.'
  if (code === 'PYTHON_DEPENDENCY_INSTALL_FAILED') return zh ? '依赖安装失败。请检查网络与安装日志后重新加载插件，无需更换 FtShare Key。'
    : 'Dependency installation failed. Check network access and the installation log, then reload the plugin. Changing the FtShare key will not fix it.'
  if (runtime?.stage === 'blocked') return zh ? '运行环境校验或准备失败。请检查启动日志并按安装排障指引修复，再重新加载插件。'
    : 'Runtime preparation or verification failed. Check the startup log and installation guide, repair the environment, then reload the plugin.'
  return zh ? 'Python 后端正在准备或恢复。首次启动需要安装依赖，请就绪后重试；不要重复执行结果未知的操作。'
    : 'The Python backend is preparing or recovering. First launch installs dependencies; retry only after readiness and never replay an operation with an unknown outcome.'
}

export function runtimeProgress() {
  let value = initial(), buffered = ''
  const snapshot = () => structuredClone(value)
  const event = data => {
    if (!data || typeof data !== 'object' || Array.isArray(data)) return false
    const version = typeof data.version === 'string' && /^\d{1,2}\.\d{1,2}(?:\.\d{1,3})?$/.test(data.version) ? data.version : undefined
    switch (data.event) {
      case 'checking': if (value.stage !== 'blocked') value = initial(); break
      case 'python_available':
        if (!version) return false
        value = { stage: 'checking', dependencies: 'pending', python: { status: 'available', minimum: '3.11', version } }; break
      case 'environment': value.stage = 'environment'; break
      case 'installing': value.stage = 'installing'; value.dependencies = 'installing'; break
      case 'verifying': value.stage = 'verifying'; break
      case 'dependencies_ready': value.stage = 'starting'; value.dependencies = 'ready'; break
      case 'failed': {
        const code = CODES.has(data.code) ? data.code : 'BOOTSTRAP_FAILED'
        const pythonState = { PYTHON_NOT_FOUND: 'missing', PYTHON_VERSION_TOO_OLD: 'too_old',
          PYTHON_VENV_UNAVAILABLE: 'venv_unavailable', PYTHON_STORE_ALIAS: 'store_alias',
          PYTHON_EXECUTION_FAILED: 'unusable' }[code]
        value = { ...value, stage: 'blocked', failure_code: code,
          python: pythonState ? { status: pythonState, minimum: '3.11', ...(version ? { version } : {}) } : value.python,
          dependencies: ['PYTHON_DEPENDENCY_INSTALL_FAILED', 'PYTHON_IMPORT_CHECK_FAILED'].includes(code) ? 'failed' : value.dependencies }
        break
      }
      default: return false
    }
    return true
  }
  return {
    snapshot,
    reset() { value = initial(); buffered = '' },
    restart() { if (value.stage !== 'blocked') value = initial(); buffered = '' },
    ready() { value = { ...value, stage: 'ready', python: { ...value.python, status: 'available' }, dependencies: 'ready' }; delete value.failure_code },
    recovering() { if (value.stage !== 'blocked') value.stage = 'recovering' },
    consume(chunk) {
      let changed = false
      // A pathological installer line must not retain unbounded stderr.
      for (const part of String(chunk).split(/(?<=\n)/)) {
        buffered = (buffered + part).slice(-4096)
        if (!part.endsWith('\n')) continue
        const line = buffered.trimEnd(); buffered = ''
        if (!line.startsWith(PREFIX)) continue
        try { changed = event(JSON.parse(line.slice(PREFIX.length))) || changed } catch { /* Not a progress frame. */ }
      }
      return changed
    },
  }
}
