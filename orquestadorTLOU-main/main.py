"""
Ponto de entrada do sistema multi-agente TLOU.

Uso:
    python main.py

Fluxo:
    Usuário → Orquestrador (router.py) → Agente correto ou fallback
"""

import os
from dotenv import load_dotenv

from memory import ContextMemory
from router import rotear

load_dotenv()

_LABEL_CATEGORIA = {
    "historia": "[História]",
    "gameplay": "[Gameplay]",
    "geral": "[Geral]",
    None: "[Fallback]",
}


def main() -> None:
    print("=" * 55)
    print("  Sistema Multi-Agente — The Last of Us")
    print("  Digite 'sair' para encerrar.")
    print("=" * 55)

    memoria = ContextMemory(max_turns=3)

    while True:
        try:
            pergunta = input("\nVocê: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nEncerrando...")
            break

        if not pergunta:
            continue
        if pergunta.lower() in {"sair", "exit", "quit"}:
            print("Até mais!")
            break

        resposta, categoria = rotear(pergunta, memoria)

        label = _LABEL_CATEGORIA.get(categoria, "[?]")
        print(f"\n{label} {resposta}")

        # Salva na memória apenas respostas reais (não fallback)
        if categoria is not None:
            memoria.adicionar(pergunta, resposta, categoria)


if __name__ == "__main__":
    main()
