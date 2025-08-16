import streamlit as st
import pandas as pd
import plotly.express as px

# Configuração da página
st.set_page_config(layout="wide")

# CSS para estilização (sem alterações)
st.markdown("""
<style>
    .main-container { padding: 10px; }
    .centered-title { text-align: center; margin-bottom: 20px; }
    .kpi-container { display: flex; justify-content: space-around; padding: 15px; background-color: #2E86C1; border-radius: 10px; color: white; margin-bottom: 30px; }
    .kpi-metric { text-align: center; }
    .kpi-metric h3 { margin: 0; font-size: 24px; }
    .kpi-metric p { margin: 0; font-size: 14px; }
    .separator { height: 2px; background-color: #3498DB; margin: 30px 0; }
</style>
""", unsafe_allow_html=True)

# --- FUNÇÃO DE CARREGAMENTO COM A CORREÇÃO PARA DATAS MISTAS ---
@st.cache_data
def carregar_dados(caminho_arquivo):
    """Carrega os dados com a leitura de data robusta para tipos mistos."""
    try:
        df = pd.read_excel(caminho_arquivo)
        df.dropna(how='all', inplace=True)

        # Trata o Número do Documento como texto para preservar todos os formatos
        df['Número Documento'] = df['Número Documento'].astype(str).str.strip()
        df = df[df['Número Documento'].notna() & (df['Número Documento'] != '')]
        
        # ***** A CORREÇÃO DEFINITIVA PARA DATAS MISTAS *****
        # 1. Primeiro, converte a coluna inteira para texto para criar um tipo uniforme.
        # Isso evita o TypeError se a coluna já contiver objetos de data.
        df['Data'] = df['Data'].astype(str)
        # 2. Agora, converte a coluna de texto para data.
        # O Pandas vai inferir o formato, e o 'coerce' tratará os erros.
        df["Data"] = pd.to_datetime(df["Data"], errors='coerce', dayfirst=True)
        # 3. Não vamos mais apagar linhas com base em datas nulas aqui.

        # Converte a coluna de valor
        df["Valor NF"] = pd.to_numeric(df["Valor NF"], errors='coerce')
        
        # Cria a coluna 'Ano' a partir das datas que foram convertidas com sucesso
        df["Ano"] = df["Data"].dt.year
        
        return df
    except Exception as e:
        st.error(f"Erro Crítico ao carregar o arquivo: {e}")
        return pd.DataFrame()

