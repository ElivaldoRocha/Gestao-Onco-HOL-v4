"""
================================================================================
MÓDULO DE VISUALIZAÇÃO DE DADOS - GESTÃO ONCO-HOL
================================================================================

Propósito:
    Centraliza a criação de gráficos e elementos visuais, garantindo
    consistência visual em todo o dashboard.

Princípios de Design Implementados:

    1. HIERARQUIA VISUAL
       Títulos grandes (26px) > Legendas médias (18px) > Labels (16px)
       
    2. ACESSIBILIDADE
       Cores com contraste WCAG AA para daltonismo.
       
    3. RESPONSIVIDADE
       Gráficos se adaptam ao container com width="stretch".

VERSÃO 3.0 - MULTI-ANO:
    - Eixo X agora exibe Mês/Ano (ex: JAN/21, FEV/21, ...)
    - Suporte a zoom e scroll lateral para séries longas
    - Novos gráficos comparativos anuais
    - Gráficos de evolução multi-ano

Autor: Equipe de Informática em Saúde - HOL
Versão: 4.0.0
================================================================================
"""

from typing import Optional, List, Dict, Any
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .config import (
    PALETA, 
    MESES_ORDENADOS,
    CONFIG_MATRIZ_RISCO,
    CONFIG_INDICE_SOBRECARGA,
)


# =============================================================================
# CONFIGURAÇÃO BASE DE LAYOUT
# =============================================================================

