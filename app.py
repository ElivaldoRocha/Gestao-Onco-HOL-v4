"""================================================================================
DASHBOARD DE INTELIGÊNCIA OPERACIONAL - GESTÃO ONCO-HOL
================================================================================

Aplicação principal do sistema de gestão de indicadores da Unidade de
Quimioterapia do Hospital Ophir Loyola.

Funcionalidades:
    1. Upload e processamento de planilhas estatísticas (Excel/CSV)
    2. Cálculo automático de KPIs assistenciais
    3. Visualização de tendências com gráficos interativos
    4. Previsão de demanda por regressão linear
    5. Sistema de alertas de segurança configurável
    6. Geração de relatórios PDF para arquivamento
    7. Análise econômica e dimensionamento de equipe
    8. NOVO v3.0: Suporte multi-ano com comparativo histórico
    9. NOVO v4.0: Governança Clínica (Matriz de Risco, CTNQ, ISE)

Arquitetura:
    - Este arquivo (app.py) controla apenas o fluxo da interface
    - Toda lógica de negócio está modularizada em src/
    - Configurações centralizadas em src/config.py

VERSÃO 4.0 - GOVERNANÇA CLÍNICA:
    - Upload de múltiplos arquivos simultâneos (até 10 anos)
    - Seletores de Ano e Mês na sidebar
    - Nova aba "Comparativo Anual" para análise lado a lado
    - Gráficos com eixo X mostrando Mês/Ano

Autor: Equipe de Informática em Saúde - HOL
Versão: 4.0.0
================================================================================
"""

import os

import streamlit as st

from hol_qt import (
    CONFIG_PREVISAO,
    MESES_ORDENADOS,
    THRESHOLDS_PADRAO,
    ThresholdsSeguranca,
    avaliar_alerta_seguranca,
    criar_grafico_carga_trabalho,
    criar_grafico_complexidade_vs_seguranca,
    criar_grafico_intensidade_vs_insumos,
    criar_grafico_previsao,
    criar_grafico_producao_vs_demanda,
    criar_grafico_sessoes_via_acesso,
    criar_grafico_top_atividades,
    gerar_parecer_automatico,
    gerar_pdf_gestao,
    prever_tendencia_pacientes,
)

# NOVO v4.0: Imports para Governança Clínica
from hol_qt.analytics import (
    calcular_custo_nao_qualidade,
    calcular_custo_nao_qualidade_serie,
    calcular_indicadores_mes_multi_ano,
    calcular_indice_sobrecarga,
    calcular_ise_serie,
    construir_dataframe_executivo_multi_ano,
    gerar_matriz_risco,
)
from hol_qt.config import (
    CONFIG_CUSTO_NAO_QUALIDADE,
)

# NOVO v3.0: Importações para multi-ano
from hol_qt.data_utils import (
    filtrar_por_ano,
    filtrar_por_periodo,
    obter_anos_disponiveis,
    obter_meses_disponiveis_por_ano,
    obter_periodos_ordenados,
    process_hospital_data_multi,
)

# Importações do módulo econômico
from hol_qt.economics import (
    ParametrosUnidade,
    calcular_analise_economica,
    calcular_dimensionamento,
    simular_contratacao,
)
from hol_qt.visualizations import (
    criar_big_number_ctnq,
    criar_big_number_ise,
    criar_grafico_comparativo_anual,
    criar_grafico_composicao_ctnq,
    criar_grafico_evolucao_ctnq,
    criar_grafico_evolucao_ise,
    # NOVO v4.0: Gráficos de Governança Clínica
    criar_grafico_matriz_risco,
)

# =============================================================================
# 1. CONFIGURAÇÃO DA PÁGINA E ESTILOS CSS
# =============================================================================


