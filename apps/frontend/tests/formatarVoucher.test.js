
import test from 'node:test';
import assert from 'node:assert/strict';

import {
  formatarDataVoucher,
  formatarValorVoucher
} from '../src/utils/formatarVoucher.js';

test('formata check-in para o padrão brasileiro', () => {
  assert.equal(formatarDataVoucher('2026-12-20'), '20/12/2026');
});

test('formata check-out para o padrão brasileiro', () => {
  assert.equal(formatarDataVoucher('2026-12-22'), '22/12/2026');
});

test('informa quando a data não foi preenchida', () => {
  assert.equal(formatarDataVoucher(null), 'Não informada');
});

test('formata valor total em reais', () => {
  assert.match(
    formatarValorVoucher('2392.00'),
    /R\$\s*2\.392,00/
  );
});

test('informa quando o valor não está disponível', () => {
  assert.equal(formatarValorVoucher(null), 'Não informado');
});