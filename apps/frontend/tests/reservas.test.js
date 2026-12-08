
import test from 'node:test'
import assert from 'node:assert/strict'

import {
  listarReservas,
  buscarReservaPorId,
  criarReserva,
  cancelarReserva,
} from '../src/services/reservas.js'

const BASE_URL = 'http://localhost:8000/api/v1/reservas'

function simularResposta(t, { ok = true, status = 200, dados = {} } = {}) {
  return t.mock.method(globalThis, 'fetch', async () => ({
    ok,
    status,
    json: async () => dados,
  }))
}

// LISTAGEM DE RESERVAS

test('lista as reservas retornadas pela API', async (t) => {
  const reservas = [{ id: 'r1' }, { id: 'r2' }]
  const fetchMock = simularResposta(t, { dados: reservas })

  assert.deepEqual(await listarReservas('token-teste'), reservas)
  assert.equal(fetchMock.mock.calls.length, 1)

  const [url, opcoes] = fetchMock.mock.calls[0].arguments

  assert.equal(url, BASE_URL)
  assert.equal(opcoes.headers.Authorization, 'Bearer token-teste')
})

test('trata erro de acesso na listagem', async (t) => {
  simularResposta(t, {
    ok: false,
    status: 403,
    dados: { detail: 'Acesso negado' },
  })

  await assert.rejects(
    listarReservas('token'),
    /Acesso negado/
  )
})

test('usa mensagem padrão quando a listagem retorna JSON inválido', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => ({
    ok: false,
    status: 500,
    json: async () => {
      throw new SyntaxError('JSON inválido')
    },
  }))

  await assert.rejects(
    listarReservas('token'),
    /Não foi possível carregar suas reservas/
  )
})

// CONSULTA DE RESERVAS

test('consulta reserva por ID com URL segura e token', async (t) => {
  const fetchMock = simularResposta(t, {
    dados: { id: 'reserva/1', status: 'Confirmada' },
  })

  const reserva = await buscarReservaPorId(
    'reserva/1',
    'token-teste'
  )

  assert.equal(reserva.status, 'Confirmada')

  const [url, opcoes] = fetchMock.mock.calls[0].arguments

  assert.equal(url, `${BASE_URL}/reserva%2F1`)
  assert.equal(opcoes.headers.Authorization, 'Bearer token-teste')
})

test('trata falha na consulta de reserva', async (t) => {
  simularResposta(t, {
    ok: false,
    status: 500,
    dados: {},
  })

  await assert.rejects(
    buscarReservaPorId('r1', 'token'),
    /Não foi possível consultar a reserva/
  )
})

// CRIAÇÃO DE RESERVAS

test('envia criação de reserva com dados corretos', async (t) => {
  const fetchMock = simularResposta(t, {
    status: 202,
    dados: { id: 'r3' },
  })

  const payload = {
    quarto_id: 'q1',
    data_checkin: '2026-12-20',
    data_checkout: '2026-12-22',
    quantidade_adultos: 2,
    early_checkin: true,
    late_checkout: true,
  }

  const resultado = await criarReserva(payload, 'token-teste')

  assert.deepEqual(resultado, { id: 'r3' })

  const [url, opcoes] = fetchMock.mock.calls[0].arguments

  assert.equal(url, BASE_URL)
  assert.equal(opcoes.method, 'POST')
  assert.equal(opcoes.headers.Authorization, 'Bearer token-teste')
  assert.equal(opcoes.headers['Content-Type'], 'application/json')
  assert.deepEqual(JSON.parse(opcoes.body), payload)
})

test('exibe erro de validação ao criar reserva', async (t) => {
  simularResposta(t, {
    ok: false,
    status: 422,
    dados: { mensagem: 'Datas inválidas' },
  })

  await assert.rejects(
    criarReserva({ quarto_id: 'q1' }, 'token'),
    /Datas inválidas/
  )
})

test('trata falha interna na criação de reserva', async (t) => {
  simularResposta(t, {
    ok: false,
    status: 500,
    dados: {},
  })

  await assert.rejects(
    criarReserva({ quarto_id: 'q1' }, 'token'),
    /Não foi possível enviar a reserva para processamento/
  )
})

// CANCELAMENTO DE RESERVAS

test('solicita cancelamento com método e token corretos', async (t) => {
  const fetchMock = simularResposta(t, {
    dados: { status: 'Cancelada' },
  })

  const resultado = await cancelarReserva('r/1', 'token-teste')

  assert.deepEqual(resultado, { status: 'Cancelada' })

  const [url, opcoes] = fetchMock.mock.calls[0].arguments

  assert.equal(url, `${BASE_URL}/r%2F1/cancelar`)
  assert.equal(opcoes.method, 'POST')
  assert.equal(opcoes.headers.Authorization, 'Bearer token-teste')
})

test('trata erro 404 no cancelamento', async (t) => {
  simularResposta(t, {
    ok: false,
    status: 404,
    dados: {},
  })

  await assert.rejects(
    cancelarReserva('r1', 'token'),
    /Cancelamento indisponível ou reserva não encontrada/
  )
})

test('trata erro 405 no cancelamento', async (t) => {
  simularResposta(t, {
    ok: false,
    status: 405,
    dados: {},
  })

  await assert.rejects(
    cancelarReserva('r1', 'token'),
    /Cancelamento indisponível ou reserva não encontrada/
  )
})

test('exibe mensagem da API quando reserva já foi cancelada', async (t) => {
  simularResposta(t, {
    ok: false,
    status: 409,
    dados: { detail: 'Reserva já cancelada' },
  })

  await assert.rejects(
    cancelarReserva('r1', 'token'),
    /Reserva já cancelada/
  )
})

test('usa mensagem padrão em falha de cancelamento', async (t) => {
  simularResposta(t, {
    ok: false,
    status: 500,
    dados: null,
  })

  await assert.rejects(
    cancelarReserva('r1', 'token'),
    /Não foi possível cancelar a reserva/
  )
})
