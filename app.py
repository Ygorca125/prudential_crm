import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime

st.set_page_config(page_title="Funil Prudential - Life Planner", layout="wide", page_icon="📊")

st.title("📊 Dashboard de Funil de Vendas")
st.markdown("**Prudential Life Planner** | Análise operacional do funil")

uploaded_file = st.file_uploader("Faça upload da base (Excel)", type=["xlsx", "xls"])

if uploaded_file is None:
    st.info("Faça o upload do arquivo Excel para visualizar os insights.")
    st.stop()

df = pd.read_excel(uploaded_file)

# Tratamento de Delay negativo → NA
for col in ["Delay OI (Em dias)", "Delay PC"]:
    if col in df.columns:
        df[col] = df[col].where(df[col] >= 0, np.nan)

st.success(f"✅ Base carregada: **{len(df)} clientes**")

# ====================== SIDEBAR - FILTROS ======================
st.sidebar.header("Filtros")

recomendantes = ["Todos"] + sorted(df["Recomendante"].dropna().unique().tolist())
recomendante_sel = st.sidebar.selectbox("Recomendante", recomendantes)

status_ta_opts = ["Todos"] + sorted(df["Status TA"].dropna().unique().tolist())
status_ta_sel = st.sidebar.selectbox("Status TA", status_ta_opts)

df_filtrado = df.copy()
if recomendante_sel != "Todos":
    df_filtrado = df_filtrado[df_filtrado["Recomendante"] == recomendante_sel]
if status_ta_sel != "Todos":
    df_filtrado = df_filtrado[df_filtrado["Status TA"] == status_ta_sel]

st.sidebar.metric("Clientes filtrados", len(df_filtrado))

# ====================== KPIs ======================
st.header("Indicadores Principais")

total = len(df_filtrado)
falou = (df_filtrado["Falou com cliente no TA?"] == "Sim").sum()
oi_real = df_filtrado["Data OI Realizado"].notna().sum()
pc_real = df_filtrado["Data realização do PC"].notna().sum()
vendas = (df_filtrado["Vendeu apolice? "] == "sim").sum()

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total Clientes", total)
col2.metric("Falou no TA", falou)
col3.metric("OI Realizado", oi_real)
col4.metric("PC Realizado", pc_real)
col5.metric("Vendas", vendas)

# ====================== FUNIL + CONVERSÕES ======================
st.header("Funil de Conversão")

col_funil, col_conv = st.columns([2, 1])

with col_funil:
    fig_funil = go.Figure(go.Funnel(
        y=["Total Clientes", "Falou no TA", "OI Realizado", "PC Realizado", "Vendeu Apólice"],
        x=[total, falou, oi_real, pc_real, vendas],
        textinfo="value+percent initial",
        marker={"color": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]}
    ))
    fig_funil.update_layout(height=480, margin=dict(l=20, r=20, t=30, b=20))
    st.plotly_chart(fig_funil, use_container_width=True)

with col_conv:
    st.subheader("Conversão entre etapas")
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
            st.markdown(f"{num} / {den} → **{taxa:.1f}%**")
            st.progress(min(taxa / 100, 1.0))
            st.write("")
        else:
            st.markdown(f"**{nome}**: sem dados")

# ====================== ABAS ======================
tab1, tab2, tab3, tab4 = st.tabs([
    "⏱️ Delays", 
    "🤝 Recomendações", 
    "💰 Vendas & Motivos",
    "👥 Recomendantes"
])

