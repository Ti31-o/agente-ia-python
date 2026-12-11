"""Testes simples das ferramentas do agente.

Roda sem chave de API: verifica se cada ferramenta funciona e devolve
o resultado esperado. Execute com: python testes.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import buscar_arquivo, calculadora, consultar_entregas, data_hora_atual, executar


def verificar(nome, condicao, detalhe=""):
    status = "OK  " if condicao else "FALHOU"
    print(f"[{status}] {nome} {detalhe}")
    return condicao


def main():
    ok = True
    ok &= verificar("calculadora: 2 + 3 * 4", calculadora("2 + 3 * 4") == "2 + 3 * 4 = 14")
    ok &= verificar("calculadora: 128 * 46 + 320", "6208" in calculadora("128 * 46 + 320"))
    ok &= verificar("calculadora: divisão por zero", "divisão por zero" in calculadora("10 / 0"))
    ok &= verificar("calculadora: rejeita código", "Erro" in calculadora("__import__('os')"))
    ok &= verificar("calculadora: parênteses", calculadora("(10 + 2) * 3") == "(10 + 2) * 3 = 36")

    resultado = consultar_entregas(status="atrasada")
    ok &= verificar("entregas atrasadas: 4 registros", "4 entrega(s)" in resultado, f"-> {resultado.splitlines()[0]}")
    resultado = consultar_entregas(destino="Vitória")
    ok &= verificar("entregas de Vitória: 3 registros", "3 entrega(s)" in resultado)
    ok &= verificar("entregas sem filtro: 10 registros", "10 entrega(s)" in consultar_entregas())
    ok &= verificar("entregas com filtro vazio", "Nenhuma entrega" in consultar_entregas(destino="Paris"))

    ok &= verificar("data/hora: contém a data de hoje", "/" in data_hora_atual() and "Brasília" in data_hora_atual())

    ok &= verificar("buscar arquivo README", "README.md" in buscar_arquivo("README"))
    ok &= verificar("buscar arquivo inexistente", "Nenhum arquivo" in buscar_arquivo("zzz_inexistente"))

    ok &= verificar("executar() com ferramenta desconhecida", "desconhecida" in executar("nao_existe", {}))

    print("\n" + ("Todos os testes passaram." if ok else "Alguns testes FALHARAM."))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
