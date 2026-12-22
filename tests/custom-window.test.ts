import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { runInNewContext } from 'node:vm'

const html = readFileSync(new URL('../view/kline.html', import.meta.url), 'utf8')
const between = (a: string, b: string) => html.slice(html.indexOf(a), html.indexOf(b, html.indexOf(a)))
const api = runInNewContext(between('function exchangeClockValue(', 'function activeCustomWindow(')
  + ';({dateInputTimestamp, dateInputValue, rowsInCustomWindow, customWindowCoverage})', { exchangeTimezone: 'Asia/Shanghai' })
const close = (value: string) => Date.parse(value + '+08:00') / 1000
const candle = (open: string, end: string) => ({open_time: close(open), time: close(end)})

test('ambiguous and invalid exchange wall times are rejected', () => {
  assert.equal(api.dateInputTimestamp('2026-12-18', false, '10:00'), close('2026-12-18T10:00'))
  assert.equal(api.dateInputValue(close('2026-12-18T00:30')), '2026-12-18')
  assert.equal(api.dateInputTimestamp('2026-02-30'), null)
  assert.equal(api.dateInputTimestamp('2026-03-08', false, '02:30', 'America/New_York'), null)
  assert.equal(api.dateInputTimestamp('2026-11-01', false, '01:30', 'America/New_York'), null)
  assert.equal(api.dateInputTimestamp('2026-12-18', false, '10:00', 'America/New_York'), Date.parse('2026-12-18T15:00Z') / 1000)
})

test('15m window includes whole bars across sessions and never snaps or expands an empty window', () => {
  const rows = [
    candle('2026-12-17T14:15', '2026-12-17T14:30'),
    candle('2026-12-17T14:30', '2026-12-17T14:45'),
    candle('2026-12-17T14:45', '2026-12-17T15:00'),
    candle('2026-12-18T09:30', '2026-12-18T09:45'),
    candle('2026-12-18T09:45', '2026-12-18T10:00'),
    candle('2026-12-18T10:00', '2026-12-18T10:15'),
  ]
  const bounds = {start_date: '2026-12-17', end_date: '2026-12-18', start_time: '14:30', end_time: '10:00'}
  assert.deepEqual([...api.rowsInCustomWindow(rows, bounds, true)], rows.slice(1, 5))
  assert.ok(api.customWindowCoverage(rows, bounds, 'Asia/Shanghai'))
  assert.ok(!api.customWindowCoverage(rows, {...bounds, start_date: '2026-12-16'}, 'Asia/Shanghai'))
  const lunch = {...bounds, start_date: '2026-12-18', start_time: '11:30', end_time: '13:00'}
  assert.equal(api.rowsInCustomWindow(rows, lunch, true).length, 0)
  const withUnknownOpen = [{time: rows[1].time}, ...rows.slice(2)]
  assert.deepEqual([...api.rowsInCustomWindow(withUnknownOpen, bounds, true)], rows.slice(2, 5))
})
