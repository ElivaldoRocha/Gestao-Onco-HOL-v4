"""
================================================================================
MÓDULO DE ANÁLISE ECONÔMICA E DIMENSIONAMENTO - GESTÃO ONCO-HOL
================================================================================

Propósito:
    Traduz indicadores assistenciais em linguagem financeira para
    embasar decisões de gestão e solicitação de recursos.

Funcionalidades:
    1. Cálculo de custo por paciente atendido
    2. Economia gerada por eventos evitados
    3. Análise de dimensionamento (COFEN 543/2017)
    4. Simulador de ROI para novas contratações

Referências Técnicas:
    - Resolução COFEN 543/2017 (Dimensionamento de Enfermagem)
    - RDC 220/2004 ANVISA (Quimioterapia Antineoplásica)
    - Tabela SUS de procedimentos oncológicos

Autor: Equipe de Informática em Saúde - HOL
Versão: 2.1.0
================================================================================
"""

from dataclasses import dataclass
from typing import Optional, List, Tuple
import pandas as pd


# =============================================================================
# ESTRUTURAS DE DADOS
# =============================================================================

@dataclass
class ParametrosUnidade:
    """
    Parâmetros configuráveis da unidade de quimioterapia.
    
    Estes valores são informados uma vez pela enfermeira gestora
    e usados em todos os cálculos econômicos.
    """
    # Equipe
    qtd_enfermeiros: int = 5
    qtd_tecnicos: int = 12
    carga_horaria_mensal: int = 180  # horas/mês por profissional
    
    # Custos (R$)
    salario_enfermeiro: float = 6500.0
    salario_tecnico: float = 3200.0
    custo_evento_adverso: float = 3000.0  # Inclui: medicamento perdido + internação
    
    # Metas
    meta_eventos_1k: float = 2.0  # Meta de eventos por 1.000 procedimentos
    
    # Valores de referência SUS (R$)
    valor_sessao_qt: float = 350.0  # Valor médio sessão quimioterapia


@dataclass
class ResultadoEconomico:
    """
    Resultados da análise econômica mensal.
    """
    # Custos
    custo_total_equipe: float
    custo_por_paciente: float
    custo_por_procedimento: float
    
    # Produtividade
    pacientes_por_enfermeiro: float
    pacientes_por_tecnico: float
    procedimentos_por_profissional: float
    
    # Segurança e economia
    eventos_registrados: int
    eventos_esperados_meta: float
    economia_eventos_evitados: float
    custo_eventos_ocorridos: float
    
    # Status
    dentro_da_meta: bool
    percentual_meta: float


@dataclass
class ResultadoDimensionamento:
    """
    Análise de dimensionamento baseada em normativas.
    """
    # Horas de enfermagem
    horas_disponiveis: float
    horas_necessarias_estimadas: float
    deficit_horas: float
    
    # Profissionais
    profissionais_atuais: int
    profissionais_necessarios_estimado: int
    deficit_profissionais: int
    
    # Classificação
    situacao: str  # "adequado", "atencao", "critico"
    percentual_cobertura: float
    
    # Recomendação
    recomendacao: str


@dataclass
class SimulacaoContratacao:
    """
    Resultado da simulação de ROI para novas contratações.
    """
    cenario: str
    profissionais_adicionais: int
    custo_adicional_mensal: float
    custo_adicional_anual: float
    
    # Projeções
    reducao_eventos_estimada: float
    economia_eventos_anual: float
    
    # ROI
    roi_anual: float  # (economia - custo) / custo
    payback_meses: float  # Meses para recuperar investimento
    recomendacao: str


# =============================================================================
# FUNÇÕES DE CÁLCULO ECONÔMICO
# =============================================================================

