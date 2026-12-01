FROM python:3.14-slim

# Instala dependências de sistema necessárias para o Playwright rodar sem interface gráfica
RUN apt-get update && apt-get install -y \
    libglib2.0-0 \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libcups2 \
    libdbus-1-3 \
    libgdk-pixbuf-2.0-0 \
    libpango-1.0-0 \
    libx11-xcb1 \
    libxcomposite1 \
    libasound2 \
    libxdamage1 \
    libxrandr2 \
    libgbm1 \
    libpangoft2-1.0-0 \
    libfontconfig1 \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Instala o Poetry para o usuário root
RUN curl -sSL https://install.python-poetry.org | python3 -

# Define o diretório de trabalho dentro do container
WORKDIR /app

# Copia os arquivos de configuração de dependências
COPY pyproject.toml poetry.lock* ./

# Executa o poetry usando o caminho absoluto para evitar erros de PATH
RUN /root/.local/bin/poetry config virtualenvs.create false \
    && /root/.local/bin/poetry install --no-interaction --no-ansi --no-root

# Instala os binários do navegador do Playwright usando o python do ambiente
RUN python3 -m playwright install chromium

# Copia o restante do código do projeto para dentro do container
COPY . .

# Expõe a porta padrão do Streamlit
EXPOSE 8501

# Comando para iniciar o dashboard do Streamlit
CMD ["streamlit", "run", "app_dashboard.py", "--server.address=0.0.0.0"]