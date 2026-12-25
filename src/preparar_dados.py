"""Camada 1: limpeza do dado cru.

Lê data/raw/sales.csv, converte datas, padroniza o status, remove duplicados,
cria a coluna de receita e salva data/processed/sales_clean.csv
(separador ';' e vírgula como decimal).

Execução: python -m src.preparar_dados
"""
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO_BRUTO = RAIZ / "data" / "raw" / "sales.csv"
ARQUIVO_LIMPO = RAIZ / "data" / "processed" / "sales_clean.csv"


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def limpar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()

    # Datas em formatos mistos (2025-02-25 e 25/02/2025)
    df["data"] = df["data"].astype(str).str.strip()
    iso = pd.to_datetime(df["data"], format="%Y-%m-%d", errors="coerce")
    br = pd.to_datetime(df["data"], format="%d/%m/%Y", errors="coerce")
    df["data"] = iso.fillna(br)

    # Status padronizado: minúsculo, sem acento e sem espaços (CONCLUIDO, Concluído -> concluido)
    df["status"] = df["status"].astype(str).str.strip().str.lower().map(_sem_acento)

    for col in ["pedido_id", "produto", "categoria", "cliente_id", "cidade", "canal"]:
        df[col] = df[col].astype(str).str.strip()

    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce")
    df["preco_unitario"] = pd.to_numeric(df["preco_unitario"], errors="coerce")

    df = df.drop_duplicates()
    df = df.drop_duplicates(subset="pedido_id", keep="first")
    df = df.dropna(subset=["data", "quantidade", "preco_unitario"])

    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)
    return df.sort_values(["data", "pedido_id"]).reset_index(drop=True)


def salvar(df: pd.DataFrame, caminho: Path = ARQUIVO_LIMPO) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(caminho, sep=";", decimal=",", index=False, date_format="%Y-%m-%d")


def carregar_limpo(caminho: Path = ARQUIVO_LIMPO) -> pd.DataFrame:
    """Lê o arquivo limpo do mesmo jeito que foi salvo. Gera-o se ainda não existir."""
    if not caminho.exists():
        salvar(limpar(pd.read_csv(ARQUIVO_BRUTO)), caminho)
    return pd.read_csv(caminho, sep=";", decimal=",", parse_dates=["data"])


if __name__ == "__main__":
    bruto = pd.read_csv(ARQUIVO_BRUTO)
    limpo = limpar(bruto)
    salvar(limpo)
    print(f"Linhas brutas: {len(bruto)} | linhas limpas: {len(limpo)}")
    print("Status:", limpo["status"].value_counts().to_dict())
    print(f"Arquivo salvo em {ARQUIVO_LIMPO}")
