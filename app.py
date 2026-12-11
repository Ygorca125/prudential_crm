import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
import time

st.set_page_config(page_title="Funil Prudential", layout="wide", page_icon="📊")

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
    
    if "Profissão" in df.columns:
        profissoes = ["Todos"] + sorted(df["Profissão"].dropna().unique().tolist())
        profissao_sel = st.selectbox("Profissão", profissoes)
    else:
        profissao_sel = "Todos"

df_filtrado = df.copy()
if recomendante_sel != "Todos":
    df_filtrado = df_filtrado[df_filtrado["Recomendante"] == recomendante_sel]
if status_ta_sel != "Todos":
    df_filtrado = df_filtrado[df_filtrado["Status TA"] == status_ta_sel]
if profissao_sel != "Todos" and "Profissão" in df_filtrado.columns:
    df_filtrado = df_filtrado[df_filtrado["Profissão"] == profissao_sel]

st.success(f"**{len(df_filtrado)}** clientes após filtros")

# ====================== BIG NUMBERS ======================
vendas_df = df_filtrado[df_filtrado["Vendeu apolice? "] == "sim"].copy()

pa_medio = vendas_df["PA"].mean() if "PA" in vendas_df.columns and not vendas_df.empty else None
pa_mensal_medio = vendas_df["PA Mensal"].mean() if "PA Mensal" in vendas_df.columns and not vendas_df.empty else None
renda_media = vendas_df["Renda Liquida"].mean() if "Renda Liquida" in vendas_df.columns and not vendas_df.empty else None
taxa_conversao = len(vendas_df) / len(df_filtrado) * 100 if len(df_filtrado) > 0 else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("PA Médio", f"R$ {pa_medio:,.0f}".replace(",", ".") if pd.notna(pa_medio) else "—")
c2.metric("PA Mensal Médio", f"R$ {pa_mensal_medio:,.0f}".replace(",", ".") if pd.notna(pa_mensal_medio) else "—")
c3.metric("Renda Média Líquida", f"R$ {renda_media:,.0f}".replace(",", ".") if pd.notna(renda_media) else "—")
c4.metric("Taxa de Conversão", f"{taxa_conversao:.1f}%")

# KPIs do Funil
st.subheader("Indicadores do Funil")

total = len(df_filtrado)
falou = (df_filtrado["Falou com cliente no TA?"] == "Sim").sum()
oi_real = df_filtrado["Data OI Realizado"].notna().sum()
pc_real = df_filtrado["Data realização do PC"].notna().sum()
vendas = (df_filtrado["Vendeu apolice? "] == "sim").sum()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total", total)
k2.metric("Falou TA", falou)
k3.metric("OI Realizado", oi_real)
k4.metric("PC Realizado", pc_real)
k5.metric("Vendas", vendas)

# Funil
st.subheader("Funil de Conversão")
cores = ["#2563eb", "#3b82f6", "#10b981", "#f59e0b", "#8b5cf6"]
fig = go.Figure(go.Funnel(
    y=["Total", "Falou no TA", "OI Realizado", "PC Realizado", "Venda"],
    x=[total, falou, oi_real, pc_real, vendas],
    textinfo="value+percent initial",
    marker=dict(color=cores)
))
fig.update_layout(height=400, margin=dict(l=20, r=20, t=20, b=20))
st.plotly_chart(fig, use_container_width=True)

# Abas
tab1, tab2, tab3, tab4, tab5 = st.tabs(["Delays", "Recomendações", "Vendas", "Recomendantes", "Localização Clientes"])

