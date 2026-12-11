"""Ferramentas do agente.

Cada ferramenta é uma função Python simples e segura, descrita por um
dicionário no formato de "function declaration" da API do Gemini.
O agente (agent.py) envia essas descrições ao modelo; quando o modelo
decide usar uma ferramenta, o agente executa a função aqui e devolve
o resultado ao modelo.
"""

import ast
import os
import re
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

# Banco de dados local (SQLite) com entregas fictícias.
CAMINHO_BANCO = os.path.join(os.path.dirname(__file__), "dados", "entregas.db")


def criar_banco():
    """Cria o banco SQLite com dados fictícios, se ainda não existir."""
    os.makedirs(os.path.dirname(CAMINHO_BANCO), exist_ok=True)
    if os.path.exists(CAMINHO_BANCO):
        return
    conexao = sqlite3.connect(CAMINHO_BANCO)
    try:
        conexao.execute(
            """
            CREATE TABLE entregas (
                id INTEGER PRIMARY KEY,
                destino TEXT NOT NULL,
                status TEXT NOT NULL,
                custo REAL NOT NULL,
                distancia_km INTEGER NOT NULL
            )
            """
        )
        # Dados fictícios, criados apenas para demonstração.
        entregas = [
            (1, "Vitória", "entregue", 412.50, 220),
            (2, "Vitória", "atrasada", 398.00, 220),
            (3, "Vitória", "atrasada", 421.75, 220),
            (4, "Campinas", "entregue", 1150.00, 560),
            (5, "Campinas", "atrasada", 1180.40, 560),
            (6, "Juiz de Fora", "entregue", 365.00, 185),
            (7, "Juiz de Fora", "entregue", 370.20, 185),
            (8, "Juiz de Fora", "no prazo", 360.00, 185),
            (9, "Belo Horizonte", "entregue", 690.00, 340),
            (10, "Belo Horizonte", "atrasada", 705.90, 340),
        ]
        conexao.executemany(
            "INSERT INTO entregas (id, destino, status, custo, distancia_km)"
            " VALUES (?, ?, ?, ?, ?)",
            entregas,
        )
        conexao.commit()
    finally:
        conexao.close()


# ---------------------------------------------------------------------------
# Ferramenta 1: calculadora segura
# ---------------------------------------------------------------------------

def calculadora(expressao: str) -> str:
    """Calcula uma expressão aritmética de forma segura (sem eval).

    Aceita números e os operadores + - * / % ** e parênteses.
    """
    try:
        arvore = ast.parse(expressao, mode="eval")
    except SyntaxError:
        return "Erro: expressão inválida."

    def avaliar(no):
        if isinstance(no, ast.Expression):
            return avaliar(no.body)
        if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)):
            return no.value
        if isinstance(no, ast.UnaryOp) and isinstance(no.op, (ast.USub, ast.UAdd)):
            valor = avaliar(no.operand)
            return -valor if isinstance(no.op, ast.USub) else valor
        if isinstance(no, ast.BinOp) and isinstance(
            no.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod, ast.Pow)
        ):
            esquerda = avaliar(no.left)
            direita = avaliar(no.right)
            if isinstance(no.op, ast.Add):
                return esquerda + direita
            if isinstance(no.op, ast.Sub):
                return esquerda - direita
            if isinstance(no.op, ast.Mult):
                return esquerda * direita
            if isinstance(no.op, ast.Div):
                return esquerda / direita
            if isinstance(no.op, ast.Mod):
                return esquerda % direita
            if isinstance(no.op, ast.Pow):
                return esquerda ** direita
        raise ValueError("Operação não permitida.")

    try:
        resultado = avaliar(arvore)
    except ZeroDivisionError:
        return "Erro: divisão por zero."
    except (ValueError, TypeError):
        return "Erro: só são permitidos números e os operadores + - * / % ** e parênteses."
    return f"{expressao} = {resultado}"


# ---------------------------------------------------------------------------
# Ferramenta 2: consulta ao banco local de entregas (dados fictícios)
# ---------------------------------------------------------------------------

