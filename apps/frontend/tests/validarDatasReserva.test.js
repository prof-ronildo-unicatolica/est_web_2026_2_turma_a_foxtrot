
import test from 'node:test'
import assert from 'node:assert/strict'
import { datasReservaValidas } from '../src/utils/validarDatasReserva.js'

const hoje = new Date(2026, 11, 10)

test('aceita datas futuras válidas', () => {
  assert.equal(datasReservaValidas('2027-01-15', '2027-01-17', hoje), true)
})

test('aceita check-in no dia atual', () => {
  assert.equal(datasReservaValidas('2026-12-10', '2026-12-15', hoje), true)
})

test('rejeita check-out igual ao check-in', () => {
  assert.equal(datasReservaValidas('2027-01-15', '2027-01-15', hoje), false)
})

test('rejeita check-out anterior ao check-in', () => {
  assert.equal(datasReservaValidas('2027-01-17', '2027-01-15', hoje), false)
})

test('rejeita datas não preenchidas', () => {
  assert.equal(datasReservaValidas('', '2027-01-17', hoje), false)
  assert.equal(datasReservaValidas('2027-01-15', '', hoje), false)
})

test('rejeita check-in no passado', () => {
  assert.equal(datasReservaValidas('2026-12-09', '2026-12-15', hoje), false)
})

test('rejeita datas inexistentes ou malformadas', () => {
  assert.equal(datasReservaValidas('2027-02-30', '2027-03-05', hoje), false)
  assert.equal(datasReservaValidas('2027-13-01', '2027-13-05', hoje), false)
  assert.equal(datasReservaValidas('2027-2-01', '2027-03-05', hoje), false)
})

test('aceita 29 de fevereiro em ano bissexto', () => {
  assert.equal(datasReservaValidas('2028-02-29', '2028-03-01', hoje), true)
  assert.equal(datasReservaValidas('2027-02-29', '2027-03-01', hoje), false)
})
