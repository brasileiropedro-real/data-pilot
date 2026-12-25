"""Camada 4: ferramentas que o modelo pode chamar.

Cada ferramenta tem nome, descrição e parâmetros (formato de function calling
compatível com OpenAI/OpenRouter). O modelo escolhe pelo nome e
executar_ferramenta() chama a função de métricas correspondente.
"""
import json

import pandas as pd

from src import metricas as m

FILTROS = {
    "categoria": {
        "type": "string",
        "description": "Categoria de produto para filtrar, por exemplo 'Casa Inteligente', 'Utilidades', "
                       "'Móveis' ou 'Eletrônicos'. Omita para considerar todas as categorias.",
    },
    "data_inicio": {
        "type": "string",
        "description": "Data inicial do período no formato AAAA-MM-DD (inclusive). Omita para não limitar.",
    },
    "data_fim": {
        "type": "string",
        "description": "Data final do período no formato AAAA-MM-DD (inclusive). Omita para não limitar.",
    },
}


def _tool(nome: str, descricao: str, extras: dict = None, com_filtros: bool = True) -> dict:
    props = dict(FILTROS) if com_filtros else {}
    props.update(extras or {})
    return {"type": "function",
            "function": {"name": nome, "description": descricao,
                         "parameters": {"type": "object", "properties": props, "required": []}}}


FERRAMENTAS = [
    _tool("receita_total", "Receita total (faturamento em R$) dos pedidos concluídos."),
    _tool("total_pedidos", "Quantidade de pedidos concluídos (vendas realizadas)."),
    _tool("ticket_medio", "Ticket médio em R$: receita dividida pelo número de pedidos concluídos."),
    _tool("clientes_unicos", "Quantidade de clientes distintos que compraram (pedidos concluídos)."),
    _tool("taxa_cancelamento", "Percentual de pedidos cancelados sobre o total de pedidos."),
    _tool("receita_media_por_cliente",
          "Receita média por cliente em R$: quanto cada cliente gastou em média (receita / clientes únicos)."),
    _tool("receita_por_mes", "Receita mês a mês. Use para evolução, tendência, sazonalidade ou melhor/pior mês."),
    _tool("top_cidades", "Ranking das cidades que mais vendem (maior receita).",
          {"n": {"type": "integer", "description": "Quantas cidades retornar. Padrão 5."}}),
    _tool("receita_por_categoria", "Receita de cada categoria de produto, da maior para a menor. "
          "Use para comparar categorias ou descobrir a que mais vende.",
          {"data_inicio": FILTROS["data_inicio"], "data_fim": FILTROS["data_fim"]}, com_filtros=False),
    _tool("receita_por_canal", "Receita por canal de venda (site, marketplace, loja física, aplicativo), "
          "da maior para a menor. Use para comparar canais ou saber qual canal mais vende."),
    _tool("listar_categorias", "Lista as categorias de produto existentes na base.", com_filtros=False),
    _tool("periodo_disponivel", "Primeira e última data com pedidos na base.", com_filtros=False),
]

FUNCOES = {
    "receita_total": m.receita_total,
    "total_pedidos": m.total_pedidos,
    "ticket_medio": m.ticket_medio,
    "clientes_unicos": m.clientes_unicos,
    "taxa_cancelamento": m.taxa_cancelamento,
    "receita_media_por_cliente": m.receita_media_por_cliente,
    "receita_por_mes": m.receita_por_mes,
    "top_cidades": m.top_cidades,
    "receita_por_categoria": m.receita_por_categoria,
    "receita_por_canal": m.receita_por_canal,
    "listar_categorias": m.listar_categorias,
    "periodo_disponivel": m.periodo_disponivel,
}


def executar_ferramenta(df: pd.DataFrame, nome: str, argumentos) -> str:
    """Executa a ferramenta pedida pelo modelo e devolve o resultado em JSON."""
    if nome not in FUNCOES:
        return json.dumps({"erro": f"Ferramenta desconhecida: {nome}"}, ensure_ascii=False)
    if isinstance(argumentos, str):
        argumentos = json.loads(argumentos or "{}")
    # Descarta parâmetros vazios ou que a função não conhece
    permitidos = next(t["function"]["parameters"]["properties"] for t in FERRAMENTAS
                      if t["function"]["name"] == nome)
    args = {k: v for k, v in (argumentos or {}).items() if k in permitidos and v not in (None, "")}
    try:
        resultado = FUNCOES[nome](df, **args)
    except Exception as e:  # devolve o erro ao modelo em vez de quebrar o app
        return json.dumps({"erro": str(e)}, ensure_ascii=False)
    if isinstance(resultado, pd.DataFrame):
        resultado = resultado.to_dict(orient="records")
    return json.dumps({"ferramenta": nome, "parametros": args, "resultado": resultado}, ensure_ascii=False)
