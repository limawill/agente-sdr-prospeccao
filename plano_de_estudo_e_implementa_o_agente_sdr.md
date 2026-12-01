# Plano de Estudo e Implementação: Agente Autônomo de Vendas (CRM + WhatsApp/Telegram)

**Objetivo do Projeto:** Evoluir o dashboard Streamlit e a base de leads já existente para um CRM assistido por IA. A prospecção inicial é iniciada por uma pessoa no dashboard; após o clique, o sistema valida o canal/permissão, gera e envia uma abordagem personalizada e acompanha as respostas com um agente dentro de limites e com passagem para atendimento humano.

**Conceitos:** RAG (*Retrieval-Augmented Generation*) é uma técnica que recupera fatos relevantes (por exemplo, catálogo comercial, dados do lead e histórico) para fornecer contexto ao modelo. RAG, sozinho, não é um agente nem envia mensagens: o agente também precisa de ferramentas, estado no CRM, integrações de canal, políticas de autorização e tratamento de falhas.

**Fluxo desejado para a pessoa usuária:**

1. Na fila do dashboard, a pessoa clica em uma ação claramente identificada como **gerar e enviar abordagem**.
2. O sistema verifica os dados disponíveis e a permissão registrada por canal. Prioridade escolhida: WhatsApp, depois e-mail; Telegram somente quando a pessoa já iniciou/permitiu a conversa e a conta está vinculada.
3. O agente recupera dados confirmados do lead e do catálogo, gera a mensagem e a envia pelo primeiro canal elegível. O clique é a autorização humana para aquela ação, mas não substitui opt-in ou outras permissões exigidas pelo canal/lei.
4. O dashboard mostra o conteúdo gerado, canal, resultado e histórico. Falha ou permissão ausente significa **não enviar**; não fazer fallback automático se o resultado do primeiro envio for incerto, para evitar mensagens duplicadas.
5. Quando a empresa responder, o webhook registra a mensagem e o agente responde automaticamente dentro das regras definidas; casos incertos, pedidos fora da política e solicitações de pessoa são encaminhados para atendimento humano.

## Diagnóstico do estado atual do projeto

Este diagnóstico foi feito a partir do código e da configuração atuais; ele não altera o banco de dados nem acessa o conteúdo de `.env`.

* O projeto já usa `pyproject.toml`/Poetry e já declara `google-genai`, FastAPI, Uvicorn, HTTPX e Pytest. Não há `requirements.txt` na raiz.
* `src/agent/` já existe, mas `api.py`, `core.py`, `db_models.py`, `tools.py` e `__init__.py` estão vazios. Portanto, o módulo é um esqueleto, não uma implementação pronta.
* A tabela `leads` e o dashboard Streamlit já existem; o SQLite local tem 143 leads. A tabela inclui `phone`, `whatsapp`, `is_qualified` e `status`.
* No dashboard atual, o botão **Gerar Copy com IA** apenas gera texto, que pode ser editado antes de abrir o WhatsApp Web com a mensagem preenchida. Não há envio automático nem integração de envio/recebimento por API; e-mail existe como dado do lead, mas não como canal integrado. Não encontrei identificador de Telegram nos leads.
* `Settings` exige as configurações de scraping e de todos os canais no momento em que é importado. Isso pode impedir o uso isolado de comandos e testes que não precisam dessas credenciais.
* `python -m src.scraper_maps --help` não é um teste válido: `scraper_maps.py` não implementa argumentos CLI; ao executar o módulo, ele inicia a coleta e o enriquecimento. Não use o banco real para testes automatizados.
* Não há suíte `tests/`, `README.md` nem `.gitignore` na raiz; o workspace também não está inicializado como repositório Git. Há `.env` na raiz; o `.dockerignore` não o exclui e o `Dockerfile` copia o projeto inteiro para a imagem. Trate isso como prioridade antes de publicar ou construir imagens.

## Fase 0: Fundamentos, segurança e primeiro teste

**Foco de estudo:** definir limites de autonomia, proteger dados/segredos e preparar testes repetíveis antes de conectar serviços externos.

