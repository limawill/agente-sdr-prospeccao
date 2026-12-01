import urllib
import pandas as pd
import streamlit as st
from src.utils_ia import gerar_mensagem_whatsapp
from src.scraper_db import LeadModel, SessionLocal

# Configuração da página do Dashboard
st.set_page_config(
    page_title="Central de Prospecção | LupaDecor",
    page_icon="🚀",
    layout="wide"
)

def carregar_dados_banco():
    """Carrega todos os leads do banco de dados para um DataFrame do Pandas"""
    session = SessionLocal()
    leads = session.query(LeadModel).all()
    session.close()
    
    data = []
    for l in leads:
        data.append({
            "id": l.id,
            "Nome": l.name,
            "Endereço": l.address,
            "Cidade": l.city if hasattr(l, 'city') else "Pendente",
            "Estado": l.state if hasattr(l, 'state') else "Pendente",
            "latitude": l.latitude if hasattr(l, 'latitude') else None,
            "longitude": l.longitude if hasattr(l, 'longitude') else None,
            "WhatsApp": l.whatsapp or l.phone,
            "E-mail": l.email,
            "Site": l.website,
            "Qualificado": True if l.is_qualified else False,
            "Status": l.status,
            "Maps URL": l.maps_url
        })
    return pd.DataFrame(data)

def atualizar_status_lead(lead_id, novo_status):
    """Atualiza o status do lead diretamente no banco de dados"""
    session = SessionLocal()
    lead = session.query(LeadModel).filter_by(id=lead_id).first()
    if lead:
        lead.status = novo_status
        if novo_status == "Lixo":
            lead.is_qualified = False
        session.commit()
    session.close()

