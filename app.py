import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime

st.set_page_config(
    page_title="Funil Prudential",
    layout="wide",
    page_icon="📊",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main { padding-top: 1rem; }
    h1, h2, h3 { font-weight: 600; }
</style>
""", unsafe_allow_html=True)

st.title("📊 Funil de Vendas")
st.caption("Prudential Life Planner • Análise operacional")

uploaded_file = st.file_uploader("Carregar base de clientes", type=["xlsx", "xls"])

if uploaded_file is None:
    st.info("Faça o upload do Excel para começar a análise.")
    st.stop()

df = pd.read_excel(uploaded_file)

for col in ["Delay OI (Em dias)", "Delay PC"]:
    if col in df.columns:
        df[col] = df[col].where(df[col] >= 0, np.nan)

with st.sidebar:
    st.header("Filtros")
    recomendantes = ["Todos"] + sorted(df["Recomendante"].dropna().unique().tolist())
    recomendante_sel = st.selectbox("Recomendante", recomendantes)
    status_ta_opts = ["Todos"] + sorted(df["Status TA"].dropna().unique().tolist())
    status_ta_sel = st.selectbox("Status TA", status_ta_opts)
    st.divider()
    st.metric("Total na base", len(df))

df_filtrado = df.copy()
if recomendante_sel != "Todos":
    df_filtrado = df_filtrado[df_filtrado["Recomendante"] == recomendante_sel]
if status_ta_sel != "Todos":
    df_filtrado = df_filtrado[df_filtrado["Status TA"] == status_ta_sel]

st.success(f"**{len(df_filtrado)}** clientes após filtros")

# ====================== KPIs ======================
st.subheader("Indicadores Principais")

total = len(df_filtrado)
falou = (df_filtrado["Falou com cliente no TA?"] == "Sim").sum()
oi_real = df_filtrado["Data OI Realizado"].notna().sum()
pc_real = df_filtrado["Data realização do PC"].notna().sum()
vendas = (df_filtrado["Vendeu apolice? "] == "sim").sum()

kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
kpi1.metric("Total", total)
kpi2.metric("Falou TA", falou, f"{falou/total*100:.0f}%" if total else "")
kpi3.metric("OI Realizado", oi_real)
kpi4.metric("PC Realizado", pc_real)
kpi5.metric("Vendas", vendas, f"{vendas/total*100:.0f}%" if total else "")

# ====================== FUNIL (2D limpo) ======================
st.subheader("Funil de Conversão")

col_funil, col_conv = st.columns([2.2, 1])

with col_funil:
    cores = ["#3b82f6", "#60a5fa", "#34d399", "#f87171", "#a78bfa"]
    fig = go.Figure(go.Funnel(
        y=["Total", "Falou no TA", "OI Realizado", "PC Realizado", "Venda"],
        x=[total, falou, oi_real, pc_real, vendas],
        textinfo="value+percent initial",
        marker=dict(color=cores, line=dict(width=0)),
        connector={"line": {"color": "rgba(0,0,0,0)"}}
    ))
    fig.update_layout(
        height=420,
        margin=dict(l=10, r=10, t=10, b=10),
        showlegend=False
    )
    st.plotly_chart(fig, use_container_width=True)

with col_conv:
    st.markdown("**Conversão entre etapas**")
    etapas = [
        ("Total → Falou", falou, total),
        ("Falou → OI", oi_real, falou),
        ("OI → PC", pc_real, oi_real),
        ("PC → Venda", vendas, pc_real),
    ]
    for nome, num, den in etapas:
        if den > 0:
            taxa = num / den * 100
            st.markdown(f"**{nome}**")
            st.caption(f"{num} de {den} • {taxa:.1f}%")
            st.progress(min(taxa/100, 1.0))
            st.write("")

# ====================== ABAS ======================
tab_delay, tab_rec, tab_venda, tab_recom = st.tabs([
    "Delays", "Recomendações", "Vendas", "Recomendantes"
])

with tab_delay:
    tipo = st.radio("Tipo de Delay", ["OI", "PC"], horizontal=True)
    col_delay = "Delay OI (Em dias)" if tipo == "OI" else "Delay PC"
    col_data = "Data OI Realizado" if tipo == "OI" else "Data realização do PC"
    
    media = df_filtrado[col_delay].mean()
    st.metric(f"Média de Delay {tipo}", f"{media:.1f} dias" if pd.notna(media) else "—")
    
    temp = df_filtrado.dropna(subset=[col_delay, col_data]).copy()
    if not temp.empty:
        temp["Semana"] = pd.to_datetime(temp[col_data]).dt.to_period("W").astype(str)
        temp["Tem Delay"] = temp[col_delay] > 0
        resumo = temp.groupby("Semana")["Tem Delay"].sum().reset_index().tail(12)
        fig = px.bar(resumo, x="Semana", y="Tem Delay", text="Tem Delay",
                     title=f"Delays {tipo} por semana (últimas 12)")
        fig.update_traces(textposition="inside")
        fig.update_layout(height=380)
        st.plotly_chart(fig, use_container_width=True)

with tab_rec:
    recs = []
    for col_qtd, col_data in [
        ("Pegou Quantas Recomendações", "Data OI Realizado"),
        ("Quantas recomendações no PC", "Data realização do PC")
    ]:
        t = df_filtrado.dropna(subset=[col_qtd, col_data]).copy()
        if not t.empty:
            t["Data"] = pd.to_datetime(t[col_data])
            t["Semana"] = t["Data"].dt.to_period("W").astype(str)
            t["Mes"] = t["Data"].dt.to_period("M").astype(str)
            recs.append(t[["Semana", "Mes", col_qtd]].rename(columns={col_qtd: "Qtd"}))
    
    if recs:
        rec_df = pd.concat(recs)
        meses = ["Todos"] + sorted(rec_df["Mes"].unique())
        mes = st.selectbox("Mês", meses)
        if mes != "Todos":
            rec_df = rec_df[rec_df["Mes"] == mes]
        semanal = rec_df.groupby("Semana")["Qtd"].sum().reset_index().tail(12)
        fig = px.bar(semanal, x="Semana", y="Qtd", text="Qtd",
                     title="Total de recomendações por semana")
        fig.update_traces(textposition="inside")
        fig.update_layout(height=380)
        st.plotly_chart(fig, use_container_width=True)

with tab_venda:
    st.subheader("Evolução das Vendas")
    
    vendas_df = df_filtrado[df_filtrado["Vendeu apolice? "] == "sim"].copy()
    
    if not vendas_df.empty and "Data Emissão Apolice" in vendas_df.columns:
        vendas_df["Data"] = pd.to_datetime(vendas_df["Data Emissão Apolice"])
        vendas_df["Semana"] = vendas_df["Data"].dt.to_period("W").astype(str)
        vendas_df["Mes"] = vendas_df["Data"].dt.to_period("M").astype(str)
        
        # Acumulado (linha)
        vendas_sem = vendas_df.groupby("Semana").size().reset_index(name="Vendas")
        vendas_sem = vendas_sem.sort_values("Semana")
        vendas_sem["Acumulado"] = vendas_sem["Vendas"].cumsum()
        
        fig_acum = px.line(vendas_sem, x="Semana", y="Acumulado", markers=True,
                           title="Vendas acumuladas ao longo das semanas")
        fig_acum.update_layout(height=380)
        st.plotly_chart(fig_acum, use_container_width=True)
        
        # Barras por semana (últimas 12 + filtro mês)
        meses_venda = ["Todos"] + sorted(vendas_df["Mes"].unique().tolist())
        mes_venda = st.selectbox("Filtrar por mês (barras)", meses_venda)
        
        df_barra = vendas_df.copy()
        if mes_venda != "Todos":
            df_barra = df_barra[df_barra["Mes"] == mes_venda]
        
        barras = df_barra.groupby("Semana").size().reset_index(name="Vendas")
        barras = barras.sort_values("Semana").tail(12)
        
        fig_bar = px.bar(barras, x="Semana", y="Vendas", text="Vendas",
                         title="Quantidade de vendas por semana (últimas 12)")
        fig_bar.update_traces(textposition="inside")
        fig_bar.update_layout(height=380)
        st.plotly_chart(fig_bar, use_container_width=True)
    
    # Métricas e tabela
    if not vendas_df.empty:
        c1, c2 = st.columns(2)
        if "PA" in vendas_df.columns:
            c1.metric("Ticket Médio", f"R$ {vendas_df['PA'].mean():,.0f}".replace(",", "."))
        if "PA Mensal" in vendas_df.columns:
            c2.metric("PA Mensal Médio", f"R$ {vendas_df['PA Mensal'].mean():,.0f}".replace(",", "."))
        
        motivos = df_filtrado["Motivo da não venda"].value_counts().reset_index()
        if not motivos.empty:
            fig_mot = px.bar(motivos, x="Motivo da não venda", y="count", text="count",
                             title="Motivos da não venda")
            fig_mot.update_traces(textposition="inside")
            st.plotly_chart(fig_mot, use_container_width=True)
        
        if "Data Emissão Apolice" in vendas_df.columns:
            vendas_df["Dias desde emissão"] = (datetime.now() - vendas_df["Data"]).dt.days
            vendas_df = vendas_df.sort_values("Data")
            cols = ["Nome do Cliente", "Data Emissão Apolice", "Dias desde emissão",
                    "PA", "PA Mensal", "Renda Liquida", "Recomendante"]
            cols = [c for c in cols if c in vendas_df.columns]
            st.markdown("**Apólices emitidas** (mais antigas primeiro)")
            st.dataframe(vendas_df[cols], use_container_width=True, height=350)

with tab_recom:
    com_apolice = df_filtrado[df_filtrado["Vendeu apolice? "] == "sim"].copy()
    if not com_apolice.empty:
        com_apolice["Total Recomendações"] = (
            com_apolice.get("Pegou Quantas Recomendações", 0).fillna(0) +
            com_apolice.get("Quantas recomendações no PC", 0).fillna(0)
        )
        poucas = com_apolice[com_apolice["Total Recomendações"] < 5].copy()
        if not poucas.empty and "Data Emissão Apolice" in poucas.columns:
            poucas["Data Emissão Apolice"] = pd.to_datetime(poucas["Data Emissão Apolice"])
            poucas["Dias desde emissão"] = (datetime.now() - poucas["Data Emissão Apolice"]).dt.days
            poucas = poucas.sort_values("Data Emissão Apolice")
            cols = ["Nome do Cliente", "Data Emissão Apolice", "Dias desde emissão",
                    "Total Recomendações", "PA", "Renda Liquida", "Recomendante"]
            cols = [c for c in cols if c in poucas.columns]
            st.markdown("**Clientes com apólice e poucas recomendações** (< 5)")
            st.dataframe(poucas[cols], use_container_width=True, height=400)

with st.expander("Ver base filtrada completa"):
    st.dataframe(df_filtrado, use_container_width=True, height=400)
