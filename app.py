import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime, timedelta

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
    df_leads = pd.read_excel(uploaded_file, sheet_name=0)
except Exception:
    df_leads = pd.read_excel(uploaded_file)

try:
    df_clientes = pd.read_excel(uploaded_file, sheet_name="Base Clientes")
except Exception:
    df_clientes = pd.DataFrame()

try:
    df_meta = pd.read_excel(uploaded_file, sheet_name="Meta")
except Exception:
    df_meta = pd.DataFrame()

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

if "Status TA" in df_filtrado.columns and "Data Agendamento OI" in df_filtrado.columns:
    agendamento_oi = (
        (df_filtrado["Status TA"].astype(str).str.strip().str.lower() == "realizado") &
        df_filtrado["Data Agendamento OI"].notna()
    ).sum()
else:
    agendamento_oi = 0

if "Status OI" in df_filtrado.columns:
    oi_realizado = (df_filtrado["Status OI"].astype(str).str.strip().str.lower() == "realizado").sum()
else:
    oi_realizado = 0

pc_agend = df_filtrado["Data agendamento do PC"].notna().sum() if "Data agendamento do PC" in df_filtrado.columns else 0
vendas = vendas_mask.sum()

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Total", total)
k2.metric("Falou TA", falou)
k3.metric("Agendamento OI", agendamento_oi)
k4.metric("OI Realizado", oi_realizado)
k5.metric("PC Agendado", pc_agend)
k6.metric("Vendas", vendas)

fig = go.Figure(go.Funnel(
    y=["Total", "Falou no TA", "Agendamento OI", "OI Realizado", "PC Agendado", "Venda"],
    x=[total, falou, agendamento_oi, oi_realizado, pc_agend, vendas],
    textinfo="value+percent initial",
    marker=dict(color=["#1e40af", "#2563eb", "#3b82f6", "#60a5fa", "#93c5fd", "#bfdbfe"]),
    orientation="h"
))
fig.update_layout(
    height=320,
    margin=dict(l=20, r=20, t=30, b=20),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)"
)
st.plotly_chart(fig, use_container_width=True)

# ====================== GRÁFICO DE VENDAS ACUMULADAS (ABAIXO DO FUNIL) ======================
st.subheader("Vendas Acumuladas")

if "Data venda" in vendas_df.columns and not vendas_df.empty:
    vendas_evol = vendas_df.copy()
    vendas_evol["Data"] = pd.to_datetime(vendas_evol["Data venda"], errors="coerce", dayfirst=True)
    vendas_evol = vendas_evol.dropna(subset=["Data"])
    
    if not vendas_evol.empty:
        vendas_evol["Semana_Inicio"] = vendas_evol["Data"].dt.to_period("W-MON").dt.start_time
        vendas_evol["Semana"] = vendas_evol["Semana_Inicio"].dt.strftime("%d/%m/%Y")
        
        vendas_sem = vendas_evol.groupby(["Semana", "Semana_Inicio"]).size().reset_index(name="Vendas")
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
            title="Vendas acumuladas (Data venda)",
            height=400,
            xaxis_title="Semana (início na segunda)",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig_acum, use_container_width=True)
    else:
        st.info("Nenhuma data de venda válida encontrada.")
else:
    st.info("Coluna 'Data venda' não encontrada ou sem vendas.")

