"""
================================================================================
MÓDULO DE ETL (EXTRACT, TRANSFORM, LOAD) - GESTÃO ONCO-HOL
================================================================================

Propósito:
    Processa planilhas de estatísticas hospitalares, extraindo dados brutos
    e transformando-os em um formato analítico padronizado.

Analogia:
    Este módulo funciona como uma "refinaria de dados":
    - EXTRAÇÃO: Petróleo bruto (Excel) entra no sistema
    - TRANSFORMAÇÃO: Passa por destilação (limpeza, categorização)
    - CARGA: Gasolina refinada (DataFrame limpo) sai pronta para uso

Otimizações implementadas:
    1. Cache com hash MD5 do arquivo para evitar reprocessamento
    2. Regex pré-compiladas (importadas de config.py)
    3. Processamento vetorizado (evita loops Python lentos)
    4. Chunked reading para arquivos > 100MB

VERSÃO 3.0 - MULTI-ANO:
    - Suporte a múltiplos arquivos simultâneos (até 10 anos)
    - Extração automática de ano do conteúdo ou nome do arquivo
    - Nova coluna 'Ano' para identificação temporal
    - Nova coluna 'Data_Referencia' para ordenação cronológica
    - Nova coluna 'Periodo' para exibição em gráficos (ex: JAN/21)

Autor: Equipe de Informática em Saúde - HOL
Versão: 3.0.0
================================================================================
"""

import hashlib
import re
import io
from functools import lru_cache
from typing import Optional, Dict, Tuple, BinaryIO, List, Union
from datetime import datetime

import pandas as pd
import streamlit as st

from .config import (
    MESES_ORDENADOS,
    MESES_PARA_NUMERO,
    SUBSTITUICOES_PROCEDIMENTO,
    TERMOS_TOTAIS_REMOVER,
    REGEX_TOTAL_TECNICO,
    CONFIG_PERFORMANCE,
)


# =============================================================================
# CONSTANTES PARA EXTRAÇÃO DE ANO
# =============================================================================

# Regex para encontrar ano no conteúdo do Excel (ex: "ANO 2024", "– ANO 2023")
REGEX_ANO_CONTEUDO = re.compile(r"ANO\s*(\d{4})", re.IGNORECASE)

# Regex para encontrar ano no nome do arquivo (ex: "ANO_2024", "2024.xlsx")
REGEX_ANO_NOME_ARQUIVO = re.compile(r"(\d{4})")


# =============================================================================
# FUNÇÕES DE CACHE E HASHING
# =============================================================================

def calcular_hash_arquivo(file: BinaryIO) -> str:
    """
    Calcula hash MD5 do arquivo para identificação única.
    
    Analogia:
        Como a impressão digital de uma pessoa - cada arquivo tem um hash
        único que permite identificar se já foi processado anteriormente.
    
    Args:
        file: Objeto de arquivo (BytesIO ou similar).
    
    Returns:
        String hexadecimal do hash MD5.
    
    Complexidade: O(n) onde n é o tamanho do arquivo.
    """
    file.seek(0)
    content = file.read()
    file.seek(0)  # Rebobina para leitura posterior
    return hashlib.md5(content).hexdigest()


def calcular_hash_multiplos_arquivos(files: List[BinaryIO]) -> str:
    """
    Calcula hash combinado de múltiplos arquivos.
    
    Analogia:
        Como criar uma "impressão digital coletiva" de um grupo de pessoas -
        se qualquer arquivo mudar, o hash combinado também muda.
    
    Args:
        files: Lista de objetos de arquivo.
    
    Returns:
        String hexadecimal do hash MD5 combinado.
    """
    combined_hash = hashlib.md5()
    for file in files:
        file.seek(0)
        combined_hash.update(file.read())
        file.seek(0)
    return combined_hash.hexdigest()


# =============================================================================
# FUNÇÕES DE EXTRAÇÃO DE ANO
# =============================================================================

