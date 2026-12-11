with tab3:
    st.subheader("Evolução das Vendas")
    
    vendas_df = df_filtrado[df_filtrado["Vendeu apolice? "] == "sim"].copy()
    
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
            x=vendas_sem["Semana"], 
            y=vendas_sem["Acumulado"],
            mode="lines+markers",
            line=dict(color="#2563eb", width=3)
        ))
        if len(vendas_sem) > 0:
            ultimo = vendas_sem.iloc[-1]
            fig_acum.add_annotation(
                x=ultimo["Semana"], 
                y=ultimo["Acumulado"],
                text=f"<b>{int(ultimo['Acumulado'])}</b>",
                showarrow=True, 
                arrowhead=2, 
                ax=40, 
                ay=-30
            )
        fig_acum.update_layout(title="Vendas acumuladas", height=380)
        st.plotly_chart(fig_acum, use_container_width=True)
        
        # Barras com filtro de mês (versão segura)
        meses_disponiveis = sorted(vendas_df["Mes"].dropna().unique().tolist())
        meses_venda = ["Todos"] + meses_disponiveis
        mes_venda = st.selectbox("Filtrar por mês", meses_venda)
        
        if mes_venda == "Todos":
            df_barra = vendas_df
        else:
            df_barra = vendas_df[vendas_df["Mes"] == mes_venda]
        
        if not df_barra.empty:
            barras = df_barra.groupby("Semana").size().reset_index(name="Vendas").sort_values("Semana").tail(12)
            fig_bar = px.bar(barras, x="Semana", y="Vendas", text="Vendas", title="Vendas por semana")
            fig_bar.update_traces(textposition="inside")
            st.plotly_chart(fig_bar, use_container_width=True)
    
    # Resto da aba (métricas e tabela)
    if not vendas_df.empty:
        c1, c2 = st.columns(2)
        if "PA" in vendas_df.columns:
            c1.metric("Ticket Médio", f"R$ {vendas_df['PA'].mean():,.0f}".replace(",", "."))
        if "PA Mensal" in vendas_df.columns:
            c2.metric("PA Mensal Médio", f"R$ {vendas_df['PA Mensal'].mean():,.0f}".replace(",", "."))
        
        if "Data" in vendas_df.columns:
            vendas_df["Dias desde emissão"] = (datetime.now() - vendas_df["Data"]).dt.days
            vendas_df = vendas_df.sort_values("Data")
            cols = ["Nome do Cliente", "Data Emissão Apolice", "Dias desde emissão", 
                    "PA", "PA Mensal", "Renda Liquida", "Recomendante"]
            cols = [c for c in cols if c in vendas_df.columns]
            st.markdown("**Apólices emitidas** (mais antigas primeiro)")
            st.dataframe(vendas_df[cols], use_container_width=True, height=350)
