"""================================================================================
MÓDULO DE ANÁLISE ESTATÍSTICA E FORECASTING - GESTÃO ONCO-HOL
================================================================================

Propósito:
    Implementa modelos estatísticos para análise de tendências e previsão
    de demanda assistencial.

Conceitos Estatísticos Implementados:

    1. REGRESSÃO LINEAR SIMPLES (OLS - Ordinary Least Squares)
       =========================================================
       Analogia: Imagine que você está observando uma formiga subindo uma
       rampa. A regressão linear é como colocar uma régua ao longo do
       caminho da formiga para prever onde ela estará daqui a 3 passos.

       Fórmula: y = mx + b
       - y: valor previsto (ex: pacientes no mês futuro)
       - m: inclinação (taxa de crescimento mensal)
       - x: posição no tempo (número do mês)
       - b: intercepto (valor base)

       O método dos Mínimos Quadrados encontra a reta que minimiza a soma
       dos erros ao quadrado (distância entre pontos reais e a reta).

    2. TAXA DE EVENTOS POR 1.000 (NORMALIZAÇÃO)
       ==========================================
       Analogia: Como calcular "quilômetros por litro" em vez de "litros
       gastos" - permite comparar períodos com volumes diferentes.

       Fórmula: (eventos / procedimentos) × 1000

       Isso normaliza intercorrências pelo volume de trabalho, permitindo
       comparar meses com 500 procedimentos vs meses com 2000.

    3. MONTH-OVER-MONTH (MoM) - VARIAÇÃO PERCENTUAL
       ==============================================
       Analogia: Como comparar sua conta de luz este mês com a do mês
       passado para ver se aumentou ou diminuiu.

       Fórmula: ((valor_atual - valor_anterior) / valor_anterior) × 100

VERSÃO 4.0 - GOVERNANÇA CLÍNICA:
    - Cálculo de MoM entre anos (DEZ de um ano vs JAN do próximo)
    - Previsão usando série histórica completa
    - Custo da Não Qualidade (CTNQ)
    - Índice de Sobrecarga da Equipe (ISE)
    - Matriz de Risco (Produtividade vs Segurança)

Autor: Equipe de Informática em Saúde - HOL
Versão: 4.0.0
================================================================================
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

from .config import (
    # NOVO v4.0: Imports para Governança Clínica
    CONFIG_CUSTO_NAO_QUALIDADE,
    CONFIG_INDICE_SOBRECARGA,
    CONFIG_MATRIZ_RISCO,
    CONFIG_PREVISAO,
    MESES_ORDENADOS,
    REGEX_AMBULATORIAL,
    REGEX_DERRAMAMENTO,
    REGEX_EVENTOS_ADVERSOS,
    REGEX_EXTRAVASAMENTO,
    REGEX_PRIMEIRA_VEZ,
    REGEX_PUNCOES,
    THRESHOLDS_PADRAO,
    # Classes de configuração (para type hints)
    ConfigCustoNaoQualidade,
    ConfigIndiceSobrecarga,
    ConfigMatrizRisco,
)

# =============================================================================
# ESTRUTURAS DE DADOS PARA RESULTADOS
# =============================================================================


@dataclass
class ResultadoPrevisao:
    """Estrutura para armazenar resultados da análise de tendência.

    Atributos:
        meses_futuros: Lista de nomes dos meses projetados.
        valores_previstos: Lista de valores previstos.
        coeficiente_angular: Inclinação da reta (taxa de crescimento).
        intercepto: Valor base da regressão.
        r_quadrado: Coeficiente de determinação (qualidade do ajuste).
        tendencia: String descritiva ("crescente", "estável", "decrescente").
    """

    meses_futuros: List[str]
    valores_previstos: List[float]
    coeficiente_angular: float
    intercepto: float
    r_quadrado: float
    tendencia: str


@dataclass
class IndicadoresMes:
    """Estrutura para indicadores calculados de um mês específico."""

    producao: int
    pacientes: int
    pacientes_novos: int
    intercorrencias: int
    puncoes: int
    complexidade_mom: float
    taxa_eventos_1k: float
    intensidade: float  # Ações por paciente


@dataclass
class AlertaSeguranca:
    """Estrutura para alertas de segurança assistencial."""

    nivel: str  # "verde", "amarelo", "vermelho"
    mensagem: str
    taxa_atual: float
    threshold_ultrapassado: Optional[float]


# =============================================================================
# ESTRUTURAS DE DADOS PARA GOVERNANÇA CLÍNICA (NOVO v4.0)
# =============================================================================


@dataclass
class ResultadoCustoNaoQualidade:
    """Estrutura para armazenar resultados do cálculo de Custo da Não Qualidade.

    VERSÃO 4.0: Indicador estratégico para Governança Clínica.

    Analogia:
        Como um "extrato bancário de prejuízos" - mostra exatamente quanto
        a unidade perdeu com eventos adversos e ineficiências.

    Atributos:
        total_extravasamentos: Quantidade de eventos de extravasamento.
        total_derramamentos: Quantidade de eventos de derramamento.
        custo_extravasamentos: Valor total gasto com extravasamentos.
        custo_derramamentos: Valor total gasto com derramamentos.
        custo_retrabalho: Valor estimado de horas de retrabalho.
        custo_insumos_perdidos: Valor de materiais descartados.
        custo_total: Soma de todos os custos (CTNQ).
        percentual_sobre_producao: CTNQ como % do valor da produção.
    """

    total_extravasamentos: int
    total_derramamentos: int
    custo_extravasamentos: float
    custo_derramamentos: float
    custo_retrabalho: float
    custo_insumos_perdidos: float
    custo_total: float
    percentual_sobre_producao: float


@dataclass
class ResultadoIndiceSobrecarga:
    """Estrutura para armazenar resultado do Índice de Sobrecarga da Equipe (ISE).

    VERSÃO 4.0: Indicador de dimensionamento para Governança.

    Analogia:
        Como o "velocímetro" de um carro - mostra se a equipe está operando
        em velocidade segura ou se está "acelerando demais" e correndo risco.

    Atributos:
        producao_total: Volume total de procedimentos no período.
        num_profissionais: Número de profissionais na equipe.
        ise_valor: Índice calculado (produção / profissionais).
        ise_zona: Classificação ("verde", "amarelo", "vermelho").
        ise_mensagem: Descrição textual da situação.
        variacao_periodo_anterior: Variação % em relação ao período anterior.
    """

    producao_total: int
    num_profissionais: int
    ise_valor: float
    ise_zona: str
    ise_mensagem: str
    variacao_periodo_anterior: float


@dataclass
class PontoMatrizRisco:
    """Estrutura para um ponto no gráfico de Matriz de Risco.

    VERSÃO 4.0: Cada ponto representa um período (mês/ano).

    Atributos:
        periodo: Identificador do período (ex: "JAN/24").
        ise: Índice de Sobrecarga da Equipe (eixo X).
        taxa_eventos: Taxa de eventos adversos por 1000 (eixo Y).
        quadrante: Classificação do quadrante.
        producao: Volume de produção (para tamanho do ponto).
    """

    periodo: str
    ise: float
    taxa_eventos: float
    quadrante: str
    producao: int


@dataclass
class ResultadoMatrizRisco:
    """Estrutura consolidada para a Matriz de Risco.

    VERSÃO 4.0: Análise completa de Produtividade vs Segurança.

    Atributos:
        pontos: Lista de pontos para o gráfico de dispersão.
        quadrante_atual: Quadrante do período mais recente.
        tendencia: Direção da evolução ("melhorando", "piorando", "estável").
        recomendacao: Texto de recomendação baseado na análise.
    """

    pontos: List[PontoMatrizRisco]
    quadrante_atual: str
    tendencia: str
    recomendacao: str


# =============================================================================
# FUNÇÕES DE CÁLCULO DE INDICADORES
# =============================================================================


def calcular_indicadores_mes(
    df: pd.DataFrame, mes: str, meses_ordenados: List[str]
) -> IndicadoresMes:
    """Calcula todos os indicadores para um mês específico.

    Analogia:
        Como um "check-up mensal" do setor - coleta todos os sinais vitais
        (indicadores) de uma vez para análise integrada.

    Args:
        df: DataFrame completo com todos os meses.
        mes: Mês a ser analisado (ex: "JAN.").
        meses_ordenados: Lista de meses disponíveis no DataFrame.

    Returns:
        IndicadoresMes com todos os valores calculados.

    """
    df_mes = df[df["Mes"] == mes]

    # Produção total (soma de procedimentos da equipe)
    producao = df_mes[df_mes["Subgrupo"] == "Produção"]["Quantidade"].sum()

    # Pacientes ambulatoriais
    df_estatisticas = df_mes[df_mes["Subgrupo"] == "Estatísticas Gerais"]
    pacientes = df_estatisticas[
        df_estatisticas["Procedimento_Original"].str.contains(REGEX_AMBULATORIAL, na=False)
    ]["Quantidade"].sum()

    # Fallback se não encontrar ambulatorial
    if pacientes == 0:
        pacientes = df_estatisticas["Quantidade"].max() if not df_estatisticas.empty else 1

    # Pacientes novos
    pacientes_novos = df_mes[
        df_mes["Procedimento_Original"].str.contains(REGEX_PRIMEIRA_VEZ, na=False)
    ]["Quantidade"].sum()

    # Intercorrências (eventos adversos)
    intercorrencias = df_mes[
        df_mes["Procedimento_Original"].str.contains(REGEX_EVENTOS_ADVERSOS, na=False)
    ]["Quantidade"].sum()

    # Punções
    puncoes = df_mes[df_mes["Procedimento_Original"].str.contains(REGEX_PUNCOES, na=False)][
        "Quantidade"
    ].sum()

    # Complexidade MoM (variação em relação ao mês anterior)
    complexidade_mom = 0.0
    if mes in meses_ordenados:
        idx_mes = meses_ordenados.index(mes)
        if idx_mes > 0:
            mes_anterior = meses_ordenados[idx_mes - 1]
            producao_anterior = df[(df["Mes"] == mes_anterior) & (df["Subgrupo"] == "Produção")][
                "Quantidade"
            ].sum()
            if producao_anterior > 0:
                complexidade_mom = ((producao - producao_anterior) / producao_anterior) * 100

    # Taxa de eventos por 1.000 procedimentos
    taxa_eventos_1k = (intercorrencias / producao * 1000) if producao > 0 else 0

    # Intensidade (ações por paciente)
    intensidade = producao / pacientes if pacientes > 0 else 0

    return IndicadoresMes(
        producao=int(producao),
        pacientes=int(pacientes),
        pacientes_novos=int(pacientes_novos),
        intercorrencias=int(intercorrencias),
        puncoes=int(puncoes),
        complexidade_mom=complexidade_mom,
        taxa_eventos_1k=taxa_eventos_1k,
        intensidade=intensidade,
    )


def calcular_indicadores_mes_multi_ano(
    df: pd.DataFrame, ano: int, mes: str, meses_ordenados: List[str]
) -> IndicadoresMes:
    """Calcula indicadores para um mês específico em um ano específico.

    VERSÃO 3.0: Suporte a múltiplos anos com cálculo de MoM entre anos.

    Analogia:
        Como um "check-up mensal" que também considera o histórico do
        ano anterior - se for JAN/2024, compara com DEZ/2023.

    Args:
        df: DataFrame completo com todos os anos.
        ano: Ano de referência.
        mes: Mês a ser analisado (ex: "JAN.").
        meses_ordenados: Lista de meses disponíveis para o ano.

    Returns:
        IndicadoresMes com todos os valores calculados.

    """
    # Filtrar pelo ano e mês
    if "Ano" in df.columns:
        df_mes = df[(df["Ano"] == ano) & (df["Mes"] == mes)]
    else:
        df_mes = df[df["Mes"] == mes]

    # Produção total
    producao = df_mes[df_mes["Subgrupo"] == "Produção"]["Quantidade"].sum()

    # Pacientes ambulatoriais
    df_estatisticas = df_mes[df_mes["Subgrupo"] == "Estatísticas Gerais"]
    pacientes = df_estatisticas[
        df_estatisticas["Procedimento_Original"].str.contains(REGEX_AMBULATORIAL, na=False)
    ]["Quantidade"].sum()

    if pacientes == 0:
        pacientes = df_estatisticas["Quantidade"].max() if not df_estatisticas.empty else 1

    # Pacientes novos
    pacientes_novos = df_mes[
        df_mes["Procedimento_Original"].str.contains(REGEX_PRIMEIRA_VEZ, na=False)
    ]["Quantidade"].sum()

    # Intercorrências
    intercorrencias = df_mes[
        df_mes["Procedimento_Original"].str.contains(REGEX_EVENTOS_ADVERSOS, na=False)
    ]["Quantidade"].sum()

    # Punções
    puncoes = df_mes[df_mes["Procedimento_Original"].str.contains(REGEX_PUNCOES, na=False)][
        "Quantidade"
    ].sum()

    # VERSÃO 3.0: Complexidade MoM com suporte a transição de ano
    complexidade_mom = calcular_complexidade_mom_multi_ano(df, ano, mes, meses_ordenados)

    # Taxa de eventos
    taxa_eventos_1k = (intercorrencias / producao * 1000) if producao > 0 else 0

    # Intensidade
    intensidade = producao / pacientes if pacientes > 0 else 0

    return IndicadoresMes(
        producao=int(producao),
        pacientes=int(pacientes),
        pacientes_novos=int(pacientes_novos),
        intercorrencias=int(intercorrencias),
        puncoes=int(puncoes),
        complexidade_mom=complexidade_mom,
        taxa_eventos_1k=taxa_eventos_1k,
        intensidade=intensidade,
    )


def calcular_complexidade_mom_multi_ano(
    df: pd.DataFrame, ano: int, mes: str, meses_ordenados: List[str]
) -> float:
    """Calcula a variação MoM considerando transição entre anos.

    VERSÃO 3.0: Se for JAN de um ano, compara com DEZ do ano anterior.

    Analogia:
        Como calcular a variação da conta de luz de janeiro comparando
        com dezembro do ano anterior, não com janeiro do ano anterior.

    Args:
        df: DataFrame completo.
        ano: Ano de referência.
        mes: Mês atual.
        meses_ordenados: Lista de meses disponíveis.

    Returns:
        Variação percentual MoM.

    """
    if "Ano" not in df.columns:
        # Fallback para versão sem ano
        return 0.0

    # Produção do mês atual
    producao_atual = df[(df["Ano"] == ano) & (df["Mes"] == mes) & (df["Subgrupo"] == "Produção")][
        "Quantidade"
    ].sum()

    # Determinar mês e ano anterior
    idx_mes = MESES_ORDENADOS.index(mes) if mes in MESES_ORDENADOS else -1

    if idx_mes == 0:  # Janeiro
        # Comparar com dezembro do ano anterior
        mes_anterior = "DEZ."
        ano_anterior = ano - 1
    elif idx_mes > 0:
        # Comparar com mês anterior do mesmo ano
        mes_anterior = MESES_ORDENADOS[idx_mes - 1]
        ano_anterior = ano
    else:
        return 0.0

    # Produção do mês anterior
    producao_anterior = df[
        (df["Ano"] == ano_anterior) & (df["Mes"] == mes_anterior) & (df["Subgrupo"] == "Produção")
    ]["Quantidade"].sum()

    if producao_anterior > 0:
        return ((producao_atual - producao_anterior) / producao_anterior) * 100

    return 0.0


# =============================================================================
# REGRESSÃO LINEAR E FORECASTING
# =============================================================================


def calcular_regressao_linear(x: np.ndarray, y: np.ndarray) -> Tuple[float, float, float]:
    """Implementa regressão linear por Mínimos Quadrados Ordinários (OLS).

    Analogia Detalhada:
        Imagine que você tem vários pontos espalhados em um gráfico
        (meses vs pacientes). A regressão linear é como esticar um
        elástico entre esses pontos - o elástico naturalmente se posiciona
        na linha que minimiza a "tensão" (distância) de todos os pontos.

    Fórmulas Implementadas:
        m (coeficiente angular) = Σ[(xi - x̄)(yi - ȳ)] / Σ[(xi - x̄)²]
        b (intercepto) = ȳ - m × x̄

        R² = 1 - (SS_res / SS_tot)
        Onde:
            SS_res = Σ(yi - ŷi)²  (soma dos resíduos ao quadrado)
            SS_tot = Σ(yi - ȳ)²  (soma total ao quadrado)

    Args:
        x: Array de valores independentes (ex: índices dos meses).
        y: Array de valores dependentes (ex: número de pacientes).

    Returns:
        Tupla (coeficiente_angular, intercepto, r_quadrado).

    Nota sobre R²:
        - R² = 1.0: Ajuste perfeito (todos os pontos na reta)
        - R² = 0.0: Modelo não explica nenhuma variação
        - R² > 0.7: Geralmente considerado bom ajuste para dados reais

    """
    n = len(x)

    if n < 2:
        return 0.0, float(y[0]) if n == 1 else 0.0, 0.0

    # Médias
    x_media = np.mean(x)
    y_media = np.mean(y)

    # Cálculo do coeficiente angular (m)
    numerador = np.sum((x - x_media) * (y - y_media))
    denominador = np.sum((x - x_media) ** 2)

    if denominador == 0:
        return 0.0, y_media, 0.0

    m = numerador / denominador

    # Cálculo do intercepto (b)
    b = y_media - m * x_media

    # Cálculo do R² (coeficiente de determinação)
    y_previsto = m * x + b
    ss_res = np.sum((y - y_previsto) ** 2)  # Soma dos resíduos
    ss_tot = np.sum((y - y_media) ** 2)  # Soma total

    r_quadrado = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0.0

    return m, b, r_quadrado


def prever_tendencia_pacientes(
    df: pd.DataFrame,
    periodos_historico: List[str],
    meses_projecao: int = CONFIG_PREVISAO.meses_projecao,
) -> Optional[ResultadoPrevisao]:
    """Prevê o volume de pacientes para os próximos meses usando regressão linear.

    VERSÃO 3.0: Usa toda a série histórica multi-ano para previsões mais robustas.

    Analogia:
        Como um navegador GPS que traça sua rota futura baseado na direção
        e velocidade atuais. Se você está subindo uma rampa (tendência
        crescente), o GPS projeta que continuará subindo.

    Limitações do Modelo:
        - Assume que a tendência passada continuará (pode não capturar
          mudanças bruscas como surtos ou feriados).
        - Funciona melhor com dados históricos consistentes (>3 meses).
        - Não considera sazonalidade (ex: mais pacientes no inverno).

    Args:
        df: DataFrame com dados históricos.
        periodos_historico: Lista de períodos disponíveis (Mês/Ano ou Mês).
        meses_projecao: Quantos meses à frente projetar (padrão: 3).

    Returns:
        ResultadoPrevisao com valores projetados, ou None se dados insuficientes.

    """
    if len(periodos_historico) < CONFIG_PREVISAO.meses_minimos_historico:
        return None

    # Coletar dados históricos de pacientes
    dados_pacientes = []

    # Verificar se é formato multi-ano (Periodo) ou simples (Mes)
    usa_periodo = "Periodo" in df.columns

    for periodo in periodos_historico:
        if usa_periodo:
            df_periodo = df[df["Periodo"] == periodo]
        else:
            df_periodo = df[df["Mes"] == periodo]

        df_estatisticas = df_periodo[df_periodo["Subgrupo"] == "Estatísticas Gerais"]

        pacientes = df_estatisticas[
            df_estatisticas["Procedimento_Original"].str.contains(REGEX_AMBULATORIAL, na=False)
        ]["Quantidade"].sum()

        if pacientes == 0:
            pacientes = df_estatisticas["Quantidade"].max() if not df_estatisticas.empty else 0

        dados_pacientes.append(pacientes)

    # Preparar arrays para regressão
    x = np.arange(1, len(dados_pacientes) + 1, dtype=float)
    y = np.array(dados_pacientes, dtype=float)

    # Calcular regressão
    m, b, r2 = calcular_regressao_linear(x, y)

    # Gerar previsões para meses futuros
    ultimo_indice = len(dados_pacientes)
    meses_futuros = []
    valores_previstos = []

    for i in range(1, meses_projecao + 1):
        indice_futuro = ultimo_indice + i
        valor_previsto = max(0, m * indice_futuro + b)  # Não pode ser negativo
        valores_previstos.append(round(valor_previsto))

        # Calcular nome do período futuro
        ultimo_periodo = periodos_historico[-1]

        if usa_periodo and "/" in ultimo_periodo:
            # Formato Mês/Ano (ex: JAN/24)
            partes = ultimo_periodo.split("/")
            mes_str = partes[0]
            ano_str = partes[1]

            # Encontrar índice do mês
            mes_idx = next(
                (
                    j
                    for j, m in enumerate(MESES_ORDENADOS)
                    if m.replace(".", "").startswith(mes_str)
                ),
                0,
            )

            # Calcular próximo mês/ano
            novo_mes_idx = (mes_idx + i) % 12
            anos_adicionar = (mes_idx + i) // 12
            novo_ano = int(ano_str) + anos_adicionar

            novo_mes = MESES_ORDENADOS[novo_mes_idx].replace(".", "")
            meses_futuros.append(f"{novo_mes}/{novo_ano:02d}")
        else:
            # Formato simples (apenas mês)
            idx_ultimo = (
                MESES_ORDENADOS.index(ultimo_periodo) if ultimo_periodo in MESES_ORDENADOS else 0
            )
            idx_futuro = (idx_ultimo + i) % 12
            meses_futuros.append(MESES_ORDENADOS[idx_futuro])

    # Determinar tendência
    if m > 5:
        tendencia = "crescente"
    elif m < -5:
        tendencia = "decrescente"
    else:
        tendencia = "estável"

    return ResultadoPrevisao(
        meses_futuros=meses_futuros,
        valores_previstos=valores_previstos,
        coeficiente_angular=m,
        intercepto=b,
        r_quadrado=r2,
        tendencia=tendencia,
    )


# =============================================================================
# SISTEMA DE ALERTAS DE SEGURANÇA
# =============================================================================


def avaliar_alerta_seguranca(
    taxa_eventos_1k: float,
    threshold_alerta: float = THRESHOLDS_PADRAO.taxa_eventos_alerta,
    threshold_critico: float = THRESHOLDS_PADRAO.taxa_eventos_critico,
) -> AlertaSeguranca:
    """Avalia o nível de alerta baseado na taxa de eventos adversos.

    Analogia:
        Como um semáforo de trânsito para a segurança do setor:
        - Verde: Tráfego fluindo bem (taxa baixa, tudo ok)
        - Amarelo: Atenção necessária (taxa elevando)
        - Vermelho: Pare e avalie (taxa crítica)

    Níveis de Alerta:
        VERDE (taxa < 2.0/1000):
            Operação dentro dos padrões. Manter monitoramento.

        AMARELO (2.0 ≤ taxa < 5.0/1000):
            Atenção requerida. Revisar protocolos e dimensionamento.

        VERMELHO (taxa ≥ 5.0/1000):
            Situação crítica. Ação imediata necessária.

    Args:
        taxa_eventos_1k: Taxa de eventos por 1.000 procedimentos.
        threshold_alerta: Limite para alerta amarelo.
        threshold_critico: Limite para alerta vermelho.

    Returns:
        AlertaSeguranca com nível, mensagem e detalhes.

    """
    if taxa_eventos_1k >= threshold_critico:
        return AlertaSeguranca(
            nivel="vermelho",
            mensagem=f"🔴 ALERTA CRÍTICO: Taxa de {taxa_eventos_1k:.2f} eventos/1000 procedimentos "
            f"ultrapassou o limite de {threshold_critico}. Ação imediata necessária.",
            taxa_atual=taxa_eventos_1k,
            threshold_ultrapassado=threshold_critico,
        )

    elif taxa_eventos_1k >= threshold_alerta:
        return AlertaSeguranca(
            nivel="amarelo",
            mensagem=f"🟡 ATENÇÃO: Taxa de {taxa_eventos_1k:.2f} eventos/1000 procedimentos "
            f"está elevada. Monitorar dimensionamento da equipe.",
            taxa_atual=taxa_eventos_1k,
            threshold_ultrapassado=threshold_alerta,
        )

    else:
        return AlertaSeguranca(
            nivel="verde",
            mensagem=f"🟢 Seguro: Taxa de {taxa_eventos_1k:.2f} eventos/1000 procedimentos "
            "está dentro dos padrões aceitáveis.",
            taxa_atual=taxa_eventos_1k,
            threshold_ultrapassado=None,
        )


# =============================================================================
# FUNÇÕES PARA CONSTRUÇÃO DE DATAFRAME EXECUTIVO
# =============================================================================


def construir_dataframe_executivo(df: pd.DataFrame, meses_disponiveis: List[str]) -> pd.DataFrame:
    """Constrói DataFrame consolidado para visualização executiva.

    Agrega todos os indicadores mensais em uma única tabela,
    pronta para gráficos de tendência.

    Args:
        df: DataFrame com dados processados.
        meses_disponiveis: Lista de meses presentes no DataFrame.

    Returns:
        DataFrame com colunas: Mes, Trabalho, Pacientes, Complexidade,
        Taxa_Eventos, Intensidade, Insumos.

    """
    registros = []

    for mes in meses_disponiveis:
        indicadores = calcular_indicadores_mes(df, mes, meses_disponiveis)

        registros.append(
            {
                "Mes": mes,
                "Trabalho": indicadores.producao,
                "Pacientes": indicadores.pacientes,
                "Complexidade": indicadores.complexidade_mom,
                "Taxa_Eventos": indicadores.taxa_eventos_1k,
                "Intensidade": indicadores.intensidade,
                "Insumos": int(indicadores.puncoes * CONFIG_PREVISAO.margem_seguranca_insumos),
            }
        )

    df_exec = pd.DataFrame(registros)

    # Ordenar por sequência correta de meses
    df_exec["Mes"] = pd.Categorical(df_exec["Mes"], categories=MESES_ORDENADOS, ordered=True)
    df_exec = df_exec.sort_values("Mes")

    return df_exec


def construir_dataframe_executivo_multi_ano(
    df: pd.DataFrame, periodos_ordenados: List[str]
) -> pd.DataFrame:
    """Constrói DataFrame executivo consolidando múltiplos anos.

    VERSÃO 3.0: Suporte a séries temporais multi-ano.

    Analogia:
        Como criar um "livro-caixa" que consolida todos os meses de
        todos os anos em ordem cronológica, permitindo visualizar
        a evolução histórica completa.

    Args:
        df: DataFrame com dados processados (contendo coluna 'Ano').
        periodos_ordenados: Lista de períodos em ordem cronológica (ex: ["JAN/21", "FEV/21", ...]).

    Returns:
        DataFrame com colunas: Periodo, Trabalho, Pacientes, Complexidade,
        Taxa_Eventos, Intensidade, Insumos.

    """
    registros = []

    # Verificar se é formato multi-ano
    usa_periodo = "Periodo" in df.columns

    if not usa_periodo:
        # Fallback para formato simples
        return construir_dataframe_executivo(df, periodos_ordenados)

    # Criar mapeamento de período para Data_Referencia para ordenação
    periodo_para_data = df[["Periodo", "Data_Referencia"]].drop_duplicates()
    periodo_para_data = dict(
        zip(periodo_para_data["Periodo"], periodo_para_data["Data_Referencia"])
    )

    for periodo in periodos_ordenados:
        df_periodo = df[df["Periodo"] == periodo]

        if df_periodo.empty:
            continue

        # Produção
        producao = df_periodo[df_periodo["Subgrupo"] == "Produção"]["Quantidade"].sum()

        # Pacientes
        df_estatisticas = df_periodo[df_periodo["Subgrupo"] == "Estatísticas Gerais"]
        pacientes = df_estatisticas[
            df_estatisticas["Procedimento_Original"].str.contains(REGEX_AMBULATORIAL, na=False)
        ]["Quantidade"].sum()

        if pacientes == 0:
            pacientes = df_estatisticas["Quantidade"].max() if not df_estatisticas.empty else 1

        # Intercorrências
        intercorrencias = df_periodo[
            df_periodo["Procedimento_Original"].str.contains(REGEX_EVENTOS_ADVERSOS, na=False)
        ]["Quantidade"].sum()

        # Punções
        puncoes = df_periodo[
            df_periodo["Procedimento_Original"].str.contains(REGEX_PUNCOES, na=False)
        ]["Quantidade"].sum()

        # Calcular indicadores derivados
        taxa_eventos = (intercorrencias / producao * 1000) if producao > 0 else 0
        intensidade = producao / pacientes if pacientes > 0 else 0

        # Complexidade MoM (será calculada após ordenação)
        registros.append(
            {
                "Periodo": periodo,
                "Data_Referencia": periodo_para_data.get(periodo, ""),
                "Trabalho": int(producao),
                "Pacientes": int(pacientes),
                "Complexidade": 0.0,  # Será calculado depois
                "Taxa_Eventos": taxa_eventos,
                "Intensidade": intensidade,
                "Insumos": int(puncoes * CONFIG_PREVISAO.margem_seguranca_insumos),
            }
        )

    df_exec = pd.DataFrame(registros)

    # Ordenar cronologicamente
    df_exec = df_exec.sort_values("Data_Referencia").reset_index(drop=True)

    # Calcular Complexidade MoM
    for i in range(1, len(df_exec)):
        trabalho_atual = df_exec.loc[i, "Trabalho"]
        trabalho_anterior = df_exec.loc[i - 1, "Trabalho"]

        if trabalho_anterior > 0:
            df_exec.loc[i, "Complexidade"] = (
                (trabalho_atual - trabalho_anterior) / trabalho_anterior * 100
            )

    return df_exec


# =============================================================================
# FUNÇÕES DE CUSTO DA NÃO QUALIDADE (NOVO v4.0)
# =============================================================================


def calcular_custo_nao_qualidade(
    df: pd.DataFrame,
    ano: Optional[int] = None,
    mes: Optional[str] = None,
    config: "ConfigCustoNaoQualidade" = None,
) -> ResultadoCustoNaoQualidade:
    """Calcula o Custo Total da Não Qualidade (CTNQ) para um período.

    VERSÃO 4.0: Indicador estratégico que traduz falhas em valores financeiros.

    Analogia:
        Como calcular o "prejuízo oculto" de uma operação - não é apenas
        o valor do produto perdido, mas todo o custo de remediar o problema.

    Fórmula do CTNQ:
        CTNQ = (Extravasamentos × Custo_Extrav) +
               (Derramamentos × Custo_Derram) +
               (Total_Eventos × Horas_Retrabalho × Custo_Hora) +
               (Total_Eventos × Custo_Insumo_Perdido)

    Args:
        df: DataFrame com dados processados.
        ano: Ano para filtro (None = todos os anos).
        mes: Mês para filtro (None = todos os meses).
        config: Configurações de custos (usa padrão se None).

    Returns:
        ResultadoCustoNaoQualidade com todos os valores calculados.

    """
    if config is None:
        config = CONFIG_CUSTO_NAO_QUALIDADE

    # Aplicar filtros
    df_filtrado = df.copy()
    if ano is not None and "Ano" in df.columns:
        df_filtrado = df_filtrado[df_filtrado["Ano"] == ano]
    if mes is not None:
        df_filtrado = df_filtrado[df_filtrado["Mes"] == mes]

    # Contar extravasamentos
    total_extravasamentos = df_filtrado[
        df_filtrado["Procedimento_Original"].str.contains(REGEX_EXTRAVASAMENTO, na=False)
    ]["Quantidade"].sum()

    # Contar derramamentos
    total_derramamentos = df_filtrado[
        df_filtrado["Procedimento_Original"].str.contains(REGEX_DERRAMAMENTO, na=False)
    ]["Quantidade"].sum()

    # Calcular custos
    custo_extravasamentos = total_extravasamentos * config.custo_extravasamento
    custo_derramamentos = total_derramamentos * config.custo_derramamento

    # Custo de retrabalho (total de eventos × horas × custo/hora)
    total_eventos = total_extravasamentos + total_derramamentos
    custo_retrabalho = (
        total_eventos * config.horas_retrabalho_por_evento * config.custo_hora_retrabalho
    )

    # Custo de insumos perdidos
    custo_insumos = total_eventos * config.custo_insumo_perdido_medio

    # Custo total
    custo_total = custo_extravasamentos + custo_derramamentos + custo_retrabalho + custo_insumos

    # Calcular produção para percentual
    producao = df_filtrado[df_filtrado["Subgrupo"] == "Produção"]["Quantidade"].sum()

    # Estimar valor da produção (usando valor médio de sessão QT)
    valor_producao_estimado = producao * 350.0  # R$ 350 por sessão (SUS)
    percentual = (custo_total / valor_producao_estimado * 100) if valor_producao_estimado > 0 else 0

    return ResultadoCustoNaoQualidade(
        total_extravasamentos=int(total_extravasamentos),
        total_derramamentos=int(total_derramamentos),
        custo_extravasamentos=custo_extravasamentos,
        custo_derramamentos=custo_derramamentos,
        custo_retrabalho=custo_retrabalho,
        custo_insumos_perdidos=custo_insumos,
        custo_total=custo_total,
        percentual_sobre_producao=percentual,
    )


def calcular_custo_nao_qualidade_serie(
    df: pd.DataFrame, periodos_ordenados: List[str], config: "ConfigCustoNaoQualidade" = None
) -> pd.DataFrame:
    """Calcula o CTNQ para toda a série histórica.

    VERSÃO 4.0: Permite visualizar evolução do custo ao longo do tempo.

    Args:
        df: DataFrame com dados processados.
        periodos_ordenados: Lista de períodos em ordem cronológica.
        config: Configurações de custos.

    Returns:
        DataFrame com colunas: Periodo, CTNQ, Extravasamentos, Derramamentos.

    """
    if config is None:
        config = CONFIG_CUSTO_NAO_QUALIDADE

    registros = []

    for periodo in periodos_ordenados:
        df_periodo = df[df["Periodo"] == periodo] if "Periodo" in df.columns else df

        if df_periodo.empty:
            continue

        # Contar eventos
        extravasamentos = df_periodo[
            df_periodo["Procedimento_Original"].str.contains(REGEX_EXTRAVASAMENTO, na=False)
        ]["Quantidade"].sum()

        derramamentos = df_periodo[
            df_periodo["Procedimento_Original"].str.contains(REGEX_DERRAMAMENTO, na=False)
        ]["Quantidade"].sum()

        # Calcular CTNQ do período
        total_eventos = extravasamentos + derramamentos
        ctnq = (
            extravasamentos * config.custo_extravasamento
            + derramamentos * config.custo_derramamento
            + total_eventos * config.horas_retrabalho_por_evento * config.custo_hora_retrabalho
            + total_eventos * config.custo_insumo_perdido_medio
        )

        registros.append(
            {
                "Periodo": periodo,
                "CTNQ": ctnq,
                "Extravasamentos": int(extravasamentos),
                "Derramamentos": int(derramamentos),
                "Total_Eventos": int(total_eventos),
            }
        )

    return pd.DataFrame(registros)


# =============================================================================
# FUNÇÕES DO ÍNDICE DE SOBRECARGA DA EQUIPE - ISE (NOVO v4.0)
# =============================================================================


def calcular_indice_sobrecarga(
    df: pd.DataFrame,
    num_profissionais: int,
    ano: Optional[int] = None,
    mes: Optional[str] = None,
    config: "ConfigIndiceSobrecarga" = None,
) -> ResultadoIndiceSobrecarga:
    """Calcula o Índice de Sobrecarga da Equipe (ISE) para um período.

    VERSÃO 4.0: Indicador de dimensionamento para Governança.

    Analogia:
        Como medir a "pressão arterial" da equipe - um ISE alto indica
        que a equipe está trabalhando além da capacidade segura.

    Fórmula:
        ISE = Produção Total / Número de Profissionais

    Classificação:
        - Verde (ISE < 1500): Carga adequada
        - Amarelo (1500 ≤ ISE < 2500): Atenção necessária
        - Vermelho (ISE ≥ 2500): Sobrecarga crítica

    Args:
        df: DataFrame com dados processados.
        num_profissionais: Número de profissionais na equipe.
        ano: Ano para filtro (None = todos).
        mes: Mês para filtro (None = todos).
        config: Configurações do ISE.

    Returns:
        ResultadoIndiceSobrecarga com análise completa.

    """
    if config is None:
        config = CONFIG_INDICE_SOBRECARGA

    # Aplicar filtros
    df_filtrado = df.copy()
    if ano is not None and "Ano" in df.columns:
        df_filtrado = df_filtrado[df_filtrado["Ano"] == ano]
    if mes is not None:
        df_filtrado = df_filtrado[df_filtrado["Mes"] == mes]

    # Calcular produção total
    producao = df_filtrado[df_filtrado["Subgrupo"] == "Produção"]["Quantidade"].sum()

    # Calcular ISE
    ise = producao / num_profissionais if num_profissionais > 0 else 0

    # Classificar zona
    if ise < config.ise_limite_verde:
        zona = "verde"
        mensagem = "✅ Carga de trabalho adequada. Equipe operando em zona segura."
    elif ise < config.ise_limite_amarelo:
        zona = "amarelo"
        mensagem = "⚠️ Atenção: Carga de trabalho elevada. Monitorar dimensionamento."
    else:
        zona = "vermelho"
        mensagem = "🔴 ALERTA: Sobrecarga crítica! Risco aumentado de eventos adversos."

    return ResultadoIndiceSobrecarga(
        producao_total=int(producao),
        num_profissionais=num_profissionais,
        ise_valor=ise,
        ise_zona=zona,
        ise_mensagem=mensagem,
        variacao_periodo_anterior=0.0,  # Será calculado externamente se necessário
    )


def calcular_ise_serie(
    df: pd.DataFrame,
    periodos_ordenados: List[str],
    num_profissionais: int,
    config: "ConfigIndiceSobrecarga" = None,
) -> pd.DataFrame:
    """Calcula o ISE para toda a série histórica.

    VERSÃO 4.0: Permite visualizar evolução da sobrecarga ao longo do tempo.

    Args:
        df: DataFrame com dados processados.
        periodos_ordenados: Lista de períodos em ordem cronológica.
        num_profissionais: Número de profissionais.
        config: Configurações do ISE.

    Returns:
        DataFrame com colunas: Periodo, ISE, Producao, Zona.

    """
    if config is None:
        config = CONFIG_INDICE_SOBRECARGA

    registros = []

    for periodo in periodos_ordenados:
        df_periodo = df[df["Periodo"] == periodo] if "Periodo" in df.columns else df

        if df_periodo.empty:
            continue

        producao = df_periodo[df_periodo["Subgrupo"] == "Produção"]["Quantidade"].sum()
        ise = producao / num_profissionais if num_profissionais > 0 else 0

        # Classificar zona
        if ise < config.ise_limite_verde:
            zona = "verde"
        elif ise < config.ise_limite_amarelo:
            zona = "amarelo"
        else:
            zona = "vermelho"

        registros.append(
            {
                "Periodo": periodo,
                "ISE": ise,
                "Producao": int(producao),
                "Zona": zona,
            }
        )

    return pd.DataFrame(registros)


# =============================================================================
# FUNÇÕES DA MATRIZ DE RISCO (NOVO v4.0)
# =============================================================================


def gerar_matriz_risco(
    df: pd.DataFrame,
    periodos_ordenados: List[str],
    num_profissionais: int,
    config: "ConfigMatrizRisco" = None,
) -> ResultadoMatrizRisco:
    """Gera dados para o gráfico de Matriz de Risco (Produtividade vs Segurança).

    VERSÃO 4.0: Visualização estratégica para tomada de decisão.

    Analogia:
        Como um "mapa de navegação" que mostra onde a unidade está e para
        onde está indo. O objetivo é sempre estar no quadrante de EXCELÊNCIA
        (alta produtividade + baixo risco).

    Quadrantes:
        - EXCELÊNCIA (Q1): ISE alto + Taxa baixa → Meta ideal
        - OPORTUNIDADE (Q2): ISE baixo + Taxa baixa → Pode produzir mais
        - INEFICIÊNCIA (Q3): ISE baixo + Taxa alta → Problemas de processo
        - PERIGO (Q4): ISE alto + Taxa alta → Ação urgente necessária

    Args:
        df: DataFrame com dados processados.
        periodos_ordenados: Lista de períodos em ordem cronológica.
        num_profissionais: Número de profissionais na equipe.
        config: Configurações da matriz.

    Returns:
        ResultadoMatrizRisco com pontos e análise.

    """
    if config is None:
        config = CONFIG_MATRIZ_RISCO

    pontos = []

    for periodo in periodos_ordenados:
        df_periodo = df[df["Periodo"] == periodo] if "Periodo" in df.columns else df

        if df_periodo.empty:
            continue

        # Calcular produção
        producao = df_periodo[df_periodo["Subgrupo"] == "Produção"]["Quantidade"].sum()

        # Calcular ISE (eixo X)
        ise = producao / num_profissionais if num_profissionais > 0 else 0

        # Calcular taxa de eventos (eixo Y)
        eventos = df_periodo[
            df_periodo["Procedimento_Original"].str.contains(REGEX_EVENTOS_ADVERSOS, na=False)
        ]["Quantidade"].sum()
        taxa_eventos = (eventos / producao * 1000) if producao > 0 else 0

        # Determinar quadrante
        alta_produtividade = ise >= config.linha_divisoria_x
        alto_risco = taxa_eventos >= config.linha_divisoria_y

        if alta_produtividade and not alto_risco:
            quadrante = "EXCELÊNCIA"
        elif not alta_produtividade and not alto_risco:
            quadrante = "OPORTUNIDADE"
        elif not alta_produtividade and alto_risco:
            quadrante = "INEFICIÊNCIA"
        else:
            quadrante = "PERIGO"

        pontos.append(
            PontoMatrizRisco(
                periodo=periodo,
                ise=ise,
                taxa_eventos=taxa_eventos,
                quadrante=quadrante,
                producao=int(producao),
            )
        )

    # Análise do período atual e tendência
    if pontos:
        quadrante_atual = pontos[-1].quadrante

        # Calcular tendência (comparar últimos 3 períodos)
        if len(pontos) >= 3:
            ise_recentes = [p.ise for p in pontos[-3:]]
            taxa_recentes = [p.taxa_eventos for p in pontos[-3:]]

            # Tendência de ISE
            tendencia_ise = "subindo" if ise_recentes[-1] > ise_recentes[0] else "descendo"
            # Tendência de taxa
            tendencia_taxa = "subindo" if taxa_recentes[-1] > taxa_recentes[0] else "descendo"

            if tendencia_ise == "descendo" and tendencia_taxa == "descendo":
                tendencia = "melhorando"
            elif tendencia_ise == "subindo" and tendencia_taxa == "subindo":
                tendencia = "piorando"
            else:
                tendencia = "estável"
        else:
            tendencia = "dados insuficientes"

        # Gerar recomendação
        recomendacoes = {
            "EXCELÊNCIA": "Manter práticas atuais. Unidade operando no padrão ideal.",
            "OPORTUNIDADE": "Há capacidade ociosa. Avaliar aumento de demanda ou redistribuição de equipe.",
            "INEFICIÊNCIA": "Revisar processos. Taxa de eventos alta mesmo com baixa produção indica problemas sistêmicos.",
            "PERIGO": "AÇÃO URGENTE: Reduzir carga ou aumentar equipe. Risco elevado de eventos adversos.",
        }
        recomendacao = recomendacoes.get(quadrante_atual, "Análise indisponível.")
    else:
        quadrante_atual = "N/A"
        tendencia = "N/A"
        recomendacao = "Dados insuficientes para análise."

    return ResultadoMatrizRisco(
        pontos=pontos,
        quadrante_atual=quadrante_atual,
        tendencia=tendencia,
        recomendacao=recomendacao,
    )


def classificar_quadrante(
    ise: float, taxa_eventos: float, config: "ConfigMatrizRisco" = None
) -> str:
    """Classifica um ponto em um dos quadrantes da Matriz de Risco.

    Args:
        ise: Índice de Sobrecarga da Equipe.
        taxa_eventos: Taxa de eventos adversos por 1000.
        config: Configurações da matriz.

    Returns:
        Nome do quadrante ("EXCELÊNCIA", "OPORTUNIDADE", "INEFICIÊNCIA", "PERIGO").

    """
    if config is None:
        config = CONFIG_MATRIZ_RISCO

    alta_produtividade = ise >= config.linha_divisoria_x
    alto_risco = taxa_eventos >= config.linha_divisoria_y

    if alta_produtividade and not alto_risco:
        return "EXCELÊNCIA"
    elif not alta_produtividade and not alto_risco:
        return "OPORTUNIDADE"
    elif not alta_produtividade and alto_risco:
        return "INEFICIÊNCIA"
    else:
        return "PERIGO"