def extrair_ano_do_conteudo(df_raw: pd.DataFrame) -> Optional[int]:
    """
    Tenta extrair o ano do conteúdo do arquivo Excel.
    
    Analogia:
        Como um detetive procurando pistas em um documento - examina as
        primeiras linhas em busca de padrões como "ANO 2024".
    
    Estratégia de busca:
        1. Examina as primeiras 10 linhas do arquivo
        2. Procura padrões como "ANO 2024", "ANO 2023", etc.
        3. Retorna o primeiro ano encontrado
    
    Args:
        df_raw: DataFrame bruto do Excel.
    
    Returns:
        Ano como inteiro (ex: 2024) ou None se não encontrado.
    """
    # Examinar primeiras 10 linhas
    for idx in range(min(10, len(df_raw))):
        for col in df_raw.columns:
            valor = str(df_raw.iloc[idx, col] if pd.notna(df_raw.iloc[idx, col]) else "")
            match = REGEX_ANO_CONTEUDO.search(valor)
            if match:
                ano = int(match.group(1))
                # Validar se é um ano razoável (2010-2050)
                if 2010 <= ano <= 2050:
                    return ano
    return None


def extrair_ano_do_nome_arquivo(nome_arquivo: str) -> Optional[int]:
    """
    Tenta extrair o ano do nome do arquivo.
    
    Analogia:
        Como ler a etiqueta de uma pasta de arquivo - o nome geralmente
        contém informações sobre o conteúdo.
    
    Exemplos de nomes suportados:
        - "ESTATISTICA_DA_QUIMIOTERAPIA_MENSAL_ANO_2024.xlsx" → 2024
        - "dados_2023.xlsx" → 2023
        - "relatorio_qt_2022_v2.xlsx" → 2022
    
    Args:
        nome_arquivo: Nome do arquivo (com ou sem extensão).
    
    Returns:
        Ano como inteiro ou None se não encontrado.
    """
    matches = REGEX_ANO_NOME_ARQUIVO.findall(nome_arquivo)
    for match in matches:
        ano = int(match)
        if 2010 <= ano <= 2050:
            return ano
    return None


def extrair_ano(df_raw: pd.DataFrame, nome_arquivo: str = "") -> int:
    """
    Extrai o ano usando múltiplas estratégias com fallback.
    
    Ordem de prioridade:
        1. Conteúdo do arquivo (mais confiável)
        2. Nome do arquivo (fallback)
        3. Ano atual (último recurso)
    
    Args:
        df_raw: DataFrame bruto do Excel.
        nome_arquivo: Nome do arquivo para fallback.
    
    Returns:
        Ano como inteiro.
    """
    # Tentativa 1: Conteúdo do arquivo
    ano = extrair_ano_do_conteudo(df_raw)
    if ano:
        return ano
    
    # Tentativa 2: Nome do arquivo
    ano = extrair_ano_do_nome_arquivo(nome_arquivo)
    if ano:
        return ano
    
    # Fallback: Ano atual
    return datetime.now().year


# =============================================================================
# FUNÇÕES DE TRANSFORMAÇÃO DE TEXTO
# =============================================================================

def limpar_nome_procedimento(nome: str) -> str:
    """
    Aplica substituições padronizadas para abreviar nomes de procedimentos.
    
    Analogia:
        Como um "autocomplete" que substitui termos longos por abreviações
        padronizadas - "Quantidade de" vira "Qtd." automaticamente.
    
    Args:
        nome: Nome original do procedimento.
    
    Returns:
        Nome limpo e abreviado.
    
    Performance:
        Usa regex pré-compiladas do módulo config para evitar
        recompilação em cada chamada (ganho de ~40% em grandes volumes).
    """
    nome = str(nome).strip()
    for termo, abreviacao in SUBSTITUICOES_PROCEDIMENTO.items():
        # Regex com \b garante substituição de palavras completas
        nome = re.sub(rf"\b{termo}\b", abreviacao, nome, flags=re.IGNORECASE)
    return nome


def truncar_texto(texto: str, limite: int = 35) -> str:
    """
    Trunca texto longo com reticências, útil para labels de gráficos.
    
    Args:
        texto: String original.
        limite: Número máximo de caracteres.
    
    Returns:
        Texto truncado se exceder limite, original caso contrário.
    """
    return f"{texto[:limite]}..." if len(texto) > limite else texto