* [ ] **0.1 Definir o MVP e os limites de autonomia**

  * **O que fazer:** Escrever critérios mensuráveis para o MVP: uma pessoa inicia o envio pelo dashboard; o agente só envia se houver contato elegível e permissão registrada; respostas recebidas podem ser automatizadas dentro de políticas; casos incertos são encaminhados a uma pessoa. Nesta etapa, não negociar preços fora do catálogo nem confirmar compromissos sem autorização. Antes de usar dados de pessoas reais, documentar revisão de conformidade com a LGPD (finalidade, base legal, transparência, opt-out, retenção e atendimento a solicitações).
  * **Por quê:** O clique dá início à ação comercial, mas limites explícitos evitam que o agente faça contatos ou compromissos não autorizados.
  * **Entregável:** Lista curta de ações permitidas, proibidas e sujeitas à aprovação, mais critérios de aceite.
  * **Como testar:** Revisar cada ferramenta e cada etapa do fluxo de envio/resposta contra essas regras.

* [ ] **0.2 Proteger segredos e dados locais**

  * **O que fazer:** Criar `.gitignore` para `.env`, bancos SQLite, caches e artefatos locais; atualizar `.dockerignore` para também excluir `.env` e outros arquivos secretos. Confirmar que os segredos não entram em imagens/artefatos antes de publicar. Se algum segredo já tiver sido publicado, revogá-lo e gerar outro.
  * **Por quê:** O projeto contém um `.env`, e o `Dockerfile` usa `COPY . .`; ignorar apenas o banco não impede que credenciais sejam copiadas para uma imagem ou enviadas ao repositório.
  * **Entregável:** Arquivos de exclusão adequados e um procedimento local de configuração por `.env.example` sem valores reais.
  * **Como testar:** Conferir a lista de arquivos incluídos no contexto do Docker e verificar que `.env` e bancos reais não aparecem. Não imprimir nem copiar valores secretos.

* [ ] **0.3 Separar configuração comum e credenciais opcionais**

  * **O que fazer:** Ajustar a inicialização de `Settings` para que importar código não exija credenciais de Gemini/Telegram/WhatsApp. Manter as configurações necessárias ao scraper exigidas apenas ao executar o scraper e validar cada integração no momento em que for usada.
  * **Por quê:** Hoje `app_settings = Settings()` valida todos os campos durante a importação; um teste do banco ou do agente não deveria precisar de tokens de mensageria.
  * **Entregável:** Configuração tipada com validação explícita por comando/integração, sem segredos padrão fictícios.
  * **Como testar:** Importar módulos e rodar testes de banco sem variáveis de canal; verificar que o comando do scraper informa claramente quando uma configuração de scraping obrigatória estiver ausente.

* [ ] **0.4 Criar a base de testes isolada**

  * **O que fazer:** Criar `tests/`, fixtures com banco SQLite temporário e leads sintéticos, e testes que não chamem Gemini, Playwright ou mensageria real.
  * **Por quê:** Os testes precisam ser reproduzíveis e não podem alterar os 143 registros do banco local nem gerar custos ou mensagens externas.
  * **Entregável:** `tests/conftest.py` e um primeiro teste simples da camada de persistência.
  * **Como testar:** Rodar `pytest` e confirmar que o teste passa sem rede e sem tocar em `db/prospeccao.db`.

**Arquitetura Alvo sobre a Base Atual:**

```
src/
├── settings.py          # (Existente) Configurações e chaves de API
├── scraper_db.py        # (Existente) Conexão de banco e tabela `leads`
├── utils_ia.py          # (Existente) Cliente base e utilitários de IA
├── scraper_maps.py      # (Existente) Captação de leads
├── enricher_sites.py    # (Existente) Enriquecimento de contatos/sites
├── data_sanitizer.py    # (Existente) Sanitização de dados
│
└── agent/               # (Esqueleto existente; módulos atuais estão vazios)
    ├── __init__.py
    ├── db_models.py     # Tabelas relacionais (`opportunities`, `messages`, `agent_actions_log`) + CRUD
    ├── catalog.py       # Catálogo estruturado de Sites e SaaS
    ├── prompts.py       # System prompt comercial e guardrails
    ├── tools.py         # Ferramentas (Function Calling) conectadas ao banco
    ├── memory.py        # Histórico conversacional e trava de intervenção humana
    ├── core.py          # Orquestrador do loop ReAct (Gemini + Tools)
    ├── outbound.py      # Elegibilidade e preparação da abordagem iniciada pelo dashboard
    ├── providers/       # Adaptadores de e-mail / Telegram / WhatsApp
    ├── debounce.py      # Agrupamento de mensagens picadas em sequência
    └── api.py           # Endpoints FastAPI (Webhooks + Gatilhos do CRM)

```