def calcular_analise_economica(
    pacientes: int,
    producao: int,
    eventos_adversos: int,
    params: ParametrosUnidade
) -> ResultadoEconomico:
    """
    Calcula indicadores econômicos do período.
    
    Analogia:
        Como calcular o "custo-benefício" de uma fábrica:
        quanto custa a folha de pagamento vs quanto produz
        e quanto se perde com defeitos.
    
    Args:
        pacientes: Total de pacientes atendidos no período.
        producao: Total de procedimentos realizados.
        eventos_adversos: Número de intercorrências.
        params: Parâmetros configurados da unidade.
    
    Returns:
        ResultadoEconomico com todos os indicadores.
    """
    # Custo total da equipe
    custo_enfermeiros = params.qtd_enfermeiros * params.salario_enfermeiro
    custo_tecnicos = params.qtd_tecnicos * params.salario_tecnico
    custo_total = custo_enfermeiros + custo_tecnicos
    
    # Custo por paciente e procedimento
    custo_por_paciente = custo_total / pacientes if pacientes > 0 else 0
    custo_por_procedimento = custo_total / producao if producao > 0 else 0
    
    # Produtividade
    total_profissionais = params.qtd_enfermeiros + params.qtd_tecnicos
    pacientes_por_enf = pacientes / params.qtd_enfermeiros if params.qtd_enfermeiros > 0 else 0
    pacientes_por_tec = pacientes / params.qtd_tecnicos if params.qtd_tecnicos > 0 else 0
    proc_por_prof = producao / total_profissionais if total_profissionais > 0 else 0
    
    # Análise de eventos
    eventos_esperados = (producao / 1000) * params.meta_eventos_1k
    dentro_meta = eventos_adversos <= eventos_esperados
    percentual_meta = (eventos_adversos / eventos_esperados * 100) if eventos_esperados > 0 else 0
    
    # Economia por eventos evitados
    # Se a taxa real for menor que a meta, calculamos quantos eventos foram "evitados"
    if eventos_adversos < eventos_esperados:
        eventos_evitados = eventos_esperados - eventos_adversos
        economia = eventos_evitados * params.custo_evento_adverso
    else:
        economia = 0
    
    custo_eventos = eventos_adversos * params.custo_evento_adverso
    
    return ResultadoEconomico(
        custo_total_equipe=custo_total,
        custo_por_paciente=custo_por_paciente,
        custo_por_procedimento=custo_por_procedimento,
        pacientes_por_enfermeiro=pacientes_por_enf,
        pacientes_por_tecnico=pacientes_por_tec,
        procedimentos_por_profissional=proc_por_prof,
        eventos_registrados=eventos_adversos,
        eventos_esperados_meta=eventos_esperados,
        economia_eventos_evitados=economia,
        custo_eventos_ocorridos=custo_eventos,
        dentro_da_meta=dentro_meta,
        percentual_meta=percentual_meta
    )


