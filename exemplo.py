"""Exemplo de uso do agente.

Roda em modo demonstração por padrão (sem precisar de chave de API).
Para usar o Gemini de verdade, crie um arquivo .env com GEMINI_API_KEY
(ver .env.example) e rode novamente — o agente detecta a chave sozinho.
"""

from agent import Agente

PERGUNTAS = [
    "Quanto é 128 * 46 + 320?",
    "Quantas entregas atrasadas há no banco?",
    "Que dia é hoje e que horas são?",
]


def main():
    agente = Agente()
    modo = "demonstração (modelo simulado)" if agente.modo_demo else "ao vivo (Gemini)"
    print(f"Agente em modo {modo}.\n")
    for pergunta in PERGUNTAS:
        print("=" * 60)
        print(f"Pergunta: {pergunta}")
        print("-" * 60)
        resposta = agente.perguntar(pergunta)
        print(f"\nResposta final:\n{resposta}\n")


if __name__ == "__main__":
    main()
