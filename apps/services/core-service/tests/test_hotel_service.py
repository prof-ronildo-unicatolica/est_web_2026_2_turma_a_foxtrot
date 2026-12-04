"""Testes da regra de negocio de cidades e hoteis (CidadeService, HotelService)."""

from uuid import uuid4

import pytest

from app.repositories.comodidade_repository import ComodidadeRepository
from app.services.hotel_service import (
    CidadeJaExisteError,
    CidadeNaoEncontradaError,
    CidadeService,
    ComodidadeNaoEncontradaError,
    HotelNaoEncontradoError,
    HotelService,
)


# --- CidadeService -------------------------------------------------------------


def test_criar_cidade_remove_espacos(db_session):
    cidade = CidadeService(db_session).criar("  Fortaleza  ")

    assert cidade.id is not None
    assert cidade.nome == "Fortaleza"


def test_criar_cidade_duplicada_falha_mesmo_com_espacos(db_session):
    service = CidadeService(db_session)
    service.criar("Fortaleza")

    with pytest.raises(CidadeJaExisteError):
        service.criar(" Fortaleza ")


def test_listar_cidades_em_ordem_alfabetica(db_session):
    service = CidadeService(db_session)
    for nome in ["Sobral", "Crato", "Quixada"]:
        service.criar(nome)

    assert [c.nome for c in service.listar()] == ["Crato", "Quixada", "Sobral"]


# --- HotelService --------------------------------------------------------------


@pytest.fixture
def cidade(db_session):
    return CidadeService(db_session).criar("Quixada")


def test_criar_hotel_em_cidade_existente(db_session, cidade):
    hotel = HotelService(db_session).criar(
        nome="  Hotel Pedra  ",
        cidade_id=cidade.id,
        categoria_estrelas=4,
    )

    assert hotel.id is not None
    assert hotel.nome == "Hotel Pedra"
    assert hotel.cidade_id == cidade.id
    assert hotel.categoria_estrelas == 4


def test_criar_hotel_em_cidade_inexistente_falha(db_session):
    with pytest.raises(CidadeNaoEncontradaError):
        HotelService(db_session).criar(
            nome="Hotel Fantasma",
            cidade_id=uuid4(),
            categoria_estrelas=3,
        )


def test_listar_hoteis_filtra_por_cidade(db_session, cidade):
    outra = CidadeService(db_session).criar("Sobral")
    service = HotelService(db_session)
    service.criar("Hotel B", cidade.id, 3)
    service.criar("Hotel A", cidade.id, 5)
    service.criar("Hotel Sobral", outra.id, 2)

    da_cidade = service.listar(cidade_id=cidade.id)
    todos = service.listar()

    assert [h.nome for h in da_cidade] == ["Hotel A", "Hotel B"]
    assert len(todos) == 3


def test_listar_hoteis_de_cidade_inexistente_falha(db_session):
    with pytest.raises(CidadeNaoEncontradaError):
        HotelService(db_session).listar(cidade_id=uuid4())


def test_listar_sem_avaliacoes_zera_estatisticas(db_session, cidade):
    service = HotelService(db_session)
    service.criar("Hotel Novo", cidade.id, 3)

    (hotel,) = service.listar()

    assert hotel.media_avaliacoes == 0.0
    assert hotel.quantidade_avaliacoes == 0


def test_obter_detalhe_de_hotel_existente(db_session, cidade):
    service = HotelService(db_session)
    criado = service.criar("Hotel Pedra", cidade.id, 4)

    hotel = service.obter_detalhe(criado.id)

    assert hotel.id == criado.id
    assert hotel.cidade.nome == "Quixada"
    assert hotel.quantidade_avaliacoes == 0


def test_obter_detalhe_de_hotel_inexistente_falha(db_session):
    with pytest.raises(HotelNaoEncontradoError):
        HotelService(db_session).obter_detalhe(uuid4())


def test_adicionar_comodidade_nao_duplica(db_session, cidade):
    service = HotelService(db_session)
    hotel = service.criar("Hotel Pedra", cidade.id, 4)
    wifi = ComodidadeRepository(db_session).create(nome="Wi-Fi")

    service.adicionar_comodidade(hotel.id, wifi.id)
    hotel = service.adicionar_comodidade(hotel.id, wifi.id)

    assert [c.nome for c in hotel.comodidades] == ["Wi-Fi"]


def test_adicionar_comodidade_em_hotel_inexistente_falha(db_session):
    wifi = ComodidadeRepository(db_session).create(nome="Wi-Fi")

    with pytest.raises(HotelNaoEncontradoError):
        HotelService(db_session).adicionar_comodidade(uuid4(), wifi.id)


def test_adicionar_comodidade_inexistente_falha(db_session, cidade):
    service = HotelService(db_session)
    hotel = service.criar("Hotel Pedra", cidade.id, 4)

    with pytest.raises(ComodidadeNaoEncontradaError):
        service.adicionar_comodidade(hotel.id, uuid4())