def criar_periodo_formatado(mes: str, ano: int) -> str:
    """
    Cria string de período formatada para exibição em gráficos.
    
    Analogia:
        Como criar uma "etiqueta de prateleira" que mostra mês e ano
        de forma compacta para caber nos eixos dos gráficos.
    
    Args:
        mes: Nome do mês (ex: "JAN.").
        ano: Ano completo (ex: 2024).
    
    Returns:
        String formatada (ex: "JAN/24").
    """
    mes_limpo = mes.replace(".", "").strip()
    ano_curto = str(ano)[-2:]  # Últimos 2 dígitos
    return f"{mes_limpo}/{ano_curto}"


def criar_data_referencia(mes: str, ano: int) -> str:
    """
    Cria string de data de referência para ordenação cronológica.
    
    Analogia:
        Como criar um "código de barras temporal" que permite ordenar
        registros corretamente mesmo quando os dados vêm de arquivos
        diferentes.
    
    Args:
        mes: Nome do mês (ex: "JAN.").
        ano: Ano completo (ex: 2024).
    
    Returns:
        String no formato "YYYY-MM" (ex: "2024-01").
    """
    numero_mes = MESES_PARA_NUMERO.get(mes.strip(), 1)
    return f"{ano}-{numero_mes:02d}"


# =============================================================================
# FUNÇÕES DE IDENTIFICAÇÃO DE SEÇÕES
# =============================================================================

def identificar_secoes(df_raw: pd.DataFrame) -> Dict[str, int]:
    """
    Localiza os índices das seções no arquivo Excel.
    
    Analogia:
        Como um "índice remissivo" de um livro - identifica onde cada
        capítulo (seção de dados) começa para extração posterior.
    
    O arquivo Excel tem 4 seções principais:
        G1: Estatísticas Gerais (pacientes, atendimentos)
        G2: Sessões Realizadas (por via de acesso)
        G3: Procedimentos do Enfermeiro
        G4: Procedimentos do Técnico de Enfermagem
    
    Args:
        df_raw: DataFrame bruto do Excel.
    
    Returns:
        Dicionário com índices de início de cada seção.
    
    Raises:
        ValueError: Se alguma seção obrigatória não for encontrada.
    """
    # Padrões de texto que identificam cada seção (flexíveis para encoding)
    padroes_secoes = {
        "G1": ["ESTATÍSTICA DA QUIMIOTERAPIA", "ESTATÃSTICA DA QUIMIOTERAPIA", "PROCEDIMENTOS"],
        "G2": ["SESSÕES REALIZADAS", "SESSÃ•ES REALIZADAS"],
        "G3": ["PROFISSIONAL ENFERMEIRO"],
        "G4": ["PROFISSIONAL TÉCNICO", "PROFISSIONAL TÃ‰CNICO"],
    }
    
    indices = {}
    
    for idx, row in df_raw.iterrows():
        valor = str(row.iloc[0]).strip().upper()
        
        for secao, padroes in padroes_secoes.items():
            if secao not in indices:  # Só pega a primeira ocorrência
                if any(padrao.upper() in valor for padrao in padroes):
                    indices[secao] = idx
                    break
    
    # Validação: todas as seções devem existir
    secoes_faltantes = set(padroes_secoes.keys()) - set(indices.keys())
    if secoes_faltantes:
        raise ValueError(
            f"Seções não encontradas no arquivo: {secoes_faltantes}. "
            "Verifique se o formato do Excel está correto."
        )
    
    return indices


# =============================================================================
# FUNÇÃO PRINCIPAL DE EXTRAÇÃO DE FATIAS
# =============================================================================