def configurar_pagina():
    """Configura metadados da página e injeta estilos CSS customizados.

    Nota: Esta função deve ser chamada PRIMEIRO, antes de qualquer
    outro elemento Streamlit.
    """
    st.set_page_config(
        page_title="Gestão Onco-HOL v4.0",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.markdown(
        """
        <style>
        .main { background-color: #f5f7f9; }
        .stMetric { 
            background-color: #ffffff; 
            padding: 15px; 
            border-radius: 10px; 
            box-shadow: 0 2px 4px rgba(0,0,0,0.05); 
        }
        [data-testid="stMetricValue"] { 
            font-size: 28px !important; 
            color: #1f77b4 !important; 
        }
        .executive-note { 
            background-color: #e8f0f7; 
            padding: 15px; 
            border-left: 5px solid #1f77b4; 
            border-radius: 5px; 
            margin-bottom: 10px; 
            font-style: italic; 
        }
        .alerta-verde {
            background-color: #d4edda;
            border-left: 5px solid #28a745;
            padding: 15px;
            border-radius: 5px;
            margin: 10px 0;
        }
        .alerta-amarelo {
            background-color: #fff3cd;
            border-left: 5px solid #ffc107;
            padding: 15px;
            border-radius: 5px;
            margin: 10px 0;
        }
        .alerta-vermelho {
            background-color: #f8d7da;
            border-left: 5px solid #dc3545;
            padding: 15px;
            border-radius: 5px;
            margin: 10px 0;
            animation: pulse 2s infinite;
        }
        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.7; }
            100% { opacity: 1; }
        }
        .previsao-box {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            margin: 10px 0;
            text-align: center;
        }
        .ano-badge {
            background: linear-gradient(135deg, #1f77b4 0%, #2ca02c 100%);
            color: white;
            padding: 5px 15px;
            border-radius: 20px;
            font-weight: bold;
            display: inline-block;
            margin: 5px;
        }
        .multi-ano-info {
            background-color: #e8f4f8;
            border-left: 5px solid #17a2b8;
            padding: 15px;
            border-radius: 5px;
            margin: 10px 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# =============================================================================
# 2. COMPONENTES DA BARRA LATERAL
# =============================================================================


def renderizar_sidebar():
    """Renderiza a barra lateral com logo, upload e configurações.

    VERSÃO 3.0: Agora aceita múltiplos arquivos.

    Returns:
        tuple: (arquivos_upload, thresholds_customizados, parametros_unidade)

    """
    logo_path = "assets/img/Logo_HOL.png"
    if os.path.exists(logo_path):
        st.sidebar.image(logo_path, width=180)

    st.sidebar.title("⚙️ Configurações")

    # NOVO v3.0: Upload de múltiplos arquivos
    st.sidebar.markdown("### 📂 Upload de Dados")
    uploaded_files = st.sidebar.file_uploader(
        "Arraste as planilhas aqui",
        type=["csv", "xlsx"],
        accept_multiple_files=True,  # NOVO: Aceita múltiplos arquivos
        help="Formatos aceitos: Excel (.xlsx) ou CSV (.csv). Você pode carregar até 10 arquivos de anos diferentes.",
    )

    # Mostrar quantos arquivos foram carregados
    if uploaded_files:
        st.sidebar.info(f"📁 {len(uploaded_files)} arquivo(s) carregado(s)")

    threshold_alerta = THRESHOLDS_PADRAO.taxa_eventos_alerta
    threshold_critico = THRESHOLDS_PADRAO.taxa_eventos_critico

    # Parâmetros econômicos padrão
    params_unidade = ParametrosUnidade()

    if uploaded_files:
        st.sidebar.markdown("---")
        st.sidebar.subheader("🎚️ Limites de Alerta")

        with st.sidebar.expander("Configurar Thresholds", expanded=False):
            threshold_alerta = st.slider(
                "Alerta Amarelo (eventos/1000)",
                min_value=0.5,
                max_value=10.0,
                value=THRESHOLDS_PADRAO.taxa_eventos_alerta,
                step=0.5,
                help="Taxa que dispara alerta de atenção",
            )

            threshold_critico = st.slider(
                "Alerta Vermelho (eventos/1000)",
                min_value=1.0,
                max_value=15.0,
                value=THRESHOLDS_PADRAO.taxa_eventos_critico,
                step=0.5,
                help="Taxa que dispara alerta crítico",
            )

        # Parâmetros da Unidade para Análise Econômica
        st.sidebar.markdown("---")
        st.sidebar.subheader("💰 Parâmetros da Unidade")

        with st.sidebar.expander("Configurar Equipe e Custos", expanded=False):
            st.markdown("**👥 Equipe**")
            qtd_enf = st.number_input(
                "Enfermeiros",
                min_value=1,
                max_value=50,
                value=5,
                help="Número de enfermeiros na equipe",
            )

            qtd_tec = st.number_input(
                "Técnicos de Enfermagem",
                min_value=1,
                max_value=100,
                value=12,
                help="Número de técnicos na equipe",
            )

            st.markdown("**💵 Custos (R$)**")
            salario_enf = st.number_input(
                "Salário Enfermeiro",
                min_value=1000.0,
                max_value=20000.0,
                value=6500.0,
                step=100.0,
                help="Salário médio mensal do enfermeiro",
            )

            salario_tec = st.number_input(
                "Salário Técnico",
                min_value=1000.0,
                max_value=10000.0,
                value=3200.0,
                step=100.0,
                help="Salário médio mensal do técnico",
            )

            custo_evento = st.number_input(
                "Custo por Evento Adverso",
                min_value=500.0,
                max_value=20000.0,
                value=3000.0,
                step=500.0,
                help="Custo estimado por evento (medicamento + internação)",
            )

            params_unidade = ParametrosUnidade(
                qtd_enfermeiros=qtd_enf,
                qtd_tecnicos=qtd_tec,
                salario_enfermeiro=salario_enf,
                salario_tecnico=salario_tec,
                custo_evento_adverso=custo_evento,
            )

    thresholds = ThresholdsSeguranca(
        taxa_eventos_alerta=threshold_alerta,
        taxa_eventos_critico=threshold_critico,
    )

    return uploaded_files, thresholds, params_unidade


def renderizar_seletor_periodo(df, anos_disponiveis):
    """Renderiza os seletores de Ano e Mês na sidebar.

    VERSÃO 3.0: Seletores separados para Ano e Mês.

    Args:
        df: DataFrame processado com coluna 'Ano'.
        anos_disponiveis: Lista de anos disponíveis.

    Returns:
        tuple: (ano_selecionado, mes_selecionado)

    """
    st.sidebar.markdown("---")
    st.sidebar.subheader("📅 Período de Análise")

    # Seletor de Ano
    ano_selecionado = st.sidebar.selectbox(
        "Escolha o Ano",
        anos_disponiveis,
        index=len(anos_disponiveis) - 1,  # Último ano por padrão
        help="Selecione o ano para análise detalhada",
    )

    # Obter meses disponíveis para o ano selecionado
    meses_disponiveis = obter_meses_disponiveis_por_ano(df, ano_selecionado)

    # Seletor de Mês
    mes_selecionado = st.sidebar.selectbox(
        "Escolha o Mês",
        meses_disponiveis,
        index=len(meses_disponiveis) - 1 if meses_disponiveis else 0,
        help="Selecione o mês para análise detalhada",
    )

    return ano_selecionado, mes_selecionado, meses_disponiveis


# =============================================================================
# 3. COMPONENTES DE KPIs
# =============================================================================


def renderizar_kpis(indicadores, alerta, ano_selecionado, mes_selecionado):
    """Renderiza a linha de KPIs no topo do dashboard.

    VERSÃO 3.0: Inclui badge com Ano/Mês selecionado.
    """
    # Badge do período selecionado
    st.markdown(
        f'<div style="text-align:center;margin-bottom:20px;">'
        f'<span class="ano-badge">📅 {mes_selecionado} / {ano_selecionado}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric(label="👥 Pacientes Totais", value=indicadores.pacientes)

    with col2:
        st.metric(label="🆕 Pacientes Novos", value=indicadores.pacientes_novos)

    with col3:
        st.metric(label="📊 Produção Total", value=indicadores.producao)

    with col4:
        delta_cor = "inverse" if indicadores.intercorrencias > 0 else "normal"
        delta_texto = "⚠️ Atenção" if indicadores.intercorrencias > 0 else "✅ Seguro"
        st.metric(
            label="🚨 Intercorrências",
            value=indicadores.intercorrencias,
            delta=delta_texto,
            delta_color=delta_cor,
        )

    with col5:
        st.metric(label="📈 Complexidade MoM", value=f"{indicadores.complexidade_mom:+.1f}%")

    # Barra de alerta
    if alerta.nivel == "vermelho":
        st.markdown(
            f'<div class="alerta-vermelho"><strong>{alerta.mensagem}</strong></div>',
            unsafe_allow_html=True,
        )
    elif alerta.nivel == "amarelo":
        st.markdown(
            f'<div class="alerta-amarelo"><strong>{alerta.mensagem}</strong></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="alerta-verde"><strong>{alerta.mensagem}</strong></div>',
            unsafe_allow_html=True,
        )


# =============================================================================
# 4. ABAS DO DASHBOARD
# =============================================================================


def renderizar_tab_producao(df_mes):
    """Tab 1: Produção Detalhada"""
    st.subheader("📊 Análise de Produção Mensal")

    df_sessoes = df_mes[df_mes["Subgrupo"] == "Sessões Realizadas"]
    if not df_sessoes.empty:
        fig_sessoes = criar_grafico_sessoes_via_acesso(df_sessoes)
        st.plotly_chart(fig_sessoes, width="stretch")

    st.markdown("---")

    col1, col2 = st.columns(2)
    df_producao = df_mes[df_mes["Subgrupo"] == "Produção"]

    with col1:
        if not df_producao.empty:
            fig_carga = criar_grafico_carga_trabalho(df_producao)
            st.plotly_chart(fig_carga, width="stretch")

    with col2:
        if not df_producao.empty:
            fig_top = criar_grafico_top_atividades(df_producao)
            st.plotly_chart(fig_top, width="stretch")


def renderizar_tab_risco(df_mes, indicadores, alerta):
    """Tab 2: Risco Assistencial"""
    st.subheader("🛡️ Monitoramento de Segurança Assistencial")

    if alerta.nivel == "verde":
        st.success(alerta.mensagem)
    elif alerta.nivel == "amarelo":
        st.warning(alerta.mensagem)
    else:
        st.error(alerta.mensagem)

    if indicadores.intercorrencias > 0:
        st.markdown("### 📋 Detalhamento de Eventos")

        from hol_qt.config import REGEX_EVENTOS_ADVERSOS

        df_eventos = df_mes[
            df_mes["Procedimento_Original"].str.contains(REGEX_EVENTOS_ADVERSOS, na=False)
        ][["Procedimento_Original", "Profissional", "Quantidade"]]

        st.dataframe(
            df_eventos.rename(
                columns={
                    "Procedimento_Original": "Tipo de Evento",
                    "Profissional": "Categoria",
                    "Quantidade": "Ocorrências",
                }
            ),
            width="stretch",
            hide_index=True,
        )

        st.markdown("### 💡 Recomendações")
        st.info(
            "**Ações sugeridas para mitigação:**\n"
            "1. Revisar protocolo de administração de quimioterápicos vesicantes\n"
            "2. Avaliar dimensionamento da equipe no período de pico\n"
            "3. Verificar disponibilidade de kits de extravasamento"
        )
    else:
        st.markdown(
            '<div style="text-align:center;padding:50px;">'
            "<h2>✅ Operação 100% Segura</h2>"
            "<p>Nenhum evento adverso registrado neste período.</p>"
            "</div>",
            unsafe_allow_html=True,
        )


def renderizar_tab_executivo(df, periodos_ordenados, thresholds, anos_disponiveis):
    """Tab 3: Relatório Executivo

    VERSÃO 3.0: Usa períodos ordenados (Mês/Ano) no eixo X.
    """
    st.subheader("🚀 Inteligência Estratégica (Visão Diretoria)")

    # Mostrar anos carregados
    if len(anos_disponiveis) > 1:
        st.markdown(
            f'<div class="multi-ano-info">'
            f"📊 <strong>Análise Multi-Ano:</strong> Dados de {len(anos_disponiveis)} anos carregados "
            f"({min(anos_disponiveis)} a {max(anos_disponiveis)})"
            f"</div>",
            unsafe_allow_html=True,
        )

    # Construir DataFrame executivo multi-ano
    df_exec = construir_dataframe_executivo_multi_ano(df, periodos_ordenados)

    st.markdown(
        '<div class="executive-note">'
        '"Diretor, observe que o volume de trabalho assistencial não acompanha '
        "linearmente o número de pacientes; ele cresce conforme a complexidade "
        'dos protocolos terapêuticos."'
        "</div>",
        unsafe_allow_html=True,
    )

    fig1 = criar_grafico_producao_vs_demanda(df_exec)
    st.plotly_chart(fig1, width="stretch")

    st.markdown("---")

    st.markdown(
        '<div class="executive-note">'
        '"Esta correlação demonstra que picos de complexidade tendem a elevar '
        'o risco de eventos adversos."'
        "</div>",
        unsafe_allow_html=True,
    )

    fig2 = criar_grafico_complexidade_vs_seguranca(
        df_exec, thresholds.taxa_eventos_alerta, thresholds.taxa_eventos_critico
    )
    st.plotly_chart(fig2, width="stretch")

    st.markdown("---")

    st.markdown(
        '<div class="executive-note">'
        '"Baseado na intensidade de cuidado, projetamos o consumo de insumos."'
        "</div>",
        unsafe_allow_html=True,
    )

    fig3 = criar_grafico_intensidade_vs_insumos(df_exec)
    st.plotly_chart(fig3, width="stretch")


def renderizar_tab_previsao(df, periodos_ordenados):
    """Tab 4: Previsão de Demanda

    VERSÃO 3.0: Usa linha do tempo completa para previsões mais robustas.
    """
    st.subheader("🔮 Previsão de Demanda - Análise de Tendência")

    # Usar todos os períodos para previsão
    previsao = prever_tendencia_pacientes(df, periodos_ordenados)

    if previsao is None:
        st.warning(
            f"⚠️ Dados insuficientes para previsão. "
            f"São necessários pelo menos {CONFIG_PREVISAO.meses_minimos_historico} meses."
        )
        return

    df_exec = construir_dataframe_executivo_multi_ano(df, periodos_ordenados)

    fig = criar_grafico_previsao(
        df_exec,
        previsao.meses_futuros,
        previsao.valores_previstos,
        previsao.r_quadrado,
        previsao.tendencia,
    )
    st.plotly_chart(fig, width="stretch")

    st.markdown("### 📅 Projeção para os Próximos 3 Meses")

    cols = st.columns(len(previsao.meses_futuros))
    for i, (mes, valor) in enumerate(zip(previsao.meses_futuros, previsao.valores_previstos)):
        with cols[i]:
            st.markdown(
                f'<div class="previsao-box">'
                f'<h3 style="margin:0">{mes}</h3>'
                f'<h2 style="margin:0">{int(valor)} pacientes</h2>'
                f"</div>",
                unsafe_allow_html=True,
            )

    with st.expander("📚 Entenda a Metodologia"):
        st.markdown(f"""
        ### Regressão Linear Simples
        
        **Analogia:** Imagine formigas subindo uma rampa. A regressão linear é como 
        colocar uma régua ao longo do caminho delas para prever onde estarão.
        
        **Parâmetros do Modelo:**
        - Taxa de crescimento: {previsao.coeficiente_angular:.2f} pacientes/mês
        - Valor base: {previsao.intercepto:.2f}
        - Qualidade do ajuste (R²): {previsao.r_quadrado:.2%}
        
        **VERSÃO 3.0:** O modelo agora utiliza toda a série histórica carregada
        (múltiplos anos) para previsões mais robustas.
        """)


def renderizar_tab_comparativo_anual(df, anos_disponiveis):
    """Tab NOVA v3.0: Comparativo Anual

    Permite comparar o desempenho de dois anos diferentes lado a lado.
    """
    st.subheader("📈 Comparativo Anual")

    if len(anos_disponiveis) < 2:
        st.warning(
            "⚠️ Para usar o comparativo anual, carregue pelo menos 2 arquivos de anos diferentes."
        )
        return

    st.markdown(
        '<div class="multi-ano-info">'
        "📊 Compare o desempenho entre dois anos diferentes para identificar "
        "tendências de evolução e oportunidades de melhoria."
        "</div>",
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        ano1 = st.selectbox(
            "Ano Base (Referência)", anos_disponiveis, index=0, key="ano_comparativo_1"
        )

    with col2:
        # Filtrar para não permitir selecionar o mesmo ano
        anos_filtrados = [a for a in anos_disponiveis if a != ano1]
        ano2 = st.selectbox(
            "Ano Comparação",
            anos_filtrados,
            index=len(anos_filtrados) - 1 if anos_filtrados else 0,
            key="ano_comparativo_2",
        )

    # Filtrar dados por ano
    df_ano1 = filtrar_por_ano(df, ano1)
    df_ano2 = filtrar_por_ano(df, ano2)

    # Calcular totais por ano
    st.markdown("### 📊 Resumo Comparativo")

    col1, col2, col3 = st.columns(3)

    # Calcular métricas
    pacientes_ano1 = df_ano1[df_ano1["Subgrupo"] == "Estatísticas Gerais"]["Quantidade"].sum()
    pacientes_ano2 = df_ano2[df_ano2["Subgrupo"] == "Estatísticas Gerais"]["Quantidade"].sum()

    producao_ano1 = df_ano1[df_ano1["Subgrupo"] == "Produção"]["Quantidade"].sum()
    producao_ano2 = df_ano2[df_ano2["Subgrupo"] == "Produção"]["Quantidade"].sum()

    from hol_qt.config import REGEX_EVENTOS_ADVERSOS

    eventos_ano1 = df_ano1[
        df_ano1["Procedimento_Original"].str.contains(REGEX_EVENTOS_ADVERSOS, na=False)
    ]["Quantidade"].sum()
    eventos_ano2 = df_ano2[
        df_ano2["Procedimento_Original"].str.contains(REGEX_EVENTOS_ADVERSOS, na=False)
    ]["Quantidade"].sum()

    with col1:
        variacao_pacientes = (
            ((pacientes_ano2 - pacientes_ano1) / pacientes_ano1 * 100) if pacientes_ano1 > 0 else 0
        )
        st.metric(
            label=f"👥 Pacientes ({ano2} vs {ano1})",
            value=f"{pacientes_ano2:,}",
            delta=f"{variacao_pacientes:+.1f}%",
        )

    with col2:
        variacao_producao = (
            ((producao_ano2 - producao_ano1) / producao_ano1 * 100) if producao_ano1 > 0 else 0
        )
        st.metric(
            label=f"📊 Produção ({ano2} vs {ano1})",
            value=f"{producao_ano2:,}",
            delta=f"{variacao_producao:+.1f}%",
        )

    with col3:
        variacao_eventos = (
            ((eventos_ano2 - eventos_ano1) / eventos_ano1 * 100) if eventos_ano1 > 0 else 0
        )
        st.metric(
            label=f"🚨 Eventos ({ano2} vs {ano1})",
            value=f"{eventos_ano2:,}",
            delta=f"{variacao_eventos:+.1f}%",
            delta_color="inverse",  # Menos eventos é melhor
        )

    st.markdown("---")

    # Gráfico comparativo
    st.markdown("### 📈 Evolução Mensal Comparativa")

    fig = criar_grafico_comparativo_anual(df, ano1, ano2)
    st.plotly_chart(fig, width="stretch")

    # Tabela detalhada
    st.markdown("### 📋 Detalhamento por Mês")

    # Criar tabela comparativa
    dados_comparativo = []
    for mes in MESES_ORDENADOS:
        df_mes_ano1 = df_ano1[df_ano1["Mes"] == mes]
        df_mes_ano2 = df_ano2[df_ano2["Mes"] == mes]

        prod1 = df_mes_ano1[df_mes_ano1["Subgrupo"] == "Produção"]["Quantidade"].sum()
        prod2 = df_mes_ano2[df_mes_ano2["Subgrupo"] == "Produção"]["Quantidade"].sum()

        if prod1 > 0 or prod2 > 0:
            variacao = ((prod2 - prod1) / prod1 * 100) if prod1 > 0 else 0
            dados_comparativo.append(
                {
                    "Mês": mes,
                    f"Produção {ano1}": prod1,
                    f"Produção {ano2}": prod2,
                    "Variação (%)": f"{variacao:+.1f}%",
                }
            )

    if dados_comparativo:
        import pandas as pd

        df_comparativo = pd.DataFrame(dados_comparativo)
        st.dataframe(df_comparativo, width="stretch", hide_index=True)


def renderizar_tab_dados_brutos(df, df_mes, ano_selecionado, mes_selecionado):
    """Tab 6: Dados Brutos"""
    st.subheader("📋 Base de Dados para Auditoria")

    # Mostrar período selecionado
    st.info(f"📅 Exibindo dados de **{mes_selecionado}/{ano_selecionado}**")

    st.dataframe(
        df_mes[["Procedimento", "Subgrupo", "Profissional", "Quantidade", "Ano", "Periodo"]],
        width="stretch",
        height=400,
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**📊 Resumo por Subgrupo:**")
        resumo = df_mes.groupby("Subgrupo")["Quantidade"].sum().reset_index()
        st.dataframe(resumo, width="stretch", hide_index=True)

    with col2:
        st.markdown("**👥 Resumo por Profissional:**")
        resumo_prof = df_mes.groupby("Profissional")["Quantidade"].sum().reset_index()
        st.dataframe(resumo_prof, width="stretch", hide_index=True)

    # Download da base completa
    csv = df.to_csv(index=False).encode("utf-8")
    st.sidebar.download_button(
        label="📥 Baixar Base Completa (CSV)",
        data=csv,
        file_name="Auditoria_QT_MultiAno.csv",
        mime="text/csv",
    )


def renderizar_tab_relatorio(ano_selecionado, mes_selecionado, indicadores, alerta):
    """Tab 7: Gerador de Relatório PDF"""
    st.subheader("📝 Gerador de Relatório Técnico-Administrativo")

    st.info(
        "Este módulo converte os indicadores em parecer narrativo "
        "pronto para assinatura e arquivamento."
    )

    # VERSÃO 3.0: Incluir ano no parecer
    periodo_referencia = f"{mes_selecionado}/{ano_selecionado}"
    parecer = gerar_parecer_automatico(periodo_referencia, indicadores, alerta)

    texto_editado = st.text_area(
        "✏️ Revise ou edite o texto antes de exportar:",
        value=parecer,
        height=400,
    )

    if st.button("🚀 Gerar PDF", type="primary"):
        try:
            logo_path = "assets/img/Logo_HOL.png"
            pdf_bytes = gerar_pdf_gestao(
                periodo_referencia, texto_editado, logo_path if os.path.exists(logo_path) else None
            )

            st.download_button(
                label="📥 Baixar Relatório PDF",
                data=pdf_bytes,
                file_name=f"Relatorio_Gestao_{mes_selecionado}_{ano_selecionado}.pdf",
                mime="application/pdf",
            )
            st.success("✅ Relatório gerado com sucesso!")

        except Exception as e:
            st.error(f"❌ Erro ao gerar PDF: {str(e)}")


def renderizar_tab_governanca(
    df, periodos_ordenados, params_unidade, ano_selecionado, mes_selecionado
):
    """Tab NOVA v4.0: Governança Clínica

    Esta aba apresenta indicadores estratégicos para a Alta Gestão:
    - Matriz de Risco (Produtividade vs Segurança)
    - Custo da Não Qualidade (CTNQ)
    - Índice de Sobrecarga da Equipe (ISE)
    """
    st.subheader("🏛️ Governança Clínica - Indicadores Estratégicos")

    st.markdown(
        '<div class="multi-ano-info">'
        "🎯 Esta aba apresenta indicadores de alta gestão para reuniões com a Diretoria. "
        "Os dados são calculados considerando toda a série histórica carregada."
        "</div>",
        unsafe_allow_html=True,
    )

    # Obter número de profissionais dos parâmetros
    num_profissionais = params_unidade.qtd_enfermeiros + params_unidade.qtd_tecnicos

    # =========================================================================
    # SEÇÃO 1: BIG NUMBERS - RESUMO EXECUTIVO
    # =========================================================================
    st.markdown("### 📊 Resumo Executivo do Período")

    # Calcular CTNQ para o período selecionado
    ctnq_resultado = calcular_custo_nao_qualidade(df, ano_selecionado, mes_selecionado)

    # Calcular ISE para o período selecionado
    ise_resultado = calcular_indice_sobrecarga(
        df, num_profissionais, ano_selecionado, mes_selecionado
    )

    col1, col2 = st.columns(2)

    with col1:
        fig_ctnq = criar_big_number_ctnq(ctnq_resultado.custo_total)
        st.plotly_chart(fig_ctnq, width="stretch")

    with col2:
        fig_ise = criar_big_number_ise(
            ise_resultado.ise_valor, ise_resultado.ise_zona, num_profissionais
        )
        st.plotly_chart(fig_ise, width="stretch")

    # Mensagens de alerta
    col1, col2 = st.columns(2)

    with col1:
        if ctnq_resultado.custo_total > 5000:
            st.error(
                f"🚨 CTNQ elevado! Custo de R$ {ctnq_resultado.custo_total:,.2f} em eventos adversos."
            )
        elif ctnq_resultado.custo_total > 1000:
            st.warning("⚠️ CTNQ moderado. Monitorar eventos adversos.")
        else:
            st.success("✅ CTNQ dentro do esperado.")

    with col2:
        st.markdown(
            f"<div class='alerta-{ise_resultado.ise_zona}'>{ise_resultado.ise_mensagem}</div>",
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # =========================================================================
    # SEÇÃO 2: MATRIZ DE RISCO
    # =========================================================================
    st.markdown("### 🎯 Matriz de Risco: Produtividade vs Segurança")

    st.markdown(
        '<div class="executive-note">'
        '"Diretor, este gráfico mostra a trajetória da unidade ao longo do tempo. '
        'O objetivo é sempre estar no quadrante de EXCELÊNCIA (alta produtividade + baixo risco)."'
        "</div>",
        unsafe_allow_html=True,
    )

    # Gerar dados da matriz de risco
    matriz_risco = gerar_matriz_risco(df, periodos_ordenados, num_profissionais)

    # Criar gráfico
    fig_matriz = criar_grafico_matriz_risco(matriz_risco.pontos)
    st.plotly_chart(fig_matriz, width="stretch")

    # Exibir análise
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            label="Quadrante Atual",
            value=matriz_risco.quadrante_atual,
        )

    with col2:
        st.metric(
            label="Tendência",
            value=matriz_risco.tendencia.capitalize(),
        )

    with col3:
        st.info(f"📝 **Recomendação:** {matriz_risco.recomendacao}")

    st.markdown("---")

    # =========================================================================
    # SEÇÃO 3: EVOLUÇÃO DO CUSTO DA NÃO QUALIDADE
    # =========================================================================
    st.markdown("### 💸 Evolução do Custo da Não Qualidade (CTNQ)")

    st.markdown(
        '<div class="executive-note">'
        '"Este indicador traduz eventos adversos em linguagem financeira. '
        'Cada extravasamento ou derramamento tem um custo real para o hospital."'
        "</div>",
        unsafe_allow_html=True,
    )

    # Calcular CTNQ para toda a série
    df_ctnq = calcular_custo_nao_qualidade_serie(df, periodos_ordenados)

    col1, col2 = st.columns([2, 1])

    with col1:
        fig_ctnq_evolucao = criar_grafico_evolucao_ctnq(df_ctnq)
        st.plotly_chart(fig_ctnq_evolucao, width="stretch")

    with col2:
        fig_composicao = criar_grafico_composicao_ctnq(ctnq_resultado)
        st.plotly_chart(fig_composicao, width="stretch")

    # Detalhamento do CTNQ
    with st.expander("📊 Detalhamento do CTNQ"):
        st.markdown(f"""
        | Componente | Quantidade | Custo Unitário | Total |
        |------------|------------|----------------|-------|
        | Extravasamentos | {ctnq_resultado.total_extravasamentos} | R$ {CONFIG_CUSTO_NAO_QUALIDADE.custo_extravasamento:,.2f} | R$ {ctnq_resultado.custo_extravasamentos:,.2f} |
        | Derramamentos | {ctnq_resultado.total_derramamentos} | R$ {CONFIG_CUSTO_NAO_QUALIDADE.custo_derramamento:,.2f} | R$ {ctnq_resultado.custo_derramamentos:,.2f} |
        | Retrabalho | {ctnq_resultado.total_extravasamentos + ctnq_resultado.total_derramamentos} eventos | R$ {CONFIG_CUSTO_NAO_QUALIDADE.horas_retrabalho_por_evento * CONFIG_CUSTO_NAO_QUALIDADE.custo_hora_retrabalho:,.2f}/evento | R$ {ctnq_resultado.custo_retrabalho:,.2f} |
        | Insumos Perdidos | - | - | R$ {ctnq_resultado.custo_insumos_perdidos:,.2f} |
        | **TOTAL** | - | - | **R$ {ctnq_resultado.custo_total:,.2f}** |
        """)

    st.markdown("---")

    # =========================================================================
    # SEÇÃO 4: EVOLUÇÃO DO ÍNDICE DE SOBRECARGA
    # =========================================================================
    st.markdown("### 📊 Evolução do Índice de Sobrecarga da Equipe (ISE)")

    st.markdown(
        '<div class="executive-note">'
        '"O ISE mede a carga de trabalho por profissional. '
        'Valores elevados indicam risco de burnout e aumento de eventos adversos."'
        "</div>",
        unsafe_allow_html=True,
    )

    # Calcular ISE para toda a série
    df_ise = calcular_ise_serie(df, periodos_ordenados, num_profissionais)

    fig_ise_evolucao = criar_grafico_evolucao_ise(df_ise)
    st.plotly_chart(fig_ise_evolucao, width="stretch")

    # Resumo do ISE
    col1, col2, col3 = st.columns(3)

    with col1:
        ise_medio = df_ise["ISE"].mean() if not df_ise.empty else 0
        st.metric(
            label="ISE Médio (Período)",
            value=f"{ise_medio:,.0f}",
        )

    with col2:
        ise_max = df_ise["ISE"].max() if not df_ise.empty else 0
        st.metric(
            label="ISE Máximo",
            value=f"{ise_max:,.0f}",
        )

    with col3:
        periodos_criticos = len(df_ise[df_ise["Zona"] == "vermelho"]) if not df_ise.empty else 0
        st.metric(
            label="Períodos Críticos",
            value=f"{periodos_criticos}",
            delta="Requer atenção" if periodos_criticos > 0 else "Nenhum",
            delta_color="inverse" if periodos_criticos > 0 else "normal",
        )

    # Metodologia
    with st.expander("📚 Entenda a Metodologia"):
        st.markdown("""
        ### Indicadores de Governança Clínica
        
        **1. Custo da Não Qualidade (CTNQ)**
        
        O CTNQ quantifica o impacto financeiro de eventos adversos. Inclui:
        - Custo direto do evento (medicamentos, materiais)
        - Custo de retrabalho (horas adicionais da equipe)
        - Custo de insumos perdidos
        
        **2. Índice de Sobrecarga da Equipe (ISE)**
        
        Fórmula: `ISE = Produção Total / Nº de Profissionais`
        
        Classificação:
        - 🟢 Verde (< 1.500): Carga adequada
        - 🟡 Amarelo (1.500 - 2.500): Atenção necessária
        - 🔴 Vermelho (> 2.500): Sobrecarga crítica
        
        **3. Matriz de Risco**
        
        Correlaciona produtividade (ISE) com segurança (Taxa de Eventos):
        - **EXCELÊNCIA**: Alta produtividade + Baixo risco (meta ideal)
        - **OPORTUNIDADE**: Baixa produtividade + Baixo risco (capacidade ociosa)
        - **INEFICIÊNCIA**: Baixa produtividade + Alto risco (problemas de processo)
        - **PERIGO**: Alta produtividade + Alto risco (ação urgente necessária)
        """)


def renderizar_tab_economica(indicadores, params_unidade, ano_selecionado, mes_selecionado):
    """Tab 8: Análise Econômica e Dimensionamento

    Esta aba traduz indicadores assistenciais em linguagem financeira,
    permitindo que a enfermeira gestora apresente dados de forma
    convincente para a diretoria.
    """
    st.subheader("💰 Análise Econômica e Dimensionamento")

    st.info(
        f"Esta análise traduz seus indicadores de **{mes_selecionado}/{ano_selecionado}** "
        "em linguagem financeira. Configure os parâmetros da equipe na barra lateral."
    )

    # Calcular análise econômica
    economico = calcular_analise_economica(
        pacientes=indicadores.pacientes,
        producao=indicadores.producao,
        eventos_adversos=indicadores.intercorrencias,
        params=params_unidade,
    )

    # Calcular dimensionamento
    dimensionamento = calcular_dimensionamento(
        pacientes=indicadores.pacientes, producao=indicadores.producao, params=params_unidade
    )

    # =========================================================================
    # SEÇÃO 1: CUSTO OPERACIONAL
    # =========================================================================
    st.markdown("### 💵 Custo Operacional da Equipe")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            label="Investimento Mensal",
            value=f"R$ {economico.custo_total_equipe:,.0f}",
            help="Custo total da folha de pagamento da equipe",
        )

    with col2:
        st.metric(
            label="Custo por Paciente",
            value=f"R$ {economico.custo_por_paciente:.2f}",
            help="Quanto custa atender cada paciente",
        )

    with col3:
        st.metric(
            label="Custo por Procedimento",
            value=f"R$ {economico.custo_por_procedimento:.2f}",
            help="Custo médio de cada procedimento",
        )

    st.markdown("---")

    # =========================================================================
    # SEÇÃO 2: PRODUTIVIDADE
    # =========================================================================
    st.markdown("### 📊 Produtividade da Equipe")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            label="Pacientes/Enfermeiro",
            value=f"{economico.pacientes_por_enfermeiro:.0f}",
            help="Média de pacientes atendidos por enfermeiro",
        )

    with col2:
        st.metric(
            label="Pacientes/Técnico",
            value=f"{economico.pacientes_por_tecnico:.0f}",
            help="Média de pacientes atendidos por técnico",
        )

    with col3:
        st.metric(
            label="Procedimentos/Profissional",
            value=f"{economico.procedimentos_por_profissional:.0f}",
            help="Média de procedimentos por profissional",
        )

    st.markdown("---")

    # =========================================================================
    # SEÇÃO 3: IMPACTO FINANCEIRO DA SEGURANÇA
    # =========================================================================
    st.markdown("### 🛡️ Impacto Financeiro da Segurança")

    col1, col2 = st.columns(2)

    with col1:
        # Status da meta
        if economico.dentro_da_meta:
            st.success(f"✅ **DENTRO DA META** ({economico.percentual_meta:.0f}% do limite)")
        else:
            st.error(f"⚠️ **ACIMA DA META** ({economico.percentual_meta:.0f}% do limite)")

        st.markdown(f"""
        | Indicador | Valor |
        |-----------|-------|
        | Eventos registrados | {economico.eventos_registrados} |
        | Meta (benchmark) | {economico.eventos_esperados_meta:.1f} |
        """)

    with col2:
        st.metric(
            label="💸 Custo dos Eventos",
            value=f"R$ {economico.custo_eventos_ocorridos:,.0f}",
            delta="Perda evitável" if economico.custo_eventos_ocorridos > 0 else None,
            delta_color="inverse",
        )

        if economico.economia_eventos_evitados > 0:
            st.metric(
                label="💰 Economia por Prevenção",
                value=f"R$ {economico.economia_eventos_evitados:,.0f}",
                delta="Eventos evitados",
                delta_color="normal",
            )

    st.markdown("---")

    # =========================================================================
    # SEÇÃO 4: DIMENSIONAMENTO
    # =========================================================================
    st.markdown("### 👥 Análise de Dimensionamento")

    # Indicador visual de situação
    if dimensionamento.situacao == "adequado":
        st.success(f"✅ **ADEQUADO** - Cobertura de {dimensionamento.percentual_cobertura:.0f}%")
    elif dimensionamento.situacao == "atencao":
        st.warning(f"🟡 **ATENÇÃO** - Cobertura de {dimensionamento.percentual_cobertura:.0f}%")
    else:
        st.error(f"🔴 **CRÍTICO** - Cobertura de {dimensionamento.percentual_cobertura:.0f}%")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"""
        **Horas de Enfermagem:**
        - Disponíveis: {dimensionamento.horas_disponiveis:.0f}h/mês
        - Necessárias (est.): {dimensionamento.horas_necessarias_estimadas:.0f}h/mês
        - Déficit: {dimensionamento.deficit_horas:.0f}h/mês
        """)

    with col2:
        st.markdown(f"""
        **Profissionais:**
        - Atuais: {dimensionamento.profissionais_atuais}
        - Necessários (est.): {dimensionamento.profissionais_necessarios_estimado}
        - Déficit: {dimensionamento.deficit_profissionais}
        """)

    st.info(f"📋 **Recomendação:** {dimensionamento.recomendacao}")

    st.markdown("---")

    # =========================================================================
    # SEÇÃO 5: SIMULADOR DE ROI
    # =========================================================================
    st.markdown("### 🎯 Simulador de ROI para Contratações")

    st.markdown(
        "Simule o retorno do investimento em novos profissionais. "
        "O cálculo considera a redução esperada de eventos adversos."
    )

    col1, col2 = st.columns(2)

    with col1:
        tipo_prof = st.selectbox(
            "Tipo de Profissional",
            ["tecnico", "enfermeiro"],
            format_func=lambda x: "Técnico de Enfermagem" if x == "tecnico" else "Enfermeiro",
        )

    with col2:
        qtd_simular = st.slider("Quantidade a Contratar", min_value=1, max_value=5, value=1)

    # Calcular simulação
    simulacao = simular_contratacao(
        eventos_atuais=indicadores.intercorrencias,
        producao=indicadores.producao,
        params=params_unidade,
        tipo_profissional=tipo_prof,
        quantidade=qtd_simular,
    )

    # Exibir resultados da simulação
    st.markdown(f"#### Cenário: {simulacao.cenario}")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(label="Investimento Anual", value=f"R$ {simulacao.custo_adicional_anual:,.0f}")

    with col2:
        st.metric(
            label="Economia Projetada/Ano", value=f"R$ {simulacao.economia_eventos_anual:,.0f}"
        )

    with col3:
        roi_color = "normal" if simulacao.roi_anual > 0 else "inverse"
        st.metric(
            label="ROI Anual",
            value=f"{simulacao.roi_anual:.0f}%",
            delta="Positivo" if simulacao.roi_anual > 0 else "Negativo",
            delta_color=roi_color,
        )

    # Recomendação
    if simulacao.roi_anual > 50:
        st.success(simulacao.recomendacao)
    elif simulacao.roi_anual > 0:
        st.info(simulacao.recomendacao)
    elif simulacao.roi_anual > -30:
        st.warning(simulacao.recomendacao)
    else:
        st.error(simulacao.recomendacao)


# =============================================================================
# 5. FUNÇÃO PRINCIPAL
# =============================================================================


def main():
    """Função principal que orquestra todo o fluxo do dashboard.

    VERSÃO 3.0: Suporte a múltiplos arquivos e análise multi-ano.
    """
    configurar_pagina()

    st.title("🏥 Inteligência de Dados - Enfermagem Oncológica")
    st.caption("Versão 4.0 - Governança Clínica")

    uploaded_files, thresholds, params_unidade = renderizar_sidebar()

    if not uploaded_files:
        st.markdown(
            '<div style="text-align:center;padding:50px;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);border-radius:15px;color:white;">'
            "<h2>👋 Bem-vindo ao Sistema de Gestão Onco-HOL v4.0</h2>"
            '<p style="font-size:18px;">Arraste suas planilhas de estatísticas na barra lateral para começar.</p>'
            '<p style="font-size:14px;opacity:0.9;">✨ <strong>Novidade:</strong> Agora você pode carregar múltiplos anos simultaneamente!</p>'
            "</div>",
            unsafe_allow_html=True,
        )

        with st.expander("📖 Como usar este sistema"):
            st.markdown("""
            ### Passo a Passo
            1. **Upload:** Arraste os arquivos Excel (um ou mais anos) na área de upload.
            2. **Seleção:** Escolha o Ano e Mês para análise detalhada.
            3. **Configure:** Informe os dados da equipe em "Parâmetros da Unidade".
            4. **Navegue pelas Abas:** Produção, Risco, Executivo, Previsão, Comparativo, Econômico, Dados, Relatório.
            
            ### Novidades da Versão 4.0
            - 📂 **Multi-Arquivo:** Carregue até 10 arquivos de anos diferentes
            - 📈 **Comparativo Anual:** Compare desempenho entre anos
            - 📊 **Gráficos Evolutivos:** Visualize tendências ao longo dos anos
            - 🔮 **Previsões Robustas:** Modelo usa toda a série histórica
            """)

        # Bloco da Idealizadora - Fernanda da Silva Soares
        st.markdown(
            """
            <div style="
                background: linear-gradient(135deg, #ff6b9d 0%, #c44569 100%);
                padding: 25px;
                border-radius: 15px;
                color: white;
                margin-top: 20px;
                box-shadow: 0 4px 15px rgba(196, 69, 105, 0.3);
            ">
                <h3 style="margin-top:0; text-align:center;">👩‍⚕️ Idealização e Gestão</h3>
                <p style="text-align:center; font-size:16px; margin-bottom:15px;">
                    Este sistema foi idealizado e desenvolvido durante a gestão de
                </p>
                <h2 style="text-align:center; margin:10px 0; color:#fff;">
                    Enfª Fernanda da Silva Soares
                </h2>
                <p style="text-align:center; font-style:italic; margin-bottom:20px;">
                    Gerente de Enfermagem da Unidade de Quimioterapia<br>
                    Hospital Ophir Loyola (HOL)
                </p>
                <hr style="border: 1px solid rgba(255,255,255,0.3); margin: 15px 0;">
                <h4 style="margin-bottom:10px;">🎓 Formação Acadêmica</h4>
                <ul style="margin-left:20px; line-height:1.8;">
                    <li><strong>Graduação:</strong> Licenciatura e Bacharelado em Enfermagem (UFPA)</li>
                    <li><strong>Mestrado:</strong> Enfermagem no Contexto Amazônico - PPGENF/UFPA
                        <br><em style="font-size:13px; opacity:0.9;">Foco em Políticas Públicas de Saúde e o Cuidado de Enfermagem Amazônico</em>
                    </li>
                    <li><strong>Residência:</strong> Enfermagem em Clínica Médica</li>
                </ul>
                <h4 style="margin-bottom:10px; margin-top:15px;">📚 Especializações</h4>
                <ul style="margin-left:20px; line-height:1.8;">
                    <li>Enfermagem em Oncologia (UFPA)</li>
                    <li>Linhas de Cuidados em Enfermagem - Doenças Crônicas Não Transmissíveis (UFSC)</li>
                    <li>Enfermagem em Urgência e Emergência (UFPA)</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Bloco do Responsável Técnico - Elivaldo Carvalho Rocha
        st.markdown(
            """
        <div style="
            background: linear-gradient(135deg, #4169E1 0%, #1E3A8A 100%);
            padding: 25px;
            border-radius: 15px;
            color: white;
            margin-top: 20px;
            box-shadow: 0 4px 15px rgba(65, 105, 225, 0.4);
        ">
            <h3 style="margin-top:0; text-align:center;">👨‍💻 Desenvolvimento e Arquitetura</h3>
            <p style="text-align:center; font-size:16px; margin-bottom:15px;">
                Responsável técnico e arquiteto da solução tecnológica
            </p>
            <h2 style="text-align:center; margin:10px 0; color:#fff;">
                Elivaldo Carvalho Rocha
            </h2>
            <p style="text-align:center; font-style:italic; margin-bottom:20px;">
                Especialista em Dados e Inteligência Operacional
            </p>
            <hr style="border: 1px solid rgba(255,255,255,0.3); margin: 15px 0;">
            <h4 style="margin-bottom:10px;">🎓 Formação Acadêmica</h4>
            <ul style="margin-left:20px; line-height:1.8;">
                <li><strong>Mestrado:</strong> Gestão de Risco e Desastre na Amazônia (PPGGRD/UFPA)</li>
                <li><strong>Graduação:</strong> Bacharel em Meteorologia (UFPA)</li>
                <li><strong>Graduando:</strong> Análise e Desenvolvimento de Sistemas</li>
            </ul>
            <h4 style="margin-bottom:10px; margin-top:15px;">🛠️ Especializações e Expertise</h4>
            <ul style="margin-left:20px; line-height:1.8;">
                <li>Ciência de Dados Geográficos e Geotecnologias</li>
                <li>MBA em Georreferenciamento e Agrometeorologia</li>
                <li>Desenvolvimento em Python, R e Soluções Web Interativas</li>
            </ul>
        </div>
        """,
            unsafe_allow_html=True,
        )

        return

    # Processar múltiplos arquivos
    with st.spinner("Processando dados de múltiplos anos..."):
        try:
            df = process_hospital_data_multi(uploaded_files)
        except Exception as e:
            st.error(f"❌ Erro ao processar arquivos: {str(e)}")
            return

    # Obter anos disponíveis
    anos_disponiveis = obter_anos_disponiveis(df)

    if not anos_disponiveis:
        st.error("❌ Nenhum ano válido encontrado nos arquivos. Verifique o formato das planilhas.")
        return

    # Seletores de período
    ano_selecionado, mes_selecionado, meses_disponiveis = renderizar_seletor_periodo(
        df, anos_disponiveis
    )

    if not meses_disponiveis:
        st.error(f"❌ Nenhum mês válido encontrado para o ano {ano_selecionado}.")
        return

    # Filtrar dados para o período selecionado
    df_mes = filtrar_por_periodo(df, ano_selecionado, mes_selecionado)

    # Obter períodos ordenados para gráficos
    periodos_ordenados = obter_periodos_ordenados(df)

    # Calcular indicadores para o período selecionado
    indicadores = calcular_indicadores_mes_multi_ano(
        df, ano_selecionado, mes_selecionado, meses_disponiveis
    )
    alerta = avaliar_alerta_seguranca(
        indicadores.taxa_eventos_1k, thresholds.taxa_eventos_alerta, thresholds.taxa_eventos_critico
    )

    # Renderizar KPIs
    renderizar_kpis(indicadores, alerta, ano_selecionado, mes_selecionado)
    st.markdown("---")

    # Definir abas (VERSÃO 4.0: Nova aba Governança Clínica)
    tab_names = [
        "📊 Produção",
        "🛡️ Risco",
        "📈 Executivo",
        "🔮 Previsão",
        "📉 Comparativo",
        "🏛️ Governança",  # NOVA v4.0
        "💰 Econômico",
        "📋 Dados",
        "📝 Relatório",
    ]

    tabs = st.tabs(tab_names)

    with tabs[0]:
        renderizar_tab_producao(df_mes)

    with tabs[1]:
        renderizar_tab_risco(df_mes, indicadores, alerta)

    with tabs[2]:
        renderizar_tab_executivo(df, periodos_ordenados, thresholds, anos_disponiveis)

    with tabs[3]:
        renderizar_tab_previsao(df, periodos_ordenados)

    with tabs[4]:
        renderizar_tab_comparativo_anual(df, anos_disponiveis)

    with tabs[5]:  # NOVA ABA v4.0
        renderizar_tab_governanca(
            df, periodos_ordenados, params_unidade, ano_selecionado, mes_selecionado
        )

    with tabs[6]:
        renderizar_tab_economica(indicadores, params_unidade, ano_selecionado, mes_selecionado)

    with tabs[7]:
        renderizar_tab_dados_brutos(df, df_mes, ano_selecionado, mes_selecionado)

    with tabs[8]:
        renderizar_tab_relatorio(ano_selecionado, mes_selecionado, indicadores, alerta)


if __name__ == "__main__":
    main()
