import re
import time
from playwright.sync_api import sync_playwright
from .scraper_db import LeadModel, SessionLocal

def _extrair_emails(texto):
    """Extrai e-mails válidos de um texto usando Regex"""
    padrao = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    emails = re.findall(padrao, texto)
    # Filtra falsos positivos comuns (ex: imagens ou extensões de arquivo)
    exclusoes = ['.png', '.jpg', '.gif', '.svg', 'example.com', 'domain.com']
    emails_validos = [e for e in emails if not any(exc in e.lower() for exc in exclusoes)]
    return list(set(emails_validos))

def _extrair_whatsapp(html_content, hrefs):
    """Tenta localizar links ou padrões de WhatsApp no site"""
    # Procura por links do tipo wa.me ou api.whatsapp.com
    for href in hrefs:
        if href and ('wa.me/' in href or 'whatsapp.com' in href):
            # Tenta isolar os números do link
            match = re.search(r'[\d]{10,15}', href)
            if match:
                return match.group(0)
    
    # Procura por menções textuais de números com DDI/DDD se houver
    return None

def run_site_enricher():
    session = SessionLocal()
    
    # Busca apenas leads que TÊM site e ainda não preencheram whatsapp ou email
    leads_para_varrer = session.query(LeadModel).filter(
        LeadModel.website != None,
        LeadModel.website != "Pendente",
        ((LeadModel.whatsapp == None) | (LeadModel.email == None))
    ).all()
    
    if not leads_para_varrer:
        print("Nenhum lead com site pendente de varredura profunda encontrado no banco!")
        session.close()
        return

    print(f"Encontradas {len(leads_para_varrer)} empresas com site para varredura profunda.")

    with sync_playwright() as p:
        # Modo headless=False para você acompanhar o robô navegando nos sites se quiser, ou True para rodar em segundo plano
        browser = p.chromium.launch(headless=False, slow_mo=50)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800}
        )
        page = context.new_page()

        for lead in leads_para_varrer:
            print(f"\nAnalisando site de: {lead.name} -> {lead.website}")
            
            email_encontrado = None
            whats_encontrado = None

            # ==========================================
            # INSERIR AQUI O TRATAMENTO DE WHATSAPP DIRETO
            # ==========================================
            website = lead.website
            if website and ('whatsapp.com' in website or 'wa.me' in website):
                print(f"   [INFO] Link identificado como WhatsApp direto: {website}")
                match_whats = re.search(r'phone=(\d+)', website)
                if match_whats:
                    lead.whatsapp = match_whats.group(1)
                    print(f"   [WHATSAPP CAPTURADO DA URL]: {lead.whatsapp}")
                    session.commit()
                else:
                    print("   [INFO] Não foi possível extrair os dígitos do link do WhatsApp.")
                continue  # Pula o restante da navegação e vai para o próximo lead!
            # ==========================================

            try:
                # Acessa a página principal do site com timeout de 20 segundos
                page.goto(lead.website, timeout=20000)
                time.sleep(3) # Aguarda carregar scripts iniciais
                
                # 1. Varre a página principal em busca de e-mails e links úteis
                html_content = page.content()
                all_links = [el.get_attribute("href") for el in page.locator("a").all() if el.get_attribute("href")]
                
                # Extrai e-mails da Home
                emails_home = _extrair_emails(html_content)
                if emails_home:
                    email_encontrado = emails_home[0] # Pega o primeiro e-mail relevante
                
                # Procura WhatsApp na Home
                whats_home = _extrair_whatsapp(html_content, all_links)
                if whats_home:
                    whats_encontrado = whats_home

                # 2. Se não achou na Home, tenta navegar para páginas de Contato / Fale Conosco
                if not email_encontrado or not whats_encontrado:
                    link_contato = None
                    for link in all_links:
                        if link and any(termo in link.lower() for termo in ['contato', 'fale-conosco', 'empresa', 'sobre']):
                            link_contato = link
                            break
                    
                    if link_contato:
                        # Trata links relativos caso necessário
                        if link_contato.startswith('/'):
                            from urllib.parse import urlparse
                            parsed_url = urlparse(lead.website)
                            link_contato = f"{parsed_url.scheme}://{parsed_url.netloc}{link_contato}"
                        elif not link_contato.startswith('http'):
                            link_contato = f"{lead.website.rstrip('/')}/{link_contato.lstrip('/')}"
                        
                        print(f"   -> Entrando na página interna: {link_contato}")
                        try:
                            page.goto(link_contato, timeout=15000)
                            time.sleep(2)
                            html_contato = page.content()
                            links_contato = [el.get_attribute("href") for el in page.locator("a").all() if el.get_attribute("href")]
                            
                            if not email_encontrado:
                                emails_pagina = _extrair_emails(html_contato)
                                if emails_pagina:
                                    email_encontrado = emails_pagina[0]
                                    
                            if not whats_encontrado:
                                whats_pagina = _extrair_whatsapp(html_contato, links_contato)
                                if whats_pagina:
                                    whats_encontrado = whats_pagina
                        except Exception:
                            pass # Se falhar ao abrir a página interna, segue o baile com o que achou na home

                # Atualiza o objeto no banco caso tenha encontrado algo
                atualizou = False
                if email_encontrado:
                    lead.email = email_encontrado
                    print(f"   [E-MAIL ENCONTRADO]: {email_encontrado}")
                    atualizou = True
                    
                if whats_encontrado:
                    lead.whatsapp = whats_encontrado
                    print(f"   [WHATSAPP ENCONTRADO]: {whats_encontrado}")
                    atualizou = True

                if not atualizou:
                    print("   [INFO] Nenhum e-mail ou WhatsApp explícito no site.")

                session.commit()

            except Exception as e:
                print(f"   [ERRO] Falha ao acessar o site {lead.website}: {e}")
                
            time.sleep(2)

        browser.close()
    
    session.close()
    print("\nVarredura profunda de sites concluída e banco atualizado com sucesso!")

if __name__ == "__main__":
    run_site_enricher()