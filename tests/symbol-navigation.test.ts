import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  clearPendingSymbolNavigation,
  disposeSymbolNavigation,
  registerSymbolNavigator,
  requestSymbolNavigation,
} from '../src/client/symbol-navigation.ts'

test('symbol navigation queues until a chart is ready and then opens it', async () => {
  const calls: { symbol: string; name?: string }[] = []
  assert.equal(requestSymbolNavigation('conversation-a', '600106.XSHG', '重庆路桥'), true)
  const dispose = registerSymbolNavigator('conversation-a', (symbol, name) => {
    calls.push({ symbol, name })
  })
  await Promise.resolve()
  assert.deepEqual(calls, [{ symbol: '600106.XSHG', name: '重庆路桥' }])

  assert.equal(requestSymbolNavigation('conversation-a', '600519.XSHG'), true)
  await Promise.resolve()
  assert.equal(calls[1]?.symbol, '600519.XSHG')
  assert.equal(calls[1]?.name, undefined)

  dispose()
  assert.equal(requestSymbolNavigation('conversation-a', '300750.XSHE', '宁德时代'), true)
  await Promise.resolve()
  assert.equal(calls.length, 2)
  const disposeAgain = registerSymbolNavigator('conversation-a', (symbol, name) => {
    calls.push({ symbol, name })
  })
  await Promise.resolve()
  assert.deepEqual(calls[2], { symbol: '300750.XSHE', name: '宁德时代' })
  disposeAgain()
})

test('symbol navigation keeps conversations isolated and rejects empty symbols', async () => {
  const seen: string[] = []
  const dispose = registerSymbolNavigator('conversation-b', symbol => {
    seen.push(symbol)
  })
  assert.equal(requestSymbolNavigation('conversation-a', '600106.XSHG'), true)
  assert.equal(requestSymbolNavigation('conversation-b', '   '), false)
  assert.equal(requestSymbolNavigation('', '600106.XSHG'), false)
  await Promise.resolve()
  assert.deepEqual(seen, [])
  clearPendingSymbolNavigation('conversation-a')
  dispose()
  registerSymbolNavigator('conversation-a', symbol => {
    seen.push(symbol)
  })
  await Promise.resolve()
  assert.deepEqual(seen, [])
})

test('plugin disposal drops both pending requests and live openers', async () => {
  const seen: string[] = []
  registerSymbolNavigator('conversation-dispose', symbol => {
    seen.push(symbol)
  })
  disposeSymbolNavigation()
  assert.equal(requestSymbolNavigation('conversation-dispose', '600106.XSHG'), true)
  await Promise.resolve()
  assert.deepEqual(seen, [])
  disposeSymbolNavigation()
})
