
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.security import hash_password
from app.models.avaliacao import Avaliacao
from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.models.usuario import Usuario


BASE = "/api/v1/avaliacoes"
SENHA = "senha123"


def criar_usuario(db_session, email):
    usuario = Usuario(
        nome="Cliente de Teste",
        email=email,
        senha_hash=hash_password(SENHA),
        is_admin=False,
    )
    db_session.add(usuario)
    db_session.flush()
    return usuario


def autenticar(client, email):
    resposta = client.post(
        "/api/v1/auth/login",
        json={"email": email, "senha": SENHA},
    )
    assert resposta.status_code == 200, resposta.text
    token = resposta.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def criar_cenario(
    db_session,
    *,
    status="Confirmada",
    dias_apos_checkout=2,
    email="titular@teste.com",
):
    usuario = criar_usuario(db_session, email)

    cidade = Cidade(nome="Cidade Teste Avaliacao")
    db_session.add(cidade)
    db_session.flush()

    hotel = Hotel(
        nome="Hotel Teste Avaliacao",
        categoria_estrelas=3,
        cidade_id=cidade.id,
    )
    db_session.add(hotel)
    db_session.flush()

    quarto = Quarto(
        hotel_id=hotel.id,
        numero="101",
        tipo="Standard",
        preco_diaria=Decimal("150.00"),
        max_adultos=2,
        max_criancas=0,
    )
    db_session.add(quarto)
    db_session.flush()

    checkout = date.today() - timedelta(days=dias_apos_checkout)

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
        status=status,
    )
    db_session.add(reserva)
    db_session.commit()

    return usuario, hotel, quarto, reserva


def enviar_avaliacao(client, reserva_id, headers, nota=5):
    return client.post(
        BASE,
        headers=headers,
        json={
            "reserva_id": str(reserva_id),
            "nota": nota,
            "comentario": "Ótima hospedagem!",
        },
    )


def preparar_mongo(client):
    mongo_mock = MagicMock()
    client.app.state.mongo_db = mongo_mock
    return mongo_mock


def test_criar_avaliacao_com_reserva_valida(client, db_session):
    _, hotel, _, reserva = criar_cenario(db_session)
    headers = autenticar(client, "titular@teste.com")
    preparar_mongo(client)

    with patch(
        "app.api.v1.avaliacoes.CatalogoHotelService.sincronizar_hotel",
        new_callable=AsyncMock,
    ):
        resposta = enviar_avaliacao(client, reserva.id, headers, nota=5)

    assert resposta.status_code == 201, resposta.text
    dados = resposta.json()
    assert dados["reserva_id"] == str(reserva.id)
    assert dados["hotel_id"] == str(hotel.id)
    assert dados["nota"] == 5

    avaliacao = db_session.query(Avaliacao).filter(
        Avaliacao.reserva_id == reserva.id
    ).first()
    assert avaliacao is not None
    assert avaliacao.nota == 5


def test_outro_usuario_nao_pode_avaliar_reserva(client, db_session):
    criar_cenario(db_session)
    criar_usuario(db_session, "outro@teste.com")
    db_session.commit()

    headers = autenticar(client, "outro@teste.com")
    preparar_mongo(client)

    resposta = enviar_avaliacao(
        client,
        db_session.query(Reserva).first().id,
        headers,
    )

    assert resposta.status_code == 404


def test_reserva_cancelada_nao_pode_ser_avaliada(client, db_session):
    _, _, _, reserva = criar_cenario(
        db_session,
        status="Cancelada",
    )
    headers = autenticar(client, "titular@teste.com")
    preparar_mongo(client)

    resposta = enviar_avaliacao(client, reserva.id, headers)

    assert resposta.status_code == 409


def test_reserva_pendente_nao_pode_ser_avaliada(client, db_session):
    _, _, _, reserva = criar_cenario(
        db_session,
        status="Pendente",
    )
    headers = autenticar(client, "titular@teste.com")
    preparar_mongo(client)

    resposta = enviar_avaliacao(client, reserva.id, headers)

    assert resposta.status_code == 409


def test_avaliacao_duplicada_retorna_409(client, db_session):
    _, _, _, reserva = criar_cenario(db_session)
    headers = autenticar(client, "titular@teste.com")
    preparar_mongo(client)

    with patch(
        "app.api.v1.avaliacoes.CatalogoHotelService.sincronizar_hotel",
        new_callable=AsyncMock,
    ):
        primeira = enviar_avaliacao(client, reserva.id, headers)
        segunda = enviar_avaliacao(client, reserva.id, headers)

    assert primeira.status_code == 201, primeira.text
    assert segunda.status_code == 409, segunda.text


@pytest.mark.parametrize("nota", [0, 6, -1])
def test_nota_invalida_retorna_422(client, db_session, nota):
    _, _, _, reserva = criar_cenario(db_session)
    headers = autenticar(client, "titular@teste.com")
    preparar_mongo(client)

    resposta = enviar_avaliacao(
        client,
        reserva.id,
        headers,
        nota=nota,
    )

    assert resposta.status_code == 422


def test_sem_autenticacao_nao_pode_avaliar(client, db_session):
    _, _, _, reserva = criar_cenario(db_session)
    preparar_mongo(client)

    resposta = client.post(
        BASE,
        json={
            "reserva_id": str(reserva.id),
            "nota": 5,
            "comentario": "Teste",
        },
    )

    assert resposta.status_code in (401, 403)

def test_checkout_futuro_nao_permite_avaliacao(client, db_session):
    _, _, _, reserva = criar_cenario(
        db_session,
        dias_apos_checkout=-1,
    )
    headers = autenticar(client, "titular@teste.com")
    preparar_mongo(client)

    resposta = enviar_avaliacao(client, reserva.id, headers)

    assert resposta.status_code == 409
    assert resposta.json()["detail"] == (
        "A reserva so pode ser avaliada apos o check-out."
    )