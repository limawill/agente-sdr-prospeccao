import os
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# 1. Injeta variáveis fictícias ANTES de importar qualquer módulo de `src`
# Isso garante que `app_settings = Settings()` passe sem precisar do `.env` real
_TEST_ENV_VARS = {
    "GEMINI_API_KEY": "test-gemini-key",
    "GOOGLE_MODEL": "gemini-2.5-flash",
    "SEARCH_CITYS": '["Marília"]',
    "TERMOS_BASE": "loja de papel de parede",
    "TARGET_KEYWORDS": '["decor", "papel de parede"]',
    "EXCLUDE_KEYWORDS": '["construtora"]',
    "TELEGRAM_BOT_TOKEN": "123456:test-telegram-token",
    "WHATSAPP_TOKEN": "test-whatsapp-token",
    "WHATSAPP_PHONE_ID": "100000000000001",
    "CRM_TRIGGER_API_KEY": "test-crm-trigger-key",
}
for key, value in _TEST_ENV_VARS.items():
    os.environ.setdefault(key, value)

from src.scraper_db import Base, LeadModel


@pytest.fixture()
def db_session(tmp_path):
    """
    Cria um banco SQLite isolado em diretório temporário para cada teste,
    com suporte a Foreign Keys ativado e sem tocar em `db/prospeccao.db`.
    """
    db_file = tmp_path / "test_prospeccao.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def sample_lead(db_session):
    """Insere um lead sintético no banco de teste para uso nos cenários do agente."""
    lead = LeadModel(
        name="Ateliê Teste Decorações",
        maps_url="https://www.google.com/maps/place/Atelie+Teste/@-22.213,-49.945",
        address="Av. Sampaio Vidal, 100",
        city="Marília",
        state="SP",
        latitude=-22.213,
        longitude=-49.945,
        phone="551434000000",
        website="https://atelieteste.com.br",
        whatsapp="5514999990000",
        email="contato@atelieteste.com.br",
        is_qualified=True,
        status="Novo",
    )
    db_session.add(lead)
    db_session.commit()
    db_session.refresh(lead)
    return lead