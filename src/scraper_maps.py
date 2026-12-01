import re
import json
import time
from .settings import app_settings
from playwright.sync_api import sync_playwright
from . import scraper_db
from . import enricher_sites
from .data_sanitizer import DataSanitizer

agent = DataSanitizer()  # Instancia a classe de sanitização de dados

def run_prospecting_agent(cidades=None, termo_base="loja de papel de parede e decoracao"):
    """
    Executa a prospecção iterando sobre uma lista de cidades/regiões,
    enriquecendo e salvando incrementalmente no banco de dados.
    """
    if cidades is None:
        print("Nenhuma cidade fornecida. Abortando a execução.")
        return
    
    if termo_base is None:
        print("Nenhum termo base fornecido. Abortando a execução.")
        return

    # Garante que o banco e a tabela estão criados antes de começar
    scraper_db.init_db()
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=50)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800}
        )
        page = context.new_page()
        
        # Itera sobre cada cidade da lista
        for cidade in cidades:
            query = f"{termo_base} em {cidade}"
            print(f"\n========================================")
            print(f"🌍 Iniciando varredura para: {cidade}")
            print(f"🔍 Query: '{query}'")
            print(f"========================================")
            
            leads_da_cidade = []
            
            try:
                print("1. Acessando o Google Maps...")
                page.goto("https://www.google.com/maps", timeout=60000)
                time.sleep(5)
                
                print(f"2. Pesquisando por: '{query}'...")
                search_box = page.locator('input[name="q"]').first
                search_box.click()
                search_box.fill(query)
                search_box.press("Enter")
                
                print("3. Aguardando os resultados da busca...")
                page.wait_for_selector('div[role="feed"]', timeout=15000)
                
                feed = page.locator('div[role="feed"]')
                print("Rolando a página para carregar mais estabelecimentos...")
                for _ in range(3):
                    feed.evaluate("node => node.scrollBy(0, 1000)")
                    time.sleep(2)
                    
                listings = page.locator('div[role="feed"] a[href*="/maps/place/"]').all()
                print(f"Encontrados {len(listings)} links preliminares para {cidade}.")
                
                seen_urls = set()
                for listing in listings:
                    name = listing.get_attribute("aria-label")
                    link = listing.get_attribute("href")
                    
                    if link and link not in seen_urls and name:
                        seen_urls.add(link)
                        
                        is_qual = agent.is_qualified(name)
                        
                        lead_obj = {
                            "name": name,
                            "maps_url": link,
                            "address": "Pendente",
                            "city": "Pendente",
                            "state": "Pendente",
                            "phone": "Pendente",
                            "website": "Pendente",
                            "is_qualified": is_qual
                        }
                        leads_da_cidade.append(lead_obj)
                
                print(f"\nTotal de {len(leads_da_cidade)} empresas mapeadas em {cidade}. Iniciando enriquecimento...")
                
                # Enriquecimento dos leads desta cidade específica
                for index, lead in enumerate(leads_da_cidade):
                    status_txt = "APROVADO" if lead["is_qualified"] else "REVISÃO"
                    print(f"[{index + 1}/{len(leads_da_cidade)}] [{status_txt}] Enriquecendo: {lead['name']}")
                    
                    try:
                        page.goto(lead["maps_url"], timeout=30000)
                        time.sleep(2)
                        
                        # Coleta Endereço
                        address_elem = page.locator('button[data-item-id="address"]').first
                        if address_elem.count() > 0:
                            dados_endereco = agent.limpar_endereco(address_elem.inner_text())
                            if dados_endereco:
                                lead["address"] = dados_endereco["endereco"]
                                lead["city"] = dados_endereco["cidade"]
                                lead["state"] = dados_endereco["estado"]

                        # Coleta Telefone
                        phone_elem = page.locator('button[data-item-id^="phone:"]').first
                        if phone_elem.count() > 0:
                            lead["phone"] = agent.limpar_telefone(phone_elem.inner_text())

                        # Coleta Site Oficial
                        website_elem = page.locator('a[data-item-id="authority"]').first
                        if website_elem.count() > 0:
                            lead["website"] = website_elem.get_attribute("href")

                    except Exception as e:
                        print(f"Erro ao processar {lead['name']}: {e}")
                    
                    # Grava direto no banco (se já existir pela maps_url, o método de salvamento apenas ignora)
                    scraper_db.salvar_lead(lead, is_qualified=lead["is_qualified"])
                    time.sleep(1)
                    
            except Exception as e:
                print(f"Erro geral ao processar a cidade {cidade}: {e}")
            
            print(f"✅ Concluída a varredura para {cidade}.\n")
            time.sleep(3) # Pausa amigável entre uma cidade e outra

        browser.close()
        print(f"\n🎉 Processo finalizado com sucesso para todas as cidades da lista!")

if __name__ == "__main__":
    # Exemplo: Rodando para múltiplas cidades de forma sequencial e limpa
    run_prospecting_agent(app_settings.SEARCH_CITYS, termo_base=app_settings.TERMOS_BASE)
    
    # Depois roda o enriquecidor de sites em lote para todas as pendências do banco
    enricher_sites.run_site_enricher()