"""Gera data/raw/sales.csv no mesmo formato da planilha usada nas aulas.

Colunas: pedido_id, data, produto, categoria, cliente_id, cidade, canal,
quantidade, preco_unitario, status (225 linhas, com sujeira proposital).
Se você tiver a planilha original, basta colocá-la em data/raw/sales.csv.

Execução: python scripts/gerar_dados.py
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(7)

SAIDA = Path(__file__).resolve().parents[1] / "data" / "raw" / "sales.csv"

PRODUTOS = {
    "Casa Inteligente": [("Luminária Smart", 189.90), ("Tomada Inteligente", 79.90), ("Câmera Wi-Fi", 299.90)],
    "Utilidades": [("Mochila Urban", 224.91), ("Suporte para Notebook", 125.91), ("Garrafa Térmica", 89.90)],
    "Móveis": [("Cadeira Ergo", 1199.90), ("Mesa Ajustável", 1499.90), ("Estante Modular", 549.90)],
    "Eletrônicos": [("Fone Bluetooth", 249.90), ("Teclado Mecânico", 389.90), ("Mouse sem Fio", 119.90)],
}
CIDADES = ["São Paulo", "Rio de Janeiro", "Belo Horizonte", "Salvador", "Recife",
           "Curitiba", "Porto Alegre", "Fortaleza"]
PESOS_CIDADES = [28, 16, 12, 10, 10, 9, 8, 7]
CANAIS = ["site", "marketplace", "loja física", "aplicativo"]
STATUS = [("Concluido", 55), ("concluido", 10), ("CONCLUIDO", 8), ("Concluído ", 5),
          ("Cancelado", 9), ("cancelado", 4), ("Pendente", 6), ("pendente", 3)]

linhas = []
for i in range(1, 216):
    categoria = random.choice(list(PRODUTOS))
    produto, preco = random.choice(PRODUTOS[categoria])
    preco = round(preco * random.choice([1, 1, 1, 0.95, 1.05]), 2)  # promoções e reajustes
    dia = date(2025, 1, 1) + timedelta(days=random.randint(0, 364))
    linhas.append({
        "pedido_id": f"PED-{i:04d}",
        "data": dia.strftime("%Y-%m-%d") if random.random() < 0.9 else dia.strftime("%d/%m/%Y"),
        "produto": produto,
        "categoria": categoria,
        "cliente_id": f"CLI-{random.randint(1, 80):03d}",
        "cidade": random.choices(CIDADES, weights=PESOS_CIDADES)[0],
        "canal": random.choice(CANAIS),
        "quantidade": random.choices([1, 2, 3, 4], weights=[45, 30, 15, 10])[0],
        "preco_unitario": f"{preco:.2f}",
        "status": random.choices([s for s, _ in STATUS], weights=[w for _, w in STATUS])[0],
    })

# 10 pedidos duplicados de propósito, totalizando 225 linhas como na aula
linhas += random.sample(linhas, 10)
linhas.sort(key=lambda r: r["pedido_id"])

SAIDA.parent.mkdir(parents=True, exist_ok=True)
with open(SAIDA, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(linhas[0]))
    writer.writeheader()
    writer.writerows(linhas)

print(f"{len(linhas)} linhas gravadas em {SAIDA}")