# ==========================================
# MÉTODO DA PÁGINA: HOME (Visão Geral)
# ==========================================
def render_home(df):
    st.title("📊 Visão Geral - Central de Prospecção")
    st.markdown("Acompanhe o panorama geral das empresas mapeadas, distribuição do funil e dados geográficos.")
    
    if df.empty:
        st.warning("Nenhum dado encontrado no banco de dados (`prospeccao.db`). Execute os scrapers primeiro!")
        return

    total_leads = len(df)
    ativos_count = len(df[df["Qualificado"] == True])
    com_site = len(df[(df["Site"].notnull()) & (df["Site"] != "Pendente")])
    com_whats = len(df[df["WhatsApp"].notnull()])
    taxa_qualificacao = (ativos_count / total_leads * 100) if total_leads > 0 else 0

    st.markdown(
        """
        <style>
        .metric-card {
            background-color: #ffffff;
            border: 1px solid #e0e0e0;
            padding: 15px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
            text-align: left;
        }
        .metric-title {
            font-size: 12px;
            color: #6c757d;
            font-weight: 600;
            text-transform: uppercase;
            margin-bottom: 6px;
        }
        .metric-value {
            font-size: 24px;
            color: #1f2937;
            font-weight: 700;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Total</div><div class="metric-value">{total_leads}</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Aprovados</div><div class="metric-value">{ativos_count}</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Com Site</div><div class="metric-value">{com_site}</div></div>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Com WhatsApp</div><div class="metric-value">{com_whats}</div></div>', unsafe_allow_html=True)
    with col5:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Taxa Qualif.</div><div class="metric-value">{taxa_qualificacao:.1f}%</div></div>', unsafe_allow_html=True)

    st.markdown("---")

    col_esq, col_dir = st.columns(2)

    with col_esq:
        st.subheader("📈 Análise do Funil")
        if "Status" in df.columns:
            st.markdown("**Volume por Status**")
            status_counts = df["Status"].value_counts()
            st.bar_chart(status_counts, height=180)

        if "Cidade" in df.columns:
            st.markdown("**Concentração por Cidade**")
            cidade_counts = df["Cidade"].value_counts()
            st.bar_chart(cidade_counts, height=180)

    with col_dir:
        st.subheader("🗺️ Radar Geográfico")
        df_mapa = df.dropna(subset=["latitude", "longitude"]).copy()
        
        if df_mapa.empty:
            st.info("Ainda não há leads com coordenadas cadastradas.")
        else:
            filtro_mapa = st.radio(
                "Filtrar mapa por status:",
                ["Todos", "Novo", "Contactado", "Fechado"],
                horizontal=True,
                key="filtro_mapa_status"
            )
            
            if filtro_mapa != "Todos":
                df_mapa = df_mapa[df_mapa["Status"] == filtro_mapa]
                
            if df_mapa.empty:
                st.warning(f"Nenhum lead com o status '{filtro_mapa}' possui coordenadas.")
            else:
                df_plot = df_mapa.rename(columns={"latitude": "lat", "longitude": "lon"})
                st.map(df_plot, zoom=9, use_container_width=True)
                
                with st.expander("Ver empresas exibidas neste filtro"):
                    st.dataframe(df_mapa[["Nome", "Cidade", "Status", "WhatsApp"]], use_container_width=True, hide_index=True)

    st.markdown("---")

    st.subheader("🕒 Atividade Recente — Últimos Leads Capturados")
    if "id" in df.columns:
        df_recentes = df.sort_values(by="id", ascending=False).head(5)
        st.dataframe(df_recentes[["id", "Nome", "Cidade", "Status", "WhatsApp", "Site"]], use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum histórico recente disponível.")


# ==========================================
# MÉTODO DA PÁGINA: NOVO (Fila de Abordagem)
# ==========================================
def render_novos(df):
    st.title("🆕 Fila de Leads Novos (Qualificados)")
    st.markdown(
        "Gerencie aqui os leads aprovados e prontos para a primeira abordagem"
        " comercial do LupaDecor."
    )

    if df.empty:
        st.warning("Nenhum dado encontrado no banco.")
        return

    # Filtra apenas os leads Novos e Qualificados
    df_novos = df[(df["Status"] == "Novo") & (df["Qualificado"] == True)].copy()

    if df_novos.empty:
        st.success(
            "🎉 Não há novos leads pendentes na fila! Todos já foram contatados"
            " ou categorizados."
        )
        return

    # Filtros de apoio na página
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        cidades_disponiveis = ["Todas"] + list(df_novos["Cidade"].unique())
        cidade_escolhida = st.selectbox(
            "Filtrar por Cidade:", cidades_disponiveis
        )
        if cidade_escolhida != "Todas":
            df_novos = df_novos[df_novos["Cidade"] == cidade_escolhida]

    with col_f2:
        busca_nome = st.text_input("🔍 Buscar empresa por nome:")
        if busca_nome:
            df_novos = df_novos[
                df_novos["Nome"].str.contains(busca_nome, case=False, na=False)
            ]

    st.markdown(f"**Total de leads nesta fila:** {len(df_novos)}")
    st.markdown("---")

    # Listagem interativa em cards/linhas customizadas
    for index, row in df_novos.iterrows():
        lead_id = row["id"]
        key_copy = f"copy_{lead_id}"

        with st.container():
            col_info1, col_info2, col_acoes = st.columns([3, 2, 2])

            with col_info1:
                st.markdown(f"### **{row['Nome']}**")
                tem_site_valido = (
                    pd.notnull(row["Site"])
                    and row["Site"] != "Pendente"
                    and str(row["Site"]).strip() != ""
                )
                site_link = (
                    f"[Acessar Site]({row['Site']})"
                    if tem_site_valido
                    else "Sem site cadastrado"
                )
                st.markdown(
                    f"📍 **Cidade:** {row['Cidade']} | 🌐 **Web:**"
                    f" {site_link}",
                    unsafe_allow_html=True,
                )

            with col_info2:
                whatsapp = (
                    row["WhatsApp"]
                    if pd.notnull(row["WhatsApp"])
                    else "Não cadastrado"
                )
                email = (
                    row["E-mail"]
                    if pd.notnull(row["E-mail"])
                    else "Não cadastrado"
                )
                st.markdown(f"📱 **WhatsApp:** `{whatsapp}`")
                st.markdown(f"📧 **E-mail:** `{email}`")

            with col_acoes:
                st.markdown("**Ações do Lead:**")

                # Botão para disparar o Gemini API e gerar a copy
                if st.button("✨ Gerar Copy com IA", key=f"btn_ia_{lead_id}"):
                    with st.spinner("Gemini gerando abordagem..."):
                        copy_gerada = gerar_mensagem_whatsapp(
                            nome_empresa=row["Nome"],
                            cidade=row["Cidade"],
                            tem_site=tem_site_valido,
                        )
                        st.session_state[key_copy] = copy_gerada

                # Botões normais de movimentação no banco (Passo 4)
                if st.button(
                    "Marcar como Contactado", key=f"btn_cont_{lead_id}"
                ):
                    atualizar_status_lead(lead_id, "Contactado")
                    st.success("Lead movido para Contactado!")
                    st.rerun()

                if st.button("Mover para Lixo", key=f"btn_lixo_{lead_id}"):
                    atualizar_status_lead(lead_id, "Lixo")
                    st.warning("Lead enviado para o Lixo.")
                    st.rerun()

            # BLOCAGEM DA IA: Exibição da mensagem e disparo via WhatsApp
            if key_copy in st.session_state:
                st.markdown("#### ✉️ Copy Personalizada pela IA:")
                texto_editado = st.text_area(
                    "Revise ou edite antes de enviar:",
                    value=st.session_state[key_copy],
                    height=140,
                    key=f"area_{lead_id}",
                )

                # Formata número do WhatsApp e cria o link direto
                if (
                    pd.notnull(row["WhatsApp"])
                    and str(row["WhatsApp"]).strip() != ""
                ):
                    numero_limpo = "".join(
                        filter(str.isdigit, str(row["WhatsApp"]))
                    )
                    texto_encoded = urllib.parse.quote(texto_editado)
                    link_wa = (
                        f"https://wa.me/55{numero_limpo}?text={texto_encoded}"
                    )

                    st.markdown(
                        f'<a href="{link_wa}" target="_blank" style="text-decoration:none;">'
                        '<button style="background-color:#25D366; color:white; border:none; padding:10px 18px; border-radius:8px; font-weight:bold; cursor:pointer; width:100%; font-size:15px;">'
                        "📲 Disparar no WhatsApp Web"
                        "</button></a>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.error("Lead sem número de WhatsApp cadastrado.")

            st.markdown("---")

# ==========================================
# MÉTODO DA PÁGINA: REPESCAGEM (Revisão)
# ==========================================
def render_repescagem(df):
    st.title("🔍 Fila de Repescagem (Revisão de Descartados)")
    st.markdown("Audite aqui os estabelecimentos que foram filtrados automaticamente pelo robô. Se encontrar algum parceiro potencial, resgate-o para a fila de novos.")
    
    if df.empty:
        st.warning("Nenhum dado encontrado no banco.")
        return

    # Filtra os leads que foram marcados como não qualificados ou descartados
    df_repescagem = df[(df["Qualificado"] == False) & (df["Status"] != "Lixo")].copy()

    if df_repescagem.empty:
        st.success("🎉 Não há leads pendentes de revisão na repescagem!")
        return

    # Filtros de apoio
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        cidades_disponiveis = ["Todas"] + list(df_repescagem["Cidade"].unique())
        cidade_escolhida = st.selectbox("Filtrar por Cidade (Repescagem):", cidades_disponiveis, key="cidade_repesc")
        if cidade_escolhida != "Todas":
            df_repescagem = df_repescagem[df_repescagem["Cidade"] == cidade_escolhida]

    with col_f2:
        busca_nome = st.text_input("🔍 Buscar empresa descartada:", key="busca_repesc")
        if busca_nome:
            df_repescagem = df_repescagem[df_repescagem["Nome"].str.contains(busca_nome, case=False, na=False)]

    st.markdown(f"**Total de leads para revisar:** {len(df_repescagem)}")
    st.markdown("---")

    # Listagem interativa para auditoria
    for index, row in df_repescagem.iterrows():
        with st.container():
            col_info1, col_info2, col_acoes = st.columns([3, 2, 2])
            
            with col_info1:
                st.markdown(f"### **{row['Nome']}**")
                site_link = f"[Acessar Site]({row['Site']})" if row['Site'] and row['Site'] != "Pendente" else "Sem site cadastrado"
                st.markdown(f"📍 **Cidade:** {row['Cidade']} | 🌐 **Web:** {site_link}", unsafe_allow_html=True)
                # Mostra o link do Maps para checagem rápida do local se necessário
                if pd.notnull(row['Maps URL']):
                    st.markdown(f"🗺️ [Ver no Google Maps]({row['Maps URL']})", unsafe_allow_html=True)
            
            with col_info2:
                whatsapp = row['WhatsApp'] if pd.notnull(row['WhatsApp']) else "Não cadastrado"
                email = row['E-mail'] if pd.notnull(row['E-mail']) else "Não cadastrado"
                st.markdown(f"📱 **WhatsApp:** `{whatsapp}`")
                st.markdown(f"📧 **E-mail:** `{email}`")
                
            with col_acoes:
                st.markdown("**Ações de Recuperação:**")
                
                # Botão para resgatar o lead para a fila de Novos
                if st.button("♻️ Resgatar para 'Novo'", key=f"btn_resgatar_{row['id']}"):
                    session = SessionLocal()
                    lead_db = session.query(LeadModel).filter_by(id=row['id']).first()
                    if lead_db:
                        lead_db.is_qualified = True
                        lead_db.status = "Novo"
                        session.commit()
                    session.close()
                    st.success(f"Lead '{row['Nome']}' resgatado com sucesso para a fila de Novos!")
                    st.rerun()
                    
                # Botão para enviar definitivamente para o Lixo
                if st.button("🗑️ Enviar para o Lixo", key=f"btn_lixo_def_{row['id']}"):
                    atualizar_status_lead(row['id'], "Lixo")
                    st.warning(f"Lead '{row['Nome']}' descartado definitivamente.")
                    st.rerun()
            
            st.markdown("---")


# ==========================================
# MÉTODO DA PÁGINA: CONTACTADO (Acompanhamento)
# ==========================================
def render_contactados(df):
    st.title("💬 Fila de Leads Contactados")
    st.markdown("Acompanhe as empresas que já receberam a primeira abordagem comercial e gerencie o andamento dos follow-ups.")
    
    if df.empty:
        st.warning("Nenhum dado encontrado no banco.")
        return

    # Filtra apenas os leads com status 'Contactado'
    df_contactados = df[df["Status"] == "Contactado"].copy()

    if df_contactados.empty:
        st.info("💡 Nenhum lead na aba de contactados no momento. Vá até a aba 'Novo' e comece a disparar as abordagens!")
        return

    # Filtros de apoio na página
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        cidades_disponiveis = ["Todas"] + list(df_contactados["Cidade"].unique())
        cidade_escolhida = st.selectbox("Filtrar por Cidade (Contactados):", cidades_disponiveis, key="cidade_cont")
        if cidade_escolhida != "Todas":
            df_contactados = df_contactados[df_contactados["Cidade"] == cidade_escolhida]

    with col_f2:
        busca_nome = st.text_input("🔍 Buscar empresa contactada:", key="busca_cont")
        if busca_nome:
            df_contactados = df_contactados[df_contactados["Nome"].str.contains(busca_nome, case=False, na=False)]

    st.markdown(f"**Total em acompanhamento:** {len(df_contactados)}")
    st.markdown("---")

    # Listagem interativa dos contactados
    for index, row in df_contactados.iterrows():
        with st.container():
            col_info1, col_info2, col_acoes = st.columns([3, 2, 2])
            
            with col_info1:
                st.markdown(f"### **{row['Nome']}**")
                site_link = f"[Acessar Site]({row['Site']})" if row['Site'] and row['Site'] != "Pendente" else "Sem site cadastrado"
                st.markdown(f"📍 **Cidade:** {row['Cidade']} | 🌐 **Web:** {site_link}", unsafe_allow_html=True)
            
            with col_info2:
                whatsapp = row['WhatsApp'] if pd.notnull(row['WhatsApp']) else "Não cadastrado"
                email = row['E-mail'] if pd.notnull(row['E-mail']) else "Não cadastrado"
                st.markdown(f"📱 **WhatsApp:** `{whatsapp}`")
                st.markdown(f"📧 **E-mail:** `{email}`")
                
            with col_acoes:
                st.markdown("**Ações de Follow-up:**")
                if pd.notnull(row['WhatsApp']) and row['WhatsApp'] != "Pendente":
                    st.markdown(f"[💬 Reabrir WhatsApp](https://wa.me/{row['WhatsApp']})", unsafe_allow_html=True)
                
                # Botão para marcar como Fechado (Sucesso!)
                if st.button("🤝 Marcar como Fechado", key=f"btn_fechado_{row['id']}"):
                    atualizar_status_lead(row['id'], "Fechado")
                    st.success(f"Parabéns! Lead '{row['Nome']}' convertido em Cliente Fechado!")
                    st.rerun()
                    
                # Botão para enviar para o Lixo caso não tenha dado certo
                if st.button("🗑️ Mover para Lixo", key=f"btn_lixo_cont_{row['id']}"):
                    atualizar_status_lead(row['id'], "Lixo")
                    st.warning(f"Lead '{row['Nome']}' enviado para o Lixo.")
                    st.rerun()
            
            st.markdown("---")


# ==========================================
# MÉTODO DA PÁGINA: FECHADOS (Clientes Conquistados)
# ==========================================
def render_fechados(df):
    st.title("🤝 Clientes Fechados (Parceiros LupaDecor)")
    st.markdown("Parabéns! Acompanhe aqui todas as empresas que fecharam negócio e já fazem parte da sua base de clientes ativos.")
    
    if df.empty:
        st.warning("Nenhum dado encontrado no banco.")
        return

    # Filtra apenas os leads com status 'Fechado'
    df_fechados = df[df["Status"] == "Fechado"].copy()

    if df_fechados.empty:
        st.info("💡 Ainda não há clientes fechados registados. Continue a fazer as abordagens na aba 'Contactado' para preencher esta secção de sucesso!")
        return

    # Filtros de apoio na página
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        cidades_disponiveis = ["Todas"] + list(df_fechados["Cidade"].unique())
        cidade_escolhida = st.selectbox("Filtrar por Cidade (Fechados):", cidades_disponiveis, key="cidade_fechado")
        if cidade_escolhida != "Todas":
            df_fechados = df_fechados[df_fechados["Cidade"] == cidade_escolhida]

    with col_f2:
        busca_nome = st.text_input("🔍 Buscar cliente fechado:", key="busca_fechado")
        if busca_nome:
            df_fechados = df_fechados[df_fechados["Nome"].str.contains(busca_nome, case=False, na=False)]

    st.markdown(f"**Total de parceiros fechados:** {len(df_fechados)}")
    st.markdown("---")

    # Listagem interativa dos clientes fechados em destaque corporativo verde
    for index, row in df_fechados.iterrows():
        with st.container():
            col_info1, col_info2, col_acoes = st.columns([3, 2, 2])
            
            with col_info1:
                st.markdown(f"### 🌟 **{row['Nome']}**")
                site_link = f"[Acessar Site]({row['Site']})" if row['Site'] and row['Site'] != "Pendente" else "Sem site cadastrado"
                st.markdown(f"📍 **Cidade:** {row['Cidade']} | 🌐 **Web:** {site_link}", unsafe_allow_html=True)
            
            with col_info2:
                whatsapp = row['WhatsApp'] if pd.notnull(row['WhatsApp']) else "Não cadastrado"
                email = row['E-mail'] if pd.notnull(row['E-mail']) else "Não cadastrado"
                st.markdown(f"📱 **WhatsApp de Suporte:** `{whatsapp}`")
                st.markdown(f"📧 **E-mail de Contato:** `{email}`")
                
            with col_acoes:
                st.markdown("**Ações de Pós-Venda:**")
                if pd.notnull(row['WhatsApp']) and row['WhatsApp'] != "Pendente":
                    st.markdown(f"[💬 Abrir Chat Cliente](https://wa.me/{row['WhatsApp']})", unsafe_allow_html=True)
                
                # Caso precise reverter por algum motivo operacional
                if st.button("↩️ Retornar para Contactado", key=f"btn_reverter_{row['id']}"):
                    atualizar_status_lead(row['id'], "Contactado")
                    st.warning(f"Lead '{row['Nome']}' retornado para a fila de contactados.")
                    st.rerun()
            
            st.markdown("---")


# ==========================================
# MÉTODO DA PÁGINA: LIXO (Descartados Definitivos)
# ==========================================
def render_lixo(df):
    st.title("🗑️ Arquivo Morto / Leads Descartados")
    st.markdown("Consulte aqui as empresas que foram descartadas ou consideradas fora do perfil. Se necessário, pode restaurá-las para a fila de novos.")
    
    if df.empty:
        st.warning("Nenhum dado encontrado no banco.")
        return

    # Filtra apenas os leads com status 'Lixo' ou não qualificados em definitivo
    df_lixo = df[df["Status"] == "Lixo"].copy()

    if df_lixo.empty:
        st.info("💡 A lixeira está limpa! Nenhum lead descartado no momento.")
        return

    # Filtros de apoio na página
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        cidades_disponiveis = ["Todas"] + list(df_lixo["Cidade"].unique())
        cidade_escolhida = st.selectbox("Filtrar por Cidade (Lixo):", cidades_disponiveis, key="cidade_lixo")
        if cidade_escolhida != "Todas":
            df_lixo = df_lixo[df_lixo["Cidade"] == cidade_escolhida]

    with col_f2:
        busca_nome = st.text_input("🔍 Buscar lead descartado:", key="busca_lixo")
        if busca_nome:
            df_lixo = df_lixo[df_lixo["Nome"].str.contains(busca_nome, case=False, na=False)]

    st.markdown(f"**Total de leads descartados:** {len(df_lixo)}")
    st.markdown("---")

    # Listagem interativa dos descartados
    for index, row in df_lixo.iterrows():
        with st.container():
            col_info1, col_info2, col_acoes = st.columns([3, 2, 2])
            
            with col_info1:
                st.markdown(f"### ❌ ~~{row['Nome']}~~")
                site_link = f"[Acessar Site]({row['Site']})" if row['Site'] and row['Site'] != "Pendente" else "Sem site cadastrado"
                st.markdown(f"📍 **Cidade:** {row['Cidade']} | 🌐 **Web:** {site_link}", unsafe_allow_html=True)
            
            with col_info2:
                whatsapp = row['WhatsApp'] if pd.notnull(row['WhatsApp']) else "Não cadastrado"
                email = row['E-mail'] if pd.notnull(row['E-mail']) else "Não cadastrado"
                st.markdown(f"📱 **WhatsApp:** `{whatsapp}`")
                st.markdown(f"📧 **E-mail:** `{email}`")
                
            with col_acoes:
                st.markdown("**Ações de Recuperação:**")
                
                # Botão para restaurar o lead para a fila de Novos
                if st.button("♻️ Restaurar para 'Novo'", key=f"btn_restaurar_{row['id']}"):
                    session = SessionLocal()
                    lead_db = session.query(LeadModel).filter_by(id=row['id']).first()
                    if lead_db:
                        lead_db.status = "Novo"
                        lead_db.is_qualified = True
                        session.commit()
                    session.close()
                    st.success(f"Lead '{row['Nome']}' restaurado com sucesso para a fila de Novos!")
                    st.rerun()
            
            st.markdown("---")


# ==========================================
# ROTEADOR PRINCIPAL (MENU LATERAL)
# ==========================================
def main():
    df = carregar_dados_banco()

    st.sidebar.title("🧭 Navegação")
    st.sidebar.markdown("---")
    
    menu = st.sidebar.radio(
        "Selecione a Seção:",
        [
            "🏠 Home", 
            "🆕 Novo", 
            "🔍 Repescagem (Revisão)", 
            "💬 Contactado", 
            "🤝 Fechados", 
            "🗑️ Lixo (Descartados)"
        ]
    )

    st.sidebar.markdown("---")
    st.sidebar.info("💡 **Dica:** Utilize o menu acima para transitar entre as etapas do seu pipeline comercial.")

    # Roteamento das telas
    if menu == "🏠 Home":
        render_home(df)
    elif menu == "🆕 Novo":
        render_novos(df)
    elif menu == "🔍 Repescagem (Revisão)":
        render_repescagem(df)
    elif menu == "💬 Contactado":
        render_contactados(df)
    elif menu == "🤝 Fechados":
        render_fechados(df)
    elif menu == "🗑️ Lixo (Descartados)":
        render_lixo(df)

if __name__ == "__main__":
    main()