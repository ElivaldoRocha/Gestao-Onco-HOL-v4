# Gestão Onco-HOL v4.0: Plataforma de Inteligência de Dados para Enfermagem Oncológica

![Streamlit](https://img.shields.io/badge/Streamlit-1.35.0-FF4B4B.svg?style=for-the-badge&logo=Streamlit) ![Python](https://img.shields.io/badge/Python-3.10+-3776AB.svg?style=for-the-badge&logo=Python) ![Plotly](https://img.shields.io/badge/Plotly-5.18.0-3F4F75.svg?style=for-the-badge&logo=Plotly) ![Pandas](https://img.shields.io/badge/Pandas-2.0.0-150458.svg?style=for-the-badge&logo=Pandas)

---

## 1. Visão Geral

O **Gestão Onco-HOL** é uma plataforma de _Business Intelligence_ (BI) desenvolvida como uma aplicação web em Streamlit, projetada para transformar dados brutos de produção da Unidade de Quimioterapia do Hospital Ophir Loyola (HOL) em insights estratégicos e acionáveis. O sistema automatiza o cálculo de indicadores-chave de desempenho (KPIs), monitora a segurança assistencial, realiza análises econômicas, projeta demandas futuras e fornece uma base sólida para a tomada de decisão gerencial, alinhada aos princípios da Governança Clínica.

Este projeto é uma iniciativa _open-source_ e foi desenvolvido de forma gratuita, visando o fortalecimento da gestão do cuidado em enfermagem oncológica e a otimização de recursos no Sistema Único de Saúde (SUS).

## 2. Idealização e Contexto

O sistema foi idealizado pela Enfermeira **Fernanda da Silva Soares**, que atua como Gerente de Enfermagem da Quimioterapia no Hospital Ophir Loyola. A concepção da plataforma nasceu da necessidade de superar os desafios da gestão manual, que dependia de planilhas estáticas e análises demoradas, e evoluir para um modelo de gestão mais eficiente, dinâmico e baseado em evidências.

O objetivo central era criar uma ferramenta que permitisse à gestão de enfermagem não apenas visualizar a produção, mas também compreender a complexidade do cuidado, antecipar riscos, justificar a necessidade de recursos e, fundamentalmente, garantir uma assistência mais segura e de maior qualidade ao paciente oncológico.

### Sobre a Idealizadora

**Fernanda da Silva Soares** possui uma vasta e robusta formação acadêmica e profissional, que foi fundamental para a concepção dos indicadores e da metodologia do sistema:

- **Graduação:** Licenciatura e Bacharelado em Enfermagem pela Universidade Federal do Pará (UFPA).
- **Especializações:**
  - Enfermagem em Oncologia (UFPA).
  - Linhas de Cuidados em Enfermagem - Doenças Crônicas Não Transmissíveis (UFSC).
  - Enfermagem em Urgência e Emergência (UFPA).
- **Residência:** Uniprofissional em Enfermagem em Clínica Médica.
- **Mestrado:** Programa de Pós-Graduação em Enfermagem no Contexto Amazônico (PPGENF/UFPA), com foco em Políticas Públicas de Saúde e o Cuidado de Enfermagem Amazônico.

## 3. Desenvolvimento

O desenvolvimento da plataforma foi realizado por **Elivaldo Carvalho Rocha**, que traduziu as necessidades gerenciais e a complexidade da assistência oncológica em uma solução tecnológica robusta e intuitiva. A arquitetura do sistema foi pensada para ser modular, escalável e de fácil manutenção.

### Sobre o Desenvolvedor

**Elivaldo Carvalho Rocha** é um profissional multidisciplinar com sólida experiência em desenvolvimento de software, análise de dados e geotecnologias. Sua formação inclui:

- **Mestrado:** Mestrado Profissional em Gestão de Risco e Desastre na Amazônia (PPGGRD/UFPA).
- **Pós-graduações:** Especializações e MBAs nas áreas de Geotecnologias, Ciência de Dados Geográficos, Georreferenciamento e Agrometeorologia.
- **Graduação:** Bacharel em Meteorologia (UFPA) e graduando em Análise e Desenvolvimento de Sistemas.

Sua expertise em linguagens como Python e R, e em tecnologias de desenvolvimento web e análise de dados, foi crucial para a construção de todas as camadas do sistema, desde o processamento dos dados até a interface interativa.

## 4. Arquitetura do Sistema

O projeto é estruturado em um pacote Python chamado `hol_qt`, que encapsula toda a lógica de negócio em módulos distintos e coesos. A interface do usuário é construída com Streamlit em `app.py`, que consome as funcionalidades do pacote.

| Módulo              | Responsabilidade                                                                                                   |
| ------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `app.py`            | Orquestra a interface do usuário (UI), renderiza os componentes, abas e gráficos, e gerencia o fluxo da aplicação. |
| `config.py`         | Centraliza todas as constantes, configurações, thresholds de alerta, expressões regulares e paletas de cores.      |
| `data_utils.py`     | Módulo de ETL (Extract, Transform, Load). Responsável por ler, limpar, validar e transformar os dados brutos.      |
| `analytics.py`      | Coração analítico do sistema. Implementa os cálculos de todos os KPIs, modelos de previsão e indicadores.          |
| `visualizations.py` | Centraliza a criação de todos os gráficos com Plotly, garantindo consistência visual e aplicando estilos.          |
| `economics.py`      | Implementa a lógica para análise de custos, dimensionamento de equipe e simulação de ROI.                          |
| `reports.py`        | Gera os relatórios técnicos em formato PDF, com cabeçalho e rodapé institucionais, prontos para arquivamento.      |

---

## 📁 Estrutura do Projeto

```
F:\hol_qt_v4\
│
├── app.py                 # Aplicação principal Streamlit
├── requirements.txt       # Dependências Python
├── pyproject.toml         # Configuração do projeto
├── README.md              # Este arquivo
│
├── hol_qt/                # Pacote principal
│   ├── __init__.py        # Exportações do módulo
│   ├── config.py          # Configurações centralizadas
│   ├── data_utils.py      # ETL e processamento de dados
│   ├── analytics.py       # Cálculos estatísticos e KPIs
│   ├── visualizations.py  # Gráficos Plotly
│   ├── reports.py         # Geração de PDFs
│   └── economics.py       # Análise econômica
│
└── assets/                # Recursos estáticos
    └── img/
        └── Logo_HOL.png   # Logo institucional

```

## 5. Funcionalidades Principais

O dashboard é organizado em abas, cada uma focada em uma dimensão da gestão:

- **Upload de Dados:** Permite o carregamento de múltiplos arquivos de estatística (Excel/CSV) simultaneamente, representando diferentes anos, para análise histórica consolidada.
- **Dashboard de KPIs:** Visão geral dos indicadores mais importantes do período selecionado (mês/ano), com um sistema de alertas visuais para a segurança do paciente.
- **Análise de Produção:** Detalhamento da produção mensal, incluindo sessões por via de acesso, carga de trabalho por categoria profissional e ranking de atividades.
- **Monitoramento de Risco:** Foco nos eventos adversos, detalhando as ocorrências e fornecendo recomendações baseadas em protocolos.
- **Relatório Executivo:** Gráficos estratégicos para a alta gestão, correlacionando produção, demanda, complexidade e segurança ao longo do tempo.
- **Previsão de Demanda:** Utiliza regressão linear para projetar a demanda de pacientes para os próximos meses, auxiliando no planejamento de recursos.
- **Comparativo Anual:** Ferramenta para comparar o desempenho de indicadores-chave entre dois anos diferentes, mês a mês.
- **Governança Clínica:** Aba estratégica (v4.0) com indicadores avançados para a diretoria, como a Matriz de Risco, o Custo da Não Qualidade (CTNQ) e o Índice de Sobrecarga da Equipe (ISE).
- **Análise Econômica:** Traduz os dados assistenciais em impacto financeiro, calculando custos, produtividade e simulando o ROI de novas contratações.
- **Gerador de Relatórios:** Cria um parecer técnico-administrativo em PDF com um clique, consolidando os dados do mês em um formato narrativo pronto para assinatura e arquivamento.

## 6. Indicadores e Metodologias

A plataforma calcula e apresenta um conjunto rico de indicadores, baseados em metodologias estatísticas e de gestão em saúde.

### Indicadores Operacionais e de Segurança

| Indicador                           | Descrição                                                                                                               | Metodologia                                                        |
| ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| **Produção Total**                  | Soma de todos os procedimentos realizados pela equipe de enfermagem.                                                    | Soma simples da coluna "Quantidade".                               |
| **Pacientes Atendidos**             | Número total de pacientes únicos em atendimento ambulatorial.                                                           | Contagem baseada em registros de "paciente ambulatorial".          |
| **Taxa de Eventos Adversos**        | Número de eventos (extravasamentos, derramamentos) a cada 1.000 procedimentos.                                          | `(Total de Eventos / Produção Total) * 1000`                       |
| **Complexidade Assistencial (MoM)** | Variação percentual da produção total em relação ao mês anterior, indicando aumento ou diminuição da carga de trabalho. | `((Produção Atual - Produção Anterior) / Produção Anterior) * 100` |
| **Intensidade do Cuidado**          | Média de procedimentos realizados por paciente, refletindo a complexidade do tratamento.                                | `Produção Total / Pacientes Atendidos`                             |

### Indicadores de Governança Clínica (v4.0)

| Indicador                                | Descrição                                                                                                                               | Metodologia                                                                    |
| ---------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| **Custo da Não Qualidade (CTNQ)**        | Traduz eventos adversos em impacto financeiro, somando custos diretos (medicamentos, materiais) e indiretos (retrabalho da equipe).     | Baseado em valores configuráveis para cada tipo de evento.                     |
| **Índice de Sobrecarga da Equipe (ISE)** | Mede a carga de trabalho por profissional, comparando a produção com o número de profissionais na equipe.                               | `Produção Total / (Nº de Enfermeiros + Nº de Técnicos)`                        |
| **Matriz de Risco**                      | Gráfico de dispersão que posiciona cada mês em um quadrante baseado na relação entre produtividade (ISE) e segurança (Taxa de Eventos). | Classificação em 4 quadrantes: Excelência, Oportunidade, Ineficiência, Perigo. |

### Metodologia de Previsão

- **Regressão Linear Simples (OLS):** O sistema utiliza o método dos Mínimos Quadrados Ordinários para ajustar uma linha de tendência à série histórica de pacientes. A equação da reta (`y = mx + b`) é então usada para extrapolar e prever o número de pacientes para os próximos meses. O coeficiente de determinação (R²) é exibido para indicar a qualidade do ajuste do modelo.

## 7. Como Utilizar

1.  **Execute a Aplicação:** Clone o repositório e execute o comando `streamlit run app.py` no seu terminal.
2.  **Upload dos Dados:** Na barra lateral, arraste e solte um ou mais arquivos de estatística nos formatos `.xlsx` ou `.csv`.
3.  **Configure os Parâmetros:** Ajuste os parâmetros da sua unidade (quantidade de profissionais, salários, etc.) na barra lateral para refinar as análises econômicas.
4.  **Navegue e Analise:** Utilize os seletores de Ano e Mês para filtrar os dados e navegue pelas abas para explorar as diferentes análises.

## 8. Instalação e Dependências

Para executar este projeto localmente, certifique-se de ter o Python 3.10+ instalado e siga os passos abaixo:

```bash
# 1. Clone o repositório
git clone https://github.com/ElivaldoRocha/Gestao-Onco-HOL-v4.git
cd gestao-onco-v4

# 2. Crie e ative um ambiente virtual (recomendado)
python -m venv .venv
source .venv/bin/activate  # No Windows: .venv\Scripts\activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Execute a aplicação
streamlit run app.py
```

As principais dependências são:

- `streamlit`: Para a construção da interface web.
- `pandas`: Para manipulação e análise dos dados.
- `plotly`: Para a criação dos gráficos interativos.
- `openpyxl`: Para a leitura de arquivos Excel (`.xlsx`).
- `fpdf2`: Para a geração dos relatórios em PDF.

### Fluxo de Dados (v4.0)

```

1. **Upload**: Múltiplos arquivos Excel são carregados
2. **Extração de Ano**: Sistema identifica o ano de cada arquivo
3. **ETL**: Dados são processados e consolidados com colunas `Ano`, `Periodo`, `Data_Referencia`
4. **Análise**: KPIs calculados com suporte a comparação entre anos
5. **Visualização**: Gráficos com eixo X mostrando Mês/Ano
6. **Relatório**: PDFs identificam claramente o período de referência

```

## 9. Licença

Este projeto é distribuído sob a licença MIT. Veja o arquivo `LICENSE` para mais detalhes.