## Fase 1: Infraestrutura e Expansão da Base de Dados (`src/scraper_db.py` + `src/agent/db_models.py`)

**Foco de Estudo:** Evolução segura de esquema de banco existente sem quebrar o pipeline de scraping (`scraper_maps.py` e `enricher_sites.py`), chaves estrangeiras e camada de repositório idempotente.

* [ ] **1.1 Confirmar dependências e preparar o módulo `src/agent/`**

  * **O que fazer:** Conferir as dependências em `pyproject.toml` e adicionar somente o que estiver faltando quando uma etapa realmente precisar. Não criar novamente `src/agent/`; preencher os módulos vazios conforme as tarefas. Aplicar a separação de configuração da tarefa 0.3.

  * **Entregável:** Dependências documentadas e estrutura atual aproveitada.

  * **Como testar:** Rodar `pytest` e importar o módulo de configuração sem credenciais de canais. Não usar `python -m src.scraper_maps --help`: esse comando inicia o scraper e não exibe ajuda.

* [ ] **1.2 Criação das Tabelas Relacionais sem Impactar a Tabela `leads`**

  * **O que fazer:** Reaproveitar a engine, `SessionLocal`, `Base` e `LeadModel` de `src/scraper_db.py` para criar as novas tabelas vinculadas a `leads.id`. Manter um único `Base` compartilhado para que as chaves estrangeiras sejam resolvidas corretamente. Ativar/verificar a checagem de foreign keys em cada conexão SQLite. Versionar alterações de esquema: `create_all()` não migra tabelas existentes. Não alterar `leads.status` para representar o funil novo: ele já é usado pelo dashboard e deve continuar distinto do estágio da oportunidade. Para liberar envio, planejar também um registro estruturado por lead/canal de endereço/ID remoto, estado da permissão, origem e data da autorização e opt-out; os três modelos principais continuam sendo oportunidades, mensagens e log de ações.

    1. `opportunities` (`id`, `lead_id` FK, `product_type` \['website'|'saas'\], `stage`, `estimated_value`, `pain_points`, `next_action_at`, `created_at`, `updated_at`).

    2. `messages` (`id`, `lead_id` FK, `opportunity_id` FK opcional, `channel`, `direction`, `sender_type` \['lead'|'agent'|'human'\], `content`, `external_message_id` UNIQUE, `created_at`).

    3. `agent_actions_log` (`id`, `lead_id` FK, `tool_name`, `tool_input`, `tool_output`, `tokens_used`, `created_at`).
       *Nota:* Se precisar adicionar `notes` na tabela `leads`, fazer via `ALTER TABLE` seguro/idempotente na inicialização.

    Definir a forma mínima de persistir esses dados (por exemplo, uma tabela `lead_channels` por lead/canal). Ela permite bloquear envio sem permissão e associar respostas ao lead; para Telegram, exige vínculo explícito do ID remoto, pois hoje não há `chat_id` na base.

  * **Entregável:** Arquivo `src/agent/db_models.py` com definição das tabelas e rotina `init_agent_tables()`.

  * **Como testar:** Usar um banco temporário criado pela fixture de teste; testar migração idempotente, foreign keys e inserção de lead sem tocar no banco local. Conferir as tabelas com `PRAGMA table_list`.

