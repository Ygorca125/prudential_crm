import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from math import radians, sin, cos, sqrt, atan2
import pydeck as pdk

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

# Abas no topo
tab1, tab2, tab3, tab5 = st.tabs(["Delays", "Recomendações", "Vendas", "Localização Clientes"])

# Big Numbers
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

# Funil horizontal
st.subheader("Funil de Conversão")
cores = ["#1e40af", "#2563eb", "#3b82f6", "#60a5fa", "#93c5fd"]
fig = go.Figure(go.Funnel(
    y=["Total", "Falou no TA", "OI Realizado", "PC Realizado", "Venda"],
    x=[total, falou, oi_real, pc_real, vendas],
    textinfo="value+percent initial",
    marker=dict(color=cores),
    orientation="h"
))
fig.update_layout(height=280, margin=dict(l=20, r=20, t=30, b=20))
st.plotly_chart(fig, use_container_width=True)

# Abas (apenas o conteúdo específico de cada uma)
tab1, tab2, tab3, tab5 = st.tabs(["Delays", "Recomendações", "Vendas", "Localização Clientes"])

with tab1:
    tipo = st.radio("Tipo de Delay", ["OI", "PC"], horizontal=True)
    col_delay = "Delay OI (Em dias)" if tipo == "OI" else "Delay PC"
    col_data = "Data OI Realizado" if tipo == "OI" else "Data realização do PC"
    
    media = df_filtrado[col_delay].mean()
    st.metric(f"Média Delay {tipo}", f"{media:.1f} dias" if pd.notna(media) else "—")
    
    temp = df_filtrado.dropna(subset=[col_delay, col_data]).copy()
    if not temp.empty:
        temp["Data"] = pd.to_datetime(temp[col_data], errors="coerce")
        temp = temp.dropna(subset=["Data"])
        temp["Semana_Inicio"] = temp["Data"].dt.to_period("W-MON").dt.start_time
        temp["Semana"] = temp["Semana_Inicio"].dt.strftime("%d/%m/%Y")
        temp["Tem Delay"] = temp[col_delay] > 0
        
        resumo = temp.groupby(["Semana", "Semana_Inicio"])["Tem Delay"].sum().reset_index()
        resumo = resumo.sort_values("Semana_Inicio").tail(12)
        
        fig = px.bar(resumo, x="Semana", y="Tem Delay", text="Tem Delay", title=f"Delays {tipo} por semana")
        fig.update_traces(textposition="inside")
        fig.update_layout(xaxis_title="Semana (início na segunda)")
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Recomendações")
    recs = []
    data_col = "Data Coleta Recomendação" if "Data Coleta Recomendação" in df_filtrado.columns else "Data OI Realizado"
    
    for col_qtd in ["Pegou Quantas Recomendações", "Quantas recomendações no PC"]:
        t = df_filtrado.dropna(subset=[col_qtd, data_col]).copy()
        if not t.empty:
            t["Data"] = pd.to_datetime(t[data_col], errors="coerce")
            t = t.dropna(subset=["Data"])
            t["Semana_Inicio"] = t["Data"].dt.to_period("W-MON").dt.start_time
            t["Semana"] = t["Semana_Inicio"].dt.strftime("%d/%m/%Y")
            t["Mes"] = t["Data"].dt.to_period("M").astype(str)
            recs.append(t[["Semana", "Semana_Inicio", "Mes", col_qtd]].rename(columns={col_qtd: "Qtd"}))
    
    if recs:
        rec_df = pd.concat(recs)
        meses = ["Todos"] + sorted(rec_df["Mes"].dropna().unique().tolist())
        mes = st.selectbox("Mês", meses)
        if mes != "Todos":
            rec_df = rec_df[rec_df["Mes"] == mes]
        
        semanal = rec_df.groupby(["Semana", "Semana_Inicio"])["Qtd"].sum().reset_index()
        semanal = semanal.sort_values("Semana_Inicio").tail(12)
        
        # Cores: verde se >= 100
        semanal["Cor"] = semanal["Qtd"].apply(lambda x: "#22c55e" if x >= 100 else "#3b82f6")
        
        fig = px.bar(semanal, x="Semana", y="Qtd", text="Qtd", title="Recomendações por semana",
                     color="Cor", color_discrete_map="identity")
        fig.update_traces(textposition="inside")
        fig.add_hline(y=100, line_dash="dash", line_color="red", annotation_text="Meta 100")
        fig.update_layout(xaxis_title="Semana (início na segunda)", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.subheader("Evolução das Vendas")
    
    if not vendas_df.empty and "Data Emissão Apolice" in vendas_df.columns:
        vendas_df["Data"] = pd.to_datetime(vendas_df["Data Emissão Apolice"], errors="coerce")
        vendas_df = vendas_df.dropna(subset=["Data"])
        vendas_df["Semana_Inicio"] = vendas_df["Data"].dt.to_period("W-MON").dt.start_time
        vendas_df["Semana"] = vendas_df["Semana_Inicio"].dt.strftime("%d/%m/%Y")
        vendas_df["Mes"] = vendas_df["Data"].dt.to_period("M").astype(str)
        
        # Acumulado
        vendas_sem = vendas_df.groupby(["Semana", "Semana_Inicio"]).size().reset_index(name="Vendas")
        vendas_sem = vendas_sem.sort_values("Semana_Inicio")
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
        fig_acum.update_layout(title="Vendas acumuladas", height=380, xaxis_title="Semana (início na segunda)")
        st.plotly_chart(fig_acum, use_container_width=True)
        
        # Barras com meta 5
        meses_venda = ["Todos"] + sorted(vendas_df["Mes"].dropna().unique().tolist())
        mes_venda = st.selectbox("Filtrar por mês", meses_venda)
        df_barra = vendas_df if mes_venda == "Todos" else vendas_df[vendas_df["Mes"] == mes_venda]
        
        if not df_barra.empty:
            barras = df_barra.groupby(["Semana", "Semana_Inicio"]).size().reset_index(name="Vendas")
            barras = barras.sort_values("Semana_Inicio").tail(12)
            barras["Cor"] = barras["Vendas"].apply(lambda x: "#22c55e" if x >= 5 else "#3b82f6")
            
            fig_bar = px.bar(barras, x="Semana", y="Vendas", text="Vendas", title="Vendas por semana",
                             color="Cor", color_discrete_map="identity")
            fig_bar.update_traces(textposition="inside")
            fig_bar.add_hline(y=5, line_dash="dash", line_color="red", annotation_text="Meta 5")
            fig_bar.update_layout(xaxis_title="Semana (início na segunda)", showlegend=False)
            st.plotly_chart(fig_bar, use_container_width=True)
    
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
    
    if not vendas_df.empty and "Data" in vendas_df.columns:
        vendas_df["Dias desde emissão"] = (datetime.now() - vendas_df["Data"]).dt.days
        vendas_df = vendas_df.sort_values("Data")
        vendas_df["Data Emissão Apolice"] = vendas_df["Data"].dt.strftime("%d/%m/%Y")
        cols = ["Nome do Cliente", "Profissão", "Data Emissão Apolice", "Dias desde emissão", 
                "PA", "PA Mensal", "Renda Liquida", "Recomendante"]
        cols = [c for c in cols if c in vendas_df.columns]
        st.markdown("**Apólices emitidas** (mais antigas primeiro)")
        st.dataframe(vendas_df[cols], use_container_width=True, height=350)

with tab5:
    st.subheader("Localização Clientes Recomendados")
    
    colunas_end = ["Rua ou Avenida", "Bairro", "Cidade", "Estado", "Numero"]
    colunas_necessarias = ["Data Coleta Recomendação"] + colunas_end
    
    if not all(col in df_filtrado.columns for col in colunas_necessarias):
        st.warning("Colunas de endereço ou data não encontradas.")
    else:
        df_loc = df_filtrado.dropna(subset=["Data Coleta Recomendação"]).copy()
        df_loc["Data"] = pd.to_datetime(df_loc["Data Coleta Recomendação"], errors="coerce")
        df_loc = df_loc.dropna(subset=["Data"])
        
        if df_loc.empty:
            st.info("Nenhum registro com data preenchida.")
        else:
            def montar_endereco(row):
                partes = []
                for col in ["Rua ou Avenida", "Numero", "Bairro", "Cidade", "Estado"]:
                    if pd.notna(row.get(col)):
                        partes.append(str(row[col]))
                return ", ".join(partes)
            
            df_loc["Endereco_Completo"] = df_loc.apply(montar_endereco, axis=1)
            df_loc = df_loc[df_loc["Endereco_Completo"].str.len() > 10]
            
            if df_loc.empty:
                st.info("Nenhum endereço válido encontrado.")
            else:
                df_loc["Semana_Inicio"] = df_loc["Data"].dt.to_period("W-MON").dt.start_time
                df_loc["Numero_Semana"] = df_loc["Semana_Inicio"].dt.isocalendar().week
                df_loc["Semana"] = df_loc.apply(
                    lambda row: f"Semana {int(row['Numero_Semana'])} - {row['Semana_Inicio'].strftime('%d/%m/%Y')}",
                    axis=1
                )
                
                semanas_df = df_loc[["Semana", "Semana_Inicio"]].drop_duplicates().sort_values("Semana_Inicio", ascending=False)
                semanas = ["Todas"] + semanas_df["Semana"].tolist()
                
                semana_sel = st.selectbox("Selecionar semana (segunda a domingo)", semanas)
                
                if semana_sel != "Todas":
                    df_loc = df_loc[df_loc["Semana"] == semana_sel]
                
                st.markdown(f"**{len(df_loc)}** clientes recomendados nesta semana")
                
                if not df_loc.empty:
                    with st.spinner("Geocodificando endereços..."):
                        geolocator = Nominatim(user_agent="prudential_funil_app")
                        geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1.2)
                        
                        def get_coords(endereco):
                            try:
                                location = geocode(f"{endereco}, Brasil")
                                if location:
                                    return location.latitude, location.longitude
                            except:
                                pass
                            return None, None
                        
                        coords = df_loc["Endereco_Completo"].apply(get_coords)
                        df_loc["lat"] = [c[0] for c in coords]
                        df_loc["lon"] = [c[1] for c in coords]
                        
                        map_df = df_loc.dropna(subset=["lat", "lon"]).copy()
                        
                        if len(map_df) >= 1:
                            def haversine(lat1, lon1, lat2, lon2):
                                R = 6371
                                dlat = radians(lat2 - lat1)
                                dlon = radians(lon2 - lon1)
                                a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
                                return R * 2 * atan2(sqrt(a), sqrt(1-a))
                            
                            if len(map_df) > 1:
                                ordered = [0]
                                remaining = set(range(1, len(map_df)))
                                current = 0
                                
                                while remaining:
                                    current_lat = map_df.iloc[current]["lat"]
                                    current_lon = map_df.iloc[current]["lon"]
                                    nearest = min(remaining, key=lambda i: haversine(
                                        current_lat, current_lon,
                                        map_df.iloc[i]["lat"], map_df.iloc[i]["lon"]
                                    ))
                                    ordered.append(nearest)
                                    remaining.remove(nearest)
                                    current = nearest
                                
                                map_df = map_df.iloc[ordered].reset_index(drop=True)
                            
                            tooltip = {
                                "html": "<b>{Nome do Cliente}</b><br>{Endereco_Completo}<br><b>Recomendante:</b> {Recomendante}",
                                "style": {"backgroundColor": "white", "color": "black", "fontSize": "13px"}
                            }
                            
                            layer = pdk.Layer(
                                "ScatterplotLayer",
                                data=map_df,
                                get_position=["lon", "lat"],
                                get_color=[200, 30, 0, 200],
                                get_radius=150,
                                pickable=True,
                            )
                            
                            view_state = pdk.ViewState(
                                latitude=map_df["lat"].mean(),
                                longitude=map_df["lon"].mean(),
                                zoom=12,
                                pitch=0,
                            )
                            
                            r = pdk.Deck(
                                layers=[layer],
                                initial_view_state=view_state,
                                tooltip=tooltip,
                                map_style="road",
                            )
                            
                            st.pydeck_chart(r, use_container_width=True)
                            st.caption(f"{len(map_df)} endereços localizados. Passe o mouse sobre as bolinhas.")
                            
                            if len(map_df) > 1:
                                st.subheader("Roteiro sugerido e tempo de deslocamento")
                                distancias = []
                                for i in range(len(map_df)-1):
                                    d = haversine(
                                        map_df.iloc[i]["lat"], map_df.iloc[i]["lon"],
                                        map_df.iloc[i+1]["lat"], map_df.iloc[i+1]["lon"]
                                    )
                                    tempo_min = round((d / 20) * 60) + 4
                                    distancias.append({
                                        "De": map_df.iloc[i]["Nome do Cliente"],
                                        "Para": map_df.iloc[i+1]["Nome do Cliente"],
                                        "Distância (km)": round(d, 1),
                                        "Tempo estimado (min)": tempo_min
                                    })
                                
                                st.dataframe(pd.DataFrame(distancias), use_container_width=True)
                                tempo_total = sum(x["Tempo estimado (min)"] for x in distancias)
                                st.metric("Tempo total estimado de deslocamento", f"{tempo_total} minutos")
                        
                        if "Data Coleta Recomendação" in map_df.columns:
                            map_df["Data Coleta Recomendação"] = pd.to_datetime(map_df["Data Coleta Recomendação"]).dt.strftime("%d/%m/%Y")
                        
                        cols_mostrar = ["Nome do Cliente", "Rua ou Avenida", "Numero", "Bairro", 
                                        "Cidade", "Estado", "Apt", "Data Coleta Recomendação", "Recomendante"]
                        cols_mostrar = [c for c in cols_mostrar if c in map_df.columns]
                        st.dataframe(map_df[cols_mostrar], use_container_width=True, height=350)

with st.expander("Ver base filtrada completa"):
    st.dataframe(df_filtrado, use_container_width=True)
