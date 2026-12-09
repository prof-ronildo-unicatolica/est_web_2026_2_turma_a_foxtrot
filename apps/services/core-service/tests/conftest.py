import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import configure_mappers, sessionmaker

from app.core.database import get_db
from app.main import app
from app.core.config import settings


# Ativa o modo de teste
settings.TESTING = True

# Base principal
from app.models.base import Base
from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.models.avaliacao import Avaliacao

# Importar todos os models para registrá-los no Base.metadata
from app.models.tutorial import (
    Disciplina,
    Linguagem,
    Professor,
    ProfessorDetail,
    Stack,
    Tecnologia,
)
from app.models.usuario import Usuario

print("MODELS CARREGADOS NO CONFTEST:")
print(sorted(Base.registry._class_registry.keys()))

configure_mappers()

print("MAPPERS CONFIGURADOS NO CONFTEST")

# Banco SQLite em arquivo temporário para os testes
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    # Desativamos raise_server_exceptions para validar retornos de erro 500
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c

    app.dependency_overrides.clear()

# --- Fixtures compartilhadas pelos testes de API ---------------------------------


def _headers_de(db_session, email: str, is_admin: bool) -> dict:
    """Cria um usuario direto no banco e devolve o header com o JWT dele."""
    from app.core.security import create_access_token

    usuario = Usuario(
        nome="Usuario de Teste",
        email=email,
        senha_hash="hash-nao-usado-no-teste",
        is_admin=is_admin,
    )
    db_session.add(usuario)
    db_session.commit()
    db_session.refresh(usuario)

    token = create_access_token(str(usuario.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(db_session):
    return _headers_de(db_session, "admin@teste.com", is_admin=True)


@pytest.fixture
def cliente_headers(db_session):
    return _headers_de(db_session, "cliente@teste.com", is_admin=False)


@pytest.fixture
def mongo_mock(client):
    """Troca o MongoDB por um mock: as rotas sincronizam o catalogo sem rede."""
    from unittest.mock import AsyncMock, MagicMock

    mongo = MagicMock()
    colecao = mongo["catalogo_hoteis"]
    colecao.replace_one = AsyncMock()
    colecao.find.return_value.to_list = AsyncMock(return_value=[])

    client.app.state.mongo_db = mongo
    return mongo
