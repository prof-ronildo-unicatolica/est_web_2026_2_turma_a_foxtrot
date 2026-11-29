
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
import asyncio

from app.models.avaliacao import Avaliacao
from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.models.usuario import Usuario
from app.services.catalogo_hotel_service import CatalogoHotelService


def test_calcula_media_e_quantidade_de_avaliacoes(db_session):
    usuario = Usuario(
        nome="Cliente Teste",
        email="media@teste.com",
        senha_hash="senha_hash_teste",
        is_admin=False,
    )
    db_session.add(usuario)
    db_session.flush()

    cidade = Cidade(nome="Cidade Teste Media")
    db_session.add(cidade)
    db_session.flush()

    hotel = Hotel(
        nome="Hotel Teste Media",
        categoria_estrelas=3,
        cidade_id=cidade.id,
    )
    db_session.add(hotel)
    db_session.flush()

    quarto = Quarto(
        hotel_id=hotel.id,
        numero="201",
        tipo="Standard",
        preco_diaria=Decimal("150.00"),
        max_adultos=2,
        max_criancas=0,
    )
    db_session.add(quarto)
    db_session.flush()

    notas = [4, 5]

    for indice, nota in enumerate(notas):
        checkout = date.today() - timedelta(days=indice + 2)

        reserva = Reserva(
            usuario_id=usuario.id,
            quarto_id=quarto.id,
            data_checkin=checkout - timedelta(days=2),
            data_checkout=checkout,
            quantidade_adultos=1,
            quantidade_criancas=0,
            quantidade_bebes=0,
            tarifa_tipo="flexivel",
            valor_total=Decimal("300.00"),
            status="Confirmada",
        )
        db_session.add(reserva)
        db_session.flush()

        avaliacao = Avaliacao(
            reserva_id=reserva.id,
            hotel_id=hotel.id,
            nota=nota,
            comentario="Teste de média",
        )
        db_session.add(avaliacao)

    db_session.commit()

    mongo_db = MagicMock()
    mongo_db.__getitem__.return_value.replace_one = AsyncMock()

    servico = CatalogoHotelService(db_session, mongo_db)

    asyncio.run(servico.sincronizar_hotel(hotel.id))

    mongo_db["catalogo_hoteis"].replace_one.assert_awaited_once()

    argumentos = mongo_db["catalogo_hoteis"].replace_one.await_args
    documento = argumentos.args[1]

    assert documento["media_avaliacoes"] == 4.5
    assert documento["quantidade_avaliacoes"] == 2
    assert documento["hotel_id"] == str(hotel.id)


def test_media_sem_avaliacoes_retorna_zero(db_session):
    cidade = Cidade(nome="Cidade Sem Avaliacoes")
    db_session.add(cidade)
    db_session.flush()

    hotel = Hotel(
        nome="Hotel Sem Avaliacoes",
        categoria_estrelas=3,
        cidade_id=cidade.id,
    )
    db_session.add(hotel)
    db_session.commit()

    mongo_db = MagicMock()
    mongo_db.__getitem__.return_value.replace_one = AsyncMock()

    servico = CatalogoHotelService(db_session, mongo_db)

    asyncio.run(servico.sincronizar_hotel(hotel.id))

    argumentos = mongo_db["catalogo_hoteis"].replace_one.await_args
    documento = argumentos.args[1]

    assert documento["media_avaliacoes"] == 0.0
    assert documento["quantidade_avaliacoes"] == 0
