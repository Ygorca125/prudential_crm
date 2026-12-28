# ---------- ABA META ----------
with tab_meta:
    st.subheader("Meta")
    st.caption("Acompanhamento da meta de apólices e PA")

    if df_meta.empty or df_clientes.empty:
        st.info("Dados da aba Meta ou Base Clientes não disponíveis.")
    else:
        # Assume uma única meta (primeira linha)
        meta_row = df_meta.iloc[0]
        inicio = pd.to_datetime(meta_row["Inicio"], dayfirst=True, errors="coerce")
        fim = pd.to_datetime(meta_row["Fim"], dayfirst=True, errors="coerce")
        meta_qtde = pd.to_numeric(meta_row["Qtde Apólices"], errors="coerce")
        meta_pa = pd.to_numeric(meta_row["PA"], errors="coerce")

        if pd.isna(inicio) or pd.isna(fim) or pd.isna(meta_qtde):
            st.warning("Dados da meta incompletos (Inicio, Fim ou Qtde Apólices).")
        else:
            # Gera semanas a partir da data Inicio
            semanas = pd.date_range(start=inicio, end=fim, freq="W-MON")
            if len(semanas) == 0:
                semanas = pd.date_range(start=inicio, end=fim, freq="W")

            n_semanas = len(semanas)
            media_apolices_semana = meta_qtde / n_semanas if n_semanas > 0 else 0
            media_pa_semana = meta_pa / n_semanas if n_semanas > 0 and pd.notna(meta_pa) else 0

            # Realizado = quantidade de linhas com alguma coluna preenchida na Base Clientes
            realizado_apolices = len(df_clientes.dropna(how="all"))

            # Dados realizados por semana (Base Clientes)
            df_real = df_clientes.copy()
            if "Data Emissão Apolice" in df_real.columns:
                df_real["Data"] = pd.to_datetime(df_real["Data Emissão Apolice"], dayfirst=True, errors="coerce")
                df_real = df_real.dropna(subset=["Data"])
                df_real = df_real[(df_real["Data"] >= inicio) & (df_real["Data"] <= fim)]

                df_real["Semana"] = df_real["Data"].dt.to_period("W-MON").dt.start_time

                qtde_sem = df_real.groupby("Semana").size().reset_index(name="Qtde")
                qtde_sem = qtde_sem.sort_values("Semana")
                qtde_sem["Acumulado_Qtde"] = qtde_sem["Qtde"].cumsum()

                if "PA" in df_real.columns:
                    df_real["PA_num"] = pd.to_numeric(df_real["PA"], errors="coerce").fillna(0)
                    pa_sem = df_real.groupby("Semana")["PA_num"].sum().reset_index(name="PA")
                    pa_sem = pa_sem.sort_values("Semana")
                    pa_sem["Acumulado_PA"] = pa_sem["PA"].cumsum()
                else:
                    pa_sem = pd.DataFrame()
            else:
                qtde_sem = pd.DataFrame()
                pa_sem = pd.DataFrame()

            # DataFrame base das semanas com label no formato solicitado
            df_graf = pd.DataFrame({"Semana": semanas})
            df_graf["Semana_Label"] = [
                f"{d.strftime('%d/%m')} - Sem. {i+1}" 
                for i, d in enumerate(df_graf["Semana"])
            ]
            df_graf["Meta_Apolices"] = media_apolices_semana
            df_graf["Meta_PA"] = media_pa_semana

            # Merge realizado
            if not qtde_sem.empty:
                df_graf = df_graf.merge(qtde_sem[["Semana", "Acumulado_Qtde"]], on="Semana", how="left")
                df_graf["Acumulado_Qtde"] = df_graf["Acumulado_Qtde"].fillna(method="ffill").fillna(0)
            else:
                df_graf["Acumulado_Qtde"] = 0

            if not pa_sem.empty:
                df_graf = df_graf.merge(pa_sem[["Semana", "Acumulado_PA"]], on="Semana", how="left")
                df_graf["Acumulado_PA"] = df_graf["Acumulado_PA"].fillna(method="ffill").fillna(0)
            else:
                df_graf["Acumulado_PA"] = 0

            # Gráfico
            fig_meta = go.Figure()

            fig_meta.add_trace(go.Scatter(
                x=df_graf["Semana_Label"], y=df_graf["Meta_Apolices"].cumsum(),
                mode="lines", name="Meta Média Apólices (acum.)",
                line=dict(color="#2563eb", width=3, dash="dash")
            ))

            if pd.notna(meta_pa) and meta_pa > 0:
                fig_meta.add_trace(go.Scatter(
                    x=df_graf["Semana_Label"], y=df_graf["Meta_PA"].cumsum(),
                    mode="lines", name="Meta Média PA (acum.)",
                    line=dict(color="#eab308", width=3, dash="dash"),
                    yaxis="y2"
                ))

            fig_meta.add_trace(go.Scatter(
                x=df_graf["Semana_Label"], y=df_graf["Acumulado_Qtde"],
                mode="lines+markers", name="Apólices Realizadas (acum.)",
                line=dict(color="#15803d", width=3)
            ))

            if "Acumulado_PA" in df_graf.columns and df_graf["Acumulado_PA"].sum() > 0:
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
                height=500,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(fig_meta, use_container_width=True)

            # Cards de resumo
            col1, col2, col3 = st.columns(3)
            col1.metric("Meta de Apólices", int(meta_qtde) if pd.notna(meta_qtde) else "—")
            col2.metric("Meta de PA", f"R$ {meta_pa:,.0f}".replace(",", ".") if pd.notna(meta_pa) else "—")
            col3.metric("Realizado (Apólices)", realizado_apolices)
