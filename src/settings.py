from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    
    # 🤖 INTELIGÊNCIA ARTIFICIAL (Google Gemini)
    GEMINI_API_KEY: str
    GOOGLE_MODEL: str
    
    SEARCH_CITYS: list[str]
    TERMOS_BASE: str
    
    TARGET_KEYWORDS: list[str]
    EXCLUDE_KEYWORDS: list[str]


    TELEGRAM_BOT_TOKEN: str
    WHATSAPP_TOKEN: str
    WHATSAPP_PHONE_ID: str
    CRM_TRIGGER_API_KEY: str

    # ⚙️ CONFIGURAÇÃO DO PYDANTIC
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"  # Ignora variáveis que o Docker põe no sistema mas que não listamos aqui
    )

# Instancia o objeto. Se falhar aqui, o app nem liga!
app_settings = Settings()