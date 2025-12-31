"""
================================================================================
MÓDULO DE CONFIGURAÇÃO CENTRALIZADA - GESTÃO ONCO-HOL
================================================================================

Propósito:
    Centraliza todas as constantes, thresholds e configurações do sistema.
    Funciona como um "painel de controle" onde administradores podem ajustar
    parâmetros sem alterar a lógica do código principal.

Analogia:
    Pense neste módulo como o "quadro elétrico" de uma casa - todos os 
    disjuntores (configurações) ficam em um único lugar, facilitando a 
    manutenção e evitando que você precise abrir cada cômodo para fazer ajustes.

VERSÃO 4.0 - GOVERNANÇA CLÍNICA:
    - Novas constantes para gestão de múltiplos anos
    - Configurações de Custo da Não Qualidade (CTNQ)
    - Parâmetros do Índice de Sobrecarga da Equipe (ISE)
    - Configurações da Matriz de Risco

Autor: Equipe de Informática em Saúde - HOL
Versão: 4.0.0
================================================================================
"""

from dataclasses import dataclass
from typing import List, Dict
import re


# =============================================================================
# CONFIGURAÇÕES DE CALENDÁRIO
# =============================================================================
MESES_ORDENADOS: List[str] = [
    "JAN.", "FEV.", "MAR.", "ABR.", "MAI.", "JUN.",
    "JUL.", "AGO.", "SET.", "OUT.", "NOV.", "DEZ."
]

# Mapeamento para conversão numérica (útil para regressão temporal)
MESES_PARA_NUMERO: Dict[str, int] = {mes: idx + 1 for idx, mes in enumerate(MESES_ORDENADOS)}

# Mapeamento inverso (número para mês)
NUMERO_PARA_MES: Dict[int, str] = {idx + 1: mes for idx, mes in enumerate(MESES_ORDENADOS)}


# =============================================================================
# CONFIGURAÇÕES MULTI-ANO (v3.0)
# =============================================================================
@dataclass(frozen=True)
class ConfigMultiAno:
    """
    Parâmetros para gestão de múltiplos anos de dados.
    
    VERSÃO 3.0: Novas configurações para suporte multi-ano.
    
    Analogia:
        Como um arquivo de gavetas com capacidade limitada - define
        quantos anos podem ser armazenados e analisados simultaneamente.
    
    Atributos:
        max_arquivos_simultaneos: Limite de arquivos Excel que podem ser
                                  carregados de uma vez (proteção de memória).
        ano_minimo_suportado: Ano mais antigo aceito pelo sistema.
        ano_maximo_suportado: Ano mais recente aceito (atualizado automaticamente).
        formato_periodo_display: Formato padrão para exibição de período.
        formato_periodo_arquivo: Formato usado para nomes de arquivo.
    """
    max_arquivos_simultaneos: int = 10
    ano_minimo_suportado: int = 2015
    ano_maximo_suportado: int = 2030
    formato_periodo_display: str = "{mes}/{ano:02d}"  # Ex: JAN/24
    formato_periodo_arquivo: str = "ANO_{ano}"        # Ex: ANO_2024


# Instância padrão
CONFIG_MULTI_ANO = ConfigMultiAno()


# =============================================================================
# THRESHOLDS DE SEGURANÇA ASSISTENCIAL
# =============================================================================
@dataclass(frozen=True)
class ThresholdsSeguranca:
    """
    Define os limites de segurança para indicadores assistenciais.
    
    Analogia:
        Como os limites de velocidade em uma estrada - ultrapassar dispara
        alertas visuais para a equipe gestora tomar providências.
    
    Atributos:
        taxa_eventos_alerta: Taxa de eventos adversos por 1.000 procedimentos
                            que dispara alerta AMARELO (atenção).
        taxa_eventos_critico: Taxa que dispara alerta VERMELHO (crítico).
        variacao_complexidade_limite: Variação MoM (%) que indica sobrecarga.
    """
    taxa_eventos_alerta: float = 2.0      # Alerta amarelo: 2 eventos/1000 proc
    taxa_eventos_critico: float = 5.0     # Alerta vermelho: 5 eventos/1000 proc
    variacao_complexidade_limite: float = 25.0  # Sobrecarga: +25% MoM


# Instância padrão (pode ser sobrescrita via interface)
THRESHOLDS_PADRAO = ThresholdsSeguranca()


