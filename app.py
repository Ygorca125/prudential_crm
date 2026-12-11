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

# Aplicar filtros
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

conv_falou = falou / total * 100 if total > 0 else 0
conv_oi = oi_real / falou * 100 if falou > 0 else 0
conv_pc = pc_real / oi_real * 100 if oi_real > 0 else 0
conv_venda = vendas / pc_real * 100 if pc_real > 0 else 0

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total Clientes", total)
col2.metric("Falou no TA", f"{falou} ({conv_falou:.1f}%)")
col3.metric("OI Realizado", f"{oi_real} ({conv_oi:.1f}%)")
col4.metric("PC Realizado", f"{pc_real} ({conv_pc:.1f}%)")
col5.metric("Vendas", f"{vendas} ({conv_venda:.1f}%)")

# ====================== FUNIL ======================
st.header("Funil de Conversão")

fig_funil = go.Figure(go.Funnel(
    y=["Total Clientes", "Falou no TA", "OI Realizado", "PC Realizado", "Vendeu Apólice"],
    x=[total, falou, oi_real, pc_real, vendas],
    textinfo="value+percent previous",
    marker={"color": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]}
))
fig_funil.update_layout(height=450, margin=dict(l=20, r=20, t=40, b=20))
st.plotly_chart(fig_funil, use_container_width=True)

# ====================== ABAS DE ANÁLISE ======================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Conversões", 
    "⏱️ Delays", 
    "🤝 Recomendações", 
    "💰 Vendas & Motivos",
    "👥 Recomendantes"
])

with tab1:
    st.subheader("Taxas de Conversão por Etapa")
    taxas = pd.DataFrame({
        "Etapa": ["TA → Falou", "Falou → OI", "OI → PC", "PC → Venda"],
        "Taxa (%)": [conv_falou, conv_oi, conv_pc, conv_venda]
    })
    fig = px.bar(taxas, x="Etapa", y="Taxa (%)", text="Taxa (%)", 
                 title="Taxa de Conversão entre Etapas",
                 color="Taxa (%)", color_continuous_scale="Blues")
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Análise de Delay (valores negativos tratados como NA)")
    col1, col2 = st.columns(2)
    with col1:
        fig = px.histogram(df_filtrado.dropna(subset=["Delay OI (Em dias)"]), 
                           x="Delay OI (Em dias)", nbins=20,
                           title="Delay OI (dias)", color_discrete_sequence=["#1f77b4"])
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.histogram(df_filtrado.dropna(subset=["Delay PC"]), 
                           x="Delay PC", nbins=20,
                           title="Delay PC (dias)", color_discrete_sequence=["#ff7f0e"])
        st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.subheader("Volume de Recomendações")
    col1, col2 = st.columns(2)
    with col1:
        fig = px.histogram(df_filtrado, x="Pegou Quantas Recomendações",
                           title="Recomendações no OI", nbins=15)
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.histogram(df_filtrado, x="Quantas recomendações no PC",
                           title="Recomendações no PC", nbins=15)
        st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.subheader("Vendas e Motivos")
    col1, col2 = st.columns(2)
    with col1:
        fig = px.pie(df_filtrado, names="Vendeu apolice? ", title="Vendeu Apólice?",
                     hole=0.4)
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        motivos = df_filtrado["Motivo da não venda"].value_counts().reset_index()
        if not motivos.empty:
            fig = px.bar(motivos, x="Motivo da não venda", y="count",
                         title="Motivos da Não Venda", color="count")
            st.plotly_chart(fig, use_container_width=True)

    vendas_df = df_filtrado[df_filtrado["Vendeu apolice? "] == "sim"]
    if not vendas_df.empty and "PA" in vendas_df.columns:
        st.subheader("Prêmio Anual (PA) das Vendas")
        col1, col2 = st.columns(2)
        col1.metric("Ticket Médio", f"R$ {vendas_df['PA'].mean():,.0f}")
        col2.metric("Total PA", f"R$ {vendas_df['PA'].sum():,.0f}")
        fig = px.box(vendas_df, y="PA", title="Distribuição do PA")
        st.plotly_chart(fig, use_container_width=True)

with tab5:
    st.subheader("Performance por Recomendante")
    if "Recomendante" in df_filtrado.columns:
        rec_summary = df_filtrado.groupby("Recomendante").agg(
            Total=("Nome do Cliente", "count"),
            Vendas=("Vendeu apolice? ", lambda x: (x == "sim").sum())
        ).reset_index()
        rec_summary["Taxa Venda (%)"] = (rec_summary["Vendas"] / rec_summary["Total"] * 100).round(1)
        rec_summary = rec_summary.sort_values("Total", ascending=False).head(15)
        
        fig = px.bar(rec_summary, x="Recomendante", y="Total", 
                     color="Taxa Venda (%)", title="Top Recomendantes",
                     text="Total")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(rec_summary, use_container_width=True)

# Tabela final
with st.expander("Ver base filtrada completa"):
    st.dataframe(df_filtrado, use_container_width=True)