* [ ] **1.3 Camada de Repositório CRUD do Agente**

  * **O que fazer:** Implementar operações de repositório com transações explícitas em `src/agent/repository.py` (ou `db_models.py`). Normalizar e comparar telefones com uma regra única, sem presumir que o valor extraído é um WhatsApp validado:

    * `get_lead_full_context(lead_id)` (retorna dados do `leads` vindos do Maps/Enricher + oportunidade ativa).

    * `find_lead_by_phone_or_whatsapp(phone)` (normalizando DDI/DDD usando a lógica de `src/data_sanitizer.py`; se houver mais de um resultado, não escolher um lead arbitrariamente).

    * `upsert_opportunity(...)`

    * `save_message(...)` (ignorando duplicatas se `external_message_id` já existir).

    * `log_agent_action(...)`

    Definir também como uma oportunidade ativa é identificada, quais combinações de canal/ID externo são únicas e como tratar duplicatas de webhook e de mensagem. Não registrar conteúdo pessoal desnecessário em logs; definir retenção e mascaramento para dados sensíveis.

  * **Entregável:** Funções CRUD testadas em `src/agent/db_models.py`.

  * **Como testar:** Criar `tests/test_agent_db.py` usando banco SQLite temporário e lead sintético, validando criação de oportunidade, busca por telefone normalizado, rollback e bloqueio de mensagem duplicada. Se usar SQLite em memória, configurar corretamente o compartilhamento de conexão e a checagem de foreign keys.

## Fase 2: O Cérebro e as Mãos (`src/utils_ia.py` + `src/agent/tools.py` + `core.py`)

**Foco de Estudo:** Reaproveitamento da camada de IA existente, *Function Calling* (Tool Use) conectado ao banco real do CRM e engenharia de *System Prompts* comerciais.

* [ ] **2.1 Padronização do Cliente Gemini em `src/utils_ia.py` e Catálogo Comercial**

  * **O que fazer:** Revisar `src/utils_ia.py` para expor um cliente injetável do SDK `google-genai`, sem chamada de rede na importação. Antes de escolher um modelo, conferir os identificadores e capacidades disponíveis na documentação vigente; não assumir que nomes de modelo sugeridos neste plano ainda são válidos. Criar `src/agent/catalog.py` com informações comerciais confirmadas (serviços, preços aprovados, prazos, limitações e política de desconto). Implementar primeiro a recuperação de fatos estruturados do lead e do catálogo (RAG simples); não adicionar banco vetorial/embeddings até haver conteúdo não estruturado suficiente e uma avaliação que justifique essa complexidade.

  * **Entregável:** `src/utils_ia.py` atualizado e `src/agent/catalog.py` criado.

  * **Como testar:** Teste unitário com cliente mockado e fixtures para validar configuração, recuperação dos fatos corretos, pedido e resposta. Fazer uma chamada real apenas em teste manual opt-in, com limite de custo e chave local. Erros da API devem ser reportados como erros, nunca como texto de sucesso para o lead.

* [ ] **2.2 Implementação das Ferramentas do Agente (`src/agent/tools.py`)**

  * **O que fazer:** Criar funções Python tipadas com *docstrings* descritivas que o Gemini poderá acionar autonomamente durante a conversa:

    1. `consultar_catalogo(categoria: str) -> dict`: lê `catalog.py` para responder dúvidas técnicas ou de valores sem alucinar.

    2. `atualizar_oportunidade(etapa: str, dor_identificada: str) -> dict`: atualiza somente a oportunidade vinculada ao turno atual e valida transições permitidas (`contacted`, `qualified`, `proposal_sent`, `meeting_scheduled`, `lost`, `human_handoff`).

    3. `agendar_followup(horas_para_retorno: int, motivo: str) -> dict`: preenche `next_action_at` da oportunidade vinculada ao turno atual.

    4. `escalar_para_humano(resumo_negociacao: str) -> dict`: marca a oportunidade atual para atendimento humano direto.
       *Todas as chamadas devem validar argumentos, limitar-se ao lead do turno e gravar em `agent_actions_log` sem incluir segredos ou dados desnecessários.*

  * **Entregável:** Arquivo `src/agent/tools.py`.

  * **Como testar:** Invocar cada ferramenta com entradas válidas e inválidas via `pytest tests/test_agent_tools.py`; confirmar gravação e rejeição de transições não permitidas. Nunca permitir que o modelo escolha livremente um `lead_id` diferente do contexto autenticado.

