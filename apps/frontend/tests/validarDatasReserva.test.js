
import test from 'node:test'
import assert from 'node:assert/strict'

import { datasReservaValidas } from '../src/utils/validarDatasReserva.js'

test('aceita check-out posterior ao check-in', () => {
  assert.equal(
    datasReservaValidas('2026-12-10', '2026-12-15'),
    true
  )
})

test('rejeita check-out igual ao check-in', () => {
  assert.equal(
    datasReservaValidas('2026-12-10', '2026-12-10'),
    false
  )
})

test('rejeita check-out anterior ao check-in', () => {
  assert.equal(
    datasReservaValidas('2026-12-15', '2026-12-10'),
    false
  )
})

test('rejeita datas não preenchidas', () => {
  assert.equal(datasReservaValidas('', '2026-12-15'), false)
  assert.equal(datasReservaValidas('2026-12-10', ''), false)
})