def consultar_entregas(status: str = "", destino: str = "") -> str:
    """Consulta as entregas fictícias do banco local.

    Pode filtrar por status (entregue, atrasada, no prazo) e/ou destino.
    Sem filtros, devolve um resumo com totais.
    """
    criar_banco()
    conexao = sqlite3.connect(CAMINHO_BANCO)
    conexao.row_factory = sqlite3.Row
    try:
        consulta = "SELECT id, destino, status, custo, distancia_km FROM entregas"
        condicoes = []
        valores = []
        if status:
            condicoes.append("status = ?")
            valores.append(status.lower())
        if destino:
            condicoes.append("destino LIKE ?")
            valores.append(f"%{destino}%")
        if condicoes:
            consulta += " WHERE " + " AND ".join(condicoes)
        linhas = conexao.execute(consulta, valores).fetchall()
        if not linhas:
            return "Nenhuma entrega encontrada com esses filtros."
        total_custo = sum(linha["custo"] for linha in linhas)
        resumo = [
            f"{len(linhas)} entrega(s) encontrada(s); custo total R$ {total_custo:.2f}."
        ]
        for linha in linhas:
            resumo.append(
                f"#{linha['id']} {linha['destino']} — {linha['status']} — "
                f"R$ {linha['custo']:.2f} — {linha['distancia_km']} km"
            )
        return "\n".join(resumo)
    finally:
        conexao.close()


# ---------------------------------------------------------------------------
# Ferramenta 3: data e hora atual
# ---------------------------------------------------------------------------

def data_hora_atual() -> str:
    """Devolve a data e a hora atuais no fuso horário de São Paulo."""
    agora = datetime.now(ZoneInfo("America/Sao_Paulo"))
    return agora.strftime("Hoje é %d/%m/%Y e são %H:%M (horário de Brasília).")


# ---------------------------------------------------------------------------
# Ferramenta 4: busca de arquivos no projeto
# ---------------------------------------------------------------------------

def buscar_arquivo(nome: str) -> str:
    """Busca arquivos pelo nome dentro da pasta do projeto.

    Devolve os caminhos encontrados (no máximo 10). Não lê o conteúdo
    nem acessa nada fora da pasta do projeto.
    """
    raiz = os.path.dirname(os.path.abspath(__file__))
    encontrados = []
    for pasta, pastas, arquivos in os.walk(raiz):
        # Ignora pastas de ambiente virtual e de cache.
        pastas[:] = [p for p in pastas if p not in ("venv", ".venv", "__pycache__", ".git")]
        for arquivo in arquivos:
            if nome.lower() in arquivo.lower():
                encontrados.append(os.path.relpath(os.path.join(pasta, arquivo), raiz))
        if len(encontrados) >= 10:
            break
    if not encontrados:
        return f"Nenhum arquivo com '{nome}' encontrado neste projeto."
    return "Arquivos encontrados:\n" + "\n".join(f"- {caminho}" for caminho in encontrados)


# ---------------------------------------------------------------------------
# Registro das ferramentas (nome -> função + descrição para o Gemini)
# ---------------------------------------------------------------------------

FERRAMENTAS = {
    "calculadora": {
        "funcao": calculadora,
        "declaracao": {
            "name": "calculadora",
            "description": "Calcula uma expressão aritmética com números e os operadores + - * / % ** e parênteses.",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "expressao": {
                        "type": "STRING",
                        "description": "A expressão a calcular, por exemplo '128 * 46 + 320'.",
                    }
                },
                "required": ["expressao"],
            },
        },
    },
    "consultar_entregas": {
        "funcao": consultar_entregas,
        "declaracao": {
            "name": "consultar_entregas",
            "description": "Consulta o banco local de entregas fictícias. Pode filtrar por status (entregue, atrasada, no prazo) e por destino.",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "status": {
                        "type": "STRING",
                        "description": "Status da entrega: entregue, atrasada ou no prazo. Vazio traz todos.",
                    },
                    "destino": {
                        "type": "STRING",
                        "description": "Cidade de destino, por exemplo Vitória. Vazio traz todos.",
                    },
                },
            },
        },
    },
    "data_hora_atual": {
        "funcao": data_hora_atual,
        "declaracao": {
            "name": "data_hora_atual",
            "description": "Devolve a data e a hora atuais no horário de Brasília.",
            "parameters": {"type": "OBJECT", "properties": {}},
        },
    },
    "buscar_arquivo": {
        "funcao": buscar_arquivo,
        "declaracao": {
            "name": "buscar_arquivo",
            "description": "Busca arquivos pelo nome dentro da pasta do projeto e devolve os caminhos encontrados.",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "nome": {
                        "type": "STRING",
                        "description": "Trecho do nome do arquivo a buscar, por exemplo 'README'.",
                    }
                },
                "required": ["nome"],
            },
        },
    },
}


def executar(nome: str, argumentos: dict) -> str:
    """Executa uma ferramenta pelo nome e devolve o resultado como texto."""
    ferramenta = FERRAMENTAS.get(nome)
    if ferramenta is None:
        return f"Erro: ferramenta desconhecida: {nome}"
    try:
        return str(ferramenta["funcao"](**argumentos))
    except TypeError as erro:
        return f"Erro ao chamar a ferramenta {nome}: {erro}"