def calcular_dimensionamento(
    pacientes: int,
    producao: int,
    params: ParametrosUnidade
) -> ResultadoDimensionamento:
    """
    Analisa o dimensionamento da equipe baseado em normativas.
    
    Referência: COFEN 543/2017
    - Assistência semi-intensiva: 9,4 horas de enfermagem/paciente/dia
    - Quimioterapia ambulatorial: aproximadamente 3-4 horas/paciente
    
    Analogia:
        Como verificar se um restaurante tem garçons suficientes
        para o número de mesas: existe uma proporção ideal.
    
    Args:
        pacientes: Pacientes atendidos no período.
        producao: Procedimentos realizados.
        params: Parâmetros da unidade.
    
    Returns:
        ResultadoDimensionamento com análise completa.
    """
    # Constantes de referência (baseadas em literatura)
    HORAS_POR_PACIENTE_QT = 2.5  # Média ambulatorial com preparo
    DIAS_UTEIS_MES = 22
    
    # Horas disponíveis da equipe atual
    total_profissionais = params.qtd_enfermeiros + params.qtd_tecnicos
    horas_disponiveis = total_profissionais * params.carga_horaria_mensal
    
    # Horas necessárias estimadas
    # Considerando média de atendimentos por dia
    pacientes_dia = pacientes / DIAS_UTEIS_MES
    horas_necessarias = pacientes * HORAS_POR_PACIENTE_QT
    
    # Análise de déficit
    deficit_horas = max(0, horas_necessarias - horas_disponiveis)
    
    # Profissionais necessários
    prof_necessarios = int(horas_necessarias / params.carga_horaria_mensal) + 1
    deficit_prof = max(0, prof_necessarios - total_profissionais)
    
    # Percentual de cobertura
    cobertura = (horas_disponiveis / horas_necessarias * 100) if horas_necessarias > 0 else 100
    
    # Classificação da situação
    if cobertura >= 90:
        situacao = "adequado"
        recomendacao = "Dimensionamento dentro dos parâmetros. Manter monitoramento."
    elif cobertura >= 70:
        situacao = "atencao"
        recomendacao = f"Equipe operando no limite. Considerar contratação de {deficit_prof} profissional(is)."
    else:
        situacao = "critico"
        recomendacao = f"ALERTA: Subdimensionamento crítico. Necessário {deficit_prof} profissional(is) adicional(is) para adequação às normas."
    
    return ResultadoDimensionamento(
        horas_disponiveis=horas_disponiveis,
        horas_necessarias_estimadas=horas_necessarias,
        deficit_horas=deficit_horas,
        profissionais_atuais=total_profissionais,
        profissionais_necessarios_estimado=prof_necessarios,
        deficit_profissionais=deficit_prof,
        situacao=situacao,
        percentual_cobertura=cobertura,
        recomendacao=recomendacao
    )


def simular_contratacao(
    eventos_atuais: int,
    producao: int,
    params: ParametrosUnidade,
    tipo_profissional: str = "tecnico",
    quantidade: int = 1
) -> SimulacaoContratacao:
    """
    Simula o ROI de contratar profissionais adicionais.
    
    Hipótese:
        Mais profissionais = menor sobrecarga = menos eventos adversos.
        Estudos indicam redução de 15-25% em eventos por profissional
        adicional em equipes subdimensionadas.
    
    Analogia:
        Como calcular se vale a pena comprar uma máquina nova:
        quanto custa vs quanto economiza em defeitos/retrabalho.
    
    Args:
        eventos_atuais: Eventos adversos no período atual.
        producao: Volume de produção.
        params: Parâmetros da unidade.
        tipo_profissional: "enfermeiro" ou "tecnico".
        quantidade: Número de profissionais a simular.
    
    Returns:
        SimulacaoContratacao com análise de ROI.
    """
    # Custo da contratação
    if tipo_profissional == "enfermeiro":
        salario = params.salario_enfermeiro
        cenario = f"+{quantidade} Enfermeiro(s)"
    else:
        salario = params.salario_tecnico
        cenario = f"+{quantidade} Técnico(s)"
    
    custo_mensal = quantidade * salario
    custo_anual = custo_mensal * 12
    
    # Estimativa de redução de eventos
    # Premissa: cada profissional adicional reduz ~20% dos eventos
    # (baseado em literatura sobre dimensionamento)
    fator_reducao = 0.20 * quantidade
    fator_reducao = min(fator_reducao, 0.60)  # Máximo 60% de redução
    
    eventos_evitados_mes = eventos_atuais * fator_reducao
    eventos_evitados_ano = eventos_evitados_mes * 12
    economia_anual = eventos_evitados_ano * params.custo_evento_adverso
    
    # Cálculo do ROI
    lucro_liquido = economia_anual - custo_anual
    roi = (lucro_liquido / custo_anual * 100) if custo_anual > 0 else 0
    
    # Payback
    if economia_anual > custo_mensal:
        payback = custo_anual / economia_anual * 12  # meses
    else:
        payback = float('inf')
    
    # Recomendação
    if roi > 50:
        recomendacao = "✅ ALTAMENTE RECOMENDADO: ROI positivo significativo."
    elif roi > 0:
        recomendacao = "🟡 RECOMENDADO: Investimento com retorno positivo."
    elif roi > -30:
        recomendacao = "⚠️ AVALIAR: Retorno marginal, mas pode melhorar qualidade."
    else:
        recomendacao = "❌ NÃO RECOMENDADO no cenário atual (baixo volume de eventos)."
    
    return SimulacaoContratacao(
        cenario=cenario,
        profissionais_adicionais=quantidade,
        custo_adicional_mensal=custo_mensal,
        custo_adicional_anual=custo_anual,
        reducao_eventos_estimada=fator_reducao * 100,
        economia_eventos_anual=economia_anual,
        roi_anual=roi,
        payback_meses=payback if payback != float('inf') else 999,
        recomendacao=recomendacao
    )