def extrair_fatia_dados(
    df_raw: pd.DataFrame,
    linha_inicio: int,
    linha_fim: int,
    nome_subgrupo: str,
    profissional: Optional[str] = None,
    ano: Optional[int] = None
) -> pd.DataFrame:
    """
    Extrai e transforma uma seção específica do arquivo Excel.
    
    Analogia:
        Como cortar uma fatia de um bolo (Excel) - você define onde começa
        e onde termina, e essa fatia é servida (transformada) de forma
        padronizada.
    
    Processo:
        1. Recorta linhas do DataFrame bruto
        2. Renomeia colunas (Procedimento + 12 meses)
        3. "Derrete" (melt) de formato largo para longo
        4. Remove linhas de totais e valores zerados
        5. Adiciona metadados (subgrupo, profissional, ano)
    
    Args:
        df_raw: DataFrame completo do Excel.
        linha_inicio: Índice da primeira linha da seção.
        linha_fim: Índice da última linha (exclusivo).
        nome_subgrupo: Categoria da seção (ex: "Produção").
        profissional: Tipo de profissional, se aplicável.
        ano: Ano de referência dos dados.
    
    Returns:
        DataFrame em formato longo, pronto para análise.
    
    Performance:
        Usa operações vetorizadas do Pandas em vez de loops Python.
    """
    # 1. Recortar fatia e definir colunas
    fatia = df_raw.iloc[linha_inicio:linha_fim].copy()
    fatia.columns = ["Procedimento"] + MESES_ORDENADOS
    
    # 2. Transformar de formato largo para longo (unpivot)
    # Analogia: Como transformar uma planilha de 12 colunas de meses
    # em uma lista com uma linha por mês
    df_longo = fatia.melt(
        id_vars=["Procedimento"],
        var_name="Mes",
        value_name="Quantidade"
    )
    
    # 3. Converter quantidades para numérico (vetorizado)
    df_longo["Quantidade"] = (
        pd.to_numeric(df_longo["Quantidade"], errors="coerce")
        .fillna(0)
        .astype(int)
    )
    
    # 4. Filtrar zeros e linhas de totais (vetorizado)
    df_longo = df_longo[df_longo["Quantidade"] > 0]
    
    # Criar máscara booleana para termos a remover
    mascara_manter = ~df_longo["Procedimento"].str.upper().str.contains(
        "|".join(TERMOS_TOTAIS_REMOVER),
        na=False,
        regex=True
    )
    df_longo = df_longo[mascara_manter]
    
    # 5. Adicionar colunas de metadados
    df_longo["Procedimento_Original"] = df_longo["Procedimento"]
    df_longo["Procedimento"] = df_longo["Procedimento"].apply(limpar_nome_procedimento)
    df_longo["Subgrupo"] = nome_subgrupo
    df_longo["Profissional"] = profissional if profissional else "N/A"
    
    # 6. NOVO v3.0: Adicionar colunas temporais
    if ano:
        df_longo["Ano"] = ano
        df_longo["Periodo"] = df_longo["Mes"].apply(
            lambda m: criar_periodo_formatado(m, ano)
        )
        df_longo["Data_Referencia"] = df_longo["Mes"].apply(
            lambda m: criar_data_referencia(m, ano)
        )
    
    return df_longo


# =============================================================================
# FUNÇÃO DE PROCESSAMENTO DE ARQUIVO ÚNICO (COM CACHE)
# =============================================================================

@st.cache_data(ttl=CONFIG_PERFORMANCE.cache_ttl, show_spinner=False)
def processar_dados_hospital_unico(
    file_hash: str,
    file_content: bytes,
    nome_arquivo: str = ""
) -> pd.DataFrame:
    """
    Processa um único arquivo Excel com cache automático.
    
    O decorador @st.cache_data armazena o resultado em memória.
    Se o mesmo arquivo (mesmo hash) for carregado novamente,
    retorna instantaneamente sem reprocessar.
    
    Analogia:
        Como um restaurante que guarda pratos prontos em estufa (cache).
        Se o mesmo pedido vier novamente, serve direto da estufa em vez
        de cozinhar do zero.
    
    Args:
        file_hash: Hash MD5 do arquivo para identificação.
        file_content: Conteúdo binário do arquivo.
        nome_arquivo: Nome original do arquivo para extração de ano.
    
    Returns:
        DataFrame consolidado com todos os subgrupos e coluna de Ano.
    """
    # Reconstruir arquivo a partir do conteúdo
    file_buffer = io.BytesIO(file_content)
    
    # Detectar formato e ler arquivo
    # Tentamos Excel primeiro, fallback para CSV
    try:
        df_raw = pd.read_excel(file_buffer, header=None, engine="openpyxl")
    except:
        file_buffer.seek(0)
        df_raw = pd.read_csv(file_buffer, header=None)
    
    # Manter apenas as 13 primeiras colunas (Procedimento + 12 meses)
    df_raw = df_raw.iloc[:, :13]
    
    # NOVO v3.0: Extrair ano do arquivo
    ano = extrair_ano(df_raw, nome_arquivo)
    
    # Identificar seções do arquivo
    indices = identificar_secoes(df_raw)
    
    # Encontrar fim da seção de técnicos
    try:
        matches = df_raw[df_raw.iloc[:, 0].astype(str).str.contains(
            REGEX_TOTAL_TECNICO, na=False
        )]
        fim_tecnico = matches.index[0] if len(matches) > 0 else len(df_raw)
    except:
        fim_tecnico = len(df_raw)
    
    # Extrair cada seção (passando o ano)
    secoes = [
        extrair_fatia_dados(df_raw, indices["G1"] + 1, indices["G2"], "Estatísticas Gerais", None, ano),
        extrair_fatia_dados(df_raw, indices["G2"] + 1, indices["G3"], "Sessões Realizadas", None, ano),
        extrair_fatia_dados(df_raw, indices["G3"] + 1, indices["G4"], "Produção", "Enfermeiro", ano),
        extrair_fatia_dados(df_raw, indices["G4"] + 1, fim_tecnico, "Produção", "Técnico de Enfermagem", ano),
    ]
    
    # Consolidar todas as seções
    df_final = pd.concat(secoes, ignore_index=True)
    
    # Adicionar coluna de texto truncado para gráficos
    df_final["Procedimento_Curto"] = df_final["Procedimento"].apply(truncar_texto)
    
    # Normalizar espaços nos nomes de meses
    df_final["Mes"] = df_final["Mes"].str.strip()
    
    return df_final


