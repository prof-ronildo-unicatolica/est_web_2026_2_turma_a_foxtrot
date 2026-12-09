"""Testes das rotas /api/v1/hoteis."""

from uuid import uuid4

import pytest

from app.models.cidade import Cidade
from app.models.comodidade import Comodidade

BASE = "/api/v1/hoteis"


@pytest.fixture
def cidade(db_session):
    cidade = Cidade(nome="Quixada")
    db_session.add(cidade)
    db_session.commit()
    return cidade


def criar_hotel(client, headers, cidade_id, nome="Hotel Pedra", estrelas=4):
    return client.post(
        BASE,
        json={
            "nome": nome,
            "cidade_id": str(cidade_id),
            "categoria_estrelas": estrelas,
        },
        headers=headers,
    )


def test_admin_cria_hotel_e_sincroniza_catalogo(
    client, admin_headers, mongo_mock, cidade
):
    resp = criar_hotel(client, admin_headers, cidade.id)

    assert resp.status_code == 201
    body = resp.json()
    assert body["nome"] == "Hotel Pedra"
    assert body["categoria_estrelas"] == 4
    assert body["cidade"]["nome"] == "Quixada"

    replace_one = mongo_mock["catalogo_hoteis"].replace_one
    replace_one.assert_awaited_once()
    filtro, documento = replace_one.await_args.args
    assert filtro == {"hotel_id": body["id"]}
    assert documento["nome"] == "Hotel Pedra"


def test_criar_hotel_em_cidade_inexistente_retorna_404(
    client, admin_headers, mongo_mock
):
    resp = criar_hotel(client, admin_headers, uuid4())

    assert resp.status_code == 404
    mongo_mock["catalogo_hoteis"].replace_one.assert_not_awaited()


@pytest.mark.parametrize("estrelas", [0, 6])
def test_criar_hotel_com_estrelas_fora_de_1_a_5_retorna_422(
    client, admin_headers, mongo_mock, cidade, estrelas
):
    resp = criar_hotel(client, admin_headers, cidade.id, estrelas=estrelas)

    assert resp.status_code == 422


def test_cliente_comum_nao_cria_hotel(client, cliente_headers, mongo_mock, cidade):
    resp = criar_hotel(client, cliente_headers, cidade.id)

    assert resp.status_code == 403
    assert client.get(BASE).json() == []


def test_listar_hoteis_filtra_por_cidade(
    client, admin_headers, mongo_mock, cidade, db_session
):
    outra = Cidade(nome="Sobral")
    db_session.add(outra)
    db_session.commit()
    criar_hotel(client, admin_headers, cidade.id, nome="Hotel B")
    criar_hotel(client, admin_headers, cidade.id, nome="Hotel A")
    criar_hotel(client, admin_headers, outra.id, nome="Hotel Sobral")

    todos = client.get(BASE)
    filtrados = client.get(BASE, params={"cidade_id": str(cidade.id)})

    assert len(todos.json()) == 3
    assert [h["nome"] for h in filtrados.json()] == ["Hotel A", "Hotel B"]
    assert filtrados.json()[0]["quantidade_avaliacoes"] == 0


def test_listar_hoteis_de_cidade_inexistente_retorna_404(client):
    resp = client.get(BASE, params={"cidade_id": str(uuid4())})

    assert resp.status_code == 404


def test_detalhe_do_hotel(client, admin_headers, mongo_mock, cidade):
    hotel_id = criar_hotel(client, admin_headers, cidade.id).json()["id"]

    resp = client.get(f"{BASE}/{hotel_id}")

    assert resp.status_code == 200
    assert resp.json()["id"] == hotel_id
    assert resp.json()["media_avaliacoes"] == 0.0


def test_detalhe_de_hotel_inexistente_retorna_404(client):
    assert client.get(f"{BASE}/{uuid4()}").status_code == 404


def test_adicionar_comodidade_sincroniza_catalogo(
    client, admin_headers, mongo_mock, cidade, db_session
):
    wifi = Comodidade(nome="Wi-Fi")
    db_session.add(wifi)
    db_session.commit()
    hotel_id = criar_hotel(client, admin_headers, cidade.id).json()["id"]

    resp = client.post(
        f"{BASE}/{hotel_id}/comodidades/{wifi.id}", headers=admin_headers
    )

    assert resp.status_code == 200
    documento = mongo_mock["catalogo_hoteis"].replace_one.await_args.args[1]
    assert [c["nome"] for c in documento["comodidades"]] == ["Wi-Fi"]


def test_adicionar_comodidade_inexistente_retorna_404(
    client, admin_headers, mongo_mock, cidade
):
    hotel_id = criar_hotel(client, admin_headers, cidade.id).json()["id"]

    resp = client.post(
        f"{BASE}/{hotel_id}/comodidades/{uuid4()}", headers=admin_headers
    )

    assert resp.status_code == 404


def test_adicionar_comodidade_em_hotel_inexistente_retorna_404(
    client, admin_headers, mongo_mock
):
    resp = client.post(
        f"{BASE}/{uuid4()}/comodidades/{uuid4()}", headers=admin_headers
    )

    assert resp.status_code == 404


def test_buscar_no_catalogo_repassa_os_filtros_ao_mongo(client, mongo_mock, cidade):
    colecao = mongo_mock["catalogo_hoteis"]
    colecao.find.return_value.to_list.return_value = [{"nome": "Hotel Pedra"}]

    resp = client.get(
        f"{BASE}/buscar",
        params={"cidade_id": str(cidade.id), "categoria_estrelas": 4},
    )

    assert resp.status_code == 200
    assert resp.json() == [{"nome": "Hotel Pedra"}]
    colecao.find.assert_called_once_with(
        {"cidade.id": str(cidade.id), "categoria_estrelas": 4},
        {"_id": 0},
    )


def test_buscar_no_catalogo_com_estrelas_invalidas_retorna_422(client, mongo_mock):
    resp = client.get(f"{BASE}/buscar", params={"categoria_estrelas": 9})

    assert resp.status_code == 422
