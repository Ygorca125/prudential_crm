import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import plotly.express as px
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

# ====================== FUNIL ======================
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

# ====================== ABAS ======================
tab1, tab2, tab3, tab4 = st.tabs([
    "⏱️ Delays", 
    "🤝 Recomendações", 
    "💰 Vendas & Motivos",
    "👥 Recomendantes"
])

with tab1:
    st.subheader("Delay por Semana")
    
    # Médias
    media_oi = df_filtrado["Delay OI (Em dias)"].mean()
    media_pc = df_filtrado["Delay PC"].mean()
    col1, col2 = st.columns(2)
    col1.metric("Média Delay OI", f"{media_oi:.1f} dias" if not pd.isna(media_oi) else "—")
    col2.metric("Média Delay PC", f"{media_pc:.1f} dias" if not pd.isna(media_pc) else "—")
    
    # Quantidade de delays por semana (últimas 12)
    delays = []
    for col_delay, col_data, nome in [
        ("Delay OI (Em dias)", "Data OI Realizado", "OI"),
        ("Delay PC", "Data realização do PC", "PC")
    ]:
        temp = df_filtrado.dropna(subset=[col_delay, col_data]).copy()
        if not temp.empty:
            temp["Data"] = pd.to_datetime(temp[col_data])
            temp["Semana"] = temp["Data"].dt.to_period("W").astype(str)
            temp["Tem Delay"] = temp[col_delay] > 0
            delays.append(temp[["Semana", "Tem Delay"]].assign(Tipo=nome))
    
    if delays:
        delays_df = pd.concat(delays)
        delays_sem = delays_df.groupby("Semana")["Tem Delay"].sum().reset_index()
        delays_sem = delays_sem.sort_values("Semana").tail(12)
        fig = px.bar(delays_sem, x="Semana", y="Tem Delay", title="Quantidade de Delays por Semana (últimas 12)")
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Total de Recomendações por Semana (OI + PC)")
    
    recs = []
    for col_rec, col_data in [
        ("Pegou Quantas Recomendações", "Data OI Realizado"),
        ("Quantas recomendações no PC", "Data realização do PC")
    ]:
        temp = df_filtrado.dropna(subset=[col_rec, col_data]).copy()
        if not temp.empty:
            temp["Data"] = pd.to_datetime(temp[col_data])
            temp["Semana"] = temp["Data"].dt.to_period("W").astype(str)
            temp["Mes"] = temp["Data"].dt.to_period("M").astype(str)
            recs.append(temp[["Semana", "Mes", col_rec]].rename(columns={col_rec: "Qtd"}))
    
    if recs:
        rec_df = pd.concat(recs)
        meses = ["Todos"] + sorted(rec_df["Mes"].unique().tolist())
        mes_sel = st.selectbox("Filtrar por mês", meses)
        
        if mes_sel != "Todos":
            rec_df = rec_df[rec_df["Mes"] == mes_sel]
        
        rec_semanal = rec_df.groupby("Semana")["Qtd"].sum().reset_index()
        rec_semanal = rec_semanal.sort_values("Semana").tail(12)
        
        fig = px.bar(rec_semanal, x="Semana", y="Qtd", title="Total de Recomendações por Semana (últimas 12)")
        st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.subheader("Vendas e Motivos")
    
    vendas_df = df_filtrado[df_filtrado["Vendeu apolice? "] == "sim"].copy()
    
    if not vendas_df.empty:
        col1, col2 = st.columns(2)
        if "PA" in vendas_df.columns:
            pa_medio = vendas_df["PA"].mean()
            col1.metric("Ticket Médio (PA)", f"R$ {pa_medio:,.0f}".replace(",", "."))
        if "PA Mensal" in vendas_df.columns:
            pa_mensal = vendas_df["PA Mensal"].mean()
            col2.metric("PA Mensal Médio", f"R$ {pa_mensal:,.0f}".replace(",", "."))
        
        motivos = df_filtrado["Motivo da não venda"].value_counts().reset_index()
        if not motivos.empty:
            fig = px.bar(motivos, x="Motivo da não venda", y="count", title="Motivos da Não Venda")
            st.plotly_chart(fig, use_container_width=True)
        
        if "Data Emissão Apolice" in vendas_df.columns:
            vendas_df["Data Emissão Apolice"] = pd.to_datetime(vendas_df["Data Emissão Apolice"])
            vendas_df["Dias desde emissão"] = (datetime.now() - vendas_df["Data Emissão Apolice"]).dt.days
            vendas_df = vendas_df.sort_values("Data Emissão Apolice")
            
            colunas = ["Nome do Cliente", "Data Emissão Apolice", "Dias desde emissão", "PA", "PA Mensal", "Recomendante"]
            colunas = [c for c in colunas if c in vendas_df.columns]
            
            st.subheader("Apólices emitidas (mais antigas primeiro)")
            st.dataframe(vendas_df[colunas], use_container_width=True)

with tab4:
    st.subheader("Clientes com Apólice e Poucas Recomendações")
    
    # Pessoas com apólice que recomendaram < 5
    com_apolice = df_filtrado[df_filtrado["Vendeu apolice? "] == "sim"].copy()
    if not com_apolice.empty and "Data Emissão Apolice" in com_apolice.columns:
        # Somar recomendações (OI + PC)
        com_apolice["Total Recomendações"] = (
            com_apolice["Pegou Quantas Recomendações"].fillna(0) + 
            com_apolice["Quantas recomendações no PC"].fillna(0)
        )
        poucas_rec = com_apolice[com_apolice["Total Recomendações"] < 5].copy()
        
        if not poucas_rec.empty:
            poucas_rec["Data Emissão Apolice"] = pd.to_datetime(poucas_rec["Data Emissão Apolice"])
            poucas_rec["Dias desde emissão"] = (datetime.now() - poucas_rec["Data Emissão Apolice"]).dt.days
            poucas_rec = poucas_rec.sort_values("Data Emissão Apolice")
            
            colunas = ["Nome do Cliente", "Data Emissão Apolice", "Dias desde emissão", 
                       "Total Recomendações", "PA", "Recomendante"]
            colunas = [c for c in colunas if c in poucas_rec.columns]
            
            st.dataframe(poucas_rec[colunas], use_container_width=True)
        else:
            st.info("Nenhum cliente com apólice e menos de 5 recomendações.")

with st.expander("Ver base filtrada completa"):
    st.dataframe(df_filtrado, use_container_width=True)
