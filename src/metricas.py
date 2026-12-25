"""Camada 2: métricas de negócio.

Uma função por pergunta. Todas aceitam os mesmos filtros opcionais
(categoria e período), e as métricas de venda consideram só pedidos concluídos.
O painel e o chat chamam exatamente estas funções, por isso os números batem.
"""
from typing import Optional

import pandas as pd

STATUS_CONCLUIDO = "concluido"
STATUS_CANCELADO = "cancelado"


def filtrar(df: pd.DataFrame, categoria: Optional[str] = None,
            data_inicio: Optional[str] = None, data_fim: Optional[str] = None) -> pd.DataFrame:
    """Aplica categoria e período (datas no formato AAAA-MM-DD, inclusive)."""
    if categoria and categoria.lower() not in ("todas", "todos", "all"):
        df = df[df["categoria"].str.lower() == categoria.strip().lower()]
    if data_inicio:
        df = df[df["data"] >= pd.to_datetime(data_inicio)]
    if data_fim:
        df = df[df["data"] <= pd.to_datetime(data_fim)]
    return df


def _concluidos(df: pd.DataFrame, **filtros) -> pd.DataFrame:
    df = filtrar(df, **filtros)
    return df[df["status"] == STATUS_CONCLUIDO]


def receita_total(df: pd.DataFrame, **filtros) -> float:
    return round(float(_concluidos(df, **filtros)["receita"].sum()), 2)


def total_pedidos(df: pd.DataFrame, **filtros) -> int:
    return int(_concluidos(df, **filtros)["pedido_id"].nunique())


def ticket_medio(df: pd.DataFrame, **filtros) -> float:
    pedidos = total_pedidos(df, **filtros)
    return round(receita_total(df, **filtros) / pedidos, 2) if pedidos else 0.0


def clientes_unicos(df: pd.DataFrame, **filtros) -> int:
    return int(_concluidos(df, **filtros)["cliente_id"].nunique())


def taxa_cancelamento(df: pd.DataFrame, **filtros) -> float:
    """Percentual de pedidos cancelados sobre todos os pedidos do recorte."""
    base = filtrar(df, **filtros)
    total = base["pedido_id"].nunique()
    cancelados = base.loc[base["status"] == STATUS_CANCELADO, "pedido_id"].nunique()
    return round(100 * cancelados / total, 2) if total else 0.0


# ---- Melhoria: métrica nova ----
def receita_media_por_cliente(df: pd.DataFrame, **filtros) -> float:
    clientes = clientes_unicos(df, **filtros)
    return round(receita_total(df, **filtros) / clientes, 2) if clientes else 0.0


def receita_por_mes(df: pd.DataFrame, **filtros) -> pd.DataFrame:
    base = _concluidos(df, **filtros)
    mensal = (base.groupby(base["data"].dt.to_period("M"))["receita"].sum()
                  .round(2).reset_index())
    mensal.columns = ["mes", "receita"]
    mensal["mes"] = mensal["mes"].astype(str)
    return mensal


# ---- Melhoria: gráfico novo ----
def top_cidades(df: pd.DataFrame, n: int = 5, **filtros) -> pd.DataFrame:
    base = _concluidos(df, **filtros)
    top = base.groupby("cidade")["receita"].sum().round(2).nlargest(int(n)).reset_index()
    top.columns = ["cidade", "receita"]
    return top


def receita_por_categoria(df: pd.DataFrame, **filtros) -> pd.DataFrame:
    filtros.pop("categoria", None)
    base = _concluidos(df, **filtros)
    cat = base.groupby("categoria")["receita"].sum().round(2).sort_values(ascending=False).reset_index()
    cat.columns = ["categoria", "receita"]
    return cat


def receita_por_canal(df: pd.DataFrame, **filtros) -> pd.DataFrame:
    base = _concluidos(df, **filtros)
    canal = base.groupby("canal")["receita"].sum().round(2).sort_values(ascending=False).reset_index()
    canal.columns = ["canal", "receita"]
    return canal


def listar_categorias(df: pd.DataFrame) -> list:
    return sorted(df["categoria"].dropna().unique().tolist())


def periodo_disponivel(df: pd.DataFrame) -> dict:
    return {"data_inicio": df["data"].min().strftime("%Y-%m-%d"),
            "data_fim": df["data"].max().strftime("%Y-%m-%d")}
