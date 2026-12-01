from src.scraper_db import LeadModel


def test_create_and_query_synthetic_lead(db_session, sample_lead):
    """Valida que o banco temporário isola os dados e persiste o LeadModel."""
    leads = db_session.query(LeadModel).all()

    assert len(leads) == 1
    assert leads[0].id == sample_lead.id
    assert leads[0].name == "Ateliê Teste Decorações"
    assert leads[0].whatsapp == "5514999990000"
    assert leads[0].status == "Novo"