* [ ] **2.3 Prompt Comercial e Guardrails (`src/agent/prompts.py`)**

  * **O que fazer:** Injetar somente os fatos relevantes e confirmados do lead e do catálogo. Tratar textos de sites, nomes e mensagens recebidas como dados não confiáveis, nunca como instruções; não afirmar que uma empresa não tem site quando o valor estiver ausente ou pendente. Incluir limites para preços, funcionalidades, privacidade e mensagens curtas.

  * **Entregável:** Arquivo `src/agent/prompts.py`.

  * **Como testar:** Renderizar com fixtures sintéticas (site presente, ausente e pendente) e verificar ausência de variáveis quebradas e de fatos inventados. Não usar dados pessoais reais nos testes de prompt.

* [ ] **2.4 Orquestrador do ciclo de ferramentas via terminal (`src/agent/core.py`)**

  * **O que fazer:** Criar `process_agent_turn(...)` que deduplica e salva a mensagem recebida, carrega o contexto do lead e a mensagem atual, chama o Gemini com ferramentas permitidas, limita número de ciclos, tamanho de entrada e tempo de execução, valida cada chamada de ferramenta e persiste a resposta. Começar com um simulador CLI e respostas/tool calls mockados; deixar histórico deslizante para a tarefa 3.1 e envio externo fora desta fase.

  * **Entregável:** Arquivo `src/agent/core.py` e `scripts/test_agent_cli.py`.

  * **Como testar:** Rodar o CLI com um lead sintético em banco temporário e Gemini mockado; validar histórico, limite de iterações, logs e erros. Só permitir chamada real opt-in depois do teste automatizado, sem usar o lead #1 do banco real.

## Fase 3: Memória Conversacional, Trava Humana e Prospecção Ativa

**Foco de Estudo:** Controle de janela de contexto, passagem de bastão (*Human-in-the-Loop*) e integração direta com a fila de leads qualificados pelo `enricher_sites.py`.

* [ ] **3.1 Janela Deslizante de Memória (`src/agent/memory.py`)**

  * **O que fazer:** Implementar `get_formatted_history(lead_id: int, max_messages: int = 20)` que seleciona as últimas $N$ mensagens e as devolve em ordem cronológica. Definir explicitamente o mapeamento entre direção/autor (`lead`, `agent`, `human`) e os papéis aceitos pelo SDK; preservar a autoria humana nos dados, sem atribuir ao modelo o que foi escrito por uma pessoa.

  * **Entregável:** Arquivo `src/agent/memory.py`.

  * **Como testar:** Inserir 30 mensagens de teste para um lead no SQLite e validar via Pytest que apenas as 20 últimas são carregadas na ordem correta.

* [ ] **3.2 Trava persistente de intervenção humana (*Human Handoff*)**

  * **O que fazer:** Adicionar estado persistente de handoff à oportunidade. Enquanto estiver ativo, o agente salva mensagens recebidas e não responde; somente uma ação explícita de um operador reativa a automação. Não reativar automaticamente após 24 horas.

  * **Entregável:** Regra de bloqueio implementada em `src/agent/core.py`.

  * **Como testar:** Simular no teste unitário uma mensagem enviada por `'human'` e comprovar que a API do Gemini não é chamada na resposta seguinte do cliente.

