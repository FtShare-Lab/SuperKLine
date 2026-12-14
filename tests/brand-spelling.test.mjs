import test from 'node:test'
import assert from 'node:assert/strict'
import {brandSpellingIssues,checkBrandSpelling} from '../scripts/check-brand-spelling.mjs'
const old = ['FT','Share'].join('')
test('brand text is checked without rewriting repository, SDK or environment identifiers',()=>{
  assert.equal(brandSpellingIssues(`${old} 配置 / Register ${old} for free`).length,2)
  assert.equal(brandSpellingIssues(`<strong>${old}</strong>`).length,1)
  assert.equal(brandSpellingIssues(`{developerName: "${old}-Lab", label: "${old}-MCP"}`).length,2)
  assert.deepEqual(brandSpellingIssues(`FtShare https://github.com/${old}-Lab/${old}-python-sdk FTSHARE_API_KEY ${old}Client`),[])
})
test('tracked source, metadata, documentation and generated copies use FtShare',async()=>{
  await checkBrandSpelling()
})
