# My Agent

Agent Python simples usando Azure OpenAI com o SDK `openai`.

## Setup

```powershell
cd C:\Users\renatocamara\projects\landingzone\ai\my-agent
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edite o arquivo `.env` e preencha `AZURE_OPENAI_API_KEY`.

## Rodar

Modo interativo:

```powershell
python agent.py
```

Uma pergunta unica:

```powershell
python agent.py --once "Qual e a capital da Franca?"
```

## Configuracao

O arquivo `.env.example` ja aponta para:

```text
AZURE_OPENAI_ENDPOINT=https://aif-alz-eastus2.services.ai.azure.com/openai/v1
AZURE_OPENAI_DEPLOYMENT=gpt-5.4
```

O agent inclui duas ferramentas locais:

- `get_current_time`: pega data e hora por timezone.
- `calculate`: calcula expressoes matematicas simples.
