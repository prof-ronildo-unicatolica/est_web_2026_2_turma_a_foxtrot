"""Testes unitarios do AuthService (cadastro e login, sem passar pela API)."""

import pytest

from app.core.security import decode_access_token, verify_password
from app.services.auth_service import AuthService


def test_register_salva_hash_e_nao_a_senha(db_session):
    usuario = AuthService(db_session).register(
        nome="Caio", email="caio@teste.com", senha="segredo123"
    )

    assert usuario.id is not None
    assert usuario.is_admin is False
    assert usuario.senha_hash != "segredo123"
    assert verify_password("segredo123", usuario.senha_hash)


def test_register_com_email_duplicado_falha(db_session):
    service = AuthService(db_session)
    service.register(nome="Caio", email="caio@teste.com", senha="segredo123")

    with pytest.raises(ValueError, match="E-mail já cadastrado"):
        service.register(nome="Outro", email="caio@teste.com", senha="outra456")


def test_login_valido_gera_token_com_id_do_usuario(db_session):
    service = AuthService(db_session)
    usuario = service.register(nome="Caio", email="caio@teste.com", senha="segredo123")

    token = service.login(email="caio@teste.com", senha="segredo123")

    assert token is not None
    assert decode_access_token(token)["sub"] == str(usuario.id)


def test_login_com_senha_errada_retorna_none(db_session):
    service = AuthService(db_session)
    service.register(nome="Caio", email="caio@teste.com", senha="segredo123")

    assert service.login(email="caio@teste.com", senha="errada") is None


def test_login_com_email_inexistente_retorna_none(db_session):
    assert AuthService(db_session).login(email="ninguem@teste.com", senha="x") is None