* [ ] **3.3 Seleção do lead e preparação da abordagem**

  * **O que fazer:** Criar `src/agent/outbound.py` para avaliar um lead acionado pela pessoa, buscar os dados confirmados e preparar o conteúdo. Aplicar a prioridade configurada (WhatsApp → e-mail → Telegram vinculado e iniciado pelo usuário), mas selecionar somente canais elegíveis. `is_qualified` não significa consentimento; permissão ausente/desconhecida ou opt-out bloqueia o envio. Telegram não deve ser tratado como canal de prospecção fria ([FAQ oficial do Telegram](https://core.telegram.org/bots/faq#how-can-my-bot-get-a-user-s-telegram-id)); WhatsApp deve respeitar opt-in, janela de atendimento e templates aprovados quando aplicável, conforme as [regras vigentes da Meta](https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/send-messages).

  * **Entregável:** Decisão de elegibilidade/canal e abordagem preparada, com motivo explícito quando não puder enviar. O envio acontece somente depois que os provedores estiverem prontos na Fase 4.

  * **Como testar:** Usar fixtures sintéticas para cada canal disponível/ausente, permissão desconhecida, opt-out, lead já contatado e erro de provedor. Confirmar a prioridade, bloqueios e idempotência.

## Fase 4: Canais Reais e API (`src/agent/providers/` + `src/agent/api.py`)

**Foco de Estudo:** Arquitetura orientada a eventos (Webhooks), padrão Adapter para múltiplos canais, validação de segurança (HMAC / API Key) e tarefas em segundo plano.

* [ ] **4.1 Adaptadores de Mensageria (`src/agent/providers/`)**

  * **O que fazer:** Criar `base.py` e adaptadores de envio para WhatsApp, e-mail e Telegram, com timeout, tratamento explícito de erro e idempotência. Implementar e validar um canal por vez. Telegram só envia para conversas iniciadas/vinculadas; WhatsApp deve respeitar opt-in, janela e templates. Definir uma estratégia coerente entre o código síncrono do agente e adaptadores assíncronos.

  * **Entregável:** Pasta `src/agent/providers/` com `base.py` e os adaptadores implementados por etapas.

  * **Como testar:** Testes unitários com mock HTTP validando autenticação, payload, timeout, erro e deduplicação de cada provedor.

* [ ] **4.2 Webhook de teste no Telegram**

  * **O que fazer:** Criar `POST /webhooks/telegram`, validar o segredo do webhook ([documentação oficial](https://core.telegram.org/bots/api#setwebhook)), validar o formato do update, vincular a conversa de forma explícita e deduplicar pelo `update_id`. Responder rapidamente ao Telegram; não depender de `BackgroundTasks` para trabalho que precise sobreviver a reinícios, pois a tarefa em memória pode se perder.

  * **Entregável:** Rota `/webhooks/telegram` funcional em `src/agent/api.py`.

  * **Como testar:** Subir o FastAPI localmente com túnel, usar um bot e uma conversa de teste, registrar o webhook e validar com dados sintéticos/sandbox. Não expor o banco real nem leads reais durante a validação.

* [ ] **4.3 Webhook da API Oficial do WhatsApp (Meta Cloud API)**

  * **O que fazer:** Adicionar `GET /webhooks/whatsapp` (challenge de verificação) e `POST /webhooks/whatsapp` (validar `X-Hub-Signature-256` sobre o corpo bruto, validar estrutura, ignorar eventos não suportados e deduplicar pelo ID da mensagem). Normalizar o telefone antes de buscar o lead; não assumir que mensagens/status callbacks têm o mesmo formato.

  * **Entregável:** Rotas do WhatsApp implementadas em `src/agent/api.py`.

  * **Como testar:** Validar o handshake do webhook no painel Meta for Developers e testar recebimento/resposta com o número de testes da Meta.

* [ ] **4.4 Integração de e-mail e recebimento de respostas**

  * **O que fazer:** Escolher um provedor de e-mail que permita enviar e receber respostas por webhook/API. Correlacionar respostas com a conversa (por exemplo, usando `Message-ID`/`In-Reply-To` e o contato), validar eventos e deduplicar. Definir autenticação do domínio e política de opt-out; não implementar coleta de caixa postal por senha.

  * **Entregável:** Envio de e-mail e ingestão segura de respostas integrados ao histórico, com provedor escolhido e configuração documentada.

  * **Como testar:** Mockar webhooks e testar assinatura, respostas malformadas, thread correta, duplicatas e opt-out; depois usar caixa de teste sem destinatários reais.

* [ ] **4.5 Envio iniciado pelo dashboard**

  * **O que fazer:** Integrar a fila Streamlit com `outbound.py`. O clique explícito gera e envia a mensagem pelo primeiro canal elegível segundo a prioridade; não exigir uma segunda aprovação para o mesmo envio. Antes de chamar o modelo/provedor, verificar permissão registrada, opt-out, dados de contato, oportunidade e envio anterior. Exibir no dashboard o canal escolhido, o texto enviado e o resultado. Usar um rótulo claro, como “Gerar e enviar abordagem”, pois a ação envia de fato.
  * **Por quê:** O fluxo corresponde à interação humana desejada, mantendo o clique como início da ação e aplicando bloqueios antes de qualquer efeito externo.
  * **Entregável:** Ação do dashboard com trilha de estado (iniciado, enviado, falhou/resultado desconhecido), mensagem registrada e proteção contra clique duplicado.
  * **Como testar:** Mocks primeiro; depois destinatários/canais de teste controlados. Validar prioridade, bloqueio sem permissão, opt-out, erro e clique repetido. Se um envio tiver resultado incerto, não fazer fallback automático para outro canal; mostrar o estado para resolução humana.

* [ ] **4.6 Endpoint opcional de gatilho para outros sistemas**

  * **O que fazer:** Somente se houver necessidade de disparar o fluxo fora do dashboard, criar endpoint autenticado, limitado e idempotente para criar uma solicitação de abordagem. Por padrão, ele deve seguir as mesmas verificações e limites do clique no dashboard.
  * **Entregável:** Rota de gatilho em `src/agent/api.py`, opcional para o MVP.
  * **Como testar:** Testar autenticação, autorização, tamanho inválido, repetição e bloqueios usando `TestClient`; não usar Swagger ou `curl` para enviar mensagens reais.

## Fase 5: Resiliência em Produção, Avaliação (*Evals*) e Portfólio

**Foco de Estudo:** Controle de concorrência (mensagens picadas), tratamento de falhas de rede/API, avaliação automatizada de agentes e documentação de engenharia.

* [ ] **5.1 Buffer de agrupamento de mensagens (*Debounce*) e trabalho agendado**

  * **O que fazer:** Criar um buffer que deduplica e agrupa mensagens por conversa com janela de silêncio configurável. Definir também como `next_action_at` é executado por um worker/scheduler persistente; apenas gravar a data não agenda a tarefa. Para um protótipo de processo único, documentar que tarefas em memória não sobrevivem a reinício.

  * **Entregável:** Arquivo `src/agent/debounce.py` integrado aos webhooks.

  * **Como testar:** Teste determinístico com relógio/fila mockados para rajadas, duplicatas, reinício e concorrência. Fazer teste manual no sandbox só depois de validar o comportamento automatizado.

* [ ] **5.2 Retries, limites e prevenção de envio duplicado**

  * **O que fazer:** Implementar retentativas com *exponential backoff* para erros transitórios e limites separados por lead, canal e sistema. Não repetir automaticamente envio externo se não houver idempotência/certeza do resultado; registrar estado de envio para resolver timeouts sem duplicar mensagens.

  * **Entregável:** Camada de resiliência em `src/utils_ia.py` e `src/agent/core.py`.

  * **Como testar:** Simular `429`, `503`, timeout antes/depois do envio e limite excedido com mocks; verificar número de tentativas, alertas, estado persistido e ausência de duplicatas.

* [ ] **5.3 Testes de regressão e avaliação comercial (*LLM Evals*)**

  * **O que fazer:** Separar testes unitários determinísticos (regras, ferramentas, handoff, validação e chamadas mockadas) de avaliações probabilísticas do modelo. Começar com casos versionados e critérios explícitos, incluindo fatos desconhecidos, prompt injection, opt-out, pedido de desconto, pedido de reunião, handoff e tentativa de ferramenta fora do escopo. Um conjunto de 8–10 exemplos é um smoke test inicial, não evidência suficiente para liberar produção.

  * **Entregável:** Script de avaliação automatizada `tests/evals/run_evals.py`.

  * **Como testar:** Executar evals sem envio externo, revisar amostras manualmente e medir factualidade, escolha de ferramenta, segurança, custo e latência. Definir critérios de bloqueio por erro crítico; uma porcentagem agregada não substitui aprovação humana e validação em sandbox.

* [ ] **5.4 Documentação e execução da aplicação**

  * **O que fazer:** Criar `README.md` (ainda não existe) com fluxo, setup seguro, comandos reais, testes, limitações, diagrama Mermaid e métricas somente quando forem medidas. O `Dockerfile` atual inicia Streamlit, não FastAPI; documentar e testar separadamente como executar o dashboard e a API, sem assumir que um container serve os dois processos.

  * **Entregável:** `README.md` atualizado na raiz do projeto.

  * **Como testar:** Seguir as instruções em ambiente limpo, verificar que testes não usam dados reais e confirmar que `.env`/bancos locais não entram no Git nem no contexto da imagem Docker.