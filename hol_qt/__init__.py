"""
================================================================================
PACOTE HOL_QT - GESTÃO ONCO-HOL
================================================================================

Módulos disponíveis:
    - config: Configurações e constantes centralizadas
    - data_utils: ETL e processamento de dados
    - analytics: Análises estatísticas e previsões
    - visualizations: Gráficos e elementos visuais
    - reports: Geração de relatórios PDF
    - economics: Análise econômica e dimensionamento

VERSÃO 4.0 - GOVERNANÇA CLÍNICA:
    - Suporte a múltiplos arquivos simultâneos
    - Extração automática de ano
    - Análise temporal evolutiva
    - Gráficos comparativos anuais
    - Matriz de Risco (Produtividade vs Segurança)
    - Custo da Não Qualidade (CTNQ)
    - Índice de Sobrecarga da Equipe (ISE)

Autor: Equipe de Informática em Saúde - HOL
Versão: 4.0.0
================================================================================
"""

from .config import (
    MESES_ORDENADOS,
    MESES_PARA_NUMERO,
    THRESHOLDS_PADRAO,
    CONFIG_PREVISAO,
    PALETA,
    ThresholdsSeguranca,
    # NOVO v4.0: Configurações de Governança Clínica
    CONFIG_CUSTO_NAO_QUALIDADE,
    CONFIG_INDICE_SOBRECARGA,
    CONFIG_MATRIZ_RISCO,
    ConfigCustoNaoQualidade,
    ConfigIndiceSobrecarga,
    ConfigMatrizRisco,
    REGEX_EXTRAVASAMENTO,
    REGEX_DERRAMAMENTO,
)

from .data_utils import (
    process_hospital_data,
    process_hospital_data_multi,
    obter_anos_disponiveis,
    obter_periodos_ordenados,
    filtrar_por_ano,
    filtrar_por_periodo,
    obter_meses_disponiveis_por_ano,
)

from .analytics import (
    calcular_indicadores_mes,
    calcular_indicadores_mes_multi_ano,
    prever_tendencia_pacientes,
    avaliar_alerta_seguranca,
    construir_dataframe_executivo,
    construir_dataframe_executivo_multi_ano,
    IndicadoresMes,
    ResultadoPrevisao,
    AlertaSeguranca,
    # NOVO v4.0: Funções de Governança Clínica
    calcular_custo_nao_qualidade,
    calcular_custo_nao_qualidade_serie,
    calcular_indice_sobrecarga,
    calcular_ise_serie,
    gerar_matriz_risco,
    classificar_quadrante,
    ResultadoCustoNaoQualidade,
    ResultadoIndiceSobrecarga,
    PontoMatrizRisco,
    ResultadoMatrizRisco,
)

from .visualizations import (
    aplicar_estilo_padrao,
    criar_grafico_sessoes_via_acesso,
    criar_grafico_carga_trabalho,
    criar_grafico_top_atividades,
    criar_grafico_producao_vs_demanda,
    criar_grafico_complexidade_vs_seguranca,
    criar_grafico_intensidade_vs_insumos,
    criar_grafico_previsao,
    criar_grafico_comparativo_anual,
    criar_grafico_evolucao_multi_ano,
    # NOVO v4.0: Gráficos de Governança Clínica
    criar_grafico_matriz_risco,
    criar_grafico_evolucao_ctnq,
    criar_grafico_evolucao_ise,
    criar_big_number_ctnq,
    criar_big_number_ise,
    criar_grafico_composicao_ctnq,
)

from .reports import (
    gerar_pdf_gestao,
    gerar_parecer_automatico,
)

__version__ = "4.0.0"
__all__ = [
    # Configurações
    "MESES_ORDENADOS",
    "MESES_PARA_NUMERO",
    "THRESHOLDS_PADRAO",
    "CONFIG_PREVISAO",
    "PALETA",
    "ThresholdsSeguranca",
    # NOVO v4.0: Configurações de Governança
    "CONFIG_CUSTO_NAO_QUALIDADE",
    "CONFIG_INDICE_SOBRECARGA",
    "CONFIG_MATRIZ_RISCO",
    "ConfigCustoNaoQualidade",
    "ConfigIndiceSobrecarga",
    "ConfigMatrizRisco",
    "REGEX_EXTRAVASAMENTO",
    "REGEX_DERRAMAMENTO",
    
    # ETL (v3.0: Multi-Arquivo)
    "process_hospital_data",
    "process_hospital_data_multi",
    "obter_anos_disponiveis",
    "obter_periodos_ordenados",
    "filtrar_por_ano",
    "filtrar_por_periodo",
    "obter_meses_disponiveis_por_ano",
    
    # Analytics (v4.0: Governança Clínica)
    "calcular_indicadores_mes",
    "calcular_indicadores_mes_multi_ano",
    "prever_tendencia_pacientes",
    "avaliar_alerta_seguranca",
    "construir_dataframe_executivo",
    "construir_dataframe_executivo_multi_ano",
    "IndicadoresMes",
    "ResultadoPrevisao",
    "AlertaSeguranca",
    # NOVO v4.0
    "calcular_custo_nao_qualidade",
    "calcular_custo_nao_qualidade_serie",
    "calcular_indice_sobrecarga",
    "calcular_ise_serie",
    "gerar_matriz_risco",
    "classificar_quadrante",
    "ResultadoCustoNaoQualidade",
    "ResultadoIndiceSobrecarga",
    "PontoMatrizRisco",
    "ResultadoMatrizRisco",
    
    # Visualizações (v4.0: Gráficos de Governança)
    "aplicar_estilo_padrao",
    "criar_grafico_sessoes_via_acesso",
    "criar_grafico_carga_trabalho",
    "criar_grafico_top_atividades",
    "criar_grafico_producao_vs_demanda",
    "criar_grafico_complexidade_vs_seguranca",
    "criar_grafico_intensidade_vs_insumos",
    "criar_grafico_previsao",
    "criar_grafico_comparativo_anual",
    "criar_grafico_evolucao_multi_ano",
    # NOVO v4.0
    "criar_grafico_matriz_risco",
    "criar_grafico_evolucao_ctnq",
    "criar_grafico_evolucao_ise",
    "criar_big_number_ctnq",
    "criar_big_number_ise",
    "criar_grafico_composicao_ctnq",
    
    # Relatórios
    "gerar_pdf_gestao",
    "gerar_parecer_automatico",
]