with tab1:
    tipo = st.radio("Tipo de Delay", ["OI", "PC"], horizontal=True)
    col_delay = "Delay OI (Em dias)" if tipo == "OI" else "Delay PC"
    col_data = "Data OI Realizado" if tipo == "OI" else "Data realização do PC"
    
    media = df_filtrado[col_delay].mean()
    st.metric(f"Média Delay {tipo}", f"{media:.1f} dias" if pd.notna(media) else "—")
    
    temp = df_filtrado.dropna(subset=[col_delay, col_data]).copy()
    if not temp.empty:
        temp["Semana"] = pd.to_datetime(temp[col_data]).dt.to_period("W").astype(str)
        temp["Tem Delay"] = temp[col_delay] > 0
        resumo = temp.groupby("Semana")["Tem Delay"].sum().reset_index().tail(12)
        fig = px.bar(resumo, x="Semana", y="Tem Delay", text="Tem Delay", title=f"Delays {tipo} por semana")
        fig.update_traces(textposition="inside")
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Recomendações")
    recs = []
    data_col = "Data Coleta Recomendação" if "Data Coleta Recomendação" in df_filtrado.columns else "Data OI Realizado"
    
    for col_qtd, col_data in [("Pegou Quantas Recomendações", data_col),
                              ("Quantas recomendações no PC", data_col)]:
        t = df_filtrado.dropna(subset=[col_qtd, col_data]).copy()
        if not t.empty:
            t["Data"] = pd.to_datetime(t[col_data], errors="coerce")
            t = t.dropna(subset=["Data"])
            t["Semana"] = t["Data"].dt.to_period("W").astype(str)
            t["Mes"] = t["Data"].dt.to_period("M").astype(str)
            recs.append(t[["Semana", "Mes", col_qtd]].rename(columns={col_qtd: "Qtd"}))
    
    if recs:
        rec_df = pd.concat(recs)
        meses = ["Todos"] + sorted(rec_df["Mes"].dropna().unique().tolist())
        mes = st.selectbox("Mês", meses)
        if mes != "Todos":
            rec_df = rec_df[rec_df["Mes"] == mes]
        semanal = rec_df.groupby("Semana")["Qtd"].sum().reset_index().tail(12)
        fig = px.bar(semanal, x="Semana", y="Qtd", text="Qtd", title="Recomendações por semana")
        fig.update_traces(textposition="inside")
        st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.subheader("Evolução das Vendas")
    
    if not vendas_df.empty and "Data Emissão Apolice" in vendas_df.columns:
        vendas_df["Data"] = pd.to_datetime(vendas_df["Data Emissão Apolice"], errors="coerce")
        vendas_df = vendas_df.dropna(subset=["Data"])
        vendas_df["Semana"] = vendas_df["Data"].dt.to_period("W").astype(str)
        vendas_df["Mes"] = vendas_df["Data"].dt.to_period("M").astype(str)
        
        # Acumulado
        vendas_sem = vendas_df.groupby("Semana").size().reset_index(name="Vendas").sort_values("Semana")
        vendas_sem["Acumulado"] = vendas_sem["Vendas"].cumsum()
        
        fig_acum = go.Figure()
        fig_acum.add_trace(go.Scatter(
            x=vendas_sem["Semana"], y=vendas_sem["Acumulado"],
            mode="lines+markers", line=dict(color="#2563eb", width=3)
        ))
        if len(vendas_sem) > 0:
            ultimo = vendas_sem.iloc[-1]
            fig_acum.add_annotation(
                x=ultimo["Semana"], y=ultimo["Acumulado"],
                text=f"<b>{int(ultimo['Acumulado'])}</b>",
                showarrow=True, arrowhead=2, ax=40, ay=-30
            )
        fig_acum.update_layout(title="Vendas acumuladas", height=380)
        st.plotly_chart(fig_acum, use_container_width=True)
        
        # Barras
        meses_venda = ["Todos"] + sorted(vendas_df["Mes"].dropna().unique().tolist())
        mes_venda = st.selectbox("Filtrar por mês", meses_venda)
        df_barra = vendas_df if mes_venda == "Todos" else vendas_df[vendas_df["Mes"] == mes_venda]
        
        if not df_barra.empty:
            barras = df_barra.groupby("Semana").size().reset_index(name="Vendas").sort_values("Semana").tail(12)
            fig_bar = px.bar(barras, x="Semana", y="Vendas", text="Vendas", title="Vendas por semana")
            fig_bar.update_traces(textposition="inside")
            st.plotly_chart(fig_bar, use_container_width=True)
    
    # Gráfico de Profissão
    if "Profissão" in df_filtrado.columns:
        st.subheader("Clientes por Profissão")
        prof = df_filtrado["Profissão"].value_counts().reset_index()
        prof.columns = ["Profissão", "Quantidade"]
        prof = prof.sort_values("Quantidade", ascending=True)
        
        fig_prof = px.bar(prof, x="Quantidade", y="Profissão", orientation="h",
                          text="Quantidade", title="Distribuição por Profissão")
        fig_prof.update_traces(textposition="outside")
        fig_prof.update_layout(height=max(350, len(prof) * 28))
        st.plotly_chart(fig_prof, use_container_width=True)
    
    if not vendas_df.empty:
        if "Data" in vendas_df.columns:
            vendas_df["Dias desde emissão"] = (datetime.now() - vendas_df["Data"]).dt.days
            vendas_df = vendas_df.sort_values("Data")
            cols = ["Nome do Cliente", "Profissão", "Data Emissão Apolice", "Dias desde emissão", 
                    "PA", "PA Mensal", "Renda Liquida", "Recomendante"]
            cols = [c for c in cols if c in vendas_df.columns]
            st.markdown("**Apólices emitidas** (mais antigas primeiro)")
            st.dataframe(vendas_df[cols], use_container_width=True, height=350)