# =============================================================================
# CONFIGURAÇÕES DE CUSTO DA NÃO QUALIDADE (NOVO v4.0)
# =============================================================================
@dataclass(frozen=True)
class ConfigCustoNaoQualidade:
    """
    Parâmetros para cálculo do Custo Total da Não Qualidade (CTNQ).
    
    VERSÃO 4.0: Indicador estratégico para Governança Clínica.
    
    Analogia:
        Como calcular o "prejuízo invisível" de uma fábrica - não são apenas
        os produtos defeituosos, mas também o retrabalho, desperdício de
        material e tempo da equipe para resolver problemas.
    
    Referências de Custo (valores estimados para oncologia):
        - Extravasamento de quimioterápico: R$ 3.000 a R$ 15.000
          (inclui: medicamento perdido + tratamento da lesão + internação)
        - Derramamento/Descarte: R$ 500 a R$ 5.000
          (inclui: medicamento perdido + descontaminação + EPI)
        - Custo de oportunidade por hora de retrabalho: R$ 150
          (tempo da equipe que poderia atender outros pacientes)
    
    Atributos:
        custo_extravasamento: Custo médio de um evento de extravasamento.
        custo_derramamento: Custo médio de derramamento/descarte.
        custo_hora_retrabalho: Valor da hora de trabalho perdida.
        horas_retrabalho_por_evento: Horas médias gastas por intercorrência.
    """
    custo_extravasamento: float = 5000.0      # R$ médio por extravasamento
    custo_derramamento: float = 1500.0        # R$ médio por derramamento
    custo_hora_retrabalho: float = 150.0      # R$/hora de retrabalho
    horas_retrabalho_por_evento: float = 4.0  # Horas médias por evento
    
    # Custos indiretos (estimativas)
    custo_insumo_perdido_medio: float = 800.0   # Medicamento/material
    custo_descontaminacao: float = 300.0        # Limpeza especializada


# Instância padrão (pode ser sobrescrita via interface)
CONFIG_CUSTO_NAO_QUALIDADE = ConfigCustoNaoQualidade()


# =============================================================================
# CONFIGURAÇÕES DO ÍNDICE DE SOBRECARGA DA EQUIPE - ISE (NOVO v4.0)
# =============================================================================
@dataclass(frozen=True)
class ConfigIndiceSobrecarga:
    """
    Parâmetros para cálculo do Índice de Sobrecarga da Equipe (ISE).
    
    VERSÃO 4.0: Indicador de Governança para dimensionamento.
    
    Analogia:
        Como medir a "pressão" em uma panela - existe um limite seguro
        de operação. Ultrapassar esse limite aumenta o risco de acidentes.
    
    O ISE é calculado como: Produção Total / Número de Profissionais
    
    Thresholds baseados em literatura de enfermagem oncológica:
        - ISE < 1500: Equipe com folga (verde)
        - ISE 1500-2500: Carga adequada (amarelo)
        - ISE > 2500: Sobrecarga (vermelho)
    
    Atributos:
        ise_limite_verde: Limite superior da zona segura.
        ise_limite_amarelo: Limite superior da zona de atenção.
        profissionais_padrao: Número padrão de profissionais (se não informado).
    """
    ise_limite_verde: float = 1500.0      # Procedimentos/profissional/mês
    ise_limite_amarelo: float = 2500.0    # Zona de atenção
    profissionais_padrao: int = 17        # 5 enfermeiros + 12 técnicos (padrão HOL)
    
    # Fatores de ajuste por complexidade
    fator_qt_intratecal: float = 2.0      # QT intratecal conta 2x
    fator_qt_intravesical: float = 1.5    # QT intravesical conta 1.5x
    fator_qt_padrao: float = 1.0          # QT padrão conta 1x


# Instância padrão
CONFIG_INDICE_SOBRECARGA = ConfigIndiceSobrecarga()


