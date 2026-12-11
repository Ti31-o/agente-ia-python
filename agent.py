"""Agente com tool calling usando a API do Google Gemini.

Como funciona (o ciclo de tool calling):
1. O usuário faz uma pergunta.
2. O agente envia a pergunta ao Gemini junto com a descrição das
   ferramentas disponíveis (tools.py).
3. O modelo pode responder com texto OU pedir para chamar uma
   ferramenta (functionCall), com os argumentos que ele escolheu.
4. O agente executa a ferramenta de verdade, em Python, e devolve
   o resultado ao modelo (functionResponse).
5. O modelo usa o resultado para dar a resposta final. O ciclo se
   repete até o modelo responder com texto (no máximo 5 voltas).

Modo ao vivo: precisa da variável de ambiente GEMINI_API_KEY
(ver .env.example). Usa apenas a biblioteca padrão do Python
(urllib) para chamar a API REST do Gemini — sem SDK.

Modo demonstração (sem chave): `Agente(modo_demo=True)` usa um
modelo simulado, que imita as decisões do modelo real apenas para
mostrar o ciclo de ferramentas funcionando. Serve para testar sem
gastar chamadas da API e sem precisar de chave.
"""

import json
import os
import re
import urllib.error
import urllib.request

from tools import FERRAMENTAS, executar

MODELO = "gemini-2.0-flash"
URL_BASE = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent"
MAX_VOLTAS = 5


def carregar_env(caminho=".env"):
    """Lê um arquivo .env simples (CHAVE=valor) para as variáveis de ambiente."""
    if not os.path.exists(caminho):
        return
    with open(caminho, encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip().strip("\"'"))


class Agente:
    def __init__(self, api_key=None, modo_demo=False):
        carregar_env()
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        self.modo_demo = modo_demo or not self.api_key
        if self.modo_demo and not modo_demo and not self.api_key:
            print("[aviso] GEMINI_API_KEY não encontrada. Usando modo demonstração.")
        self.historico = []

    # ------------------------------------------------------------------
    # Chamada ao Gemini (ao vivo)
    # ------------------------------------------------------------------
    def _chamar_gemini(self, mensagens):
        corpo = {
            "contents": mensagens,
            "tools": [{"functionDeclarations": [f["declaracao"] for f in FERRAMENTAS.values()]}],
        }
        requisicao = urllib.request.Request(
            f"{URL_BASE}?key={self.api_key}",
            data=json.dumps(corpo).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(requisicao, timeout=60) as resposta:
                dados = json.loads(resposta.read().decode("utf-8"))
        except urllib.error.HTTPError as erro:
            detalhe = erro.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Erro da API do Gemini (HTTP {erro.code}): {detalhe}") from erro
        partes = dados["candidates"][0]["content"]["parts"]
        return partes

    # ------------------------------------------------------------------
    # Modelo simulado (modo demonstração, sem chave)
    # ------------------------------------------------------------------
    def _modelo_simulado(self, pergunta):
        """Imita um modelo que decide chamar ferramentas.

        Regras simples, só para demonstrar o ciclo: expressões
        aritméticas vão para a calculadora; perguntas sobre entregas
        vão para o banco local; perguntas de data/hora e de arquivos
        usam as ferramentas correspondentes.
        """
        texto = pergunta.lower()
        # Calculadora: procura uma expressão aritmética na pergunta.
        expressao = re.search(r"(\d[\d\s+\-*/%().]*)", pergunta)
        if any(p in texto for p in ("calcul", "quanto é", "some", "multipl")) and expressao:
            return [{"functionCall": {"name": "calculadora", "args": {"expressao": expressao.group(1).strip()}}}]
        if "entrega" in texto:
            status = ""
            for possivel in ("atrasada", "atrasadas", "entregue", "entregues", "no prazo"):
                if possivel in texto:
                    status = "atrasada" if possivel.startswith("atrasad") else (
                        "entregue" if possivel.startswith("entregue") else "no prazo"
                    )
                    break
            return [{"functionCall": {"name": "consultar_entregas", "args": {"status": status}}}]
        if "hora" in texto or "data" in texto or "que dia" in texto:
            return [{"functionCall": {"name": "data_hora_atual", "args": {}}}]
        if "arquivo" in texto:
            nome = re.search(r"arquivo[s]?\s+(?:chamado[s]?\s+)?['\"]?([\w.\-]+)", texto)
            return [{"functionCall": {"name": "buscar_arquivo", "args": {"nome": nome.group(1) if nome else ""}}}]
        return [{"text": "No modo demonstração eu só consigo responder perguntas que usam as ferramentas: cálculos, entregas, data/hora ou busca de arquivos."}]

    def _resposta_final_simulada(self, pergunta, resultados):
        """Monta a resposta final do modo demonstração a partir dos resultados."""
        partes = [f"Pergunta: {pergunta}"]
        for nome, resultado in resultados:
            partes.append(f"Resultado de {nome}:\n{resultado}")
        return "\n\n".join(partes)

    # ------------------------------------------------------------------
    # Ciclo principal
    # ------------------------------------------------------------------
    def perguntar(self, pergunta, mostrar_passos=True):
        """Faz uma pergunta ao agente e devolve a resposta final (texto)."""
        mensagens = [{"role": "user", "parts": [{"text": pergunta}]}]
        resultados = []
        for volta in range(1, MAX_VOLTAS + 1):
            if self.modo_demo:
                partes = self._modelo_simulado(pergunta) if volta == 1 else [{"text": "ok"}]
            else:
                partes = self._chamar_gemini(mensagens)
            chamadas = [p["functionCall"] for p in partes if "functionCall" in p]
            textos = [p["text"] for p in partes if "text" in p]
            if not chamadas:
                resposta = " ".join(textos) if textos else "(sem resposta do modelo)"
                if self.modo_demo:
                    resposta = self._resposta_final_simulada(pergunta, resultados)
                if mostrar_passos:
                    print(f"[volta {volta}] O modelo respondeu com texto. Fim do ciclo.")
                return resposta
            for chamada in chamadas:
                nome = chamada["name"]
                argumentos = chamada.get("args", {})
                if mostrar_passos:
                    print(f"[volta {volta}] O modelo pediu a ferramenta '{nome}' com {argumentos}")
                resultado = executar(nome, argumentos)
                resultados.append((nome, resultado))
                if mostrar_passos:
                    print(f"[volta {volta}] Resultado: {resultado[:200]}")
                mensagens.append({"role": "model", "parts": [{"functionCall": chamada}]})
                mensagens.append(
                    {
                        "role": "user",
                        "parts": [
                            {
                                "functionResponse": {
                                    "name": nome,
                                    "response": {"result": resultado},
                                }
                            }
                        ],
                    }
                )
        return self._resposta_final_simulada(pergunta, resultados) if self.modo_demo else "O agente atingiu o limite de voltas sem chegar a uma resposta final."


if __name__ == "__main__":
    import sys

    pergunta = " ".join(sys.argv[1:]) or "Quanto é 128 * 46 + 320?"
    agente = Agente()
    print(agente.perguntar(pergunta))
