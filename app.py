"""Camada 3: interface do Data Pilot (Streamlit).

Execução: streamlit run app.py
"""
import html
import re

import plotly.express as px
import streamlit as st
import streamlit_shadcn_ui as ui
from streamlit_chat import message

from src import metricas as m
from src.agente import ErroAgente, perguntar
from src.preparar_dados import carregar_limpo

st.set_page_config(page_title="Data Pilot", page_icon="📊", layout="wide")


@st.cache_data
def carregar():
    return carregar_limpo()


def para_html(texto: str) -> str:
    """O st-chat mostra texto puro: converte negrito e quebras de linha do modelo em HTML seguro."""
    texto = html.escape(texto)
    # O st-chat interpreta texto entre "$" como fórmula (LaTeX): escapa o cifrão de "R$"
    texto = texto.replace("$", "&#36;")
    texto = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)
    return texto.replace("\n", "<br>")


def balao(texto: str, usuario: bool, chave: str) -> None:
    """Desenha um balão de conversa do st-chat (usuário à direita, Data Pilot à esquerda)."""
    message(para_html(texto), is_user=usuario, key=chave, allow_html=True,
            avatar_style="fun-emoji" if usuario else "bottts", seed="usuario" if usuario else "data-pilot")


def brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


df = carregar()

st.sidebar.title("📊 Data Pilot")
menu = st.sidebar.radio("Menu", ["Painel", "Conversa com os dados"])

# ------------------------------------------------------------------ Painel
if menu == "Painel":
    st.title("Painel de vendas")

    categorias = ["Todas"] + m.listar_categorias(df)
    col_f1, col_f2 = st.columns([1, 2])
    categoria = col_f1.selectbox("Categoria", categorias)
    periodo = col_f2.date_input("Período", value=(df["data"].min().date(), df["data"].max().date()),
                                format="DD/MM/YYYY")

    filtros = {"categoria": None if categoria == "Todas" else categoria}
    if isinstance(periodo, tuple) and len(periodo) == 2:
        filtros["data_inicio"], filtros["data_fim"] = str(periodo[0]), str(periodo[1])

    # Filtros ativos (shadcn badges)
    texto_periodo = "Período completo"
    if filtros.get("data_inicio"):
        texto_periodo = f"{periodo[0]:%d/%m/%Y} a {periodo[1]:%d/%m/%Y}"
    ui.badges([(f"Categoria: {categoria}", "default"), (texto_periodo, "secondary")], key="badges_filtros")

    # Cards de métricas (shadcn metric_card)
    c1, c2, c3 = st.columns(3)
    with c1:
        ui.metric_card("Receita total", brl(m.receita_total(df, **filtros)),
                       description="Soma dos pedidos concluídos", key="card_receita")
    with c2:
        ui.metric_card("Pedidos concluídos", f"{m.total_pedidos(df, **filtros):,}".replace(",", "."),
                       description="Vendas efetivadas", key="card_pedidos")
    with c3:
        ui.metric_card("Ticket médio", brl(m.ticket_medio(df, **filtros)),
                       description="Receita ÷ pedidos", key="card_ticket")
    c4, c5, c6 = st.columns(3)
    with c4:
        ui.metric_card("Clientes únicos", m.clientes_unicos(df, **filtros),
                       description="Clientes que compraram", key="card_clientes")
    with c5:
        ui.metric_card("Receita média por cliente", brl(m.receita_media_por_cliente(df, **filtros)),
                       description="Receita ÷ clientes únicos", key="card_rec_cliente")
    with c6:
        ui.metric_card("Taxa de cancelamento", f"{m.taxa_cancelamento(df, **filtros):.2f}%".replace(".", ","),
                       description="Cancelados ÷ todos os pedidos", key="card_cancelamento")

    mensal = m.receita_por_mes(df, **filtros)
    if mensal.empty:
        st.info("Nenhum pedido concluído para os filtros selecionados.")
    else:
        # Gráficos organizados em abas (shadcn tabs)
        aba = ui.tabs(["Receita mensal", "Cidades", "Categorias", "Canais"], value="Receita mensal",
                      key="abas_graficos")

        if aba == "Receita mensal":
            fig = px.line(mensal, x="mes", y="receita", markers=True, title="Receita por mês",
                          labels={"mes": "Mês", "receita": "Receita (R$)"})
        elif aba == "Cidades":
            top = m.top_cidades(df, n=5, **filtros)
            fig = px.bar(top.sort_values("receita"), x="receita", y="cidade", orientation="h",
                         title="Top 5 cidades por receita", labels={"receita": "Receita (R$)", "cidade": ""})
        elif aba == "Categorias":
            cat = m.receita_por_categoria(df, data_inicio=filtros.get("data_inicio"),
                                          data_fim=filtros.get("data_fim"))
            fig = px.bar(cat, x="categoria", y="receita", title="Receita por categoria",
                         labels={"receita": "Receita (R$)", "categoria": ""})
        else:
            canal = m.receita_por_canal(df, **filtros)
            fig = px.pie(canal, names="canal", values="receita", hole=0.45, title="Receita por canal de venda")
        st.plotly_chart(fig, width="stretch")

    st.caption("Métricas de venda consideram apenas pedidos concluídos.")

# ------------------------------------------------------------------ Conversa
else:
    st.title("Conversa com os dados")
    st.caption("Pergunte em português. O modelo escolhe a ferramenta, o Python calcula e a IA só explica.")

    if "mensagens" not in st.session_state:
        st.session_state.mensagens = []

    if st.sidebar.button("Limpar conversa"):
        st.session_state.mensagens = []

    with st.expander("Exemplos de perguntas"):
        st.markdown("- Qual foi a receita total?\n"
                    "- Qual o ticket médio de Móveis?\n"
                    "- Quanto cada cliente gasta em média?\n"
                    "- Quais as 5 cidades que mais vendem?\n"
                    "- Qual foi a receita entre março e junho de 2025?\n"
                    "- Qual categoria mais vendeu no segundo semestre?\n"
                    "- Qual canal de venda fatura mais?")

    # Balões de conversa com o componente st-chat (streamlit-chat)
    balao("Olá! Sou o Data Pilot. Pergunte sobre receita, pedidos, ticket médio, clientes, "
          "cidades, categorias ou canais de venda.", usuario=False, chave="boas_vindas")

    for i, msg in enumerate(st.session_state.mensagens):
        balao(msg["content"], usuario=msg["role"] == "user", chave=f"msg_{i}")
        if msg.get("ferramentas"):
            with st.expander("Ferramentas usadas"):
                st.json(msg["ferramentas"])

    pergunta = st.chat_input("Ex.: Qual o ticket médio de Móveis em 2025?")
    if pergunta:
        n = len(st.session_state.mensagens)
        balao(pergunta, usuario=True, chave=f"msg_{n}")

        historico = [{"role": x["role"], "content": x["content"]} for x in st.session_state.mensagens[-6:]]
        with st.spinner("Consultando os dados..."):
            try:
                resposta, ferramentas = perguntar(df, pergunta, historico)
            except ErroAgente as e:
                resposta, ferramentas = f"⚠️ {e}", []
            except Exception as e:
                resposta, ferramentas = f"⚠️ Falha ao consultar o modelo: {e}", []

        balao(resposta, usuario=False, chave=f"msg_{n + 1}")
        if ferramentas:
            with st.expander("Ferramentas usadas"):
                st.json(ferramentas)

        st.session_state.mensagens.append({"role": "user", "content": pergunta})
        st.session_state.mensagens.append({"role": "assistant", "content": resposta, "ferramentas": ferramentas})