# --- Funções para criar gráficos (sem alteração) ---
def criar_grafico_barras(df, y, x, x_label, y_label, formato_texto=None):
    fig = px.bar(df, y=y, x=x, text=x, color=y, orientation='h', color_discrete_sequence=px.colors.qualitative.Pastel)
    fig.update_layout(xaxis_title=x_label, yaxis_title=y_label, showlegend=False, plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', height=500, yaxis={'categoryorder':'total ascending'})
    if formato_texto: fig.update_traces(texttemplate=formato_texto, textposition='outside')
    else: fig.update_traces(textposition='outside')
    return fig

def criar_grafico_linha(df, x, y, x_label, y_label):
    fig = px.line(df, x=x, y=y, markers=True, line_shape="spline", color_discrete_sequence=["#3498DB"])
    fig.update_layout(xaxis_title=x_label, yaxis_title=y_label, plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', height=400)
    fig.update_traces(marker=dict(size=8), line=dict(width=3))
    return fig

# --- Início do Dashboard ---
st.markdown("<h1 class='centered-title'>📊 Dashboard de Análise de Documentos</h1>", unsafe_allow_html=True)

df_principal = carregar_dados("documentos.xlsx")

if not df_principal.empty:
    st.sidebar.header("Filtros Interativos")

    df_filtrado = df_principal.copy()

    motoristas_disponiveis = sorted(df_principal["Motorista"].dropna().unique())
    motoristas_selecionados = st.sidebar.multiselect("Filtro por Motorista", motoristas_disponiveis, default=motoristas_disponiveis)
    df_filtrado = df_filtrado[df_filtrado['Motorista'].isin(motoristas_selecionados)]

    df_com_data = df_principal.dropna(subset=['Data']).copy()
    anos_disponiveis = sorted(df_com_data["Ano"].astype(int).unique(), reverse=True)
    
    opcoes_ano = ["Todos os Anos"] + anos_disponiveis
    ano_selecionado = st.sidebar.selectbox("Filtro por Ano", opcoes_ano)

    if ano_selecionado != "Todos os Anos":
        df_filtrado = df_filtrado[df_filtrado['Ano'] == ano_selecionado]
        df_para_datas = df_filtrado.dropna(subset=['Data'])
        if not df_para_datas.empty:
            min_date = df_para_datas["Data"].min().date()
            max_date = df_para_datas["Data"].max().date()
            data_inicial, data_final = st.sidebar.date_input("Filtro por Período", value=(min_date, max_date), min_value=min_date, max_value=max_date)
            df_filtrado = df_filtrado.loc[df_filtrado['Data'].notna() & (df_filtrado['Data'].dt.date.between(data_inicial, data_final))]

    st.sidebar.markdown("---")
    motoristas_foco_disponiveis = sorted(df_filtrado["Motorista"].dropna().unique())
    lista_foco = ['— Visão Geral —'] + motoristas_foco_disponiveis
    motorista_foco = st.sidebar.selectbox("Foco por Motorista (Drill-Down)", lista_foco)

    if motorista_foco != '— Visão Geral —':
        df_filtrado = df_filtrado[df_filtrado['Motorista'] == motorista_foco]

    st.markdown("---")
    st.subheader(f"Exibindo Análise para: {ano_selecionado if ano_selecionado != 'Todos os Anos' else 'Todos os Documentos'}")
    
    if not df_filtrado.empty:
        st.markdown("<div class='main-container'>", unsafe_allow_html=True)
        
        total_docs = df_filtrado['Número Documento'].nunique()
        valor_total_nf = df_filtrado["Valor NF"].sum()
        valor_medio_nf = df_filtrado["Valor NF"].fillna(0).mean()
        st.markdown(f"""
        <div class="kpi-container">
            <div class="kpi-metric"><h3>{total_docs}</h3><p>Documentos nos Filtros Atuais</p></div>
            <div class="kpi-metric"><h3>R$ {valor_total_nf:,.2f}</h3><p>Valor Total das NFs</p></div>
            <div class="kpi-metric"><h3>R$ {valor_medio_nf:,.2f}</h3><p>Valor Médio por NF</p></div>
        </div>""", unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("<h2 style='text-align: center;'>Quantidade por Motorista</h2>", unsafe_allow_html=True)
            doc_count = df_filtrado.groupby("Motorista")["Número Documento"].nunique().reset_index().sort_values(by="Número Documento", ascending=False)
            fig_quantidade = criar_grafico_barras(doc_count, y="Motorista", x="Número Documento", x_label="Nº de Documentos Únicos", y_label="Motorista")
            st.plotly_chart(fig_quantidade, use_container_width=True)
        with col2:
            st.markdown("<h2 style='text-align: center;'>Valor Total por Motorista</h2>", unsafe_allow_html=True)
            valor_total = df_filtrado.groupby("Motorista")["Valor NF"].sum().reset_index().sort_values(by="Valor NF", ascending=False)
            fig_valor = criar_grafico_barras(valor_total, y="Motorista", x="Valor NF", x_label="Valor Total (R$)", y_label="Motorista", formato_texto='R$ %{x:,.2f}')
            st.plotly_chart(fig_valor, use_container_width=True)
        
        st.markdown("<div class='separator'></div>", unsafe_allow_html=True)
        
        df_timeline = df_filtrado.dropna(subset=['Data']).copy()
        if not df_timeline.empty:
            st.markdown("<h2 style='text-align: center;'>Evolução dos Valores de NF ao Longo do Tempo</h2>", unsafe_allow_html=True)
            df_timeline_grouped = df_timeline.groupby(df_timeline["Data"].dt.date)["Valor NF"].sum().reset_index()
            fig_linha = criar_grafico_linha(df_timeline_grouped.sort_values("Data"), x="Data", y="Valor NF", x_label="Data", y_label="Valor Total (R$)")
            st.plotly_chart(fig_linha, use_container_width=True)
        else:
            st.markdown("<h2 style='text-align: center;'>Evolução dos Valores de NF ao Longo do Tempo</h2>", unsafe_allow_html=True)
            st.info("Não há dados de data para exibir a evolução no tempo para os filtros selecionados.")
        
        st.markdown("<div class='separator'></div>", unsafe_allow_html=True)
        st.markdown("<h2 style='text-align: center;'>Dados Detalhados</h2>", unsafe_allow_html=True)
        if df_filtrado['Data'].notna().any():
            st.dataframe(df_filtrado.sort_values("Data", ascending=False, na_position='last'))
        else:
            st.dataframe(df_filtrado)
        
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.warning("Não há dados para os filtros selecionados.")
else:
    st.error("A carga inicial dos dados falhou ou o arquivo está vazio.")