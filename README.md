# Data Pilot 📊

Painel de vendas em Python que também conversa: você pergunta em português e um agente de IA responde com as métricas que o código calculou.

**Regra do projeto: o Python calcula, a IA só explica.** O modelo de linguagem nunca faz contas: ele escolhe qual função chamar, o Python executa e o modelo apenas transforma o resultado em texto. Por isso dá para usar um modelo gratuito sem que ele invente números.

## Prints

| Painel | Conversa |
|---|---|
| ![Painel](docs/painel.png) | ![Conversa](docs/chat.png) |

## O que o Data Pilot faz

A aplicação tem dois menus:

- **Painel:** receita total, pedidos concluídos, ticket médio, clientes únicos, receita média por cliente e taxa de cancelamento, além dos gráficos de receita por mês, top 5 cidades, receita por categoria e receita por canal de venda. Tudo filtrável por **categoria** e **período**. A interface usa componentes do [streamlit-shadcn-ui](https://github.com/ObservedObserver/streamlit-shadcn-ui): cards de métricas (`metric_card`), etiquetas com os filtros ativos (`badges`) e abas para alternar entre os gráficos (`tabs`).
- **Conversa com os dados:** chatbot LLM em linguagem natural, com balões de conversa e avatares do componente [st-chat](https://github.com/AI-Yash/st-chat) (`streamlit-chat`). O modelo escolhe sozinho qual ferramenta chamar, e cada resposta mostra as ferramentas usadas, com parâmetros e resultado, para conferir que os números batem com o painel.

### De onde vêm os dados

Os dados ficam em `data/raw/sales.csv`, uma planilha de pedidos de uma loja com 225 linhas e as colunas `pedido_id`, `data`, `produto`, `categoria`, `cliente_id`, `cidade`, `canal`, `quantidade`, `preco_unitario` e `status`.

A planilha segue a mesma estrutura mostrada nas aulas (mesmas colunas, 225 linhas, vendas de 2025), recriada por `scripts/gerar_dados.py`. Ela vem propositalmente "suja": status escritos de jeitos diferentes (`CONCLUIDO`, `concluido`, `Concluido`, `Concluído `), algumas datas no formato `DD/MM/AAAA` e pedidos duplicados. Para usar a planilha original, basta substituir `data/raw/sales.csv` e apagar `data/processed/sales_clean.csv`, que é recriado automaticamente.

## Arquitetura em camadas

```
data-pilot/
├── app.py                  # Camada 3: interface Streamlit (painel + chat)
├── src/
│   ├── preparar_dados.py   # Camada 1: limpeza do dado cru
│   ├── metricas.py         # Camada 2: uma função por pergunta de negócio
│   ├── ferramentas.py      # Camada 4: descrição das ferramentas e execução pelo nome
│   └── agente.py           # Camada 4: chat com o modelo via OpenRouter (sem framework)
├── data/
│   ├── raw/sales.csv
│   └── processed/sales_clean.csv
├── scripts/gerar_dados.py  # gera a base de exemplo
├── requirements.txt
└── .env.example
```

1. **Preparação (`src/preparar_dados.py`):** converte as datas, padroniza o status (minúsculo, sem acento e sem espaços), remove duplicados e cria a coluna `receita = quantidade × preco_unitario`. O arquivo limpo é salvo com `;` como separador e vírgula como decimal, e lido do mesmo jeito.
2. **Métricas (`src/metricas.py`):** uma função por pergunta, sempre sobre pedidos **concluídos** (a taxa de cancelamento usa todos os pedidos). Todas aceitam os filtros `categoria`, `data_inicio` e `data_fim`.
3. **Interface (`app.py`):** filtros no Streamlit, cards, etiquetas e abas com streamlit-shadcn-ui, gráficos no Plotly e balões de conversa com st-chat.
4. **Chat (`src/agente.py` e `src/ferramentas.py`):** a pergunta vai ao modelo junto com a lista de ferramentas. Se ele pedir uma ferramenta, o Python a executa pelo nome e devolve o resultado em JSON; o modelo então escreve a resposta. O painel e o chat usam as **mesmas funções**, por isso os números são iguais.

## Como instalar e rodar

Pré-requisito: Python 3.10 ou mais recente.

```bash
git clone https://github.com/SEU-USUARIO/data-pilot.git
cd data-pilot
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```

### Configurar o `.env`

1. Crie uma conta em [openrouter.ai](https://openrouter.ai) e gere uma chave de API.
2. Copie o arquivo de exemplo:
   ```bash
   cp .env.example .env      # Windows: copy .env.example .env
   ```
3. Edite o `.env`:
   ```
   OPENROUTER_API_KEY=sua-chave-aqui
   OPENROUTER_MODEL=openrouter/free
   ```

O `.env` está no `.gitignore` e nunca vai para o repositório. Se trocar de modelo, confira no OpenRouter se ele suporta chamada de ferramentas (*tool calling*).

### Rodar

```bash
python -m src.preparar_dados   # opcional: o app gera o arquivo limpo se ele não existir
streamlit run app.py
```

O app roda com `streamlit run`, não com `python app.py`. O modelo gratuito tem limite de uso e a velocidade varia, então às vezes uma resposta falha; basta perguntar de novo.

## Ferramentas que o modelo pode chamar

| Ferramenta | O que responde | Parâmetros |
|---|---|---|
| `receita_total` | Faturamento dos pedidos concluídos | `categoria`, `data_inicio`, `data_fim` |
| `total_pedidos` | Quantidade de pedidos concluídos | `categoria`, `data_inicio`, `data_fim` |
| `ticket_medio` | Receita ÷ pedidos | `categoria`, `data_inicio`, `data_fim` |
| `clientes_unicos` | Clientes distintos que compraram | `categoria`, `data_inicio`, `data_fim` |
| `taxa_cancelamento` | % de pedidos cancelados | `categoria`, `data_inicio`, `data_fim` |
| `receita_media_por_cliente` ⭐ | Receita ÷ clientes únicos | `categoria`, `data_inicio`, `data_fim` |
| `receita_por_mes` | Receita mês a mês | `categoria`, `data_inicio`, `data_fim` |
| `top_cidades` ⭐ | Cidades que mais vendem | `n`, `categoria`, `data_inicio`, `data_fim` |
| `receita_por_categoria` ⭐ | Receita de cada categoria | `data_inicio`, `data_fim` |
| `receita_por_canal` ⭐ | Receita por canal (site, marketplace, loja física, aplicativo) | `categoria`, `data_inicio`, `data_fim` |
| `listar_categorias` | Categorias existentes | nenhum |
| `periodo_disponivel` | Primeira e última data da base | nenhum |

⭐ = ferramentas novas em relação ao projeto das aulas.

Exemplos de perguntas:

- "Qual foi a receita total?"
- "Qual o ticket médio de Móveis entre março e junho de 2025?"
- "Quanto cada cliente gasta em média?"
- "Quais as 3 cidades que mais vendem em Casa Inteligente?"
- "Qual categoria mais vendeu no segundo semestre?"
- "Qual canal de venda fatura mais?"

## Melhorias escolhidas

Fiz os quatro caminhos sugeridos ao fim das aulas:

1. **Métrica nova:** receita média por cliente, no painel e no chat.
2. **Gráficos novos:** top 5 cidades por receita, receita por categoria e receita por canal de venda.
3. **Intenção nova com parâmetro de período:** todas as métricas aceitam `data_inicio` e `data_fim`. Assim o chat responde perguntas como "receita entre março e junho", e o painel ganhou um filtro de período. A ferramenta `top_cidades` também recebe `n`, a quantidade de cidades.
4. **Portfólio:** este README com prints, arquitetura e instruções.

Também troquei os cards padrão do Streamlit por componentes do **streamlit-shadcn-ui** (cards de métricas, etiquetas de filtros e abas de gráficos), deixando o painel com visual de dashboard moderno. No chat, a interface usa o **st-chat**: balões estilo mensageiro, com avatares para o usuário e para o Data Pilot.

Outros cuidados: erros do OpenRouter (limite de uso, chave ausente) aparecem como aviso no chat em vez de derrubar o app, e cada resposta mostra as ferramentas usadas para auditar os números.

## Tecnologias

Python · pandas · Streamlit · streamlit-shadcn-ui · streamlit-chat (st-chat) · Plotly · OpenRouter (tool calling) · requests · python-dotenv
