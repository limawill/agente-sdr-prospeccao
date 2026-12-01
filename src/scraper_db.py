from pathlib import Path
from datetime import datetime
from .data_sanitizer import DataSanitizer
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Float

agent = DataSanitizer()  # Instancia a classe de sanitização de dados

def _cria_tabela() -> str:
    """
    Cria o diretório do banco na raiz do projeto
    e retorna a URL de conexão SQLite.
    """

    # Sobe de src/ para a raiz do projeto
    raiz_projeto = Path(__file__).resolve().parent.parent

    # Diretório db na raiz
    dir_banco = raiz_projeto / "db"
    dir_banco.mkdir(parents=True, exist_ok=True)

    # Caminho do arquivo SQLite
    dir_path = dir_banco / "prospeccao.db"

    return f"sqlite:///{dir_path}"


# Conexão SQLite (facílima de migrar para PostgreSQL amanhã alterando apenas esta string)
DB_URL = _cria_tabela()
engine = create_engine(DB_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class LeadModel(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    maps_url = Column(String, unique=True, index=True)
    address = Column(String, default="Pendente")
    city = Column(String, default="Pendente")
    state = Column(String, default="Pendente")
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    phone = Column(String, nullable=True)
    website = Column(String, nullable=True)

    # NOVOS CAMPOS PARA O ENRIQUECIMENTO PROFUNDO
    whatsapp = Column(String, nullable=True)       # WhatsApp garimpado no site
    email = Column(String, nullable=True)          # E-mail garimpado no site

    # Campo chave para diferenciar os aprovados dos descartados para revisão
    is_qualified = Column(Boolean, default=True)
    status = Column(String, default="Novo")
    created_at = Column(DateTime, default=datetime.utcnow)

def init_db():
    """Cria a tabela no banco de dados."""
    Base.metadata.create_all(bind=engine)

def salvar_lead(lead_data, is_qualified=True):
    """
    Salva o lead na mesma tabela, definindo se ele é qualificado ou descartado 
    através do parâmetro is_qualified. Evita duplicatas pela maps_url.
    """
    session = SessionLocal()
    try:
        maps_url = lead_data.get("maps_url")
        existe = session.query(LeadModel).filter_by(maps_url=maps_url).first()
        if existe:
            return
            
        # Extrai as coordenadas usando a classe de sanitização antes de criar o modelo
        lat = None
        lon = None
        if maps_url:
            coords = agent.extrair_coordenadas(maps_url)
            if coords:
                lat = coords.get("lat")
                lon = coords.get("lon")

        novo_lead = LeadModel(
            name=lead_data.get("name"),
            maps_url=maps_url,
            address=lead_data.get("address", "Pendente"),
            city=lead_data.get("city", "Pendente"),
            state=lead_data.get("state", "Pendente"),
            latitude=lat,
            longitude=lon,
            phone=lead_data.get("phone"),
            website=lead_data.get("website"),
            whatsapp=lead_data.get("whatsapp"),
            email=lead_data.get("email"),
            is_qualified=is_qualified,
            status="Novo" if is_qualified else "Descartado"
        )
        
        session.add(novo_lead)
        session.commit()
    except Exception as e:
        session.rollback()
        print(f"Erro ao salvar lead no banco: {e}")
    finally:
        session.close()