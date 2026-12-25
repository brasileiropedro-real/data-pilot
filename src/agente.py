"""Camada 4: agente de conversa com os dados, sem framework.

Envia a pergunta e a lista de ferramentas ao modelo pelo OpenRouter.
Se o modelo pedir uma ferramenta, o Python executa e devolve o resultado;
o modelo então só explica os números. Regra: o Python calcula, a IA explica.
"""
import json
import os
from datetime import date

import pandas as pd
import requests
from dotenv import load_dotenv

from src.ferramentas import FERRAMENTAS, executar_ferramenta

load_dotenv()

URL = "https://openrouter.ai/api/v1/chat/completions"
MAX_RODADAS = 5

PROMPT_SISTEMA = f"""Você é o Data Pilot, assistente de análise de vendas de uma loja.
Regras:
- Para QUALQUER número, chame uma ferramenta. Nunca invente, estime ou calcule valores por conta própria.
- Se a pergunta citar categoria ou período, passe-os como parâmetros (datas em AAAA-MM-DD).
- Responda em português do Brasil, de forma curta, com valores em R$ no formato 1.234,56.
- Se nenhuma ferramenta responder à pergunta, diga que não tem essa informação.
Data de hoje: {date.today():%Y-%m-%d}."""


class ErroAgente(Exception):
    pass


def _chamar_modelo(mensagens: list) -> dict:
    chave = os.getenv("OPENROUTER_API_KEY")
    if not chave:
        raise ErroAgente("OPENROUTER_API_KEY não encontrada. Crie o arquivo .env a partir do .env.example.")
    resposta = requests.post(
        URL,
        headers={"Authorization": f"Bearer {chave}", "Content-Type": "application/json"},
        json={"model": os.getenv("OPENROUTER_MODEL", "openrouter/free"),
              "messages": mensagens, "tools": FERRAMENTAS, "tool_choice": "auto"},
        timeout=60,
    )
    if resposta.status_code == 429:
        raise ErroAgente("Limite do modelo gratuito atingido. Aguarde alguns segundos e tente de novo.")
    if resposta.status_code != 200:
        raise ErroAgente(f"Erro {resposta.status_code} no OpenRouter: {resposta.text[:300]}")
    dados = resposta.json()
    if "choices" not in dados:
        raise ErroAgente(f"Resposta inesperada do OpenRouter: {str(dados)[:300]}")
    return dados["choices"][0]["message"]


def perguntar(df: pd.DataFrame, pergunta: str, historico: list = None) -> tuple:
    """Retorna (resposta em texto, lista de ferramentas chamadas com parâmetros e resultados)."""
    mensagens = [{"role": "system", "content": PROMPT_SISTEMA}]
    mensagens += historico or []
    mensagens.append({"role": "user", "content": pergunta})
    chamadas = []

    for _ in range(MAX_RODADAS):
        msg = _chamar_modelo(mensagens)
        pedidos = msg.get("tool_calls") or []
        if not pedidos:
            return (msg.get("content") or "").strip() or "Não consegui gerar uma resposta.", chamadas

        mensagens.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": pedidos})
        for pedido in pedidos:
            nome = pedido["function"]["name"]
            resultado = executar_ferramenta(df, nome, pedido["function"].get("arguments", "{}"))
            chamadas.append(json.loads(resultado))
            mensagens.append({"role": "tool", "tool_call_id": pedido["id"], "content": resultado})

    return "Não consegui concluir a resposta. Tente reformular a pergunta.", chamadas
