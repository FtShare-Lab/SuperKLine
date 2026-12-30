import { useState, type CSSProperties } from 'react'

const control: CSSProperties = {
  boxSizing: 'border-box', height: 28, border: '1px solid var(--border, #c2c6cb)',
  borderRadius: 4, padding: '0 8px', color: 'inherit', background: 'transparent', font: 'inherit',
}

function shortIssue(issue: string) {
  if (issue.includes('无法连接依赖下载站点')) return '依赖下载失败，请检查网络'
  const reason = issue.match(/ — ([^\n]+)/)?.[1]
  if (reason) return 'Python 环境未就绪 · ' + reason
  return issue.replace(/。$/, '')
}

type Props = {
  issue: string
  working: boolean
  path: string
  setPath: (path: string) => void
  choose: (prepare: boolean) => Promise<void>
}

export function PythonEnvironmentNotice({ issue, working, path, setPath, choose }: Props) {
  const [open, setOpen] = useState(false)
  const summary = shortIssue(issue)
  return <section aria-label="Python 环境" style={{ padding: '3px 10px', font: '12px/1.4 system-ui, sans-serif', borderBottom: '1px solid var(--border, #c2c6cb)' }}>
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, minHeight: 24 }}>
      <span role="status" title={issue} style={{ flex: 1, minWidth: 0, overflow: 'hidden', whiteSpace: 'nowrap', textOverflow: 'ellipsis' }}>
        {summary}
      </span>
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}
        style={{ ...control, height: 22, flexShrink: 0, cursor: 'pointer' }}>{open ? '收起' : '设置'}</button>
    </div>
    {open && <>
      <div style={{ overflowY: 'auto', maxHeight: 48, overflowWrap: 'anywhere', whiteSpace: 'pre-line' }} hidden={summary === issue.replace(/。$/, '')}>{issue}</div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, margin: '4px 0' }}>
        <input aria-label="Python 路径" placeholder="Python 可执行文件路径" value={path}
          onChange={e => setPath(e.target.value)} disabled={working} style={{ ...control, flex: '1 1 140px', minWidth: 0 }} />
        <button type="button" style={control} disabled={working} onClick={() => void choose(false)}>{path.trim() ? '使用此路径' : '重新检测'}</button>
        <button type="button" style={control} disabled={working} onClick={() => void choose(true)}>{working ? '处理中…' : '准备环境'}</button>
      </div>
    </>}
  </section>
}
