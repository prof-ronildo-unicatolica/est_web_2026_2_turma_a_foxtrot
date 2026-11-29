
from datetime import date, timedelta
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models.reserva import Reserva
from app.services.avaliacao_service import validar_reserva_para_avaliacao


def criar_banco_simulado(reserva=None):
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = reserva
    return db


def criar_reserva(status="Confirmada", data_checkout=None):
    reserva = MagicMock(spec=Reserva)
    reserva.id = uuid4()
    reserva.usuario_id = uuid4()
    reserva.status = status
    reserva.data_checkout = (
        data_checkout
        if data_checkout is not None
        else date.today() - timedelta(days=1)
    )
    return reserva


def test_reserva_inexistente_retorna_404():
    db = criar_banco_simulado()

    with pytest.raises(HTTPException) as exc:
        validar_reserva_para_avaliacao(
            db=db,
            reserva_id=uuid4(),
            usuario_id=uuid4(),
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Reserva nao encontrada."


def test_reserva_de_outro_usuario_retorna_404():
    db = criar_banco_simulado(reserva=None)

    with pytest.raises(HTTPException) as exc:
        validar_reserva_para_avaliacao(
            db=db,
            reserva_id=uuid4(),
            usuario_id=uuid4(),
        )

    assert exc.value.status_code == 404


def test_reserva_cancelada_nao_pode_ser_avaliada():
    reserva = criar_reserva(status="Cancelada")
    db = criar_banco_simulado(reserva)

    with pytest.raises(HTTPException) as exc:
        validar_reserva_para_avaliacao(
            db=db,
            reserva_id=reserva.id,
            usuario_id=reserva.usuario_id,
        )

    assert exc.value.status_code == 409
    assert exc.value.detail == (
        "Apenas reservas confirmadas podem ser avaliadas."
    )


def test_checkin_pendente_nao_pode_ser_avaliado():
    reserva = criar_reserva(status="Pendente")
    db = criar_banco_simulado(reserva)

    with pytest.raises(HTTPException) as exc:
        validar_reserva_para_avaliacao(
            db=db,
            reserva_id=reserva.id,
            usuario_id=reserva.usuario_id,
        )

    assert exc.value.status_code == 409


def test_check_out_na_data_atual_nao_permite_avaliacao():
    reserva = criar_reserva(data_checkout=date.today())
    db = criar_banco_simulado(reserva)

    with pytest.raises(HTTPException) as exc:
        validar_reserva_para_avaliacao(
            db=db,
            reserva_id=reserva.id,
            usuario_id=reserva.usuario_id,
        )

    assert exc.value.status_code == 409
    assert exc.value.detail == (
        "A reserva so pode ser avaliada apos o check-out."
    )


def test_check_out_futuro_nao_permite_avaliacao():
    reserva = criar_reserva(
        data_checkout=date.today() + timedelta(days=1)
    )
    db = criar_banco_simulado(reserva)

    with pytest.raises(HTTPException) as exc:
        validar_reserva_para_avaliacao(
            db=db,
            reserva_id=reserva.id,
            usuario_id=reserva.usuario_id,
        )

    assert exc.value.status_code == 409


def test_reserva_confirmada_com_checkout_passado_pode_ser_avaliada():
    reserva = criar_reserva(
        data_checkout=date.today() - timedelta(days=1)
    )
    db = criar_banco_simulado(reserva)

    resultado = validar_reserva_para_avaliacao(
        db=db,
        reserva_id=reserva.id,
        usuario_id=reserva.usuario_id,
    )

    assert resultado == reserva
