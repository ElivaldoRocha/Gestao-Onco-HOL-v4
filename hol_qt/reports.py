"""================================================================================
MÓDULO DE GERAÇÃO DE RELATÓRIOS PDF - GESTÃO ONCO-HOL
================================================================================

Propósito:
    Gera documentos PDF formatados para impressão e arquivamento,
    com cabeçalho institucional e campos para assinatura.

Padrões Seguidos:
    - Formato A4 (210 x 297 mm)
    - Margens de 10mm
    - Fonte Arial para compatibilidade universal
    - Encoding Latin-1 para caracteres especiais do Português

VERSÃO 3.0 - MULTI-ANO:
    - Cabeçalho e corpo do parecer agora identificam claramente o Ano
    - Função gerar_pdf_gestao recebe período no formato "MÊS/ANO"
    - Suporte a análise comparativa entre anos no texto narrativo

Autor: Equipe de Informática em Saúde - HOL
Versão: 3.0.0
================================================================================
"""

import os
import re
from typing import Optional, Tuple

from fpdf import FPDF

from .analytics import AlertaSeguranca, IndicadoresMes

# =============================================================================
# CLASSE PDF CUSTOMIZADA
# =============================================================================


class RelatorioHOL(FPDF):
    """Classe PDF customizada com cabeçalho e rodapé institucionais.

    Extende FPDF para adicionar automaticamente elementos visuais
    padrão do Hospital Ophir Loyola em cada página.

    VERSÃO 3.0: Cabeçalho agora inclui período de referência (Mês/Ano).
    """

    def __init__(self, logo_path: Optional[str] = None, periodo_referencia: str = ""):
        """Inicializa o relatório.

        Args:
            logo_path: Caminho para o arquivo de logo (PNG).
            periodo_referencia: Período no formato "MÊS/ANO" ou "MÊS/ANO" (ex: "JAN./2024").

        """
        super().__init__()
        self.logo_path = logo_path
        self.periodo_referencia = periodo_referencia
        self.set_auto_page_break(auto=True, margin=25)

    def header(self):
        """Cabeçalho institucional aplicado a todas as páginas.

        VERSÃO 3.0: Inclui período de referência no subtítulo.
        """
        # Logo (se existir)
        if self.logo_path and os.path.exists(self.logo_path):
            self.image(self.logo_path, x=10, y=8, w=20)
            self.set_x(35)

        # Nome do hospital
        self.set_font("Arial", "B", 16)
        self.cell(0, 10, sanitizar_texto("HOSPITAL OPHIR LOYOLA"), ln=True, align="C")

        # Subtítulo com período
        self.set_font("Arial", "B", 12)
        subtitulo = sanitizar_texto("UNIDADE DE QUIMIOTERAPIA - RELATÓRIO DE GESTÃO")
        self.cell(0, 8, subtitulo, ln=True, align="C")

        # NOVO v3.0: Período de referência destacado
        if self.periodo_referencia:
            self.set_font("Arial", "I", 10)
            texto_periodo = sanitizar_texto(f"Período de Referência: {self.periodo_referencia}")
            self.cell(0, 6, texto_periodo, ln=True, align="C")

        # Linha separadora
        self.ln(3)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(8)

    def footer(self):
        """Rodapé com número da página e versão do sistema."""
        self.set_y(-15)
        self.set_font("Arial", "I", 8)
        self.cell(0, 5, sanitizar_texto(f"Página {self.page_no()}/{{nb}}"), align="C", ln=True)
        self.cell(
            0,
            5,
            sanitizar_texto("Enfermagem Oncológica- Sistema de Gestão Onco-HOL v4.0"),
            align="C",
        )


# =============================================================================
# FUNÇÕES DE PARSING DE PERÍODO
# =============================================================================


def extrair_mes_ano_do_periodo(periodo: str) -> Tuple[str, int]:
    """Extrai mês e ano de uma string de período.

    Analogia:
        Como um "decodificador de etiqueta" que lê diferentes formatos
        de data e extrai as informações padronizadas.

    Formatos suportados:
        - "JAN./2024" → ("JAN.", 2024)
        - "JAN/24" → ("JAN.", 2024)
        - "JAN. 2024" → ("JAN.", 2024)
        - "JANEIRO/2024" → ("JAN.", 2024)

    Args:
        periodo: String do período em qualquer formato suportado.

    Returns:
        Tupla (mes_abreviado, ano_completo).

    """
    # Mapeamento de nomes extensos para abreviações
    meses_extenso_para_abrev = {
        "JANEIRO": "JAN.",
        "FEVEREIRO": "FEV.",
        "MARCO": "MAR.",
        "MARÇO": "MAR.",
        "ABRIL": "ABR.",
        "MAIO": "MAI.",
        "JUNHO": "JUN.",
        "JULHO": "JUL.",
        "AGOSTO": "AGO.",
        "SETEMBRO": "SET.",
        "OUTUBRO": "OUT.",
        "NOVEMBRO": "NOV.",
        "DEZEMBRO": "DEZ.",
    }

    # Normalizar string
    periodo_upper = periodo.upper().strip()

    # Tentar extrair ano (4 ou 2 dígitos)
    match_ano = re.search(r"(\d{4}|\d{2})$", periodo_upper)
    if match_ano:
        ano_str = match_ano.group(1)
        ano = int(ano_str) if len(ano_str) == 4 else 2000 + int(ano_str)
    else:
        from datetime import datetime

        ano = datetime.now().year

    # Extrair mês
    # Remover ano e separadores
    mes_parte = re.sub(r"[\d/\-\s]+$", "", periodo_upper).strip()

    # Verificar se é nome extenso
    for extenso, abrev in meses_extenso_para_abrev.items():
        if extenso in mes_parte:
            return (abrev, ano)

    # Se já é abreviação, normalizar
    mes_abrev = mes_parte.replace(".", "").strip()
    if len(mes_abrev) == 3:
        return (f"{mes_abrev}.", ano)

    # Fallback
    return (periodo_upper.split("/")[0] if "/" in periodo_upper else periodo_upper, ano)


