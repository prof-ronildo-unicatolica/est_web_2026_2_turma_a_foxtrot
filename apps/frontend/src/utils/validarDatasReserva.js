
function dataCalendarioValida(data) {
  if (typeof data !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(data)) {
    return false
  }

  const [ano, mes, dia] = data.split('-').map(Number)
  const calendario = new Date(Date.UTC(ano, mes - 1, dia))

  return (
    calendario.getUTCFullYear() === ano &&
    calendario.getUTCMonth() === mes - 1 &&
    calendario.getUTCDate() === dia
  )
}

export function datasReservaValidas(checkin, checkout, hoje = new Date()) {
  const dataHoje = [
    hoje.getFullYear(),
    String(hoje.getMonth() + 1).padStart(2, '0'),
    String(hoje.getDate()).padStart(2, '0')
  ].join('-')

  return (
    dataCalendarioValida(checkin) &&
    dataCalendarioValida(checkout) &&
    checkin >= dataHoje &&
    checkout > checkin
  )
}
