with tab_venda:
    st.subheader("Evolução das Vendas")
    
    vendas_df = df_filtrado[df_filtrado["Vendeu apolice? "] == "sim"].copy()
    
    if not vendas_df.empty and "Data Emissão Apolice" in vendas_df.columns:
        vendas_df["Data"] = pd.to_datetime(vendas_df["Data Emissão Apolice"])
        vendas_df["Semana"] = vendas_df["Data"].dt.to_period("W").astype(str)
        vendas_df["Mes"] = vendas_df["Data"].dt.to_period("M").astype(str)  # força string
        
        # Acumulado (linha)
        vendas_sem = vendas_df.groupby("Semana").size().reset_index(name="Vendas")
        vendas_sem = vendas_sem.sort_values("Semana")
        vendas_sem["Acumulado"] = vendas_sem["Vendas"].cumsum()
        
        fig_acum = px.line(vendas_sem, x="Semana", y="Acumulado", markers=True,
                           title="Vendas acumuladas ao longo das semanas")
        fig_acum.update_layout(height=380)
        st.plotly_chart(fig_acum, use_container_width=True)
        
        # Barras por semana (últimas 12 + filtro mês)
        meses_venda = ["Todos"] + sorted(vendas_df["Mes"].dropna().unique().tolist())
        mes_venda = st.selectbox("Filtrar por mês (barras)", meses_venda)
        
        df_barra = vendas_df.copy()
        if mes_venda != "Todos":
            df_barra = df_barra[df_barra["Mes"] == mes_venda]
        
        barras = df_barra.groupby("Semana").size().reset_index(name="Vendas")
        barras = barras.sort_values("Semana").tail(12)
        
        fig_bar = px.bar(barras, x="Semana", y="Vendas", text="Vendas",
                         title="Quantidade de vendas por semana (últimas 12)")
        fig_bar.update_traces(textposition="inside")
        fig_bar.update_layout(height=380)
        st.plotly_chart(fig_bar, use_container_width=True)
    
    # Métricas e tabela (mantém igual)
    if not vendas_df.empty:
        c1, c2 = st.columns(2)
        if "PA" in vendas_df.columns:
            c1.metric("Ticket Médio", f"R$ {vendas_df['PA'].mean():,.0f}".replace(",", "."))
        if "PA Mensal" in vendas_df.columns:
            c2.metric("PA Mensal Médio", f"R$ {vendas_df['PA Mensal'].mean():,.0f}".replace(",", "."))
        
        motivos = df_filtrado["Motivo da não venda"].value_counts().reset_index()
        if not motivos.empty:
            fig_mot = px.bar(motivos, x="Motivo da não venda", y="count", text="count",
                             title="Motivos da não venda")
            fig_mot.update_traces(textposition="inside")
            st.plotly_chart(fig_mot, use_container_width=True)
        
        if "Data Emissão Apolice" in vendas_df.columns:
            vendas_df["Dias desde emissão"] = (datetime.now() - vendas_df["Data"]).dt.days
            vendas_df = vendas_df.sort_values("Data")
            cols = ["Nome do Cliente", "Data Emissão Apolice", "Dias desde emissão",
                    "PA", "PA Mensal", "Renda Liquida", "Recomendante"]
            cols = [c for c in cols if c in vendas_df.columns]
            st.markdown("**Apólices emitidas** (mais antigas primeiro)")
            st.dataframe(vendas_df[cols], use_container_width=True, height=350)
