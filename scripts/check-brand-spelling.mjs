import { execFileSync } from 'node:child_process'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const retired = ['FT', 'Share'].join('')
const sourcePattern = new RegExp(`(?<![A-Za-z0-9_-])${retired}(?![A-Za-z0-9_-])`, 'g')
// Actual URLs and compound repository/SDK identifiers are technical names.
// Keep their bytes; this check governs the spelling of the displayed brand.
export function brandSpellingIssues(text) {
  const urls = [...text.matchAll(/https?:\/\/[^\s<>"'`]+/g)].map(match => [match.index, match.index + match[0].length])
  const offsets = new Set([...text.matchAll(sourcePattern)].map(match => match.index))
  // A display label remains display text even when it contains an org/product
  // suffix that is valid as a technical repository identifier elsewhere.
  for (const field of text.matchAll(/\b(?:displayName|developerName|label|title)["']?\s*:\s*["']([^"'\n]*)/g)) {
    const start = field.index + field[0].length - field[1].length
    for (const match of field[1].matchAll(new RegExp(retired,'g'))) offsets.add(start+match.index)
  }
  return [...offsets].filter(offset => !urls.some(([start,end]) => offset >= start && offset < end))
    .sort((a,b)=>a-b).map(offset => ({offset, line:text.slice(0,offset).split('\n').length}))
}

export async function checkBrandSpelling(root = fileURLToPath(new URL('..', import.meta.url))) {
  const files = execFileSync('git',['ls-files','-z','--cached','--others','--exclude-standard'],{cwd:root}).toString().split('\0')
    .filter(file => file && /\.(?:md|txt|ts|tsx|js|mjs|py|json|html|svg|ya?ml)$/.test(file) && !file.endsWith('pnpm-lock.yaml'))
  const issues = []
  for (const file of files) {
    const content = await readFile(resolve(root,file),'utf8')
    if (content.includes('\0')) continue
    for (const issue of brandSpellingIssues(content)) issues.push(`${file}:${issue.line}`)
  }
  if (issues.length) throw Error(`Use FtShare for displayed brand text (technical URLs/identifiers stay unchanged):\n${issues.join('\n')}`)
  return {files:files.length}
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const result = await checkBrandSpelling()
  console.log(`FtShare spelling verified in ${result.files} text files`)
}