def obter_layout_base() -> Dict[str, Any]:
    """
    Retorna configuração base de layout para todos os gráficos.
    
    Isso garante consistência visual sem repetir código.
    
    Returns:
        Dicionário com configurações de layout Plotly.
    """
    return {
        "font": dict(size=16, color=PALETA.texto),
        "legend": dict(
            font=dict(size=18),
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
        "margin": dict(l=50, r=50, t=120, b=50),
        "paper_bgcolor": "white",
        "plot_bgcolor": "white",
    }


def obter_layout_multi_ano() -> Dict[str, Any]:
    """
    Retorna configuração de layout otimizada para séries multi-ano.
    
    VERSÃO 3.0: Inclui configurações para zoom e scroll lateral.
    
    Returns:
        Dicionário com configurações de layout Plotly para séries longas.
    """
    layout = obter_layout_base()
    layout.update({
        "xaxis": dict(
            rangeslider=dict(visible=True, thickness=0.05),  # Slider para navegação
            type="category",  # Trata eixo X como categorias
        ),
        "margin": dict(l=50, r=50, t=120, b=80),  # Mais espaço para labels
    })
    return layout


def aplicar_estilo_padrao(
    fig: go.Figure,
    titulo: str,
    subtitulo: Optional[str] = None,
    multi_ano: bool = False
) -> go.Figure:
    """
    Aplica estilo institucional padrão a qualquer gráfico Plotly.
    
    Analogia:
        Como uma "marca d'água institucional" que é aplicada em todos
        os documentos oficiais para manter identidade visual.
    
    Args:
        fig: Figura Plotly a ser estilizada.
        titulo: Título principal do gráfico.
        subtitulo: Texto opcional abaixo do título.
        multi_ano: Se True, aplica layout otimizado para séries longas.
    
    Returns:
        Figura com estilo aplicado.
    """
    titulo_completo = titulo
    if subtitulo:
        titulo_completo = f"{titulo}<br><sup style='color:gray'>{subtitulo}</sup>"
    
    layout_base = obter_layout_multi_ano() if multi_ano else obter_layout_base()
    layout_base["title"] = dict(text=titulo_completo, font=dict(size=26))
    
    fig.update_layout(**layout_base)
    fig.update_xaxes(tickfont=dict(size=14), showgrid=True, gridcolor="#f0f0f0", tickangle=-45)
    fig.update_yaxes(tickfont=dict(size=16), showgrid=True, gridcolor="#f0f0f0")
    
    return fig


# =============================================================================
# GRÁFICOS DE PRODUÇÃO DETALHADA (TAB 1)
# =============================================================================

def criar_grafico_sessoes_via_acesso(df_sessoes: pd.DataFrame) -> go.Figure:
    """
    Cria gráfico de barras horizontais mostrando sessões por via de acesso.
    
    Vias de acesso comuns em quimioterapia:
        - EV (Endovenosa): Aplicação direta na veia
        - IM (Intramuscular): No músculo
        - SC (Subcutânea): Sob a pele
        - Cateter Port-a-Cath: Dispositivo implantado
    
    Args:
        df_sessoes: DataFrame filtrado com subgrupo "Sessões Realizadas".
    
    Returns:
        Figura Plotly pronta para exibição.
    """
    fig = px.bar(
        df_sessoes,
        x="Quantidade",
        y="Procedimento",
        orientation="h",
        color_discrete_sequence=[PALETA.sucesso],
        text_auto=True,
    )
    
    return aplicar_estilo_padrao(fig, "Sessões Realizadas por Via de Acesso")


def criar_grafico_carga_trabalho(df_producao: pd.DataFrame) -> go.Figure:
    """
    Cria gráfico de pizza (donut) mostrando distribuição de trabalho
    entre Enfermeiro e Técnico de Enfermagem.
    
    Analogia:
        Como um gráfico de "fatia do bolo" - mostra quem ficou com
        qual parte do trabalho total.
    
    Args:
        df_producao: DataFrame filtrado com subgrupo "Produção".
    
    Returns:
        Figura Plotly com gráfico de rosca.
    """
    fig = px.pie(
        df_producao,
        values="Quantidade",
        names="Profissional",
        hole=0.5,  # Transforma pizza em rosca (donut)
        color_discrete_sequence=[PALETA.primaria, "#aec7e8"],
    )
    
    return aplicar_estilo_padrao(fig, "Carga de Trabalho: Enfermeiro vs Técnico")


def criar_grafico_top_atividades(
    df_producao: pd.DataFrame,
    top_n: int = 10
) -> go.Figure:
    """
    Cria gráfico de barras com as principais atividades do mês.
    
    Args:
        df_producao: DataFrame filtrado com subgrupo "Produção".
        top_n: Quantidade de atividades a exibir (padrão: 10).
    
    Returns:
        Figura Plotly com ranking de atividades.
    """
    df_top = df_producao.nlargest(top_n, "Quantidade")
    
    fig = px.bar(
        df_top,
        x="Quantidade",
        y="Procedimento_Curto",
        orientation="h",
        color="Profissional",
        text_auto=True,
        color_discrete_map={
            "Enfermeiro": PALETA.primaria,
            "Técnico de Enfermagem": PALETA.secundaria,
        }
    )
    
    return aplicar_estilo_padrao(fig, f"Top {top_n} Atividades do Mês")


# =============================================================================
# GRÁFICOS EXECUTIVOS (TAB 3) - VERSÃO 3.0 MULTI-ANO
# =============================================================================

def criar_grafico_producao_vs_demanda(df_exec: pd.DataFrame) -> go.Figure:
    """
    Cria gráfico de eixo duplo comparando volume de trabalho vs pacientes.
    
    VERSÃO 3.0: Eixo X agora usa coluna 'Periodo' (Mês/Ano).
    
    Conceito Importante:
        Este gráfico demonstra que "mais pacientes" não significa
        automaticamente "mais trabalho" - a complexidade dos protocolos
        é que determina a carga real.
    
    Eixo Esquerdo: Volume de ações (produção da equipe)
    Eixo Direito: Número de pacientes atendidos
    
    Args:
        df_exec: DataFrame executivo com colunas Periodo, Trabalho, Pacientes.
    
    Returns:
        Figura Plotly com eixos duplos.
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    # Determinar coluna do eixo X (compatibilidade com versões anteriores)
    x_col = "Periodo" if "Periodo" in df_exec.columns else "Mes"
    
    # Linha de produção (eixo principal)
    fig.add_trace(
        go.Scatter(
            x=df_exec[x_col],
            y=df_exec["Trabalho"],
            name="Produção (Ações)",
            line=dict(color=PALETA.primaria, width=4),
            mode="lines+markers",
        ),
        secondary_y=False,
    )
    
    # Linha de pacientes (eixo secundário)
    fig.add_trace(
        go.Scatter(
            x=df_exec[x_col],
            y=df_exec["Pacientes"],
            name="Pacientes",
            line=dict(color=PALETA.secundaria, width=4, dash="dot"),
            mode="lines+markers",
        ),
        secondary_y=True,
    )
    
    fig.update_yaxes(title_text="Volume de Ações", secondary_y=False)
    fig.update_yaxes(title_text="Volume de Pacientes", secondary_y=True)
    
    # Verificar se é multi-ano
    multi_ano = "Periodo" in df_exec.columns and len(df_exec) > 12
    
    return aplicar_estilo_padrao(
        fig,
        "Tendência: Produção vs Demanda",
        "Volume de trabalho não acompanha linearmente o número de pacientes",
        multi_ano=multi_ano
    )


def criar_grafico_complexidade_vs_seguranca(
    df_exec: pd.DataFrame,
    threshold_alerta: float,
    threshold_critico: float
) -> go.Figure:
    """
    Cria gráfico correlacionando complexidade (sobrecarga) com eventos adversos.
    
    VERSÃO 3.0: Eixo X agora usa coluna 'Periodo' (Mês/Ano).
    
    Hipótese Clínica:
        Picos de complexidade (sobrecarga da equipe) tendem a elevar a
        taxa de eventos adversos. Este gráfico permite visualizar essa
        correlação para embasar decisões de dimensionamento.
    
    Eixo Esquerdo: Variação de complexidade MoM (%)
    Eixo Direito: Taxa de eventos por 1.000 procedimentos
    
    Linhas de threshold são adicionadas para referência visual.
    
    Args:
        df_exec: DataFrame executivo.
        threshold_alerta: Limite para alerta amarelo.
        threshold_critico: Limite para alerta vermelho.
    
    Returns:
        Figura Plotly com barras e linha de tendência.
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    # Determinar coluna do eixo X
    x_col = "Periodo" if "Periodo" in df_exec.columns else "Mes"
    
    # Barras de complexidade
    fig.add_trace(
        go.Bar(
            x=df_exec[x_col],
            y=df_exec["Complexidade"],
            name="Complexidade MoM (%)",
            marker_color=PALETA.neutro,
            opacity=0.4,
        ),
        secondary_y=False,
    )
    
    # Linha de taxa de eventos
    fig.add_trace(
        go.Scatter(
            x=df_exec[x_col],
            y=df_exec["Taxa_Eventos"],
            name="Eventos / 1k Proc.",
            line=dict(color=PALETA.perigo, width=4),
            mode="lines+markers",
        ),
        secondary_y=True,
    )
    
    # Linhas de threshold (referência visual)
    fig.add_hline(
        y=threshold_alerta,
        line_dash="dash",
        line_color=PALETA.alerta,
        annotation_text="Limite Atenção",
        secondary_y=True,
    )
    fig.add_hline(
        y=threshold_critico,
        line_dash="dash",
        line_color=PALETA.perigo,
        annotation_text="Limite Crítico",
        secondary_y=True,
    )
    
    fig.update_yaxes(title_text="Variação de Carga (%)", secondary_y=False)
    fig.update_yaxes(title_text="Taxa de Eventos", secondary_y=True)
    
    multi_ano = "Periodo" in df_exec.columns and len(df_exec) > 12
    
    return aplicar_estilo_padrao(
        fig,
        "Relação: Complexidade vs Segurança Real",
        "Picos de carga correlacionam com aumento de eventos adversos",
        multi_ano=multi_ano
    )


def criar_grafico_intensidade_vs_insumos(df_exec: pd.DataFrame) -> go.Figure:
    """
    Cria gráfico para previsão de consumo de insumos baseado em intensidade.
    
    VERSÃO 3.0: Eixo X agora usa coluna 'Periodo' (Mês/Ano).
    
    Lógica de Negócio:
        A intensidade (ações por paciente) é um indicador da complexidade
        média dos tratamentos. Quanto maior a intensidade, mais insumos
        (agulhas, cateteres) serão consumidos.
    
    Args:
        df_exec: DataFrame executivo.
    
    Returns:
        Figura Plotly para planejamento de suprimentos.
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    # Determinar coluna do eixo X
    x_col = "Periodo" if "Periodo" in df_exec.columns else "Mes"
    
    # Linha de intensidade
    fig.add_trace(
        go.Scatter(
            x=df_exec[x_col],
            y=df_exec["Intensidade"],
            name="Ações por Paciente",
            line=dict(color="#e377c2", width=4),
            mode="lines+markers",
        ),
        secondary_y=False,
    )
    
    # Barras de previsão de insumos
    fig.add_trace(
        go.Bar(
            x=df_exec[x_col],
            y=df_exec["Insumos"],
            name="Previsão de Agulhas",
            marker_color=PALETA.sucesso,
            opacity=0.4,
        ),
        secondary_y=True,
    )
    
    fig.update_yaxes(title_text="Intensidade (Ações/Pac)", secondary_y=False)
    fig.update_yaxes(title_text="Estoque Necessário", secondary_y=True)
    
    multi_ano = "Periodo" in df_exec.columns and len(df_exec) > 12
    
    return aplicar_estilo_padrao(
        fig,
        "Relação: Intensidade vs Suprimentos",
        "Projeção de consumo baseada na média de ações por paciente",
        multi_ano=multi_ano
    )


# =============================================================================
# GRÁFICO DE PREVISÃO (FORECASTING) - VERSÃO 3.0
# =============================================================================

def criar_grafico_previsao(
    df_exec: pd.DataFrame,
    meses_futuros: List[str],
    valores_previstos: List[float],
    r_quadrado: float,
    tendencia: str
) -> go.Figure:
    """
    Cria gráfico de tendência com projeção de demanda futura.
    
    VERSÃO 3.0: Usa toda a série histórica multi-ano para previsões.
    
    Visualização:
        - Linha sólida: Dados históricos reais
        - Linha tracejada: Projeção baseada em regressão linear
        - Área sombreada: Intervalo de confiança (simplificado)
    
    Args:
        df_exec: DataFrame com histórico.
        meses_futuros: Lista de meses projetados.
        valores_previstos: Valores estimados para cada mês futuro.
        r_quadrado: Qualidade do ajuste (0 a 1).
        tendencia: Descrição textual ("crescente", "estável", "decrescente").
    
    Returns:
        Figura Plotly com projeção visual.
    """
    # Determinar coluna do eixo X
    x_col = "Periodo" if "Periodo" in df_exec.columns else "Mes"
    
    # Concatenar períodos históricos com futuros
    todos_periodos = list(df_exec[x_col]) + meses_futuros
    valores_historicos = list(df_exec["Pacientes"])
    todos_valores = valores_historicos + [None] * len(meses_futuros)
    valores_projecao = [None] * len(valores_historicos) + valores_previstos
    
    # Ponto de conexão entre histórico e projeção
    valores_projecao[len(valores_historicos) - 1] = valores_historicos[-1]
    
    fig = go.Figure()
    
    # Linha de dados históricos
    fig.add_trace(
        go.Scatter(
            x=todos_periodos[:len(valores_historicos)],
            y=valores_historicos,
            name="Histórico Real",
            line=dict(color=PALETA.primaria, width=4),
            mode="lines+markers",
        )
    )
    
    # Linha de projeção
    fig.add_trace(
        go.Scatter(
            x=todos_periodos[len(valores_historicos)-1:],
            y=[valores_historicos[-1]] + valores_previstos,
            name="Projeção",
            line=dict(color=PALETA.perigo, width=4, dash="dash"),
            mode="lines+markers",
        )
    )
    
    # Anotação com qualidade do modelo
    qualidade = "Alta" if r_quadrado > 0.7 else "Média" if r_quadrado > 0.4 else "Baixa"
    
    multi_ano = "Periodo" in df_exec.columns and len(df_exec) > 12
    
    return aplicar_estilo_padrao(
        fig,
        f"Previsão de Demanda (Tendência {tendencia.capitalize()})",
        f"R² = {r_quadrado:.2f} | Confiabilidade: {qualidade}",
        multi_ano=multi_ano
    )


# =============================================================================
# GRÁFICOS COMPARATIVOS ANUAIS (NOVO v3.0)
# =============================================================================

def criar_grafico_comparativo_anual(
    df: pd.DataFrame,
    ano1: int,
    ano2: int
) -> go.Figure:
    """
    Cria gráfico comparativo entre dois anos diferentes.
    
    VERSÃO 3.0: Novo gráfico para comparação lado a lado.
    
    Analogia:
        Como colocar duas fotos lado a lado para comparar "antes e depois"
        - permite identificar evolução ou regressão entre períodos.
    
    Args:
        df: DataFrame completo com coluna 'Ano'.
        ano1: Primeiro ano (referência).
        ano2: Segundo ano (comparação).
    
    Returns:
        Figura Plotly com linhas comparativas.
    """
    fig = go.Figure()
    
    # Filtrar dados por ano
    df_ano1 = df[df["Ano"] == ano1]
    df_ano2 = df[df["Ano"] == ano2]
    
    # Calcular produção mensal para cada ano
    producao_ano1 = df_ano1[df_ano1["Subgrupo"] == "Produção"].groupby("Mes")["Quantidade"].sum()
    producao_ano2 = df_ano2[df_ano2["Subgrupo"] == "Produção"].groupby("Mes")["Quantidade"].sum()
    
    # Reindexar para garantir todos os meses
    producao_ano1 = producao_ano1.reindex(MESES_ORDENADOS, fill_value=0)
    producao_ano2 = producao_ano2.reindex(MESES_ORDENADOS, fill_value=0)
    
    # Linha do ano 1
    fig.add_trace(
        go.Scatter(
            x=MESES_ORDENADOS,
            y=producao_ano1.values,
            name=f"Produção {ano1}",
            line=dict(color=PALETA.primaria, width=4),
            mode="lines+markers",
        )
    )
    
    # Linha do ano 2
    fig.add_trace(
        go.Scatter(
            x=MESES_ORDENADOS,
            y=producao_ano2.values,
            name=f"Produção {ano2}",
            line=dict(color=PALETA.secundaria, width=4),
            mode="lines+markers",
        )
    )
    
    # Área de diferença (preenchimento entre linhas)
    fig.add_trace(
        go.Scatter(
            x=MESES_ORDENADOS,
            y=producao_ano2.values,
            fill='tonexty',
            fillcolor='rgba(255, 127, 14, 0.1)',
            line=dict(width=0),
            showlegend=False,
            hoverinfo='skip',
        )
    )
    
    return aplicar_estilo_padrao(
        fig,
        f"Comparativo de Produção: {ano1} vs {ano2}",
        "Evolução mensal da produção entre os anos selecionados"
    )


def criar_grafico_evolucao_multi_ano(
    df: pd.DataFrame,
    metrica: str = "producao"
) -> go.Figure:
    """
    Cria gráfico de evolução histórica com todos os anos carregados.
    
    VERSÃO 3.0: Visualização da série temporal completa.
    
    Args:
        df: DataFrame completo com coluna 'Ano'.
        metrica: Tipo de métrica ("producao", "pacientes", "eventos").
    
    Returns:
        Figura Plotly com linha temporal completa.
    """
    fig = go.Figure()
    
    # Obter anos únicos
    anos = sorted(df["Ano"].unique())
    
    # Cores para cada ano
    cores = [PALETA.primaria, PALETA.secundaria, PALETA.sucesso, 
             PALETA.neutro, PALETA.perigo, "#17becf", "#bcbd22"]
    
    for i, ano in enumerate(anos):
        df_ano = df[df["Ano"] == ano]
        
        if metrica == "producao":
            dados = df_ano[df_ano["Subgrupo"] == "Produção"].groupby("Mes")["Quantidade"].sum()
        elif metrica == "pacientes":
            dados = df_ano[df_ano["Subgrupo"] == "Estatísticas Gerais"].groupby("Mes")["Quantidade"].sum()
        else:
            from .config import REGEX_EVENTOS_ADVERSOS
            df_eventos = df_ano[df_ano["Procedimento_Original"].str.contains(REGEX_EVENTOS_ADVERSOS, na=False)]
            dados = df_eventos.groupby("Mes")["Quantidade"].sum()
        
        dados = dados.reindex(MESES_ORDENADOS, fill_value=0)
        
        fig.add_trace(
            go.Scatter(
                x=MESES_ORDENADOS,
                y=dados.values,
                name=str(ano),
                line=dict(color=cores[i % len(cores)], width=3),
                mode="lines+markers",
            )
        )
    
    titulos = {
        "producao": "Evolução da Produção por Ano",
        "pacientes": "Evolução de Pacientes por Ano",
        "eventos": "Evolução de Eventos Adversos por Ano"
    }
    
    return aplicar_estilo_padrao(
        fig,
        titulos.get(metrica, "Evolução Multi-Ano"),
        f"Comparativo de {len(anos)} anos carregados"
    )


# =============================================================================
# GRÁFICOS DE TENDÊNCIA COM ANOTAÇÕES (NOVO v3.0)
# =============================================================================

def criar_grafico_tendencia_anotado(
    df_exec: pd.DataFrame,
    coluna_valor: str,
    titulo: str,
    cor: str = None
) -> go.Figure:
    """
    Cria gráfico de tendência com anotações de máximo e mínimo.
    
    VERSÃO 3.0: Destaca pontos críticos automaticamente.
    
    Args:
        df_exec: DataFrame executivo.
        coluna_valor: Nome da coluna com valores a plotar.
        titulo: Título do gráfico.
        cor: Cor da linha (opcional).
    
    Returns:
        Figura Plotly com anotações.
    """
    x_col = "Periodo" if "Periodo" in df_exec.columns else "Mes"
    cor = cor or PALETA.primaria
    
    fig = go.Figure()
    
    # Linha principal
    fig.add_trace(
        go.Scatter(
            x=df_exec[x_col],
            y=df_exec[coluna_valor],
            name=coluna_valor,
            line=dict(color=cor, width=4),
            mode="lines+markers",
        )
    )
    
    # Encontrar máximo e mínimo
    idx_max = df_exec[coluna_valor].idxmax()
    idx_min = df_exec[coluna_valor].idxmin()
    
    # Anotação do máximo
    fig.add_annotation(
        x=df_exec.loc[idx_max, x_col],
        y=df_exec.loc[idx_max, coluna_valor],
        text=f"Máx: {df_exec.loc[idx_max, coluna_valor]:,.0f}",
        showarrow=True,
        arrowhead=2,
        arrowcolor=PALETA.perigo,
        font=dict(color=PALETA.perigo, size=14),
    )
    
    # Anotação do mínimo
    fig.add_annotation(
        x=df_exec.loc[idx_min, x_col],
        y=df_exec.loc[idx_min, coluna_valor],
        text=f"Mín: {df_exec.loc[idx_min, coluna_valor]:,.0f}",
        showarrow=True,
        arrowhead=2,
        arrowcolor=PALETA.sucesso,
        font=dict(color=PALETA.sucesso, size=14),
    )
    
    multi_ano = "Periodo" in df_exec.columns and len(df_exec) > 12
    
    return aplicar_estilo_padrao(fig, titulo, multi_ano=multi_ano)


# =============================================================================
# GRÁFICOS DE GOVERNANÇA CLÍNICA (NOVO v4.0)
# =============================================================================

def criar_grafico_matriz_risco(
    pontos: list,
    config = None
) -> go.Figure:
    """
    Cria gráfico de dispersão da Matriz de Risco (Produtividade vs Segurança).
    
    VERSÃO 4.0: Visualização estratégica para tomada de decisão.
    
    Analogia:
        Como um "mapa de navegação" que mostra onde a unidade está e para
        onde está indo. O objetivo é sempre estar no quadrante de EXCELÊNCIA.
    
    Quadrantes:
        - EXCELÊNCIA (Q1): ISE alto + Taxa baixa → Meta ideal (verde)
        - OPORTUNIDADE (Q2): ISE baixo + Taxa baixa → Pode produzir mais (azul)
        - INEFICIÊNCIA (Q3): ISE baixo + Taxa alta → Problemas de processo (amarelo)
        - PERIGO (Q4): ISE alto + Taxa alta → Ação urgente (vermelho)
    
    Args:
        pontos: Lista de PontoMatrizRisco com dados de cada período.
        config: Configurações da matriz (usa padrão se None).
    
    Returns:
        Figura Plotly com scatter plot e quadrantes coloridos.
    """
    if config is None:
        config = CONFIG_MATRIZ_RISCO
    
    fig = go.Figure()
    
    # Cores por quadrante
    cores_quadrante = {
        "EXCELÊNCIA": PALETA.sucesso,
        "OPORTUNIDADE": PALETA.primaria,
        "INEFICIÊNCIA": PALETA.alerta,
        "PERIGO": PALETA.perigo,
    }
    
    # Extrair dados dos pontos
    x_vals = [p.ise for p in pontos]
    y_vals = [p.taxa_eventos for p in pontos]
    periodos = [p.periodo for p in pontos]
    quadrantes = [p.quadrante for p in pontos]
    producoes = [p.producao for p in pontos]
    cores = [cores_quadrante.get(q, PALETA.neutro) for q in quadrantes]
    
    # Calcular tamanho dos pontos baseado na produção
    if producoes:
        max_prod = max(producoes) if max(producoes) > 0 else 1
        tamanhos = [max(10, (p / max_prod) * 40) for p in producoes]
    else:
        tamanhos = [20] * len(pontos)
    
    # Adicionar áreas de fundo para quadrantes
    x_max = max(x_vals) * 1.2 if x_vals else 3000
    y_max = max(y_vals) * 1.2 if y_vals else 10
    
    # Quadrante EXCELÊNCIA (direita-baixo)
    fig.add_shape(
        type="rect",
        x0=config.linha_divisoria_x, y0=0,
        x1=x_max, y1=config.linha_divisoria_y,
        fillcolor="rgba(40, 167, 69, 0.1)",
        line=dict(width=0),
        layer="below"
    )
    
    # Quadrante OPORTUNIDADE (esquerda-baixo)
    fig.add_shape(
        type="rect",
        x0=0, y0=0,
        x1=config.linha_divisoria_x, y1=config.linha_divisoria_y,
        fillcolor="rgba(31, 119, 180, 0.1)",
        line=dict(width=0),
        layer="below"
    )
    
    # Quadrante INEFICIÊNCIA (esquerda-cima)
    fig.add_shape(
        type="rect",
        x0=0, y0=config.linha_divisoria_y,
        x1=config.linha_divisoria_x, y1=y_max,
        fillcolor="rgba(255, 193, 7, 0.1)",
        line=dict(width=0),
        layer="below"
    )
    
    # Quadrante PERIGO (direita-cima)
    fig.add_shape(
        type="rect",
        x0=config.linha_divisoria_x, y0=config.linha_divisoria_y,
        x1=x_max, y1=y_max,
        fillcolor="rgba(220, 53, 69, 0.1)",
        line=dict(width=0),
        layer="below"
    )
    
    # Linhas divisórias
    fig.add_vline(
        x=config.linha_divisoria_x,
        line_dash="dash",
        line_color="gray",
        annotation_text="Limite ISE",
        annotation_position="top"
    )
    fig.add_hline(
        y=config.linha_divisoria_y,
        line_dash="dash",
        line_color="gray",
        annotation_text="Limite Taxa",
        annotation_position="right"
    )
    
    # Linha de trajetória (conectando pontos cronologicamente)
    if len(pontos) > 1:
        fig.add_trace(
            go.Scatter(
                x=x_vals,
                y=y_vals,
                mode="lines",
                line=dict(color="rgba(128, 128, 128, 0.5)", width=2, dash="dot"),
                showlegend=False,
                hoverinfo="skip"
            )
        )
    
    # Pontos de dispersão
    fig.add_trace(
        go.Scatter(
            x=x_vals,
            y=y_vals,
            mode="markers+text",
            marker=dict(
                size=tamanhos,
                color=cores,
                line=dict(width=2, color="white"),
                opacity=0.8
            ),
            text=periodos,
            textposition="top center",
            textfont=dict(size=10),
            hovertemplate=(
                "<b>%{text}</b><br>" +
                "ISE: %{x:.0f}<br>" +
                "Taxa Eventos: %{y:.2f}/1000<br>" +
                "<extra></extra>"
            ),
            name="Períodos"
        )
    )
    
    # Destacar último ponto (período atual)
    if pontos:
        ultimo = pontos[-1]
        fig.add_trace(
            go.Scatter(
                x=[ultimo.ise],
                y=[ultimo.taxa_eventos],
                mode="markers",
                marker=dict(
                    size=25,
                    color=cores_quadrante.get(ultimo.quadrante, PALETA.neutro),
                    line=dict(width=4, color="black"),
                    symbol="star"
                ),
                name=f"Atual: {ultimo.periodo}",
                hovertemplate=(
                    f"<b>PERÍODO ATUAL: {ultimo.periodo}</b><br>" +
                    f"Quadrante: {ultimo.quadrante}<br>" +
                    f"ISE: {ultimo.ise:.0f}<br>" +
                    f"Taxa: {ultimo.taxa_eventos:.2f}/1000<br>" +
                    "<extra></extra>"
                )
            )
        )
    
    # Anotações dos quadrantes
    fig.add_annotation(x=x_max*0.85, y=y_max*0.15, text="EXCELÊNCIA", showarrow=False,
                       font=dict(size=14, color=PALETA.sucesso))
    fig.add_annotation(x=config.linha_divisoria_x*0.3, y=y_max*0.15, text="OPORTUNIDADE", showarrow=False,
                       font=dict(size=14, color=PALETA.primaria))
    fig.add_annotation(x=config.linha_divisoria_x*0.3, y=y_max*0.85, text="INEFICIÊNCIA", showarrow=False,
                       font=dict(size=14, color=PALETA.alerta))
    fig.add_annotation(x=x_max*0.85, y=y_max*0.85, text="PERIGO", showarrow=False,
                       font=dict(size=14, color=PALETA.perigo))
    
    fig.update_xaxes(title_text="Índice de Sobrecarga da Equipe (ISE)")
    fig.update_yaxes(title_text="Taxa de Eventos Adversos (por 1.000)")
    
    return aplicar_estilo_padrao(
        fig,
        "Matriz de Risco: Produtividade vs Segurança",
        "Trajetória da unidade ao longo do tempo | Tamanho = Volume de Produção"
    )


def criar_grafico_evolucao_ctnq(
    df_ctnq: 'pd.DataFrame'
) -> go.Figure:
    """
    Cria gráfico de evolução do Custo da Não Qualidade (CTNQ) ao longo do tempo.
    
    VERSÃO 4.0: Visualização do impacto financeiro de eventos adversos.
    
    Args:
        df_ctnq: DataFrame com colunas Periodo, CTNQ, Extravasamentos, Derramamentos.
    
    Returns:
        Figura Plotly com barras empilhadas e linha de tendência.
    """
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    # Barras de extravasamentos
    fig.add_trace(
        go.Bar(
            x=df_ctnq["Periodo"],
            y=df_ctnq["Extravasamentos"],
            name="Extravasamentos",
            marker_color=PALETA.perigo,
            opacity=0.7,
        ),
        secondary_y=False,
    )
    
    # Barras de derramamentos
    fig.add_trace(
        go.Bar(
            x=df_ctnq["Periodo"],
            y=df_ctnq["Derramamentos"],
            name="Derramamentos",
            marker_color=PALETA.alerta,
            opacity=0.7,
        ),
        secondary_y=False,
    )
    
    # Linha de CTNQ total
    fig.add_trace(
        go.Scatter(
            x=df_ctnq["Periodo"],
            y=df_ctnq["CTNQ"],
            name="Custo Total (R$)",
            line=dict(color=PALETA.primaria, width=4),
            mode="lines+markers",
        ),
        secondary_y=True,
    )
    
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title_text="Quantidade de Eventos", secondary_y=False)
    fig.update_yaxes(title_text="Custo da Não Qualidade (R$)", secondary_y=True)
    
    multi_ano = len(df_ctnq) > 12
    
    return aplicar_estilo_padrao(
        fig,
        "Evolução do Custo da Não Qualidade (CTNQ)",
        "Impacto financeiro de eventos adversos ao longo do tempo",
        multi_ano=multi_ano
    )


def criar_grafico_evolucao_ise(
    df_ise: 'pd.DataFrame',
    config = None
) -> go.Figure:
    """
    Cria gráfico de evolução do Índice de Sobrecarga da Equipe (ISE).
    
    VERSÃO 4.0: Visualização do dimensionamento da equipe ao longo do tempo.
    
    Args:
        df_ise: DataFrame com colunas Periodo, ISE, Producao, Zona.
        config: Configurações do ISE (usa padrão se None).
    
    Returns:
        Figura Plotly com linha e zonas coloridas.
    """
    if config is None:
        config = CONFIG_INDICE_SOBRECARGA
    
    fig = go.Figure()
    
    # Zonas de fundo
    x_range = list(df_ise["Periodo"])
    
    # Zona verde (segura)
    fig.add_hrect(
        y0=0, y1=config.ise_limite_verde,
        fillcolor="rgba(40, 167, 69, 0.1)",
        line_width=0,
        annotation_text="Zona Segura",
        annotation_position="top left"
    )
    
    # Zona amarela (atenção)
    fig.add_hrect(
        y0=config.ise_limite_verde, y1=config.ise_limite_amarelo,
        fillcolor="rgba(255, 193, 7, 0.1)",
        line_width=0,
        annotation_text="Zona de Atenção",
        annotation_position="top left"
    )
    
    # Zona vermelha (crítica)
    y_max = max(df_ise["ISE"]) * 1.2 if not df_ise.empty else 3000
    fig.add_hrect(
        y0=config.ise_limite_amarelo, y1=y_max,
        fillcolor="rgba(220, 53, 69, 0.1)",
        line_width=0,
        annotation_text="Zona Crítica",
        annotation_position="top left"
    )
    
    # Cores por zona
    cores_zona = {
        "verde": PALETA.sucesso,
        "amarelo": PALETA.alerta,
        "vermelho": PALETA.perigo,
    }
    
    # Linha de ISE
    fig.add_trace(
        go.Scatter(
            x=df_ise["Periodo"],
            y=df_ise["ISE"],
            name="ISE",
            line=dict(color=PALETA.primaria, width=4),
            mode="lines+markers",
            marker=dict(
                size=12,
                color=[cores_zona.get(z, PALETA.neutro) for z in df_ise["Zona"]],
                line=dict(width=2, color="white")
            ),
            hovertemplate=(
                "<b>%{x}</b><br>" +
                "ISE: %{y:.0f}<br>" +
                "<extra></extra>"
            )
        )
    )
    
    # Linhas de limite
    fig.add_hline(
        y=config.ise_limite_verde,
        line_dash="dash",
        line_color=PALETA.sucesso,
        annotation_text=f"Limite Verde ({config.ise_limite_verde})"
    )
    fig.add_hline(
        y=config.ise_limite_amarelo,
        line_dash="dash",
        line_color=PALETA.perigo,
        annotation_text=f"Limite Crítico ({config.ise_limite_amarelo})"
    )
    
    fig.update_yaxes(title_text="Índice de Sobrecarga da Equipe (ISE)")
    
    multi_ano = len(df_ise) > 12
    
    return aplicar_estilo_padrao(
        fig,
        "Evolução do Índice de Sobrecarga da Equipe (ISE)",
        "ISE = Produção Total / Nº de Profissionais",
        multi_ano=multi_ano
    )


def criar_big_number_ctnq(
    custo_total: float,
    variacao_percentual: float = 0.0
) -> go.Figure:
    """
    Cria indicador visual (Big Number) para o Custo da Não Qualidade.
    
    VERSÃO 4.0: Destaque visual para o impacto financeiro.
    
    Args:
        custo_total: Valor total do CTNQ em reais.
        variacao_percentual: Variação em relação ao período anterior.
    
    Returns:
        Figura Plotly com indicador numérico.
    """
    # Determinar cor baseada no valor
    if custo_total < 1000:
        cor = PALETA.sucesso
    elif custo_total < 5000:
        cor = PALETA.alerta
    else:
        cor = PALETA.perigo
    
    # Determinar seta de variação
    if variacao_percentual > 0:
        delta_ref = variacao_percentual
        delta_increasing_color = PALETA.perigo  # Aumento de custo é ruim
        delta_decreasing_color = PALETA.sucesso
    else:
        delta_ref = abs(variacao_percentual)
        delta_increasing_color = PALETA.sucesso
        delta_decreasing_color = PALETA.perigo
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Indicator(
            mode="number+delta",
            value=custo_total,
            number=dict(
                prefix="R$ ",
                font=dict(size=48, color=cor),
                valueformat=",.2f"
            ),
            delta=dict(
                reference=custo_total / (1 + variacao_percentual/100) if variacao_percentual != 0 else custo_total,
                relative=True,
                valueformat=".1%",
                increasing=dict(color=PALETA.perigo),
                decreasing=dict(color=PALETA.sucesso),
            ),
            title=dict(
                text="Custo da Não Qualidade (CTNQ)",
                font=dict(size=20, color=PALETA.texto)
            ),
            domain=dict(x=[0, 1], y=[0, 1])
        )
    )
    
    fig.update_layout(
        height=200,
        margin=dict(l=20, r=20, t=60, b=20),
        paper_bgcolor="white",
    )
    
    return fig


def criar_big_number_ise(
    ise_valor: float,
    zona: str,
    num_profissionais: int
) -> go.Figure:
    """
    Cria indicador visual (Big Number) para o Índice de Sobrecarga.
    
    VERSÃO 4.0: Destaque visual para o dimensionamento da equipe.
    
    Args:
        ise_valor: Valor do ISE calculado.
        zona: Classificação da zona ("verde", "amarelo", "vermelho").
        num_profissionais: Número de profissionais na equipe.
    
    Returns:
        Figura Plotly com indicador numérico.
    """
    cores_zona = {
        "verde": PALETA.sucesso,
        "amarelo": PALETA.alerta,
        "vermelho": PALETA.perigo,
    }
    cor = cores_zona.get(zona, PALETA.neutro)
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Indicator(
            mode="number+gauge",
            value=ise_valor,
            number=dict(
                font=dict(size=48, color=cor),
                valueformat=",.0f"
            ),
            gauge=dict(
                axis=dict(range=[0, 3500], tickwidth=1),
                bar=dict(color=cor),
                bgcolor="white",
                borderwidth=2,
                bordercolor="gray",
                steps=[
                    dict(range=[0, 1500], color="rgba(40, 167, 69, 0.3)"),
                    dict(range=[1500, 2500], color="rgba(255, 193, 7, 0.3)"),
                    dict(range=[2500, 3500], color="rgba(220, 53, 69, 0.3)"),
                ],
                threshold=dict(
                    line=dict(color="black", width=4),
                    thickness=0.75,
                    value=ise_valor
                )
            ),
            title=dict(
                text=f"Índice de Sobrecarga (ISE)<br><sup>Equipe: {num_profissionais} profissionais</sup>",
                font=dict(size=18, color=PALETA.texto)
            ),
            domain=dict(x=[0, 1], y=[0, 1])
        )
    )
    
    fig.update_layout(
        height=250,
        margin=dict(l=20, r=20, t=80, b=20),
        paper_bgcolor="white",
    )
    
    return fig


def criar_grafico_composicao_ctnq(
    resultado_ctnq
) -> go.Figure:
    """
    Cria gráfico de pizza mostrando composição do Custo da Não Qualidade.
    
    VERSÃO 4.0: Detalhamento dos componentes do CTNQ.
    
    Args:
        resultado_ctnq: ResultadoCustoNaoQualidade com valores calculados.
    
    Returns:
        Figura Plotly com gráfico de pizza.
    """
    labels = [
        "Extravasamentos",
        "Derramamentos", 
        "Retrabalho",
        "Insumos Perdidos"
    ]
    values = [
        resultado_ctnq.custo_extravasamentos,
        resultado_ctnq.custo_derramamentos,
        resultado_ctnq.custo_retrabalho,
        resultado_ctnq.custo_insumos_perdidos
    ]
    colors = [PALETA.perigo, PALETA.alerta, PALETA.primaria, PALETA.neutro]
    
    fig = go.Figure()
    
    fig.add_trace(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.5,
            marker=dict(colors=colors),
            textinfo="label+percent",
            textposition="outside",
            hovertemplate=(
                "<b>%{label}</b><br>" +
                "Valor: R$ %{value:,.2f}<br>" +
                "Percentual: %{percent}<br>" +
                "<extra></extra>"
            )
        )
    )
    
    # Adicionar valor total no centro
    fig.add_annotation(
        text=f"<b>R$ {resultado_ctnq.custo_total:,.2f}</b><br>Total",
        x=0.5, y=0.5,
        font=dict(size=16, color=PALETA.texto),
        showarrow=False
    )
    
    return aplicar_estilo_padrao(
        fig,
        "Composição do Custo da Não Qualidade",
        "Detalhamento por categoria de custo"
    )