def formatar_periodo_extenso(periodo: str) -> str:
    """Converte período abreviado para formato extenso.

    Args:
        periodo: Período no formato "MÊS/ANO" (ex: "JAN./2024" ou "JAN/24").

    Returns:
        String formatada (ex: "Janeiro de 2024").

    """
    mes, ano = extrair_mes_ano_do_periodo(periodo)

    meses_extenso = {
        "JAN.": "Janeiro",
        "FEV.": "Fevereiro",
        "MAR.": "Março",
        "ABR.": "Abril",
        "MAI.": "Maio",
        "JUN.": "Junho",
        "JUL.": "Julho",
        "AGO.": "Agosto",
        "SET.": "Setembro",
        "OUT.": "Outubro",
        "NOV.": "Novembro",
        "DEZ.": "Dezembro",
    }

    nome_mes = meses_extenso.get(mes.upper(), mes)
    return f"{nome_mes} de {ano}"


# =============================================================================
# FUNÇÕES DE GERAÇÃO DE CONTEÚDO
# =============================================================================


def sanitizar_texto(texto: str) -> str:
    """Remove ou substitui caracteres incompatíveis com Latin-1.

    FPDF usa encoding Latin-1 que não suporta todos os caracteres
    Unicode. Esta função faz a conversão segura.

    Args:
        texto: String original (UTF-8).

    Returns:
        String compatível com Latin-1.

    """
    # Mapeamento de caracteres especiais
    substituicoes = {
        "–": "-",
        "—": "-",
        "'": "'",
        "'": "'",
        """: '"',
        """: '"',
        "…": "...",
        "•": "*",
        "→": "->",
        "←": "<-",
        "↑": "^",
        "↓": "v",
        "×": "x",
        "÷": "/",
        "≤": "<=",
        "≥": ">=",
        "≠": "!=",
        "≈": "~",
        "°": "o",
        "²": "2",
        "³": "3",
    }

    for original, substituto in substituicoes.items():
        texto = texto.replace(original, substituto)

    # Fallback: remove caracteres não-latin1
    return texto.encode("latin-1", "replace").decode("latin-1")