# ====================== ABAS ======================
tab_rec, tab_conv, tab_base, tab_pend, tab_meta = st.tabs([
    "Recomendações", "Conversões", "Clientes Base", "Pendentes", "Meta"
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

            opcoes_semana = ["Últimas 4 semanas", "Últimas 8 semanas", "Últimas 12 semanas"]
            semana_sel = st.selectbox("Filtrar por período", opcoes_semana, key="sem_rec")

            hoje = pd.Timestamp.now().normalize()
            if semana_sel == "Últimas 4 semanas":
                corte = hoje - timedelta(weeks=4)
            elif semana_sel == "Últimas 8 semanas":
                corte = hoje - timedelta(weeks=8)
            else:
                corte = hoje - timedelta(weeks=12)

            df_rec = df_rec[df_rec["Semana_Inicio"] >= corte]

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
                semanal["Cor"] = semanal["Qtd"].apply(lambda x: "#22c55e" if x >= 80 else "#3b82f6")

                fig = px.bar(semanal, x="Semana_Label", y="Qtd", text="Qtd",
                             title="Recomendações por semana",
                             color="Cor", color_discrete_map="identity")
                fig.update_traces(textposition="inside")
                fig.add_hline(y=80, line_dash="dash", line_color="red", annotation_text="Meta 80")
                fig.update_layout(showlegend=False, height=480, xaxis_tickangle=-45,
                                  paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Nenhum dado no período selecionado.")
        else:
            st.info("Nenhum dado de recomendação disponível.")
    else:
        st.info("Coluna de data de recomendação não encontrada.")

# ---------- ABA CONVERSÕES ----------
with tab_conv:
    st.subheader("Conversões")
    st.caption("Métricas de conversão do funil")

    total_ligacoes = len(df_filtrado)
    total_vendas = vendas_mask.sum()

    taxa = (total_vendas / total_ligacoes * 100) if total_ligacoes > 0 else 0
    ligacoes_por_venda = (total_ligacoes / total_vendas) if total_vendas > 0 else 0
    oi_por_venda = (oi_realizado / total_vendas) if total_vendas > 0 else 0

    col1, col2, col3 = st.columns(3)
    col1.metric("Taxa de Conversão (Venda / Total)", f"{taxa:.1f}%")
    col2.metric("Recomendações Necessária para 1 Venda", f"{ligacoes_por_venda:.1f}")
    col3.metric("OI Necessário para 1 venda", f"{oi_por_venda:.1f}",
                help="OI Realizado / Venda")

    st.divider()
    st.markdown("#### Resumo do Funil")

    pcts = [
        100.0,
        (falou / total * 100) if total else 0,
        (agendamento_oi / total * 100) if total else 0,
        (oi_realizado / total * 100) if total else 0,
        (pc_agend / total * 100) if total else 0,
        (vendas / total * 100) if total else 0
    ]

    perdas = ["—"]
    for i in range(1, len(pcts)):
        perda = pcts[i-1] - pcts[i]
        perdas.append(f"{perda:.1f}%")

    dados = {
        "Etapa": ["Total", "Falou no TA", "Agendamento OI", "OI Realizado", "PC Agendado", "Venda"],
        "Quantidade": [total, falou, agendamento_oi, oi_realizado, pc_agend, vendas],
        "% do Total": [f"{p:.1f}%" for p in pcts],
        "Perda Por Fase": perdas
    }
    st.dataframe(pd.DataFrame(dados), use_container_width=True, hide_index=True)

# ---------- ABA CLIENTES BASE ----------
with tab_base:
    st.subheader("Clientes Base")
    st.caption("Dados da aba 'Base Clientes' do Excel")

    if df_clientes.empty:
        st.info("Nenhum dado encontrado na aba Base Clientes.")
    else:
        st.metric("Total de Clientes", len(df_clientes))

        col_m1, col_m2, col_m3 = st.columns(3)
        if "PA" in df_clientes.columns:
            pa_medio = pd.to_numeric(df_clientes["PA"], errors="coerce").mean()
            col_m1.metric("PA Médio", f"R$ {pa_medio:,.0f}".replace(",", ".") if pd.notna(pa_medio) else "—")
        if "PA Mensal" in df_clientes.columns:
            pa_mensal = pd.to_numeric(df_clientes["PA Mensal"], errors="coerce").mean()
            col_m2.metric("PA Mensal Médio", f"R$ {pa_mensal:,.0f}".replace(",", ".") if pd.notna(pa_mensal) else "—")
        if "Renda Liquida" in df_clientes.columns:
            renda = pd.to_numeric(df_clientes["Renda Liquida"], errors="coerce").mean()
            col_m3.metric("Renda Média", f"R$ {renda:,.0f}".replace(",", ".") if pd.notna(renda) else "—")

        if "Profissão" in df_clientes.columns:
            st.subheader("Distribuição por Profissão (Clientes que compraram)")
            prof = df_clientes["Profissão"].value_counts().reset_index()
            prof.columns = ["Profissão", "Quantidade"]
            fig_prof = px.bar(prof, x="Quantidade", y="Profissão", orientation="h", text="Quantidade")
            fig_prof.update_traces(textposition="outside")
            fig_prof.update_layout(height=max(300, len(prof)*30),
                                   paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_prof, use_container_width=True)

        df_show = df_clientes.copy()
        for col in ["Data Emissão Apolice", "Data Último Contato Com Cliente da base", "Aniversário do Cliente"]:
            if col in df_show.columns:
                df_show[col] = pd.to_datetime(df_show[col], errors="coerce", dayfirst=True).dt.strftime("%d/%m/%Y")

        st.dataframe(df_show, use_container_width=True, height=500)

# ---------- ABA PENDENTES ----------
with tab_pend:
    st.subheader("Pendentes")
    st.caption("Leads com Status Geral = Pendente")

    if "Status Geral" in df_filtrado.columns:
        df_pendentes = df_filtrado[
            df_filtrado["Status Geral"].astype(str).str.strip().str.lower() == "pendente"
        ].copy()
        
        st.metric("Total de Pendentes", len(df_pendentes))
        
        if not df_pendentes.empty:
            cols_pend = ["Nome do Cliente", "Telefone", "Cidade", "Profissão", "Recomendante",
                         "Status TA", "Status OI", "Status PC", "Status Geral", "Motivo da não venda", "Observação Geral"]
            cols_pend = [c for c in cols_pend if c in df_pendentes.columns]
            st.dataframe(df_pendentes[cols_pend], use_container_width=True, height=500)
        else:
            st.info("Nenhum lead pendente no momento.")
    else:
        st.warning("Coluna 'Status Geral' não encontrada na base.")

# ---------- ABA META ----------
with tab_meta:
    st.subheader("Meta")
    st.caption("Acompanhamento da meta de apólices e PA")

    if df_meta.empty:
        st.info("Dados da aba Meta não disponíveis.")
    else:
        meta_row = df_meta.iloc[0]
        inicio = pd.to_datetime(meta_row["Inicio"], dayfirst=True, errors="coerce")
        fim = pd.to_datetime(meta_row["Fim"], dayfirst=True, errors="coerce")
        meta_qtde = pd.to_numeric(meta_row["Qtde Apólices"], errors="coerce")
        meta_pa = pd.to_numeric(meta_row["PA"], errors="coerce")

        if pd.isna(inicio) or pd.isna(fim) or pd.isna(meta_qtde):
            st.warning("Dados da meta incompletos (Inicio, Fim ou Qtde Apólices).")
        else:
            # Garante ordem correta das datas
            if inicio > fim:
                inicio, fim = fim, inicio

            # Gera semanas sempre (mesmo datas futuras)
            semanas = pd.date_range(start=inicio, end=fim, freq="W-MON")
            if len(semanas) == 0:
                semanas = pd.date_range(start=inicio, end=fim, freq="W")

            n_semanas = max(len(semanas), 1)
            media_apolices_semana = meta_qtde / n_semanas
            media_pa_semana = meta_pa / n_semanas if pd.notna(meta_pa) else 0

            # Filtra Base Clientes no período (tratamento robusto de datas)
            df_periodo = pd.DataFrame()
            realizado_apolices = 0
            qtde_sem = pd.DataFrame()
            pa_sem = pd.DataFrame()

            if not df_clientes.empty and "Data Emissão Apolice" in df_clientes.columns:
                df_real = df_clientes.copy()
                df_real["Data"] = pd.to_datetime(df_real["Data Emissão Apolice"], dayfirst=True, errors="coerce")
                df_real = df_real.dropna(subset=["Data"])
                df_periodo = df_real[(df_real["Data"] >= inicio) & (df_real["Data"] <= fim)].copy()
                realizado_apolices = len(df_periodo)

                if not df_periodo.empty:
                    df_periodo["Semana"] = df_periodo["Data"].dt.to_period("W-MON").dt.start_time
                    qtde_sem = df_periodo.groupby("Semana").size().reset_index(name="Qtde")
                    qtde_sem = qtde_sem.sort_values("Semana")
                    qtde_sem["Acumulado_Qtde"] = qtde_sem["Qtde"].cumsum()

                    if "PA" in df_periodo.columns:
                        df_periodo["PA_num"] = pd.to_numeric(df_periodo["PA"], errors="coerce").fillna(0)
                        pa_sem = df_periodo.groupby("Semana")["PA_num"].sum().reset_index(name="PA")
                        pa_sem = pa_sem.sort_values("Semana")
                        pa_sem["Acumulado_PA"] = pa_sem["PA"].cumsum()

            # DataFrame do gráfico com labels forçados
            df_graf = pd.DataFrame({"Semana": semanas})
            df_graf["Semana_Label"] = [
                f"{d.strftime('%d/%m')} - Sem. {i+1}" 
                for i, d in enumerate(df_graf["Semana"])
            ]
            df_graf["Meta_Apolices_Acum"] = [(i + 1) * media_apolices_semana for i in range(len(df_graf))]
            df_graf["Meta_PA_Acum"] = [(i + 1) * media_pa_semana for i in range(len(df_graf))]

            # Merge realizado
            if not qtde_sem.empty:
                df_graf = df_graf.merge(qtde_sem[["Semana", "Acumulado_Qtde"]], on="Semana", how="left")
                df_graf["Acumulado_Qtde"] = df_graf["Acumulado_Qtde"].ffill().fillna(0)
            else:
                df_graf["Acumulado_Qtde"] = 0

            if not pa_sem.empty:
                df_graf = df_graf.merge(pa_sem[["Semana", "Acumulado_PA"]], on="Semana", how="left")
                df_graf["Acumulado_PA"] = df_graf["Acumulado_PA"].ffill().fillna(0)
            else:
                df_graf["Acumulado_PA"] = 0

            # Gráfico com eixo X forçado
            fig_meta = go.Figure()

            fig_meta.add_trace(go.Scatter(
                x=df_graf["Semana_Label"], y=df_graf["Meta_Apolices_Acum"],
                mode="lines", name="Meta Média Apólices (acum.)",
                line=dict(color="#2563eb", width=3, dash="dash")
            ))

            if pd.notna(meta_pa) and meta_pa > 0:
                fig_meta.add_trace(go.Scatter(
                    x=df_graf["Semana_Label"], y=df_graf["Meta_PA_Acum"],
                    mode="lines", name="Meta Média PA (acum.)",
                    line=dict(color="#eab308", width=3, dash="dash"),
                    yaxis="y2"
                ))

            fig_meta.add_trace(go.Scatter(
                x=df_graf["Semana_Label"], y=df_graf["Acumulado_Qtde"],
                mode="lines+markers", name="Apólices Realizadas (acum.)",
                line=dict(color="#15803d", width=3)
            ))

            if df_graf["Acumulado_PA"].sum() > 0:
                fig_meta.add_trace(go.Scatter(
                    x=df_graf["Semana_Label"], y=df_graf["Acumulado_PA"],
                    mode="lines+markers", name="PA Realizado (acum.)",
                    line=dict(color="#86efac", width=3),
                    yaxis="y2"
                ))

            fig_meta.update_layout(
                title=f"Acompanhamento da Meta ({inicio.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')})",
                xaxis_title="Semana",
                yaxis_title="Quantidade de Apólices",
                yaxis2=dict(title="PA", overlaying="y", side="right"),
                height=520,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(
                    type="category",
                    tickmode="array",
                    tickvals=list(range(len(df_graf))),
                    ticktext=df_graf["Semana_Label"].tolist(),
                    tickangle=-45
                )
            )
            st.plotly_chart(fig_meta, use_container_width=True)

            col1, col2, col3 = st.columns(3)
            col1.metric("Meta de Apólices", int(meta_qtde) if pd.notna(meta_qtde) else "—")
            col2.metric("Meta de PA", f"R$ {meta_pa:,.0f}".replace(",", ".") if pd.notna(meta_pa) else "—")
            col3.metric("Realizado (Apólices no período)", realizado_apolices)

            # Tabela das apólices no período
            st.subheader("Apólices no Período da Meta")
            if not df_periodo.empty:
                df_tabela = df_periodo.copy()
                if "Data" in df_tabela.columns:
                    df_tabela["Data Emissão Apolice"] = df_tabela["Data"].dt.strftime("%d/%m/%Y")
                cols_mostrar = [c for c in df_tabela.columns if c not in ["Data", "Semana", "PA_num"]]
                st.dataframe(df_tabela[cols_mostrar], use_container_width=True, height=400)
            else:
                st.info("Nenhuma apólice encontrada no período da meta.")
