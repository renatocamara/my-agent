import argparse
import ast
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from openai import OpenAI


SYSTEM_PROMPT = """
Voce e um agent pratico, cuidadoso e direto. Ajude o usuario a resolver
problemas passo a passo, use ferramentas quando elas forem uteis, e seja
transparente quando nao souber algo.
""".strip()


def get_env(name: str, default: str | None = None) -> str:
    value = os.getenv(name, default)
    if not value:
        raise RuntimeError(f"Defina {name} no arquivo .env ou nas variaveis de ambiente.")
    return value


def build_client() -> tuple[OpenAI, str]:
    load_dotenv()
    endpoint = get_env("AZURE_OPENAI_ENDPOINT")
    deployment = get_env("AZURE_OPENAI_DEPLOYMENT", "gpt-5.4")
    api_key = get_env("AZURE_OPENAI_API_KEY")

    return OpenAI(base_url=endpoint, api_key=api_key), deployment


def get_current_time(timezone: str = "America/New_York") -> str:
    try:
        now = datetime.now(ZoneInfo(timezone))
    except Exception:
        now = datetime.now(ZoneInfo("UTC"))
        timezone = "UTC"
    return now.strftime(f"%Y-%m-%d %H:%M:%S {timezone}")


def calculate(expression: str) -> str:
    allowed_nodes = (
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Constant,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.FloorDiv,
        ast.Mod,
        ast.Pow,
        ast.USub,
        ast.UAdd,
        ast.Load,
    )
    tree = ast.parse(expression, mode="eval")
    if not all(isinstance(node, allowed_nodes) for node in ast.walk(tree)):
        raise ValueError("Expressao nao permitida.")
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float)):
            raise ValueError("Use apenas numeros na expressao.")
    return str(eval(compile(tree, "<calculator>", "eval"), {"__builtins__": {}}, {}))


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Retorna a data e hora atual em um fuso horario IANA.",
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone": {
                        "type": "string",
                        "description": "Exemplo: America/Sao_Paulo, America/New_York ou UTC.",
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Calcula uma expressao matematica simples.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Expressao aritmetica, por exemplo: (1200 * 0.15) + 42.",
                    }
                },
                "required": ["expression"],
            },
        },
    },
]


TOOL_HANDLERS = {
    "get_current_time": get_current_time,
    "calculate": calculate,
}


def run_agent(client: OpenAI, deployment: str, messages: list[dict]) -> str:
    while True:
        response = client.chat.completions.create(
            model=deployment,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        message = response.choices[0].message
        messages.append(message.model_dump(exclude_none=True))

        if not message.tool_calls:
            return message.content or ""

        for tool_call in message.tool_calls:
            tool_name = tool_call.function.name
            raw_args = tool_call.function.arguments or "{}"
            args = json.loads(raw_args)

            try:
                handler = TOOL_HANDLERS.get(tool_name)
                if handler is None:
                    raise ValueError(f"Ferramenta desconhecida: {tool_name}")
                result = handler(**args)
            except Exception as exc:
                result = f"Erro ao executar {tool_name}: {exc}"

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                }
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Agent simples usando Azure OpenAI.")
    parser.add_argument("--once", help="Executa uma unica pergunta e encerra.")
    args = parser.parse_args()

    client, deployment = build_client()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if args.once:
        messages.append({"role": "user", "content": args.once})
        print(run_agent(client, deployment, messages))
        return

    print("Agent pronto. Digite 'sair' para encerrar.")
    while True:
        user_input = input("\nVoce: ").strip()
        if user_input.lower() in {"sair", "exit", "quit"}:
            break
        if not user_input:
            continue

        messages.append({"role": "user", "content": user_input})
        print(f"\nAgent: {run_agent(client, deployment, messages)}")


if __name__ == "__main__":
    main()
