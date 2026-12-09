"""Testes das rotas /api/v1/cidades."""

BASE = "/api/v1/cidades"


def test_admin_cria_cidade(client, admin_headers):
    resp = client.post(
        BASE,
        json={"nome": "Quixada", "limite_territorial": {"uf": "CE"}},
        headers=admin_headers,
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["id"]
    assert body["nome"] == "Quixada"
    assert body["limite_territorial"] == {"uf": "CE"}


def test_criar_cidade_duplicada_retorna_409(client, admin_headers):
    client.post(BASE, json={"nome": "Quixada"}, headers=admin_headers)

    resp = client.post(BASE, json={"nome": "Quixada"}, headers=admin_headers)

    assert resp.status_code == 409
    assert "Quixada" in resp.json()["detail"]


def test_criar_cidade_com_nome_vazio_retorna_422(client, admin_headers):
    resp = client.post(BASE, json={"nome": ""}, headers=admin_headers)

    assert resp.status_code == 422


def test_cliente_comum_nao_cria_cidade(client, cliente_headers):
    resp = client.post(BASE, json={"nome": "Quixada"}, headers=cliente_headers)

    assert resp.status_code == 403
    assert client.get(BASE).json() == []


def test_criar_cidade_sem_token_e_barrado(client):
    resp = client.post(BASE, json={"nome": "Quixada"})

    assert resp.status_code in (401, 403)


def test_listar_cidades_e_publico_e_ordenado(client, admin_headers):
    for nome in ["Sobral", "Crato"]:
        client.post(BASE, json={"nome": nome}, headers=admin_headers)

    resp = client.get(BASE)

    assert resp.status_code == 200
    assert [c["nome"] for c in resp.json()] == ["Crato", "Sobral"]
