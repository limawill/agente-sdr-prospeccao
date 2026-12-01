import os
from google import genai
from .settings import app_settings

def gerar_mensagem_whatsapp(nome_empresa: str, cidade: str, tem_site: bool) -> str:
    """
    Utiliza a API do Google Gemini para gerar uma mensagem personalizada 
    de prospecção B2B para o WhatsApp.
    """
    # Recupera a chave de API configurada no ambiente
    api_key = app_settings.GEMINI_API_KEY
    
    if not api_key:
        return "Erro: GEMINI_API_KEY não configurada nas variáveis de ambiente."
    
    client = genai.Client(api_key=api_key)
    
    contexto_site = (
        "Eles possuem site próprio (ótimo sinal de profissionalismo)."
        if tem_site 
        else "Eles ainda não têm site cadastrado (bom gancho para ressaltar a facilidade do nosso catálogo digital)."
    )
    
    prompt = f"""
    Você é um especialista em vendas B2B da empresa 'LupaDecor' (SaaS de busca inteligente de catálogos e revestimentos para lojistas de decoração).
    
    Escreva uma mensagem curta, amigável e direta para o WhatsApp para abordar o dono/gerente do seguinte lead:
    - Nome da Loja: {nome_empresa}
    - Cidade: {cidade}
    - Contexto da Loja: {contexto_site}
    
    Diretrizes da Mensagem:
    1. Cumprimente citando o nome da loja e a cidade de forma natural.
    2. Mencione que o LupaDecor ajuda lojas de decoração a encontrarem qualquer papel de parede do acervo por foto, texto ou voz no balcão em 3 segundos.
    3. Convide para ver uma demonstração rápida de 1 minuto sem compromisso.
    4. Termine com uma pergunta simples e de baixa fricção.
    5. Use 2 a 3 emojis no máximo. Não use linguagem corporativa chata ou apelativa.
    """
    
    try:
        response = client.models.generate_content(
            model= app_settings.GOOGLE_MODEL,
            contents=prompt,
        )
        return response.text.strip()
    except Exception as e:
        return f"Erro ao gerar mensagem com Gemini: {e}"