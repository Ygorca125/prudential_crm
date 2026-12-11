import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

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

fig_funil = go.Figure(go.Funnel(
    y=["Total Clientes", "Falou no TA", "OI Realizado", "PC Realizado", "Vendeu Apólice"],
    x=[total, falou, oi_real, pc_real, vendas],
    textinfo="value+percent previous",
    marker={"color": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]}
))
fig_funil.update_layout(height=450)
st.plotly_chart(fig_funil, use_container_width=True)

# ====================== ABAS ======================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Conversões", 
    "⏱️ Delays", 
    "🤝 Recomendações", 
    "💰 Vendas & Motivos",
    "👥 Recomendantes"
])

with tab1:
    st.subheader("Taxa de Conversão entre Etapas")
    
    # Conversões explícitas
    conv_data = [
        ("Total → Falou", falou, total),
        ("Falou → OI", oi_real, falou),
        ("OI → PC", pc_real, oi_real),
        ("PC → Venda", vendas, pc_real)
    ]
    
    for nome, num, den in conv_data:
        if den > 0:
            taxa = num / den * 100
            st.markdown(f"**{nome}**: {num} / {den} → **{taxa:.1f}%**")
            st.progress(min(taxa / 100, 1.0))
        else:
            st.markdown(f"**{nome}**: sem dados")

with tab2:
    st.subheader("Delay ao longo do tempo")
    
    # Delay OI por Data OI
    delay_oi = df_filtrado.dropna(subset=["Delay OI (Em dias)", "Data OI Realizado"]).copy()
    if not delay_oi.empty:
        delay_oi["Data"] = pd.to_datetime(delay_oi["Data OI Realizado"]).dt.date
        fig = px.scatter(delay_oi, x="Data", y="Delay OI (Em dias)", 
                         title="Delay OI por Data do OI",
                         size="Delay OI (Em dias)", color="Delay OI (Em dias)",
                         color_continuous_scale="Reds")
        st.plotly_chart(fig, use_container_width=True)
    
    # Delay PC por Data PC
    delay_pc = df_filtrado.dropna(subset=["Delay PC", "Data realização do PC"]).copy()
    if not delay_pc.empty:
        delay_pc["Data"] = pd.to_datetime(delay_pc["Data realização do PC"]).dt.date
        fig = px.scatter(delay_pc, x="Data", y="Delay PC", 
                         title="Delay PC por Data do PC",
                         size="Delay PC", color="Delay PC",
                         color_continuous_scale="Oranges")
        st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.subheader("Recomendações ao longo do tempo")
    
    # Recomendações OI por data
    rec_oi = df_filtrado.dropna(subset=["Pegou Quantas Recomendações", "Data OI Realizado"]).copy()
    if not rec_oi.empty:
        rec_oi["Data"] = pd.to_datetime(rec_oi["Data OI Realizado"]).dt.to_period("M").astype(str)
        rec_mensal = rec_oi.groupby("Data")["Pegou Quantas Recomendações"].sum().reset_index()
        fig = px.bar(rec_mensal, x="Data", y="Pegou Quantas Recomendações",
                     title="Total de Recomendações no OI por Mês")
        st.plotly_chart(fig, use_container_width=True)
    
    # Recomendações PC por data
    rec_pc = df_filtrado.dropna(subset=["Quantas recomendações no PC", "Data realização do PC"]).copy()
    if not rec_pc.empty:
        rec_pc["Data"] = pd.to_datetime(rec_pc["Data realização do PC"]).dt.to_period("M").astype(str)
        rec_mensal_pc = rec_pc.groupby("Data")["Quantas recomendações no PC"].sum().reset_index()
        fig = px.bar(rec_mensal_pc, x="Data", y="Quantas recomendações no PC",
                     title="Total de Recomendações no PC por Mês")
        st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.subheader("Vendas e Motivos")
    col1, col2 = st.columns(2)
    with col1:
        fig = px.pie(df_filtrado, names="Vendeu apolice? ", title="Vendeu Apólice?", hole=0.4)
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        motivos = df_filtrado["Motivo da não venda"].value_counts().reset_index()
        if not motivos.empty:
            fig = px.bar(motivos, x="Motivo da não venda", y="count", title="Motivos da Não Venda")
            st.plotly_chart(fig, use_container_width=True)

    vendas_df = df_filtrado[df_filtrado["Vendeu apolice? "] == "sim"]
    if not vendas_df.empty and "PA" in vendas_df.columns:
        st.metric("Ticket Médio (PA)", f"R$ {vendas_df['PA'].mean():,.0f}")

with tab5:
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