# =============================================================================
# FUNÇÕES DE RELATÓRIO
# =============================================================================

def gerar_relatorio_executivo_financeiro(
    economico: ResultadoEconomico,
    dimensionamento: ResultadoDimensionamento,
    simulacoes: List[SimulacaoContratacao],
    mes: str
) -> str:
    """
    Gera relatório narrativo focado em linguagem financeira.
    
    Este relatório é formatado para apresentação à diretoria,
    traduzindo indicadores técnicos em termos de investimento e retorno.
    """
    
    # Melhor simulação (maior ROI positivo)
    melhor_sim = max(simulacoes, key=lambda s: s.roi_anual) if simulacoes else None
    
    relatorio = f"""
RELATÓRIO DE ANÁLISE ECONÔMICA - {mes}
{'='*60}

1. CUSTO OPERACIONAL DA EQUIPE
------------------------------
• Investimento mensal em pessoal: R$ {economico.custo_total_equipe:,.2f}
• Custo por paciente atendido: R$ {economico.custo_por_paciente:.2f}
• Custo por procedimento: R$ {economico.custo_por_procedimento:.2f}

2. PRODUTIVIDADE
----------------
• Pacientes/Enfermeiro: {economico.pacientes_por_enfermeiro:.1f}
• Pacientes/Técnico: {economico.pacientes_por_tecnico:.1f}
• Procedimentos/Profissional: {economico.procedimentos_por_profissional:.1f}

3. IMPACTO FINANCEIRO DA SEGURANÇA
----------------------------------
• Eventos adversos registrados: {economico.eventos_registrados}
• Meta de eventos (benchmark): {economico.eventos_esperados_meta:.1f}
• Status: {'✅ DENTRO DA META' if economico.dentro_da_meta else '⚠️ ACIMA DA META'}

• Custo dos eventos ocorridos: R$ {economico.custo_eventos_ocorridos:,.2f}
• Economia por eventos evitados: R$ {economico.economia_eventos_evitados:,.2f}

4. ANÁLISE DE DIMENSIONAMENTO
-----------------------------
• Situação atual: {dimensionamento.situacao.upper()}
• Cobertura de horas: {dimensionamento.percentual_cobertura:.1f}%
• {dimensionamento.recomendacao}

5. SIMULAÇÃO DE INVESTIMENTO
----------------------------
"""
    
    if melhor_sim and melhor_sim.roi_anual > 0:
        relatorio += f"""
CENÁRIO RECOMENDADO: {melhor_sim.cenario}
• Investimento adicional: R$ {melhor_sim.custo_adicional_anual:,.2f}/ano
• Economia projetada: R$ {melhor_sim.economia_eventos_anual:,.2f}/ano
• ROI: {melhor_sim.roi_anual:.1f}%
• Payback: {melhor_sim.payback_meses:.1f} meses

{melhor_sim.recomendacao}
"""
    else:
        relatorio += """
A equipe atual está adequada ao volume de atendimento.
Não há necessidade imediata de novas contratações.
"""
    
    relatorio += f"""
{'='*60}
Relatório gerado pelo Sistema de Inteligência Onco-HOL
"""
    
    return relatorio
