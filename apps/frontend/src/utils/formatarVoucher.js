
export function formatarDataVoucher(data) {
  if (!data) return 'Não informada';

  const [ano, mes, dia] = data.split('-');
  return `${dia}/${mes}/${ano}`;
}

export function formatarValorVoucher(valor) {
  if (valor === null || valor === undefined || valor === '') {
    return 'Não informado';
  }

  return Number(valor).toLocaleString('pt-BR', {
    style: 'currency',
    currency: 'BRL'
  });
}