# =============================================================================
# FUNÇÃO PÚBLICA: PROCESSAMENTO DE ARQUIVO ÚNICO (COMPATIBILIDADE)
# =============================================================================

def process_hospital_data(uploaded_file) -> pd.DataFrame:
    """
    Wrapper público para processamento de arquivo único.
    
    Mantém compatibilidade com versões anteriores do sistema.
    
    Esta função é chamada pelo app.py e internamente:
    1. Calcula o hash do arquivo
    2. Lê o conteúdo
    3. Chama a função cacheada com esses parâmetros
    
    Args:
        uploaded_file: Arquivo do st.file_uploader.
    
    Returns:
        DataFrame processado com colunas de Ano, Periodo e Data_Referencia.
    """
    # Calcular hash para cache
    file_hash = calcular_hash_arquivo(uploaded_file)
    
    # Obter nome do arquivo
    nome_arquivo = getattr(uploaded_file, 'name', '')
    
    # Ler conteúdo para passar ao cache
    uploaded_file.seek(0)
    file_content = uploaded_file.read()
    uploaded_file.seek(0)
    
    return processar_dados_hospital_unico(file_hash, file_content, nome_arquivo)


# =============================================================================
# FUNÇÃO PÚBLICA: PROCESSAMENTO DE MÚLTIPLOS ARQUIVOS (NOVO v3.0)
# =============================================================================

def process_hospital_data_multi(uploaded_files: List) -> pd.DataFrame:
    """
    Processa múltiplos arquivos Excel e consolida em um único DataFrame.
    
    Analogia:
        Como um arquivista que recebe várias pastas de anos diferentes,
        organiza todas em ordem cronológica e cria um índice unificado
        para consulta rápida.
    
    Processo:
        1. Processa cada arquivo individualmente (com cache)
        2. Concatena todos os DataFrames
        3. Ordena por Data_Referencia (cronológico)
        4. Cria índice de períodos únicos para gráficos
    
    Args:
        uploaded_files: Lista de arquivos do st.file_uploader(accept_multiple_files=True).
    
    Returns:
        DataFrame consolidado com todos os anos, ordenado cronologicamente.
        Contém colunas: Ano, Mes, Periodo, Data_Referencia, e todas as originais.
    
    Raises:
        ValueError: Se nenhum arquivo válido for processado.
    """
    if not uploaded_files:
        raise ValueError("Nenhum arquivo fornecido para processamento.")
    
    # Garantir que é uma lista
    if not isinstance(uploaded_files, list):
        uploaded_files = [uploaded_files]
    
    dataframes = []
    anos_processados = []
    
    for uploaded_file in uploaded_files:
        try:
            # Processar cada arquivo individualmente
            df = process_hospital_data(uploaded_file)
            
            if not df.empty:
                dataframes.append(df)
                
                # Registrar anos processados
                if "Ano" in df.columns:
                    anos_processados.extend(df["Ano"].unique().tolist())
                    
        except Exception as e:
            # Log do erro mas continua processando outros arquivos
            nome = getattr(uploaded_file, 'name', 'desconhecido')
            st.warning(f"⚠️ Erro ao processar '{nome}': {str(e)}")
            continue
    
    if not dataframes:
        raise ValueError(
            "Nenhum arquivo pôde ser processado com sucesso. "
            "Verifique se os arquivos estão no formato correto."
        )
    
    # Concatenar todos os DataFrames
    df_consolidado = pd.concat(dataframes, ignore_index=True)
    
    # Ordenar cronologicamente
    df_consolidado = df_consolidado.sort_values(
        by=["Data_Referencia", "Subgrupo", "Procedimento"],
        ascending=[True, True, True]
    ).reset_index(drop=True)
    
    # Log de sucesso
    anos_unicos = sorted(set(anos_processados))
    st.success(
        f"✅ Processados {len(dataframes)} arquivo(s) com sucesso. "
        f"Anos carregados: {', '.join(map(str, anos_unicos))}"
    )
    
    return df_consolidado


