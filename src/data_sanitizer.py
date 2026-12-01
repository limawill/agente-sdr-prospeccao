import re
from .settings import app_settings

class DataSanitizer:
    def __init__(self):
        pass



    def limpar_telefone(self, telefone:str) -> str | None:
        """
            Normaliza um número de telefone, removendo caracteres não numéricos
            e adicionando o código do país (55) quando necessário.
        """
        if not telefone or telefone == "Pendente":
            return None
        digits = re.sub(r'\D', '', telefone)
        if len(digits) in [10, 11] and not digits.startswith('55'):
            digits = '55' + digits
        return digits

    def _separar_endereco(self, endereco:str)-> dict | None:
        """
        Separa um endereço completo em endereço, cidade e estado.
        """
        if not endereco:
            return None

        padrao = r'^(.+),\s*([^,]+?)\s+([A-Z]{2}),\s*\d{8}$'
        resultado = re.match(padrao, endereco.strip())

        if not resultado:
            return None

        return {
            "endereco": resultado.group(1).strip(),
            "cidade": resultado.group(2).strip(),
            "estado": resultado.group(3).strip()
        }

    def limpar_endereco(self, endereco)-> dict | None:
        """Remove quebras de linha (\n), caracteres de ícones indesejados e separa os componentes"""
        if not endereco or endereco == "Pendente":
            return None

        endereco_limpo = re.sub(r'[\n\r\t]', ' ', endereco)
        endereco_limpo = re.sub(r'[^\w\s\u00C0-\u00FF,\.-/ºª]', '', endereco_limpo)
        endereco_limpo = re.sub(r'\s+', ' ', endereco_limpo).strip()

        return self._separar_endereco(endereco_limpo)

    def is_qualified(self, name):
        """Filtra o nome da empresa para garantir que é do nicho de decoração/papel de parede"""
        name_lower = name.lower()

        target_keywords = app_settings.TARGET_KEYWORDS

        exclude_keywords = app_settings.EXCLUDE_KEYWORDS

        for exclude in exclude_keywords:
            if exclude in name_lower and "decor" not in name_lower:
                return False

        for keyword in target_keywords:
            if keyword in name_lower:
                return True

        return False
    
    


    def extrair_coordenadas(self, url:str) -> dict | None:
        """
        Extrai a latitude e longitude limpas de uma maps_url do Google Maps.
        Retorna um dicionário com floats prontos para uso em mapas.
        """
        if not url:
            return None

        # Procura o padrão !3d(latitude)!4d(longitude)
        match = re.search(r'!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)', url)

        if match:
            return {
                "lat": float(match.group(1)),
                "lon": float(match.group(2))
            }
        return None
