"""Testes das rotas /api/v1/quartos."""

from uuid import uuid4

import pytest

from app.models.cidade import Cidade
from app.models.hotel import Hotel

BASE = "/api/v1/quartos"


@pytest.fixture
def hotel(db_session):
    cidade = Cidade(nome="Quixada")
    db_session.add(cidade)
    db_session.flush()

    hotel = Hotel(nome="Hotel Pedra", categoria_estrelas=4, cidade_id=cidade.id)
    db_session.add(hotel)
    db_session.commit()
    return hotel


def payload(hotel_id, **mudancas):
    dados = {
        "hotel_id": str(hotel_id),
        "numero": "101",
        "tipo": "Standard",
        "preco_diaria": 200.0,
        "max_adultos": 2,
        "max_criancas": 1,
    }
    dados.update(mudancas)
    return dados


def test_admin_cria_quarto_e_sincroniza_catalogo(
    client, admin_headers, mongo_mock, hotel
):
    resp = client.post(BASE, json=payload(hotel.id), headers=admin_headers)

    assert resp.status_code == 201
    body = resp.json()
    assert body["hotel_id"] == str(hotel.id)
    assert body["numero"] == "101"
    assert body["preco_diaria"] == 200.0

    documento = mongo_mock["catalogo_hoteis"].replace_one.await_args.args[1]
    assert [q["numero"] for q in documento["quartos"]] == ["101"]


def test_criar_quarto_em_hotel_inexistente_retorna_404(
    client, admin_headers, mongo_mock
):
    resp = client.post(BASE, json=payload(uuid4()), headers=admin_headers)

    assert resp.status_code == 404
    mongo_mock["catalogo_hoteis"].replace_one.assert_not_awaited()


@pytest.mark.parametrize(
    "campo_invalido",
    [{"preco_diaria": -1}, {"max_adultos": 0}, {"max_criancas": -1}, {"numero": ""}],
)
def test_criar_quarto_com_dado_invalido_retorna_422(
    client, admin_headers, mongo_mock, hotel, campo_invalido
):
    resp = client.post(
        BASE, json=payload(hotel.id, **campo_invalido), headers=admin_headers
    )

    assert resp.status_code == 422


def test_cliente_comum_nao_cria_quarto(client, cliente_headers, mongo_mock, hotel):
    resp = client.post(BASE, json=payload(hotel.id), headers=cliente_headers)

    assert resp.status_code == 403
    assert client.get(f"{BASE}/hotel/{hotel.id}").json() == []


def test_listar_quartos_do_hotel_e_publico_e_ordenado(
    client, admin_headers, mongo_mock, hotel
):
    for numero in ["202", "101"]:
        client.post(BASE, json=payload(hotel.id, numero=numero), headers=admin_headers)

    resp = client.get(f"{BASE}/hotel/{hotel.id}")

    assert resp.status_code == 200
    assert [q["numero"] for q in resp.json()] == ["101", "202"]


def test_listar_quartos_de_hotel_inexistente_retorna_404(client):
    assert client.get(f"{BASE}/hotel/{uuid4()}").status_code == 404


def test_admin_atualiza_quarto(client, admin_headers, mongo_mock, hotel):
    quarto_id = client.post(
        BASE, json=payload(hotel.id), headers=admin_headers
    ).json()["id"]

    resp = client.put(
        f"{BASE}/{quarto_id}",
        json=payload(hotel.id, numero="102", tipo="Suite", preco_diaria=350.5),
        headers=admin_headers,
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == quarto_id
    assert (body["numero"], body["tipo"], body["preco_diaria"]) == (
        "102",
        "Suite",
        350.5,
    )
    documento = mongo_mock["catalogo_hoteis"].replace_one.await_args.args[1]
    assert documento["quartos"][0]["tipo"] == "Suite"


def test_atualizar_quarto_inexistente_retorna_404(
    client, admin_headers, mongo_mock, hotel
):
    resp = client.put(
        f"{BASE}/{uuid4()}", json=payload(hotel.id), headers=admin_headers
    )

    assert resp.status_code == 404


def test_admin_exclui_quarto_e_remove_do_catalogo(
    client, admin_headers, mongo_mock, hotel
):
    quarto_id = client.post(
        BASE, json=payload(hotel.id), headers=admin_headers
    ).json()["id"]

    resp = client.delete(f"{BASE}/{quarto_id}", headers=admin_headers)

    assert resp.status_code == 204
    assert client.get(f"{BASE}/hotel/{hotel.id}").json() == []
    documento = mongo_mock["catalogo_hoteis"].replace_one.await_args.args[1]
    assert documento["quartos"] == []


def test_excluir_quarto_inexistente_retorna_404(client, admin_headers, mongo_mock):
    resp = client.delete(f"{BASE}/{uuid4()}", headers=admin_headers)

    assert resp.status_code == 404


def test_cliente_comum_nao_exclui_quarto(
    client, admin_headers, cliente_headers, mongo_mock, hotel
):
    quarto_id = client.post(
        BASE, json=payload(hotel.id), headers=admin_headers
    ).json()["id"]

    resp = client.delete(f"{BASE}/{quarto_id}", headers=cliente_headers)

    assert resp.status_code == 403
    assert len(client.get(f"{BASE}/hotel/{hotel.id}").json()) == 1