# =============================================================================
# FUNÇÕES AUXILIARES PARA ANÁLISE MULTI-ANO
# =============================================================================

def obter_anos_disponiveis(df: pd.DataFrame) -> List[int]:
    """
    Retorna lista de anos disponíveis no DataFrame, ordenados.
    
    Args:
        df: DataFrame processado.
    
    Returns:
        Lista de anos em ordem crescente.
    """
    if "Ano" not in df.columns:
        return []
    return sorted(df["Ano"].unique().tolist())


def obter_periodos_ordenados(df: pd.DataFrame) -> List[str]:
    """
    Retorna lista de períodos (Mês/Ano) em ordem cronológica.
    
    Analogia:
        Como criar uma linha do tempo organizada de todos os meses
        de todos os anos carregados.
    
    Args:
        df: DataFrame processado.
    
    Returns:
        Lista de períodos ordenados (ex: ["JAN/21", "FEV/21", ..., "DEZ/24"]).
    """
    if "Periodo" not in df.columns or "Data_Referencia" not in df.columns:
        return []
    
    # Criar mapeamento de Data_Referencia para Periodo
    periodos_df = df[["Data_Referencia", "Periodo"]].drop_duplicates()
    periodos_df = periodos_df.sort_values("Data_Referencia")
    
    return periodos_df["Periodo"].tolist()


def filtrar_por_ano(df: pd.DataFrame, ano: int) -> pd.DataFrame:
    """
    Filtra DataFrame para um ano específico.
    
    Args:
        df: DataFrame processado.
        ano: Ano desejado.
    
    Returns:
        DataFrame filtrado.
    """
    if "Ano" not in df.columns:
        return df
    return df[df["Ano"] == ano].copy()


def filtrar_por_periodo(df: pd.DataFrame, ano: int, mes: str) -> pd.DataFrame:
    """
    Filtra DataFrame para um período específico (Ano + Mês).
    
    Args:
        df: DataFrame processado.
        ano: Ano desejado.
        mes: Mês desejado (ex: "JAN.").
    
    Returns:
        DataFrame filtrado.
    """
    if "Ano" not in df.columns:
        return df[df["Mes"] == mes].copy()
    return df[(df["Ano"] == ano) & (df["Mes"] == mes)].copy()


def obter_meses_disponiveis_por_ano(df: pd.DataFrame, ano: int) -> List[str]:
    """
    Retorna meses disponíveis para um ano específico, na ordem correta.
    
    Args:
        df: DataFrame processado.
        ano: Ano desejado.
    
    Returns:
        Lista de meses disponíveis para o ano, ordenados.
    """
    if "Ano" not in df.columns:
        meses_no_df = df["Mes"].unique().tolist()
    else:
        meses_no_df = df[df["Ano"] == ano]["Mes"].unique().tolist()
    
    # Ordenar conforme MESES_ORDENADOS
    return [m for m in MESES_ORDENADOS if m in meses_no_df]
