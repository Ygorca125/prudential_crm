import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Funil Prudential - Life Planner", layout="wide")
st.title("Dashboard de Funil de Vendas - Prudential Life Planner")

uploaded_file = st.file_uploader("Faça upload da base (Excel)", type=["xlsx", "xls"])

if uploaded_file is None:
    st.info("Faça o upload do arquivo Excel no formato padrão para visualizar os gráficos.")
    st.stop()

df = pd.read_excel(uploaded_file)
st.success(f"Base carregada com sucesso: {len(df)} clientes")

# ====================== FUNIL ======================
st.header("Funil de Vendas")

total = len(df)
falou_ta = (df["Falou com cliente no TA?"] == "Sim").sum()
oi_agendado = df["Data Agendamento OI"].notna().sum()
oi_realizado = df["Data OI Realizado"].notna().sum()
pc_marcado = (df["Marcou PC?"] == "Sim").sum()
pc_realizado = df["Data realização do PC"].notna().sum()
vendeu = (df["Vendeu apolice? "] == "sim").sum()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total de Clientes", total)
col2.metric("Falou no TA", falou_ta)
col3.metric("OI Realizado", oi_realizado)
col4.metric("Vendas", vendeu)

fig_funil = go.Figure(go.Funnel(
    y=["Total Clientes", "Falou no TA", "OI Agendado", "OI Realizado", 
       "PC Marcado", "PC Realizado", "Vendeu Apólice"],
    x=[total, falou_ta, oi_agendado, oi_realizado, pc_marcado, pc_realizado, vendeu],
    textinfo="value+percent initial"
))
fig_funil.update_layout(title="Funil de Vendas - Life Planner")
st.plotly_chart(fig_funil, use_container_width=True)

# ====================== OUTRAS VISUALIZAÇÕES ======================
tab1, tab2, tab3, tab4 = st.tabs([
    "Status das Etapas", 
    "Delays", 
    "Recomendações", 
    "Vendas e Motivos"
])

with tab1:
    st.subheader("Status TA e PC")
    col_a, col_b = st.columns(2)
    with col_a:
        fig = px.pie(df, names="Status TA", title="Status TA")
        st.plotly_chart(fig, use_container_width=True)
    with col_b:
        fig = px.pie(df, names="Status PC", title="Status PC")
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Análise de Delay")
    col1, col2 = st.columns(2)
    with col1:
        fig = px.histogram(df, x="Delay OI (Em dias)", title="Delay OI (dias)")
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.histogram(df, x="Delay PC", title="Delay PC (dias)")
        st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.subheader("Recomendações")
    fig = px.histogram(df, x="Pegou Quantas Recomendações", title="Quantidade de Recomendações no OI")
    st.plotly_chart(fig, use_container_width=True)
    fig = px.histogram(df, x="Quantas recomendações no PC", title="Quantidade de Recomendações no PC")
    st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.subheader("Vendas")
    fig = px.pie(df, names="Vendeu apolice? ", title="Vendeu Apólice?")
    st.plotly_chart(fig, use_container_width=True)
    
    fig = px.bar(df["Motivo da não venda"].value_counts().reset_index(),
                 x="Motivo da não venda", y="count",
                 title="Motivos da Não Venda")
    st.plotly_chart(fig, use_container_width=True)
    
    vendas_df = df[df["Vendeu apolice? "] == "sim"]
    if not vendas_df.empty:
        fig = px.box(vendas_df, y="PA", title="Distribuição do PA (apenas vendas)")
        st.plotly_chart(fig, use_container_width=True)

st.header("Base de Dados")
st.dataframe(df, use_container_width=True)