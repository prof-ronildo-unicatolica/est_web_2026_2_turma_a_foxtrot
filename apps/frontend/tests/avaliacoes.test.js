
import test from 'node:test'
import assert from 'node:assert/strict'

import { criarAvaliacao } from '../src/services/avaliacoes.js'

const API_URL = 'http://localhost:8000/api/v1/avaliacoes'

// Teste 1 — Autenticação obrigatória
test('impede avaliação sem autenticação', async (t) => {
  const fetchMock = t.mock.method(globalThis, 'fetch')

  await assert.rejects(
    criarAvaliacao(
      { reserva_id: 'reserva-1', nota: 5 },
      null
    ),
    /Faça login para avaliar sua estadia/
  )

  assert.equal(fetchMock.mock.calls.length, 0)
})

// Teste 2 — Envio correto para a API
test('envia avaliação corretamente para a API', async (t) => {
  const fetchMock = t.mock.method(
    globalThis,
    'fetch',
    async () => ({
      ok: true,
      status: 201,
      json: async () => ({ id: 'avaliacao-1' }),
    })
  )

  const resultado = await criarAvaliacao(
    {
      reserva_id: 'reserva-1',
      nota: 5,
      comentario: '  Excelente hospedagem  ',
    },
    'token-teste'
  )

  assert.equal(resultado.id, 'avaliacao-1')
  assert.equal(fetchMock.mock.calls.length, 1)

  const [url, opcoes] = fetchMock.mock.calls[0].arguments

  assert.equal(url, API_URL)
  assert.equal(opcoes.method, 'POST')
  assert.equal(
    opcoes.headers.Authorization,
    'Bearer token-teste'
  )
  assert.equal(
    opcoes.headers['Content-Type'],
    'application/json'
  )

  assert.deepEqual(JSON.parse(opcoes.body), {
    reserva_id: 'reserva-1',
    nota: 5,
    comentario: 'Excelente hospedagem',
  })
})

// Teste 3 — Comentário opcional e conversão da nota
test('aceita comentário vazio e converte a nota', async (t) => {
  const fetchMock = t.mock.method(
    globalThis,
    'fetch',
    async () => ({
      ok: true,
      status: 201,
      json: async () => ({ id: 'avaliacao-2' }),
    })
  )

  await criarAvaliacao(
    {
      reserva_id: 'reserva-2',
      nota: '4',
      comentario: '   ',
    },
    'token-teste'
  )

  const [, opcoes] = fetchMock.mock.calls[0].arguments
  const corpo = JSON.parse(opcoes.body)

  assert.equal(corpo.nota, 4)
  assert.equal(corpo.comentario, null)
})

// Teste 4 — Sessão expirada
test('informa quando a sessão expirou', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => ({
    ok: false,
    status: 401,
    json: async () => ({
      detail: 'Não autorizado',
    }),
  }))

  await assert.rejects(
    criarAvaliacao(
      { reserva_id: 'reserva-1', nota: 4 },
      'token-expirado'
    ),
    /Sua sessão expirou/
  )
})

// Teste 5 — Avaliação duplicada
test('exibe erro de avaliação duplicada', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => ({
    ok: false,
    status: 422,
    json: async () => ({
      detail: 'Reserva já avaliada',
    }),
  }))

  await assert.rejects(
    criarAvaliacao(
      { reserva_id: 'reserva-1', nota: 5 },
      'token-teste'
    ),
    /Reserva já avaliada/
  )
})

// Teste 6 — Resposta inválida da API
test('trata erros sem resposta JSON válida', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => ({
    ok: false,
    status: 503,
    json: async () => {
      throw new SyntaxError('Resposta inválida')
    },
  }))

  await assert.rejects(
    criarAvaliacao(
      { reserva_id: 'reserva-1', nota: 3 },
      'token-teste'
    ),
    /Não foi possível registrar sua avaliação/
  )
})
