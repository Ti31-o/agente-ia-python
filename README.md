# agente-ia-python

Um pequeno agente em Python que conversa com a API do Google Gemini e **chama ferramentas de verdade** para responder perguntas. É um projeto de estudo para aprender como funciona *tool calling* (chamada de ferramentas) e orquestração de agentes com LLMs.

> **Nota honesta:** este é um projeto de aprendizado, feito para estudar. Não é um produto em produção, não é um servidor MCP e não representa experiência profissional ou corporativa com agentes de IA.

## Como funciona o tool calling

O ciclo do agente (`agent.py`) é:

1. Você faz uma pergunta.
2. O agente envia a pergunta ao Gemini junto com a descrição das ferramentas disponíveis.
3. O modelo pode responder com texto **ou** pedir para chamar uma ferramenta (`functionCall`), com os argumentos que ele escolheu.
4. O agente executa a ferramenta de verdade, em Python, e devolve o resultado ao modelo (`functionResponse`).
5. O modelo usa o resultado para dar a resposta final. O ciclo se repete até o modelo responder com texto (no máximo 5 voltas).

## Ferramentas disponíveis

| Ferramenta | O que faz |
|---|---|
| `calculadora` | Calcula expressões aritméticas de forma segura (sem `eval`), com `+ - * / % **` e parênteses |
| `consultar_entregas` | Consulta um banco SQLite local com 10 entregas **fictícias** (filtro por status e destino) |
| `data_hora_atual` | Devolve a data e a hora atuais no horário de Brasília |
| `buscar_arquivo` | Busca arquivos pelo nome dentro da pasta do projeto |

As ferramentas estão em `tools.py`. Para adicionar uma nova, crie a função e registre-a no dicionário `FERRAMENTAS` com a descrição no formato de *function declaration* do Gemini.

## Como rodar

Pré-requisito: Python 3.10 ou mais recente. Não há dependências externas — o projeto usa apenas a biblioteca padrão do Python (a chamada ao Gemini é feita por HTTP, com `urllib`).

```bash
# 1. (Opcional) criar um ambiente virtual
python -m venv venv
source venv/bin/activate   # no Windows: venv\Scripts\activate

# 2. Testar as ferramentas (não precisa de chave de API)
python testes.py

# 3. Rodar o exemplo em modo demonstração (sem chave de API)
python exemplo.py
```

## Modo demonstração (sem chave)

Sem a variável `GEMINI_API_KEY`, o agente roda em **modo demonstração**: um modelo simulado toma as decisões de chamar ferramentas, só para mostrar o ciclo funcionando. Serve para testar sem gastar chamadas da API e sem precisar de chave.

## Modo ao vivo (com o Gemini de verdade)

1. Crie uma chave de API no [Google AI Studio](https://aistudio.google.com/apikey).
2. Copie `.env.example` para `.env` e cole a sua chave:
   ```bash
   cp .env.example .env
   ```
3. Rode o exemplo ou faça perguntas direto:
   ```bash
   python exemplo.py
   python agent.py "Quantas entregas atrasadas há no banco?"
   ```

Nunca compartilhe a sua chave nem a coloque no código: o arquivo `.env` está no `.gitignore` e não vai para o repositório.

## Estrutura do projeto

```
agente-ia-python/
├── agent.py        # o agente: ciclo de tool calling com o Gemini
├── tools.py        # as 4 ferramentas e o registro delas
├── exemplo.py      # exemplo que faz 3 perguntas ao agente
├── testes.py       # testes das ferramentas (sem chave de API)
├── dados/          # banco SQLite criado na primeira execução
├── .env.example    # modelo do arquivo de configuração
└── requirements.txt
```

## O que aprendi com este projeto

- Como descrever ferramentas para um LLM no formato de *function declarations* do Gemini.
- Como orquestrar o ciclo pergunta → chamada de ferramenta → resultado → resposta final.
- Como executar ferramentas de forma segura (calculadora sem `eval`, consultas com parâmetros, busca restrita à pasta do projeto).
- Como separar o código em camadas: ferramentas, agente e exemplos.

## Licença

MIT.
