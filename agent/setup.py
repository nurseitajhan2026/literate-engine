"""Одноразовая настройка: создаёт (или обновляет) агента и окружение.

Запуск:  python -m agent.setup
ID сохраняются в agent_ids.json и используются чатом при каждом запуске.
"""

import json
from pathlib import Path

import anthropic

from agent.config import AGENT_NAME, MODEL, SYSTEM_PROMPT, TOOLS

IDS_FILE = Path(__file__).resolve().parent.parent / "agent_ids.json"


def load_ids() -> dict:
    return json.loads(IDS_FILE.read_text()) if IDS_FILE.exists() else {}


def main() -> None:
    client = anthropic.Anthropic()
    ids = load_ids()

    if "environment_id" not in ids:
        env = client.beta.environments.create(
            name=f"{AGENT_NAME} env",
            config={
                "type": "cloud",
                "networking": {
                    "type": "limited",
                    "allow_package_managers": True,
                    "allow_mcp_servers": True,
                },
            },
        )
        ids["environment_id"] = env.id
        print(f"Окружение создано: {env.id}")

    if "agent_id" not in ids:
        agent = client.beta.agents.create(
            name=AGENT_NAME, model=MODEL, system=SYSTEM_PROMPT, tools=TOOLS
        )
        print(f"Агент создан: {agent.id} (версия {agent.version})")
    else:
        # Обновление создаёт новую версию агента, а не нового агента.
        current = client.beta.agents.retrieve(ids["agent_id"])
        agent = client.beta.agents.update(
            ids["agent_id"],
            version=current.version,
            name=AGENT_NAME,
            model=MODEL,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
        )
        print(f"Агент обновлён: {agent.id} (версия {agent.version})")
    ids["agent_id"] = agent.id

    IDS_FILE.write_text(json.dumps(ids, indent=2))
    print(f"ID сохранены в {IDS_FILE.name}")


if __name__ == "__main__":
    main()