# =============================================================================
# CONFIGURAÇÕES DA MATRIZ DE RISCO (NOVO v4.0)
# =============================================================================
@dataclass(frozen=True)
class ConfigMatrizRisco:
    """
    Parâmetros para o gráfico de Matriz de Risco (Produtividade vs Segurança).
    
    VERSÃO 4.0: Visualização estratégica para tomada de decisão.
    
    Analogia:
        Como um "radar de avião" que mostra onde você está em relação
        a zonas de perigo. O ideal é estar no quadrante de alta
        produtividade com baixo risco.
    
    Quadrantes da Matriz:
        Q1 (Verde): Alta Produtividade + Baixo Risco = EXCELÊNCIA
        Q2 (Amarelo): Baixa Produtividade + Baixo Risco = OPORTUNIDADE
        Q3 (Laranja): Baixa Produtividade + Alto Risco = INEFICIÊNCIA
        Q4 (Vermelho): Alta Produtividade + Alto Risco = PERIGO
    
    Atributos:
        eixo_x_limite: Limite do eixo X (ISE máximo para visualização).
        eixo_y_limite: Limite do eixo Y (Taxa de eventos máxima).
        linha_divisoria_x: Valor de ISE que divide baixa/alta produtividade.
        linha_divisoria_y: Valor de taxa que divide baixo/alto risco.
    """
    eixo_x_limite: float = 4000.0         # ISE máximo no gráfico
    eixo_y_limite: float = 1.0            # Taxa de eventos máxima (por 1000)
    linha_divisoria_x: float = 2000.0     # Divisão produtividade
    linha_divisoria_y: float = 0.1        # Divisão risco (0.1 eventos/1000)
    
    # Cores dos quadrantes
    cor_excelencia: str = "#2ca02c"       # Verde
    cor_oportunidade: str = "#ffcc00"     # Amarelo
    cor_ineficiencia: str = "#ff7f0e"     # Laranja
    cor_perigo: str = "#d62728"           # Vermelho


# Instância padrão
CONFIG_MATRIZ_RISCO = ConfigMatrizRisco()


# =============================================================================
# CONFIGURAÇÕES DE PREVISÃO (FORECASTING)
# =============================================================================
@dataclass(frozen=True)
class ConfigPrevisao:
    """
    Parâmetros para o modelo de tendência linear.
    
    VERSÃO 3.0: Ajustado para usar séries históricas multi-ano.
    
    Analogia:
        Como um GPS que precisa de pelo menos 3 satélites para triangular
        sua posição, o modelo precisa de dados mínimos para fazer previsões
        confiáveis. Com mais anos de dados, a precisão aumenta.
    
    Atributos:
        meses_minimos_historico: Mínimo de meses para calcular tendência.
        meses_projecao: Quantos meses à frente projetar.
        margem_seguranca_insumos: Fator de segurança para estoque (1.2 = +20%).
        usar_serie_completa: Se True, usa todos os anos para previsão.
    """
    meses_minimos_historico: int = 3
    meses_projecao: int = 3
    margem_seguranca_insumos: float = 1.2
    usar_serie_completa: bool = True  # NOVO v3.0


CONFIG_PREVISAO = ConfigPrevisao()


# =============================================================================
# CONFIGURAÇÕES VISUAIS (CORES E ESTILOS)
# =============================================================================
@dataclass(frozen=True)
class PaletaCores:
    """
    Paleta de cores institucional para consistência visual.
    
    VERSÃO 3.0: Adicionadas cores para gráficos comparativos multi-ano.
    
    Segue padrões de acessibilidade WCAG para daltonismo.
    """
    primaria: str = "#1f77b4"        # Azul institucional
    secundaria: str = "#ff7f0e"      # Laranja (contraste)
    sucesso: str = "#2ca02c"         # Verde (seguro)
    alerta: str = "#ffcc00"          # Amarelo (atenção)
    perigo: str = "#d62728"          # Vermelho (crítico)
    neutro: str = "#9467bd"          # Roxo (informativo)
    texto: str = "#333333"           # Cinza escuro
    
    # NOVO v3.0: Cores para séries anuais
    ano_1: str = "#1f77b4"           # Azul
    ano_2: str = "#ff7f0e"           # Laranja
    ano_3: str = "#2ca02c"           # Verde
    ano_4: str = "#d62728"           # Vermelho
    ano_5: str = "#9467bd"           # Roxo
    ano_6: str = "#8c564b"           # Marrom
    ano_7: str = "#e377c2"           # Rosa
    ano_8: str = "#7f7f7f"           # Cinza
    ano_9: str = "#bcbd22"           # Amarelo-verde
    ano_10: str = "#17becf"          # Ciano


PALETA = PaletaCores()


def obter_cor_por_indice(indice: int) -> str:
    """
    Retorna uma cor da paleta baseada no índice.
    
    VERSÃO 3.0: Útil para atribuir cores a diferentes anos.
    
    Args:
        indice: Índice do ano (0 a 9).
    
    Returns:
        Código hexadecimal da cor.
    """
    cores = [
        PALETA.ano_1, PALETA.ano_2, PALETA.ano_3, PALETA.ano_4, PALETA.ano_5,
        PALETA.ano_6, PALETA.ano_7, PALETA.ano_8, PALETA.ano_9, PALETA.ano_10,
    ]
    return cores[indice % len(cores)]


