import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime, timedelta
from collections import defaultdict

# ====================== CONFIGURAÇÃO DA PÁGINA ======================
st.set_page_config(
    page_title="Funil Prudential",
    layout="wide",
    page_icon="📊",
    initial_sidebar_state="expanded"
)

# CSS para fundo claro e visual mais profissional
st.markdown("""
<style>
    .stApp {
        background-color: #f8fafc;
    }
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    h1, h2, h3 {
        color: #1e293b;
    }
    .stMetric {
        background-color: white;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    div[data-testid="stHorizontalBlock"] {
        gap: 1rem;
    }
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

# Classificação de Zona
def classificar_zona(row):
    cidade = str(row.get("Cidade", "")).strip().lower()
    bairro = str(row.get("Bairro", "")).strip().lower()
    
    if "olinda" in cidade or "jaboatão" in cidade or "jaboatao" in cidade:
        return "Olinda/Jaboatão"
    
    if "recife" in cidade:
        zona_sul = ["boa viagem", "pina", "brasília teimosa", "imip", "ipsep", "boa vista", "são josé", "santo antônio"]
        zona_norte = ["casa amarela", "casa forte", "poço da panela", "monteiro", "apipucos", "água fria", "arruda", "campina do barreto", "peixinhos", "córrego do jenipapo"]
        zona_oeste = ["várzea", "caxangá", "curado", "ibura", "jordão", "barro", "coqueiral", "areias", "totó"]
        zona_centro = ["boa vista", "derby", "graças", "aflitos", "espinheiro", "madalena", "ilha do leite", "santo amaro", "parnamirim"]
        
        if any(z in bairro for z in zona_sul):
            return "Zona Sul"
        elif any(z in bairro for z in zona_norte):
            return "Zona Norte"
        elif any(z in bairro for z in zona_oeste):
            return "Zona Oeste"
        elif any(z in bairro for z in zona_centro):
            return "Centro / Zona Norte"
        else:
            return "Recife - Outros"
    return "Outros"

if "Cidade" in df.columns and "Bairro" in df.columns:
    df["Zona"] = df.apply(classificar_zona, axis=1)

with st.sidebar:
    st.header("Filtros")
    
    if "Profissão" in df.columns:
        profissoes = ["Todos"] + sorted(df["Profissão"].dropna().unique().tolist())
        profissao_sel = st.selectbox("Profissão", profissoes)
    else:
        profissao_sel = "Todos"
    
    if "Tipo de Mercado" in df.columns:
        mercados = ["Todos"] + sorted(df["Tipo de Mercado"].dropna().unique().tolist())
        mercado_sel = st.selectbox("Tipo de Mercado", mercados)
    else:
        mercado_sel = "Todos"

df_filtrado = df.copy()
if profissao_sel != "Todos" and "Profissão" in df_filtrado.columns:
    df_filtrado = df_filtrado[df_filtrado["Profissão"] == profissao_sel]
if mercado_sel != "Todos" and "Tipo de Mercado" in df_filtrado.columns:
    df_filtrado = df_filtrado[df_filtrado["Tipo de Mercado"] == mercado_sel]

st.success(f"**{len(df_filtrado)}** clientes após filtros")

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
fig.update_layout(
    height=280, 
    margin=dict(l=20, r=20, t=30, b=20),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)"
)
st.plotly_chart(fig, use_container_width=True)

# Abas
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "Delays", "Recomendações", "Vendas", "Agendamentos", "CS", "Histórico Recomendações", "Conversões"
])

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
        temp["Mes"] = temp["Data"].dt.to_period("M").astype(str)
        temp["Tem Delay"] = temp[col_delay] > 0
        
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            meses = ["Todos"] + sorted(temp["Mes"].dropna().unique().tolist())
            mes_sel = st.selectbox("Filtrar por mês", meses, key="mes_delay")
        with col_f2:
            semanas = ["Todas"] + sorted(temp["Semana"].dropna().unique().tolist(), reverse=True)
            semana_sel = st.selectbox("Filtrar por semana", semanas, key="semana_delay")
        
        temp_filtrado = temp.copy()
        if mes_sel != "Todos":
            temp_filtrado = temp_filtrado[temp_filtrado["Mes"] == mes_sel]
        if semana_sel != "Todas":
            temp_filtrado = temp_filtrado[temp_filtrado["Semana"] == semana_sel]
        
        resumo = temp_filtrado.groupby(["Semana", "Semana_Inicio"])["Tem Delay"].sum().reset_index()
        resumo = resumo.sort_values("Semana_Inicio").tail(12)
        
        fig = px.bar(resumo, x="Semana", y="Tem Delay", text="Tem Delay", title=f"Delays {tipo} por semana")
        fig.update_traces(textposition="inside")
        fig.update_layout(
            xaxis_title="Semana (início na segunda)",
            height=420,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Recomendações")
    
    data_col = "Data Coleta Recomendação" if "Data Coleta Recomendação" in df_filtrado.columns else "Data OI Realizado"
    
    df_rec = df_filtrado.dropna(subset=[data_col]).copy()
    if not df_rec.empty:
        df_rec["Data"] = pd.to_datetime(df_rec[data_col], errors="coerce")
        df_rec = df_rec.dropna(subset=["Data"])
        df_rec["Semana_Inicio"] = df_rec["Data"].dt.to_period("W-MON").dt.start_time
        df_rec["Numero_Semana"] = df_rec["Semana_Inicio"].dt.isocalendar().week
        df_rec["Semana_Label"] = df_rec.apply(
            lambda row: f"Semana {int(row['Numero_Semana'])} - {row['Semana_Inicio'].strftime('%d/%m/%Y')}",
            axis=1
        )
        
        semanas_df = df_rec[["Semana_Label", "Semana_Inicio"]].drop_duplicates().sort_values("Semana_Inicio", ascending=False)
        semanas = ["Todas"] + semanas_df["Semana_Label"].tolist()
        
        semana_sel = st.selectbox("Filtrar por semana", semanas)
        
        if semana_sel != "Todas":
            df_rec = df_rec[df_rec["Semana_Label"] == semana_sel]
        
        recs = []
        for col_qtd in ["Pegou Quantas Recomendações", "Quantas recomendações no PC"]:
            if col_qtd in df_rec.columns:
                t = df_rec.dropna(subset=[col_qtd]).copy()
                if not t.empty:
                    recs.append(t[["Semana_Label", "Semana_Inicio", col_qtd]].rename(columns={col_qtd: "Qtd"}))
        
        if recs:
            rec_df = pd.concat(recs)
            semanal = rec_df.groupby(["Semana_Label", "Semana_Inicio"])["Qtd"].sum().reset_index()
            semanal = semanal.sort_values("Semana_Inicio")
            
            semanal["Cor"] = semanal["Qtd"].apply(lambda x: "#22c55e" if x >= 100 else "#3b82f6")
            
            fig = px.bar(semanal, x="Semana_Label", y="Qtd", text="Qtd", 
                         title="Recomendações por semana",
                         color="Cor", color_discrete_map="identity")
            fig.update_traces(textposition="inside")
            fig.add_hline(y=100, line_dash="dash", line_color="red", annotation_text="Meta 100")
            fig.update_layout(
                xaxis_title="Semana", 
                showlegend=False, 
                xaxis_tickangle=-45,
                height=500,
                yaxis_range=[0, max(semanal["Qtd"].max() * 1.3, 10)],
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        st.subheader("Clientes por Zona (organização logística)")
        if "Zona" in df_rec.columns:
            cols_zona = ["Nome do Cliente", "Telefone", "Zona", "Bairro", "Cidade", "Data Coleta Recomendação", 
                         "Recomendante", "Profissão", "Status TA"]
            cols_zona = [c for c in cols_zona if c in df_rec.columns]
            df_zona = df_rec[cols_zona].copy()
            if "Data Coleta Recomendação" in df_zona.columns:
                df_zona["Data Coleta Recomendação"] = pd.to_datetime(df_zona["Data Coleta Recomendação"], errors="coerce").dt.strftime("%d/%m/%Y")
            st.dataframe(df_zona.sort_values("Zona"), use_container_width=True, height=400)
    else:
        st.info("Nenhum dado de recomendação disponível.")

with tab3:
    st.subheader("Evolução das Vendas")
    
    if not vendas_df.empty and "Data Emissão Apolice" in vendas_df.columns:
        vendas_df["Data"] = pd.to_datetime(vendas_df["Data Emissão Apolice"], errors="coerce")
        vendas_df = vendas_df.dropna(subset=["Data"])
        vendas_df["Semana_Inicio"] = vendas_df["Data"].dt.to_period("W-MON").dt.start_time
        vendas_df["Semana"] = vendas_df["Semana_Inicio"].dt.strftime("%d/%m/%Y")
        vendas_df["Mes"] = vendas_df["Data"].dt.to_period("M").astype(str)
        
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
        fig_acum.update_layout(
            title="Vendas acumuladas", 
            height=380, 
            xaxis_title="Semana (início na segunda)",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig_acum, use_container_width=True)
        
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
            fig_bar.update_layout(
                xaxis_title="Semana (início na segunda)", 
                showlegend=False,
                yaxis_range=[0, 15],
                height=450,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(fig_bar, use_container_width=True)
    
    if "Profissão" in df_filtrado.columns:
        st.subheader("Clientes por Profissão")
        prof = df_filtrado["Profissão"].value_counts().reset_index()
        prof.columns = ["Profissão", "Quantidade"]
        prof = prof.sort_values("Quantidade", ascending=True)
        
        fig_prof = px.bar(prof, x="Quantidade", y="Profissão", orientation="h",
                          text="Quantidade", title="Distribuição por Profissão")
        fig_prof.update_traces(textposition="outside")
        fig_prof.update_layout(
            height=max(350, len(prof) * 28),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig_prof, use_container_width=True)

with tab4:
    st.subheader("Agendamentos")
    
    tipo_agend = st.radio("Tipo de Agendamento", ["Todos", "OI", "PC"], horizontal=True)
    
    hoje = pd.Timestamp.now().normalize()
    
    if tipo_agend == "Todos":
        dfs = []
        if "Data Agendamento OI" in df_filtrado.columns:
            df_oi = df_filtrado.dropna(subset=["Data Agendamento OI"]).copy()
            df_oi["Data"] = pd.to_datetime(df_oi["Data Agendamento OI"], errors="coerce")
            df_oi["Horario"] = df_oi.get("Horário OI Agendado", "")
            df_oi["Tipo"] = "OI"
            dfs.append(df_oi)
        if "Data agendamento do PC" in df_filtrado.columns:
            df_pc = df_filtrado.dropna(subset=["Data agendamento do PC"]).copy()
            df_pc["Data"] = pd.to_datetime(df_pc["Data agendamento do PC"], errors="coerce")
            df_pc["Horario"] = df_pc.get("Horário PC", "")
            df_pc["Tipo"] = "PC"
            dfs.append(df_pc)
        
        if not dfs:
            st.warning("Nenhuma coluna de agendamento encontrada.")
            df_agend = pd.DataFrame()
        else:
            df_agend = pd.concat(dfs, ignore_index=True)
            st.markdown("**Agendamentos de OI + PC**")
    elif tipo_agend == "OI":
        data_col = "Data Agendamento OI"
        if data_col not in df_filtrado.columns:
            st.warning(f"Coluna '{data_col}' não encontrada.")
            df_agend = pd.DataFrame()
        else:
            df_agend = df_filtrado.dropna(subset=[data_col]).copy()
            df_agend["Data"] = pd.to_datetime(df_agend[data_col], errors="coerce")
            df_agend["Horario"] = df_agend.get("Horário OI Agendado", "")
            df_agend["Tipo"] = "OI"
            st.markdown("**Agendamentos de OI**")
    else:
        data_col = "Data agendamento do PC"
        if data_col not in df_filtrado.columns:
            st.warning(f"Coluna '{data_col}' não encontrada.")
            df_agend = pd.DataFrame()
        else:
            df_agend = df_filtrado.dropna(subset=[data_col]).copy()
            df_agend["Data"] = pd.to_datetime(df_agend[data_col], errors="coerce")
            df_agend["Horario"] = df_agend.get("Horário PC", "")
            df_agend["Tipo"] = "PC"
            st.markdown("**Agendamentos de PC**")
    
    if not df_agend.empty:
        df_agend = df_agend.dropna(subset=["Data"])
        df_agend = df_agend[df_agend["Data"] >= hoje]
        
        # Força a semana a sempre começar na segunda-feira
        df_agend["Semana_Inicio"] = df_agend["Data"] - pd.to_timedelta(df_agend["Data"].dt.dayofweek, unit="D")
        dias_pt = {0: "Segunda", 1: "Terça", 2: "Quarta", 3: "Quinta", 4: "Sexta", 5: "Sábado", 6: "Domingo"}
        df_agend["Dia_Semana"] = df_agend["Data"].dt.dayofweek.map(dias_pt)
        
        semanas_reais = sorted(df_agend["Semana_Inicio"].dropna().unique())
        semanas_labels = [f"Semana {pd.Timestamp(s).strftime('%d/%m/%Y')}" for s in semanas_reais]
        semanas = ["Todas"] + semanas_labels
        
        default_index = 1 if len(semanas) > 1 else 0
        semana_sel = st.selectbox("Filtrar por semana", semanas, index=default_index, key="semana_agend")
        
        if semana_sel != "Todas":
            data_semana = pd.to_datetime(semana_sel.replace("Semana ", ""), dayfirst=True)
            df_temp = df_agend[df_agend["Semana_Inicio"] == data_semana]
        else:
            df_temp = df_agend.copy()
        
        if "Zona" in df_temp.columns:
            zonas_disponiveis = sorted(df_temp["Zona"].dropna().unique().tolist())
            
            if "ultima_semana_agend" not in st.session_state or st.session_state.ultima_semana_agend != semana_sel:
                st.session_state.ultima_semana_agend = semana_sel
                st.session_state["selecionar_todas_zonas"] = True
                for zona in zonas_disponiveis:
                    st.session_state[f"zona_{zona}"] = True
            
            st.markdown("**Filtrar por Zona**")
            
            selecionar_todas = st.checkbox("Selecionar todas", value=st.session_state.get("selecionar_todas_zonas", True), key="selecionar_todas_zonas")
            
            if selecionar_todas:
                for zona in zonas_disponiveis:
                    st.session_state[f"zona_{zona}"] = True
            
            zonas_selecionadas = []
            cols_zonas = st.columns(max(len(zonas_disponiveis), 1))
            
            for i, zona in enumerate(zonas_disponiveis):
                with cols_zonas[i]:
                    checked = st.checkbox(zona, value=st.session_state.get(f"zona_{zona}", True), key=f"zona_{zona}")
                    if checked:
                        zonas_selecionadas.append(zona)
            
            if zonas_selecionadas:
                df_filtrado_agend = df_temp[df_temp["Zona"].isin(zonas_selecionadas)]
            else:
                df_filtrado_agend = df_temp.iloc[0:0]
        else:
            df_filtrado_agend = df_temp
        
        # Gráfico por dia da semana (sempre começa na segunda)
        if not df_filtrado_agend.empty:
            if semana_sel != "Todas":
                inicio = data_semana
                dias_range = pd.date_range(inicio, periods=7, freq="D")
            else:
                inicio = pd.Timestamp.now().normalize() - pd.Timedelta(days=pd.Timestamp.now().dayofweek)
                dias_range = pd.date_range(inicio, periods=7, freq="D")
            
            dias_df = pd.DataFrame({"Data": dias_range})
            dias_df["Dia_Semana"] = dias_df["Data"].dt.dayofweek.map(dias_pt)
            dias_df["Dia_Label"] = dias_df.apply(
                lambda row: f"{row['Dia_Semana']} - {row['Data'].strftime('%d/%m')}", axis=1
            )
            
            data_to_label = dict(zip(dias_df["Data"], dias_df["Dia_Label"]))
            df_filtrado_agend["Dia_Label"] = df_filtrado_agend["Data"].map(data_to_label)
            
            if tipo_agend == "Todos" and "Tipo" in df_filtrado_agend.columns:
                contagem = df_filtrado_agend[["Dia_Label", "Tipo", "Nome do Cliente", "Bairro", "Zona", "Horario"]].copy()
                contagem["Horario"] = contagem["Horario"].fillna("")
                contagem["Quantidade"] = 1
                
                contagem = contagem.sort_values(["Dia_Label", "Horario"], ascending=[True, False])
                
                contagem = contagem.merge(dias_df[["Dia_Label"]].drop_duplicates(), on="Dia_Label", how="right")
                contagem["Quantidade"] = contagem["Quantidade"].fillna(0)
                contagem["Tipo"] = contagem["Tipo"].fillna("Sem")
                contagem["Nome do Cliente"] = contagem["Nome do Cliente"].fillna("")
                contagem["Bairro"] = contagem["Bairro"].fillna("")
                contagem["Zona"] = contagem["Zona"].fillna("")
                contagem["Horario"] = contagem["Horario"].fillna("")
                
                totais = contagem.groupby("Dia_Label")["Quantidade"].sum().reset_index(name="Total")
                
                ordem_dias = dias_df["Dia_Label"].tolist()
                
                fig = px.bar(
                    contagem, 
                    x="Dia_Label", 
                    y="Quantidade", 
                    color="Tipo",
                    color_discrete_map={"OI": "#fbbf24", "PC": "#22c55e", "Sem": "#e5e7eb"},
                    text="Nome do Cliente",
                    title="Agendamentos por dia",
                    barmode="stack",
                    custom_data=["Bairro", "Zona", "Horario"]
                )
                
                fig.update_traces(
                    textposition="inside",
                    textfont=dict(size=11, color="white"),
                    marker_line=dict(width=3, color="white"),
                    hovertemplate="<b>%{x}</b><br>Tipo: %{fullData.name}<br>Nome: %{text}<br>Horário: %{customdata[2]}<br>Bairro: %{customdata[0]}<br>Zona: %{customdata[1]}<extra></extra>"
                )
                
                for _, row in totais.iterrows():
                    if row["Total"] > 1:
                        fig.add_annotation(
                            x=row["Dia_Label"], y=row["Total"],
                            text=f"<b>{int(row['Total'])}</b>",
                            showarrow=False, yshift=12, font=dict(size=13)
                        )
                
                fig.update_layout(
                    xaxis_title="Dia da Semana",
                    xaxis={'categoryorder': 'array', 'categoryarray': ordem_dias},
                    bargap=0.2,
                    height=450,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)"
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                contagem = df_filtrado_agend.groupby("Dia_Label").size().reset_index(name="Quantidade")
                contagem = contagem.merge(dias_df[["Dia_Label"]].drop_duplicates(), on="Dia_Label", how="right")
                contagem["Quantidade"] = contagem["Quantidade"].fillna(0)
                
                ordem_dias = dias_df["Dia_Label"].tolist()
                
                fig = px.bar(
                    contagem, 
                    x="Dia_Label", 
                    y="Quantidade", 
                    text="Quantidade",
                    title="Agendamentos por dia"
                )
                fig.update_traces(textposition="outside")
                fig.update_layout(
                    xaxis_title="Dia da Semana",
                    xaxis={'categoryorder': 'array', 'categoryarray': ordem_dias},
                    height=450,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)"
                )
                st.plotly_chart(fig, use_container_width=True)
        
        if not df_filtrado_agend.empty:
            cols_agend = ["Data", "Tipo", "Nome do Cliente", "Telefone", "Zona", "Bairro", "Cidade", "Horario",
                          "Status PC", "Recomendante", "Profissão"]
            cols_agend = [c for c in cols_agend if c in df_filtrado_agend.columns]
            df_zona = df_filtrado_agend[cols_agend].copy()
            if "Data" in df_zona.columns:
                df_zona["Data"] = df_zona["Data"].dt.strftime("%d/%m/%Y")
            st.dataframe(df_zona.sort_values(["Data", "Tipo"]), use_container_width=True, height=450)
        else:
            st.info("Nenhum agendamento para as zonas selecionadas.")

with tab5:
    st.subheader("CS - Clientes sem contato recente")
    
    if not vendas_df.empty and "Data Emissão Apolice" in vendas_df.columns:
        vendas_cs = vendas_df.copy()
        vendas_cs["Data_Emissao"] = pd.to_datetime(vendas_cs["Data Emissão Apolice"], errors="coerce")
        
        if "Data Último Contato Com Cliente da base" in vendas_cs.columns:
            vendas_cs["Data_Referencia"] = pd.to_datetime(vendas_cs["Data Último Contato Com Cliente da base"], errors="coerce")
            vendas_cs["Data_Referencia"] = vendas_cs["Data_Referencia"].fillna(vendas_cs["Data_Emissao"])
        else:
            vendas_cs["Data_Referencia"] = vendas_cs["Data_Emissao"]
        
        vendas_cs = vendas_cs.dropna(subset=["Data_Referencia"])
        vendas_cs["Dias sem contato"] = (datetime.now() - vendas_cs["Data_Referencia"]).dt.days
        vendas_cs = vendas_cs.sort_values("Dias sem contato", ascending=False)
        
        vendas_cs["Data Emissão Apolice"] = vendas_cs["Data_Emissao"].dt.strftime("%d/%m/%Y")
        if "Data Último Contato Com Cliente da base" in vendas_cs.columns:
            vendas_cs["Último Contato"] = vendas_cs["Data Último Contato Com Cliente da base"].apply(
                lambda x: pd.to_datetime(x, errors="coerce").strftime("%d/%m/%Y") if pd.notna(x) else ""
            )
        
        cols = ["Nome do Cliente", "Telefone", "Profissão", "Data Emissão Apolice", "Último Contato", 
                "Dias sem contato", "PA", "PA Mensal", "Renda Liquida", "Recomendante"]
        cols = [c for c in cols if c in vendas_cs.columns]
        
        st.markdown("**Clientes ordenados por tempo sem contato** (maior tempo primeiro)")
        st.dataframe(vendas_cs[cols], use_container_width=True, height=450)
    else:
        st.info("Nenhuma apólice encontrada.")

    st.divider()
    st.subheader("Aniversariantes (próximos 30 dias)")
    
    if "Aniversário do Cliente" not in df_filtrado.columns:
        st.warning("Coluna 'Aniversário do Cliente' não encontrada na base.")
    else:
        df_aniv = df_filtrado.dropna(subset=["Aniversário do Cliente"]).copy()
        if df_aniv.empty:
            st.info("Nenhum aniversário cadastrado.")
        else:
            hoje = datetime.now()
            limite = hoje + timedelta(days=30)
            
            def calcular_proximo_aniv(data_nasc_str):
                try:
                    data_nasc = pd.to_datetime(data_nasc_str, dayfirst=True, errors="coerce")
                    if pd.isna(data_nasc):
                        return None
                    proximo = data_nasc.replace(year=hoje.year)
                    if proximo < hoje:
                        proximo = proximo.replace(year=hoje.year + 1)
                    return proximo
                except:
                    return None
            
            df_aniv["Proximo_Aniversario"] = df_aniv["Aniversário do Cliente"].apply(calcular_proximo_aniv)
            df_aniv = df_aniv.dropna(subset=["Proximo_Aniversario"])
            df_aniv = df_aniv[(df_aniv["Proximo_Aniversario"] >= hoje) & (df_aniv["Proximo_Aniversario"] <= limite)]
            
            if df_aniv.empty:
                st.info("Nenhum aniversário nos próximos 30 dias.")
            else:
                df_aniv = df_aniv.sort_values("Proximo_Aniversario")
                df_aniv["Data Aniversário"] = df_aniv["Proximo_Aniversario"].dt.strftime("%d/%m/%Y")
                cols = ["Nome do Cliente", "Telefone", "Data Aniversário", "Profissão", "Recomendante"]
                cols = [c for c in cols if c in df_aniv.columns]
                st.dataframe(df_aniv[cols], use_container_width=True, height=400)

with tab6:
    st.subheader("Histórico de Recomendações")
    st.caption("Árvore genealógica de indicações — clique para expandir e ver o poder de cada recomendante")

    if "Recomendante" not in df_filtrado.columns or "Nome do Cliente" not in df_filtrado.columns:
        st.warning("Colunas necessárias (Recomendante e Nome do Cliente) não encontradas.")
    else:
        recs_df = df_filtrado.dropna(subset=["Recomendante", "Nome do Cliente"]).copy()
        
        if "Data Coleta Recomendação" in recs_df.columns:
            recs_df["Data_Coleta"] = pd.to_datetime(recs_df["Data Coleta Recomendação"], errors="coerce")
        else:
            recs_df["Data_Coleta"] = pd.NaT
        
        # Monta dicionário: recomendante -> lista de pessoas recomendadas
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
        
        def mostrar_arvore(nome, nivel=0):
            recomendados = recs_por_pessoa.get(nome, [])
            diretos = len(recomendados)
            total_gerado = contar_descendentes(nome)
            
            label = f"**{nome}** — recomendou **{diretos}** pessoa(s)"
            if total_gerado > diretos:
                label += f" (total gerado: **{total_gerado}**)"
            
            with st.expander(label, expanded=False):
                if not recomendados:
                    st.write("Não recomendou ninguém.")
                    return
                
                # Ordena por data (mais antigas primeiro)
                recomendados_sorted = sorted(
                    recomendados, 
                    key=lambda x: x["data"] if pd.notna(x["data"]) else pd.Timestamp.max
                )
                
                for rec in recomendados_sorted:
                    data_str = rec["data"].strftime("%d/%m/%Y") if pd.notna(rec["data"]) else "—"
                    tem_filhos = rec["nome"] in recs_por_pessoa and len(recs_por_pessoa[rec["nome"]]) > 0
                    
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"• **{rec['nome']}**")
                    with col2:
                        st.caption(f"Coletado em {data_str}")
                    
                    if tem_filhos:
                        mostrar_arvore(rec["nome"], nivel + 1)
                    else:
                        st.caption(" → Não recomendou ninguém ainda")
        
        # Lista os recomendantes ordenados pelo total gerado (maior poder primeiro)
        recomendantes = list(recs_por_pessoa.keys())
        recomendantes_com_total = []
        for rec in recomendantes:
            total_gerado = contar_descendentes(rec)
            diretos = len(recs_por_pessoa[rec])
            recomendantes_com_total.append((rec, diretos, total_gerado))
        
        recomendantes_com_total.sort(key=lambda x: x[2], reverse=True)
        
        if not recomendantes_com_total:
            st.info("Nenhuma recomendação encontrada na base.")
        else:
            st.markdown(f"**{len(recomendantes_com_total)}** recomendantes encontrados")
            for nome, diretos, total_gerado in recomendantes_com_total:
                mostrar_arvore(nome)

with tab7:
    st.subheader("Conversões")
    st.caption("Métricas principais de conversão do funil (Total → Venda)")

    # Recalcula aqui para garantir que não houve sobrescrita de variáveis
    total_ligacoes = len(df_filtrado)
    total_vendas = (df_filtrado["Vendeu apolice? "] == "sim").sum()
    falou_ta = (df_filtrado["Falou com cliente no TA?"] == "Sim").sum()
    oi_realizado = df_filtrado["Data OI Realizado"].notna().sum()
    pc_realizado = df_filtrado["Data realização do PC"].notna().sum()

    # Cálculos solicitados
    taxa_conversao_venda = (total_vendas / total_ligacoes * 100) if total_ligacoes > 0 else 0
    ligacoes_por_venda = (total_ligacoes / total_vendas) if total_vendas > 0 else 0

    # Cards principais
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric(
            label="Taxa de Conversão (Venda / Total)",
            value=f"{taxa_conversao_venda:.1f}%",
            help="De quantas pessoas que você liga, você de fato converte em venda."
        )
    
    with col2:
        st.metric(
            label="Ligações necessárias para 1 venda",
            value=f"{ligacoes_por_venda:.1f}",
            help="Para fechar 1 venda, você precisa ligar para quantas pessoas em média."
        )

    st.divider()

    # Tabela resumo
    st.markdown("#### Resumo do Funil")
    
    dados_conversao = {
        "Etapa": ["Total (Ligações)", "Falou no TA", "OI Realizado", "PC Realizado", "Venda"],
        "Quantidade": [total_ligacoes, falou_ta, oi_realizado, pc_realizado, total_vendas],
        "% do Total": [
            "100%",
            f"{(falou_ta / total_ligacoes * 100):.1f}%" if total_ligacoes > 0 else "—",
            f"{(oi_realizado / total_ligacoes * 100):.1f}%" if total_ligacoes > 0 else "—",
            f"{(pc_realizado / total_ligacoes * 100):.1f}%" if total_ligacoes > 0 else "—",
            f"{(total_vendas / total_ligacoes * 100):.1f}%" if total_ligacoes > 0 else "—"
        ]
    }
    
    df_conv = pd.DataFrame(dados_conversao)
    st.dataframe(df_conv, use_container_width=True, hide_index=True)

with st.expander("Ver base filtrada completa"):
    st.dataframe(df_filtrado, use_container_width=True)
