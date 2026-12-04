"""Testes da regra de negocio de quartos (QuartoService)."""

from decimal import Decimal
from uuid import uuid4

import pytest

from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.services.quarto_service import (
    HotelNaoEncontradoError,
    QuartoNaoEncontradoError,
    QuartoService,
)


@pytest.fixture
def hotel(db_session):
    cidade = Cidade(nome="Quixada")
    db_session.add(cidade)
    db_session.flush()

    hotel = Hotel(nome="Hotel Pedra", categoria_estrelas=4, cidade_id=cidade.id)
    db_session.add(hotel)
    db_session.commit()
    return hotel


def criar_quarto(service, hotel_id, numero="101", tipo="Standard"):
    return service.criar(
        hotel_id=hotel_id,
        numero=numero,
        tipo=tipo,
        preco_diaria=200.0,
        max_adultos=2,
        max_criancas=1,
    )


def test_criar_quarto_persiste_e_remove_espacos(db_session, hotel):
    service = QuartoService(db_session)

    quarto = criar_quarto(service, hotel.id, numero="  101 ", tipo=" Luxo  ")

    assert quarto.id is not None
    assert quarto.hotel_id == hotel.id
    assert quarto.numero == "101"
    assert quarto.tipo == "Luxo"
    assert quarto.preco_diaria == Decimal("200.00")
    assert quarto.max_adultos == 2
    assert quarto.max_criancas == 1


def test_criar_quarto_em_hotel_inexistente_falha(db_session):
    service = QuartoService(db_session)

    with pytest.raises(HotelNaoEncontradoError):
        criar_quarto(service, uuid4())


def test_listar_por_hotel_ordena_por_numero(db_session, hotel):
    service = QuartoService(db_session)
    for numero in ["301", "101", "201"]:
        criar_quarto(service, hotel.id, numero=numero)

    quartos = service.listar_por_hotel(hotel.id)

    assert [q.numero for q in quartos] == ["101", "201", "301"]


def test_listar_por_hotel_nao_mistura_hoteis(db_session, hotel):
    outro = Hotel(nome="Hotel Outro", categoria_estrelas=3, cidade_id=hotel.cidade_id)
    db_session.add(outro)
    db_session.commit()

    service = QuartoService(db_session)
    criar_quarto(service, hotel.id, numero="101")
    criar_quarto(service, outro.id, numero="999")

    quartos = service.listar_por_hotel(hotel.id)

    assert [q.numero for q in quartos] == ["101"]


def test_listar_por_hotel_inexistente_falha(db_session):
    with pytest.raises(HotelNaoEncontradoError):
        QuartoService(db_session).listar_por_hotel(uuid4())


def test_buscar_quarto_existente(db_session, hotel):
    service = QuartoService(db_session)
    criado = criar_quarto(service, hotel.id)

    assert service.buscar(criado.id).id == criado.id


def test_buscar_quarto_inexistente_falha(db_session):
    with pytest.raises(QuartoNaoEncontradoError):
        QuartoService(db_session).buscar(uuid4())


def test_atualizar_quarto_altera_todos_os_campos(db_session, hotel):
    service = QuartoService(db_session)
    criado = criar_quarto(service, hotel.id)

    atualizado = service.atualizar(
        quarto_id=criado.id,
        numero=" 102 ",
        tipo=" Suite ",
        preco_diaria=350.5,
        max_adultos=3,
        max_criancas=2,
    )

    assert atualizado.id == criado.id
    assert atualizado.numero == "102"
    assert atualizado.tipo == "Suite"
    assert atualizado.preco_diaria == Decimal("350.50")
    assert atualizado.max_adultos == 3
    assert atualizado.max_criancas == 2


def test_atualizar_quarto_inexistente_falha(db_session):
    with pytest.raises(QuartoNaoEncontradoError):
        QuartoService(db_session).atualizar(
            quarto_id=uuid4(),
            numero="1",
            tipo="x",
            preco_diaria=1.0,
            max_adultos=1,
            max_criancas=0,
        )


def test_excluir_quarto_remove_do_banco(db_session, hotel):
    service = QuartoService(db_session)
    criado = criar_quarto(service, hotel.id)

    service.excluir(criado.id)

    with pytest.raises(QuartoNaoEncontradoError):
        service.buscar(criado.id)
    assert service.listar_por_hotel(hotel.id) == []


def test_excluir_quarto_inexistente_falha(db_session):
    with pytest.raises(QuartoNaoEncontradoError):
        QuartoService(db_session).excluir(uuid4())