def gerar_parecer_automatico(
    periodo: str, indicadores: IndicadoresMes, alerta: AlertaSeguranca
) -> str:
    """Gera texto narrativo automático baseado nos indicadores.

    VERSÃO 3.0: Agora recebe período no formato "MÊS/ANO" e identifica
    claramente o ano no corpo do parecer.

    Analogia:
        Como um "template inteligente" que preenche automaticamente
        um parecer técnico com os números do período, similar a uma
        mala direta que personaliza cartas com dados de cada cliente.

    Args:
        periodo: Período de referência (ex: "JAN./2024" ou "JAN/24").
        indicadores: Estrutura com valores calculados.
        alerta: Estrutura com avaliação de segurança.

    Returns:
        Texto formatado pronto para o PDF.

    """
    # Extrair mês e ano do período
    mes, ano = extrair_mes_ano_do_periodo(periodo)
    periodo_extenso = formatar_periodo_extenso(periodo)

    # Determinar classificação de segurança
    if alerta.nivel == "verde":
        classificacao_seguranca = "dentro dos padrões aceitáveis de segurança"
    elif alerta.nivel == "amarelo":
        classificacao_seguranca = "em nível de atenção, requerendo monitoramento"
    else:
        classificacao_seguranca = "em nível crítico, demandando intervenção imediata"

    # Determinar tendência de complexidade
    if indicadores.complexidade_mom > 10:
        tendencia_complexidade = "aumento significativo"
    elif indicadores.complexidade_mom < -10:
        tendencia_complexidade = "redução significativa"
    else:
        tendencia_complexidade = "estabilidade"

    parecer = f"""PARECER TÉCNICO DE ENFERMAGEM ONCOLÓGICA
Período de Referência: {periodo_extenso}
Ano: {ano}

1. RESUMO OPERACIONAL:
No período de {periodo_extenso}, a unidade registrou o atendimento de {indicadores.pacientes} pacientes em regime ambulatorial, dos quais {indicadores.pacientes_novos} foram pacientes de primeira vez. O volume total de procedimentos assistenciais realizados pela equipe de enfermagem somou {indicadores.producao} ações, resultando em um índice de intensidade de {indicadores.intensidade:.1f} procedimentos por paciente.

2. SEGURANÇA E QUALIDADE ASSISTENCIAL:
Foram registrados {indicadores.intercorrencias} eventos adversos (extravasamentos e/ou derramamentos de quimioterápicos). Estatisticamente, isso representa uma taxa de {indicadores.taxa_eventos_1k:.2f} eventos para cada 1.000 procedimentos realizados. Este indicador encontra-se {classificacao_seguranca}.

3. COMPLEXIDADE E DEMANDA DE RECURSOS:
Observou-se {tendencia_complexidade} na complexidade assistencial, com variação de {indicadores.complexidade_mom:+.1f}% em relação ao período anterior. Com base no volume de punções realizadas ({indicadores.puncoes} procedimentos), estima-se a necessidade de aproximadamente {int(indicadores.puncoes * 1.2)} dispositivos de punção venosa para manutenção do estoque de segurança no próximo ciclo.

4. CONTEXTO HISTÓRICO (ANO {ano}):
Este relatório faz parte da série histórica do ano de {ano}, permitindo comparações com períodos anteriores e análise de tendências de longo prazo através do Sistema de Inteligência Multi-Ano.

5. CONSIDERAÇÕES FINAIS:
O presente relatório baseia-se nos dados estatísticos processados pelo sistema de indicadores Gestão Onco-HOL v4.0 e tem por objetivo subsidiar a tomada de decisão gerencial e a manutenção da qualidade assistencial.

---
Este documento foi gerado automaticamente pelo Sistema de Inteligência de Dados - Enfermagem Oncológica.
Versão do Sistema: 4.0 (Multi-Ano com Governança Clínica)
"""

    return parecer


def gerar_pdf_gestao(periodo: str, texto_relatorio: str, logo_path: Optional[str] = None) -> bytes:
    """Gera o arquivo PDF completo do relatório de gestão.

    VERSÃO 3.0: Agora recebe período no formato "MÊS/ANO" e inclui
    o ano no cabeçalho e título do documento.

    Args:
        periodo: Período de referência (ex: "JAN./2024" ou "JAN/24").
        texto_relatorio: Conteúdo textual do parecer.
        logo_path: Caminho opcional para o logo.

    Returns:
        Bytes do arquivo PDF para download.

    """
    # Extrair informações do período
    mes, ano = extrair_mes_ano_do_periodo(periodo)
    periodo_extenso = formatar_periodo_extenso(periodo)

    # Criar PDF com período de referência
    pdf = RelatorioHOL(logo_path, periodo_referencia=periodo_extenso)
    pdf.alias_nb_pages()  # Habilita contagem total de páginas
    pdf.add_page()

    # Título do relatório com ano destacado
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, sanitizar_texto(f"Análise do Período: {periodo_extenso}"), ln=True)
    pdf.set_font("Arial", "B", 11)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, sanitizar_texto(f"Ano de Referência: {ano}"), ln=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(5)

    # Conteúdo principal
    pdf.set_font("Arial", "", 11)
    texto_limpo = sanitizar_texto(texto_relatorio)
    pdf.multi_cell(0, 8, texto_limpo)

    # Espaço para assinatura
    pdf.ln(20)
    pdf.line(40, pdf.get_y(), 170, pdf.get_y())
    pdf.ln(3)
    pdf.set_font("Arial", "I", 10)
    pdf.cell(
        0, 10, sanitizar_texto("Responsável Técnico / Gerência de Enfermagem"), ln=True, align="C"
    )

    # Data de emissão
    pdf.ln(5)
    pdf.set_font("Arial", "I", 9)
    from datetime import datetime

    data_emissao = datetime.now().strftime("%d/%m/%Y às %H:%M")
    pdf.cell(0, 10, sanitizar_texto(f"Documento emitido em: {data_emissao}"), ln=True, align="C")

    return pdf.output(dest="S").encode("latin-1")


# =============================================================================
# FUNÇÕES AUXILIARES DE FORMATAÇÃO (COMPATIBILIDADE)
# =============================================================================


def formatar_data_extenso(mes: str, ano: int = 2024) -> str:
    """Converte abreviação de mês para formato extenso.

    Mantida para compatibilidade com versões anteriores.

    Args:
        mes: Abreviação (ex: "JAN.").
        ano: Ano de referência.

    Returns:
        String formatada (ex: "Janeiro de 2024").

    """
    return formatar_periodo_extenso(f"{mes}/{ano}")