with tab1:
    st.subheader("Delay ao longo do tempo")
    delay_oi = df_filtrado.dropna(subset=["Delay OI (Em dias)", "Data OI Realizado"]).copy()
    if not delay_oi.empty:
        delay_oi["Data"] = pd.to_datetime(delay_oi["Data OI Realizado"]).dt.date
        fig = px.scatter(delay_oi, x="Data", y="Delay OI (Em dias)", 
                         title="Delay OI por Data do OI",
                         size="Delay OI (Em dias)", color="Delay OI (Em dias)",
                         color_continuous_scale="Reds")
        st.plotly_chart(fig, use_container_width=True)

    delay_pc = df_filtrado.dropna(subset=["Delay PC", "Data realização do PC"]).copy()
    if not delay_pc.empty:
        delay_pc["Data"] = pd.to_datetime(delay_pc["Data realização do PC"]).dt.date
        fig = px.scatter(delay_pc, x="Data", y="Delay PC", 
                         title="Delay PC por Data do PC",
                         size="Delay PC", color="Delay PC",
                         color_continuous_scale="Oranges")
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Recomendações ao longo do tempo")
    
    # Dropdown de mês
    rec_oi = df_filtrado.dropna(subset=["Pegou Quantas Recomendações", "Data OI Realizado"]).copy()
    if not rec_oi.empty:
        rec_oi["Data"] = pd.to_datetime(rec_oi["Data OI Realizado"])
        rec_oi["Mes"] = rec_oi["Data"].dt.to_period("M").astype(str)
        meses = ["Todos"] + sorted(rec_oi["Mes"].unique().tolist())
        mes_sel = st.selectbox("Filtrar por mês (Recomendações OI)", meses)
        
        if mes_sel != "Todos":
            rec_oi = rec_oi[rec_oi["Mes"] == mes_sel]
        
        # Por semana
        rec_oi["Semana"] = rec_oi["Data"].dt.to_period("W").astype(str)
        rec_semanal = rec_oi.groupby("Semana")["Pegou Quantas Recomendações"].sum().reset_index()
        
        fig_bar = px.bar(rec_semanal, x="Semana", y="Pegou Quantas Recomendações",
                         title="Total de Recomendações no OI por Semana")
        st.plotly_chart(fig_bar, use_container_width=True)
        
        fig_line = px.line(rec_semanal, x="Semana", y="Pegou Quantas Recomendações",
                           title="Tendência de Recomendações no OI por Semana",
                           markers=True)
        st.plotly_chart(fig_line, use_container_width=True)

with tab3:
    st.subheader("Vendas e Motivos")
    
    vendas_df = df_filtrado[df_filtrado["Vendeu apolice? "] == "sim"].copy()
    
    if not vendas_df.empty:
        # Métricas formatadas
        col1, col2 = st.columns(2)
        if "PA" in vendas_df.columns:
            pa_medio = vendas_df["PA"].mean()
            col1.metric("Ticket Médio (PA)", f"R$ {pa_medio:,.0f}".replace(",", "."))
        if "PA Mensal" in vendas_df.columns:
            pa_mensal_medio = vendas_df["PA Mensal"].mean()
            col2.metric("PA Mensal Médio", f"R$ {pa_mensal_medio:,.0f}".replace(",", "."))
        
        # Motivos
        motivos = df_filtrado["Motivo da não venda"].value_counts().reset_index()
        if not motivos.empty:
            fig = px.bar(motivos, x="Motivo da não venda", y="count", title="Motivos da Não Venda")
            st.plotly_chart(fig, use_container_width=True)
        
        # Tabela de apólices (mais antigas primeiro)
        if "Data Emissão Apolice" in vendas_df.columns:
            vendas_df["Data Emissão Apolice"] = pd.to_datetime(vendas_df["Data Emissão Apolice"])
            vendas_df["Dias desde emissão"] = (datetime.now() - vendas_df["Data Emissão Apolice"]).dt.days
            vendas_df = vendas_df.sort_values("Data Emissão Apolice")
            
            colunas_exibir = ["Nome do Cliente", "Data Emissão Apolice", "Dias desde emissão", "PA", "PA Mensal", "Recomendante"]
            colunas_exibir = [c for c in colunas_exibir if c in vendas_df.columns]
            
            st.subheader("Apólices emitidas (mais antigas primeiro)")
            st.dataframe(
                vendas_df[colunas_exibir].style.format({
                    "PA": "R$ {:,.0f}".format,
                    "PA Mensal": "R$ {:,.0f}".format
                }),
                use_container_width=True
            )

with tab4:
    st.subheader("Performance por Recomendante")
    if "Recomendante" in df_filtrado.columns:
        rec_summary = df_filtrado.groupby("Recomendante").agg(
            Total=("Nome do Cliente", "count"),
            Vendas=("Vendeu apolice? ", lambda x: (x == "sim").sum())
        ).reset_index()
        rec_summary["Taxa (%)"] = (rec_summary["Vendas"] / rec_summary["Total"] * 100).round(1)
        rec_summary = rec_summary.sort_values("Total", ascending=False).head(15)
        fig = px.bar(rec_summary, x="Recomendante", y="Total", color="Taxa (%)",
                     title="Top Recomendantes")
        st.plotly_chart(fig, use_container_width=True)

with st.expander("Ver base filtrada completa"):
    st.dataframe(df_filtrado, use_container_width=True)
