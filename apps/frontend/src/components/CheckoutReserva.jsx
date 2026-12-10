import { useState, useEffect } from 'react';
import { criarReserva, buscarReservaPorId } from '../services/reservas';
import { datasReservaValidas } from '../utils/validarDatasReserva';
import { formatarDataVoucher, formatarValorVoucher } from '../utils/formatarVoucher';


export default function CheckoutReserva({ quartoId, token }) {
  const [dataCheckin, setDataCheckin] = useState('');
  const [dataCheckout, setDataCheckout] = useState('');
  const [adultos, setAdultos] = useState(1);
  const [tarifa, setTarifa] = useState('flexivel');
  const [earlyCheckin, setEarlyCheckin] = useState(false);
  const [lateCheckout, setLateCheckout] = useState(false);
  const [status, setStatus] = useState('idle');
  const [mensagemErro, setMensagemErro] = useState('');
  const [reservaId, setReservaId] = useState(null);
  const [statusFinal, setStatusFinal] = useState('');
  const [reservaConfirmada, setReservaConfirmada] = useState(null);

  // Lógica de Polling: Consulta o backend a cada 2 segundos
  useEffect(() => {
    let intervalId;

    const consultarStatus = async () => {
      try {
        const dadosReserva = await buscarReservaPorId(reservaId, token);
        console.log('Estado atual no backend:', dadosReserva.status);

        if (dadosReserva.status !== 'Pendente') {
          setStatusFinal(dadosReserva.status);
          setReservaConfirmada(dadosReserva);
          setStatus('success');
          clearInterval(intervalId);
        }
      } catch (erro) {
        console.error(erro);
        setMensagemErro('Erro ao verificar o estado da reserva.');
        setStatus('error');
        clearInterval(intervalId);
      }
    };

    if (reservaId && status === 'loading') {
      intervalId = setInterval(consultarStatus, 2000);
    }

    return () => clearInterval(intervalId); // Limpa o intervalo ao desmontar o componente
  }, [reservaId, status, token]);


  const handleSubmeter = async (e) => {
    e.preventDefault();

    // Valida as datas antes de enviar a reserva
    if (!datasReservaValidas(dataCheckin, dataCheckout)) {
      setMensagemErro(
      'Informe datas válidas. O check-in não pode estar no passado e o check-out deve ser posterior ao check-in.'
    );
      setStatus('error');
      return;
    }

    setStatus('loading');
    setMensagemErro('');
    setReservaId(null);


    const payload = {
      quarto_id: quartoId,
      data_checkin: dataCheckin,
      data_checkout: dataCheckout,
      quantidade_adultos: parseInt(adultos, 10),
      idades_criancas: [],
      early_checkin: earlyCheckin,
      late_checkout: lateCheckout,
      necessita_berco: false,
      tarifa_tipo: tarifa,
      servicos_adicionais_ids: []
    };

    try {
      const resposta = await criarReserva(payload, token);
      setReservaId(resposta.id); // Guardamos o ID recebido para disparar o useEffect (polling)
    } catch (erro) {
      setMensagemErro(erro.message);
      setStatus('error');
    }
  };

  return (
    <div className="checkout-container" style={{ padding: '20px', border: '1px solid #ccc', borderRadius: '8px', maxWidth: '500px', margin: '0 auto' }}>
      <h2>Finalizar Reserva</h2>

      {status === 'error' && (
      <p role="alert" style={{ color: 'red', fontWeight: 'bold' }}>
        {mensagemErro}
      </p>
      )}

      {status === 'success' && (
        <div style={{ padding: '15px', backgroundColor: statusFinal === 'Cancelada' ? '#f8d7da' : '#d4edda', color: statusFinal === 'Cancelada' ? '#721c24' : '#155724', borderRadius: '5px' }}>
          <h3>Processo Concluído!</h3>


          {statusFinal === 'Confirmada' && reservaConfirmada && (
            <>
              <p>
                <strong>Número da reserva:</strong> {reservaConfirmada.id}
              </p>
              <p>
                <strong>Check-in:</strong>{' '}
                {formatarDataVoucher(reservaConfirmada.data_checkin)}
              </p>
              <p>
                <strong>Check-out:</strong>{' '}
                {formatarDataVoucher(reservaConfirmada.data_checkout)}

              </p>

              <p>
                <strong>Valor total:</strong>{' '}
                {formatarValorVoucher(reservaConfirmada.valor_total)}

              </p>

            </>

          )}


          <p>O estado final da sua reserva é: <strong>{statusFinal}</strong></p>
        </div>
      )}

      {status !== 'success' && (
        <form onSubmit={handleSubmeter} style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
          <div>
            <label htmlFor="checkout-checkin" style={{ display: 'block', marginBottom: '5px' }}>Data de Check-in:</label>
            <input id="checkout-checkin" type="date" required value={dataCheckin} onChange={(e) => setDataCheckin(e.target.value)} style={{ width: '100%', padding: '8px' }} />
          </div>

          <div>
            <label htmlFor="checkout-checkout" style={{ display: 'block', marginBottom: '5px' }}>Data de Check-out:</label>
            <input id="checkout-checkout" type="date" required value={dataCheckout} onChange={(e) => setDataCheckout(e.target.value)} style={{ width: '100%', padding: '8px' }} />
          </div>

          <div>
            <label htmlFor="checkout-adultos" style={{ display: 'block', marginBottom: '5px' }}>Quantidade de Adultos:</label>
            <input id="checkout-adultos" type="number" min="1" required value={adultos} onChange={(e) => setAdultos(e.target.value)} style={{ width: '100%', padding: '8px' }} />
          </div>

          <div>
            <label htmlFor="checkout-tarifa" style={{ display: 'block', marginBottom: '5px' }}>Tipo de Tarifa:</label>
            <select id="checkout-tarifa" value={tarifa} onChange={(e) => setTarifa(e.target.value)} style={{ width: '100%', padding: '8px' }}>
              <option value="flexivel">Flexível</option>
              <option value="nao_reembolsavel">Não Reembolsável</option>
            </select>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <label htmlFor="early-checkin">
              <input
                id="early-checkin"
                type="checkbox"
                checked={earlyCheckin}
                onChange={(e) => setEarlyCheckin(e.target.checked)}
              />
              {' '}Early Check-in (entrada antecipada)
            </label>

            <label htmlFor="late-checkout">
              <input
                id="late-checkout"
                type="checkbox"
                checked={lateCheckout}
                onChange={(e) => setLateCheckout(e.target.checked)}
              />
              {' '}Late Checkout (saída tardia)
            </label>
          </div>

          <button type="submit" disabled={status === 'loading'} style={{ padding: '10px', backgroundColor: '#0056b3', color: 'white', border: 'none', borderRadius: '4px', cursor: status === 'loading' ? 'not-allowed' : 'pointer' }}>
            {status === 'loading' ? 'A Processar no Backend...' : 'Confirmar Reserva'}
          </button>
        </form>
      )}
    </div>
  );
}