with tab4:
    com_apolice = df_filtrado[df_filtrado["Vendeu apolice? "] == "sim"].copy()
    if not com_apolice.empty:
        com_apolice["Total Recomendações"] = (
            com_apolice.get("Pegou Quantas Recomendações", 0).fillna(0) +
            com_apolice.get("Quantas recomendações no PC", 0).fillna(0)
        )
        poucas = com_apolice[com_apolice["Total Recomendações"] < 5]
        if not poucas.empty and "Data Emissão Apolice" in poucas.columns:
            poucas["Data Emissão Apolice"] = pd.to_datetime(poucas["Data Emissão Apolice"])
            poucas["Dias desde emissão"] = (datetime.now() - poucas["Data Emissão Apolice"]).dt.days
            poucas = poucas.sort_values("Data Emissão Apolice")
            cols = ["Nome do Cliente", "Data Emissão Apolice", "Dias desde emissão", "Total Recomendações", "PA", "Renda Liquida"]
            cols = [c for c in cols if c in poucas.columns]
            st.dataframe(poucas[cols], use_container_width=True, height=400)

with tab5:
    st.subheader("Localização dos Clientes - Pernambuco")
    
    if "Endereço da visita" in df_filtrado.columns:
        enderecos = df_filtrado[["Nome do Cliente", "Endereço da visita"]].dropna(subset=["Endereço da visita"]).copy()
        
        if not enderecos.empty:
            with st.spinner("Geocodificando endereços (pode demorar alguns segundos)..."):
                geolocator = Nominatim(user_agent="prudential_funil")
                geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)
                
                def get_coords(endereco):
                    try:
                        location = geocode(endereco + ", Pernambuco, Brasil")
                        if location:
                            return location.latitude, location.longitude
                    except:
                        pass
                    return None, None
                
                coords = enderecos["Endereço da visita"].apply(get_coords)
                enderecos["lat"] = coords.apply(lambda x: x[0])
                enderecos["lon"] = coords.apply(lambda x: x[1])
                
                map_df = enderecos.dropna(subset=["lat", "lon"])
                
                if not map_df.empty:
                    fig_map = px.scatter_mapbox(
                        map_df,
                        lat="lat",
                        lon="lon",
                        hover_name="Nome do Cliente",
                        hover_data=["Endereço da visita"],
                        zoom=7,
                        height=600,
                        title="Localização dos Clientes em Pernambuco"
                    )
                    fig_map.update_layout(
                        mapbox_style="open-street-map",
                        margin={"r":0,"t":40,"l":0,"b":0}
                    )
                    st.plotly_chart(fig_map, use_container_width=True)
                    st.caption(f"{len(map_df)} endereços localizados com sucesso.")
                else:
                    st.warning("Não foi possível geocodificar os endereços.")
        else:
            st.info("Nenhum endereço preenchido.")
    else:
        st.warning("Coluna 'Endereço da visita' não encontrada.")

with st.expander("Ver base filtrada completa"):
    st.dataframe(df_filtrado, use_container_width=True)
