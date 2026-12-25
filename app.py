import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime, timedelta
from collections import defaultdict

# ====================== CONFIGURAÇÃO DA PÁGINA ======================
st.set_page_config(
    page_title="Funil Leads Prudential",
    layout="wide",
    page_icon="📊",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .stApp { background-color: #f8fafc; }
    .block-container { padding-top: 2rem; padding-bottom: 2rem; }
    h1, h2, h3 { color: #1e293b; }
    .stMetric {
        background-color: white;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    div[data-testid="stHorizontalBlock"] { gap: 1rem; }
</style>
""", unsafe_allow_html=True)

st.title("📊 Funil Leads")
st.caption("Prudential Life Planner • Análise operacional")

uploaded_file = st.file_uploader("Carregar planilha Excel", type=["xlsx", "xls"])

if uploaded_file is None:
    st.info("Faça o upload do Excel para começar a análise.")
    st.stop()

# ====================== LEITURA DAS ABAS ======================
try:
    df_leads = pd.read_excel(uploaded_file, sheet_name=0)  # Funil Leads (primeira aba)
except Exception:
    df_leads = pd.read_excel(uploaded_file)

try:
    df_clientes = pd.read_excel(uploaded_file, sheet_name="Base Clientes")
except Exception:
    df_clientes = pd.DataFrame()
    st.warning("Aba 'Base Clientes' não encontrada no arquivo.")

# ====================== FILTROS (SIDEBAR) ======================
with st.sidebar:
    st.header("Filtros")
    
    if "Profissão" in df_leads.columns:
        profissoes = ["Todos"] + sorted(df_leads["Profissão"].dropna().unique().tolist())
        profissao_sel = st.selectbox("Profissão", profissoes)
    else:
        profissao_sel = "Todos"

df_filtrado = df_leads.copy()
if profissao_sel != "Todos" and "Profissão" in df_filtrado.columns:
    df_filtrado = df_filtrado[df_filtrado["Profissão"] == profissao_sel]

st.success(f"**{len(df_filtrado)}** leads após filtros")

# ====================== MÉTRICAS PRINCIPAIS ======================
vendas_mask = df_filtrado["Vendeu apolice? "].astype(str).str.strip().str.lower() == "sim"
vendas_df = df_filtrado[vendas_mask].copy()

taxa_conversao = len(vendas_df) / len(df_filtrado) * 100 if len(df_filtrado) > 0 else 0

c1, c2, c3 = st.columns(3)
c1.metric("Total de Leads", len(df_filtrado))
c2.metric("Vendas", len(vendas_df))
c3.metric("Taxa de Conversão", f"{taxa_conversao:.1f}%")

# ====================== FUNIL ======================
st.subheader("Funil de Conversão")

total = len(df_filtrado)
falou = (df_filtrado["Falou com cliente no TA?"].astype(str).str.strip().str.lower() == "sim").sum()
oi_agend = df_filtrado["Data Agendamento OI"].notna().sum() if "Data Agendamento OI" in df_filtrado.columns else 0
pc_agend = df_filtrado["Data agendamento do PC"].notna().sum() if "Data agendamento do PC" in df_filtrado.columns else 0
vendas = vendas_mask.sum()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total", total)
k2.metric("Falou TA", falou)
k3.metric("OI Agendado", oi_agend)
k4.metric("PC Agendado", pc_agend)
k5.metric("Vendas", vendas)

fig = go.Figure(go.Funnel(
    y=["Total", "Falou no TA", "OI Agendado", "PC Agendado", "Venda"],
    x=[total, falou, oi_agend, pc_agend, vendas],
    textinfo="value+percent initial",
    marker=dict(color=["#1e40af", "#2563eb", "#3b82f6", "#60a5fa", "#93c5fd"]),
    orientation="h"
))
fig.update_layout(
    height=280,
    margin=dict(l=20, r=20, t=30, b=20),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)"
)
st.plotly_chart(fig, use_container_width=True)

# ====================== ABAS ======================
tab_rec, tab_vendas, tab_hist, tab_conv, tab_base = st.tabs([
    "Recomendações", "Vendas", "Histórico Recomendações", "Conversões", "Clientes Base"
])

# ---------- ABA RECOMENDAÇÕES ----------
with tab_rec:
    st.subheader("Recomendações")
    
    data_col = "Data Coleta Recomendação"
    if data_col in df_filtrado.columns:
        df_rec = df_filtrado.dropna(subset=[data_col]).copy()
        if not df_rec.empty:
            df_rec["Data"] = pd.to_datetime(df_rec[data_col], errors="coerce", dayfirst=True)
            df_rec = df_rec.dropna(subset=["Data"])
            df_rec["Semana_Inicio"] = df_rec["Data"].dt.to_period("W-MON").dt.start_time
            df_rec["Numero_Semana"] = df_rec["Semana_Inicio"].dt.isocalendar().week
            df_rec["Semana_Label"] = df_rec.apply(
                lambda r: f"Semana {int(r['Numero_Semana'])} - {r['Semana_Inicio'].strftime('%d/%m/%Y')}",
                axis=1
            )

            semanas_df = df_rec[["Semana_Label", "Semana_Inicio"]].drop_duplicates().sort_values("Semana_Inicio", ascending=False)
            semanas = ["Todas"] + semanas_df["Semana_Label"].tolist()
            semana_sel = st.selectbox("Filtrar por semana", semanas, key="sem_rec")

            if semana_sel != "Todas":
                df_rec = df_rec[df_rec["Semana_Label"] == semana_sel]

            recs = []
            for col in ["Pegou Quantas Recomendações", "Quantas recomendações no PC"]:
                if col in df_rec.columns:
                    t = df_rec.dropna(subset=[col]).copy()
                    if not t.empty:
                        recs.append(t[["Semana_Label", "Semana_Inicio", col]].rename(columns={col: "Qtd"}))

            if recs:
                rec_df = pd.concat(recs, ignore_index=True)
                semanal = rec_df.groupby(["Semana_Label", "Semana_Inicio"])["Qtd"].sum().reset_index()
                semanal = semanal.sort_values("Semana_Inicio")
                semanal["Cor"] = semanal["Qtd"].apply(lambda x: "#22c55e" if x >= 100 else "#3b82f6")

                fig = px.bar(semanal, x="Semana_Label", y="Qtd", text="Qtd",
                             title="Recomendações por semana",
                             color="Cor", color_discrete_map="identity")
                fig.update_traces(textposition="inside")
                fig.add_hline(y=100, line_dash="dash", line_color="red", annotation_text="Meta 100")
                fig.update_layout(showlegend=False, height=480, xaxis_tickangle=-45,
                                  paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, use_container_width=True)

            # Tabela de clientes
            cols_show = ["Nome do Cliente", "Telefone", "Cidade", "Profissão", "Recomendante",
                         "Data Coleta Recomendação", "Pegou Quantas Recomendações", "Status TA"]
            cols_show = [c for c in cols_show if c in df_rec.columns]
            st.dataframe(df_rec[cols_show], use_container_width=True, height=400)
        else:
            st.info("Nenhum dado de recomendação disponível.")
    else:
        st.info("Coluna de data de recomendação não encontrada.")

# ---------- ABA VENDAS ----------
with tab_vendas:
    st.subheader("Vendas")
    if not vendas_df.empty:
        st.metric("Total de Vendas", len(vendas_df))
        
        cols_venda = ["Nome do Cliente", "Telefone", "Cidade", "Profissão", "Recomendante",
                      "Status TA", "Status PC", "Motivo da não venda", "Observação Geral"]
        cols_venda = [c for c in cols_venda if c in vendas_df.columns]
        st.dataframe(vendas_df[cols_venda], use_container_width=True, height=450)
    else:
        st.info("Nenhuma venda registrada.")

    if "Profissão" in df_filtrado.columns:
        st.subheader("Distribuição por Profissão")
        prof = df_filtrado["Profissão"].value_counts().reset_index()
        prof.columns = ["Profissão", "Quantidade"]
        fig_prof = px.bar(prof, x="Quantidade", y="Profissão", orientation="h", text="Quantidade")
        fig_prof.update_traces(textposition="outside")
        fig_prof.update_layout(height=max(300, len(prof)*28),
                               paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_prof, use_container_width=True)

# ---------- ABA HISTÓRICO RECOMENDAÇÕES ----------
with tab_hist:
    st.subheader("Histórico de Recomendações")
    st.caption("Árvore de indicações")

    if "Recomendante" in df_filtrado.columns and "Nome do Cliente" in df_filtrado.columns:
        recs_df = df_filtrado.dropna(subset=["Recomendante", "Nome do Cliente"]).copy()
        
        if "Data Coleta Recomendação" in recs_df.columns:
            recs_df["Data_Coleta"] = pd.to_datetime(recs_df["Data Coleta Recomendação"], errors="coerce", dayfirst=True)
        else:
            recs_df["Data_Coleta"] = pd.NaT

        recs_por_pessoa = defaultdict(list)
        for _, row in recs_df.iterrows():
            recs_por_pessoa[str(row["Recomendante"]).strip()].append({
                "nome": str(row["Nome do Cliente"]).strip(),
                "data": row["Data_Coleta"]
            })

        def contar_descendentes(nome, visited=None):
            if visited is None:
                visited = set()
            if nome in visited:
                return 0
            visited.add(nome)
            total_desc = 0
            for rec in recs_por_pessoa.get(nome, []):
                total_desc += 1 + contar_descendentes(rec["nome"], visited)
            return total_desc

        def mostrar_arvore(nome):
            recomendados = recs_por_pessoa.get(nome, [])
            diretos = len(recomendados)
            total_gerado = contar_descendentes(nome)
            label = f"**{nome}** — recomendou **{diretos}** (total gerado: **{total_gerado}**)"

            with st.expander(label, expanded=False):
                if not recomendados:
                    st.write("Não recomendou ninguém.")
                    return
                for rec in sorted(recomendados, key=lambda x: x["data"] if pd.notna(x["data"]) else pd.Timestamp.max):
                    data_str = rec["data"].strftime("%d/%m/%Y") if pd.notna(rec["data"]) else "—"
                    st.write(f"• **{rec['nome']}** ({data_str})")
                    if rec["nome"] in recs_por_pessoa:
                        mostrar_arvore(rec["nome"])

        recomendantes = list(recs_por_pessoa.keys())
        lista = [(r, len(recs_por_pessoa[r]), contar_descendentes(r)) for r in recomendantes]
        lista.sort(key=lambda x: x[2], reverse=True)

        if lista:
            st.markdown(f"**{len(lista)}** recomendantes encontrados")
            for nome, diretos, total_g in lista:
                mostrar_arvore(nome)
        else:
            st.info("Nenhuma recomendação encontrada.")
    else:
        st.warning("Colunas Recomendante / Nome do Cliente não encontradas.")

# ---------- ABA CONVERSÕES ----------
with tab_conv:
    st.subheader("Conversões")
    st.caption("Métricas de conversão do funil")

    total_ligacoes = len(df_filtrado)
    total_vendas = vendas_mask.sum()

    taxa = (total_vendas / total_ligacoes * 100) if total_ligacoes > 0 else 0
    ligacoes_por_venda = (total_ligacoes / total_vendas) if total_vendas > 0 else 0

    col1, col2 = st.columns(2)
    col1.metric("Taxa de Conversão (Venda / Total)", f"{taxa:.1f}%")
    col2.metric("Ligações necessárias para 1 venda", f"{ligacoes_por_venda:.1f}")

    st.divider()
    st.markdown("#### Resumo do Funil")

    dados = {
        "Etapa": ["Total", "Falou no TA", "OI Agendado", "PC Agendado", "Venda"],
        "Quantidade": [total, falou, oi_agend, pc_agend, vendas],
        "% do Total": [
            "100%",
            f"{(falou/total*100):.1f}%" if total else "—",
            f"{(oi_agend/total*100):.1f}%" if total else "—",
            f"{(pc_agend/total*100):.1f}%" if total else "—",
            f"{(vendas/total*100):.1f}%" if total else "—"
        ]
    }
    st.dataframe(pd.DataFrame(dados), use_container_width=True, hide_index=True)

# ---------- ABA CLIENTES BASE ----------
with tab_base:
    st.subheader("Clientes Base")
    st.caption("Dados da aba 'Base Clientes' do Excel")

    if df_clientes.empty:
        st.info("Nenhum dado encontrado na aba Base Clientes.")
    else:
        # Métricas rápidas (se as colunas existirem)
        if "PA" in df_clientes.columns:
            pa_medio = pd.to_numeric(df_clientes["PA"], errors="coerce").mean()
            st.metric("PA Médio", f"R$ {pa_medio:,.0f}".replace(",", ".") if pd.notna(pa_medio) else "—")

        # Formatação de datas
        df_show = df_clientes.copy()
        for col in ["Data Emissão Apolice", "Data Último Contato Com Cliente da base", "Aniversário do Cliente"]:
            if col in df_show.columns:
                df_show[col] = pd.to_datetime(df_show[col], errors="coerce", dayfirst=True).dt.strftime("%d/%m/%Y")

        st.dataframe(df_show, use_container_width=True, height=500)

# ====================== EXPANDER BASE COMPLETA ======================
with st.expander("Ver base filtrada completa (Funil Leads)"):
    st.dataframe(df_filtrado, use_container_width=True)
