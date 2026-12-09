// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { boardView } from '../../expansion/mot-cua-xa/plugins/lich-hen/cong/bang.js'

const data = {
  co_quan: 'UBND xã Mẫu',
  goi: [{ so: 7, quay: 1, luc: 't3' }, { so: 2, quay: 2, luc: 't2' }, { so: 1, quay: 1, luc: 't1' }],
  tiep: [8, 9],
  dang_cho: 2,
}

test('the latest call is the big one, the others are recent', () => {
  const view = boardView(data, null)
  assert.equal(view.agency, 'UBND xã Mẫu')
  assert.deepEqual(view.current, { so: 7, quay: 1 })
  assert.deepEqual(view.recent.map((call) => call.so), [2, 1])
  assert.deepEqual(view.next, [8, 9])
  assert.equal(view.waiting, 2)
  assert.deepEqual(view.fresh, [], 'nothing is announced on the first load')
})

test('a number called again is fresh again', () => {
  const first = boardView(data, null)
  const recalled = { ...data, goi: [{ so: 2, quay: 1, luc: 't4' }, ...data.goi] }
  const again = boardView(recalled, first.seen)
  assert.deepEqual(again.fresh, [{ so: 2, quay: 1 }])
  assert.deepEqual(again.current, { so: 2, quay: 1 })
  assert.deepEqual(boardView(recalled, again.seen).fresh, [], 'announced once, not on every refresh')
})

test('at most six recent calls are listed', () => {
  const goi = Array.from({ length: 10 }, (_, i) => ({ so: 20 - i, quay: 1, luc: `t${20 - i}` }))
  assert.equal(boardView({ ...data, goi }, null).recent.length, 6)
})

test('nobody called yet', () => {
  const view = boardView({ co_quan: 'X', goi: [], tiep: [], dang_cho: 0 }, null)
  assert.equal(view.current, null)
  assert.deepEqual(view.recent, [])
  assert.deepEqual(view.next, [])
})