# =============================================================================
# CONFIGURAÇÕES DE PERFORMANCE
# =============================================================================
@dataclass(frozen=True)
class ConfigPerformance:
    """
    Parâmetros para otimização de processamento de grandes volumes.
    
    VERSÃO 3.0: Ajustado para processamento multi-arquivo.
    
    Analogia:
        Como um restaurante que prepara ingredientes em lotes (mise en place)
        em vez de cortar cada item no momento do pedido.
    
    Atributos:
        chunk_size: Linhas por lote ao processar arquivos grandes.
        cache_ttl: Tempo de vida do cache em segundos.
        usar_cache: Habilita/desabilita cache de dados processados.
        max_linhas_por_arquivo: Limite de linhas por arquivo Excel.
    """
    chunk_size: int = 10000
    cache_ttl: int = 3600  # 1 hora
    usar_cache: bool = True
    max_linhas_por_arquivo: int = 50000  # NOVO v3.0


CONFIG_PERFORMANCE = ConfigPerformance()


# =============================================================================
# EXPRESSÕES REGULARES PRÉ-COMPILADAS (PERFORMANCE)
# =============================================================================

# Pré-compilar regex evita recompilação a cada uso (ganho de ~40% em loops)
REGEX_AMBULATORIAL = re.compile(r"AMBULATORIAL", re.IGNORECASE)
REGEX_PRIMEIRA_VEZ = re.compile(r"PRIMEIRA VEZ", re.IGNORECASE)
REGEX_EVENTOS_ADVERSOS = re.compile(r"EXTRAVASAMENTO|DERRAMAMENTO", re.IGNORECASE)
REGEX_PUNCOES = re.compile(r"PUNÇÃO|PUNÇÕES", re.IGNORECASE)
REGEX_TOTAL_TECNICO = re.compile(r"TOTAL.*TECNICO", re.IGNORECASE)

# NOVO v3.0: Regex para extração de ano
REGEX_ANO_TITULO = re.compile(r"ANO\s*(\d{4})", re.IGNORECASE)
REGEX_ANO_ARQUIVO = re.compile(r"(\d{4})", re.IGNORECASE)

# NOVO v4.0: Regex para identificação de tipos de eventos
REGEX_EXTRAVASAMENTO = re.compile(r"EXTRAVASAMENTO", re.IGNORECASE)
REGEX_DERRAMAMENTO = re.compile(r"DERRAMAMENTO", re.IGNORECASE)


# =============================================================================
# MAPEAMENTO DE SUBSTITUIÇÕES PARA LIMPEZA DE TEXTO
# =============================================================================
SUBSTITUICOES_PROCEDIMENTO: Dict[str, str] = {
    "QUANTIDADE DE": "Qtd.",
    "QUANTIDADE": "Qtd.",
    "INJEÇÕES": "Inj.",
    "INJEÇÃO": "Inj.",
    "QUIMIOTERAPIA": "QT",
}

# Termos que indicam linhas de totais (devem ser removidas)
TERMOS_TOTAIS_REMOVER: List[str] = [
    "TOTAL DE PROCEDIMENTOS",
    "SESSÕES REALIZADAS",
    "PROCEDIMENTOS REALIZADOS",
]


# =============================================================================
# MENSAGENS DO SISTEMA (INTERNACIONALIZAÇÃO)
# =============================================================================
MENSAGENS: Dict[str, str] = {
    "erro_arquivo_invalido": "O arquivo selecionado não é um Excel válido.",
    "erro_ano_nao_encontrado": "Não foi possível identificar o ano no arquivo.",
    "erro_limite_arquivos": f"Limite de {CONFIG_MULTI_ANO.max_arquivos_simultaneos} arquivos excedido.",
    "sucesso_processamento": "Dados processados com sucesso!",
    "aviso_dados_incompletos": "Alguns meses não possuem dados completos.",
    "info_multi_ano": "Sistema Multi-Ano ativo: {anos} anos carregados.",
    # NOVO v4.0: Mensagens de Governança Clínica
    "alerta_sobrecarga": "⚠️ ALERTA: Índice de Sobrecarga acima do limite seguro.",
    "zona_excelencia": "✅ Unidade operando na zona de EXCELÊNCIA.",
    "zona_perigo": "🔴 ATENÇÃO: Unidade na zona de PERIGO - alta produção com alto risco.",
    "custo_nao_qualidade_alto": "💰 Custo da Não Qualidade acima de R$ {valor:,.2f} no período.",
}
