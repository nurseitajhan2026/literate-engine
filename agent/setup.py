"""Одноразовая настройка: создаёт (или обновляет) агента и общее окружение.

Запуск:  python -m agent.setup [--profile assistant|support]
ID сохраняются в agent_ids.json и используются чатом при каждом запуске.
"""

import argparse
import json
from pathlib import Path

import anthropic

from agent.profiles import PROFILES, load_profile

IDS_FILE = Path(__file__).resolve().parent.parent / "agent_ids.json"


def load_ids() -> dict:
    return json.loads(IDS_FILE.read_text()) if IDS_FILE.exists() else {}


def parse_profile() -> str:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=PROFILES, default="assistant")
    return parser.parse_args().profile


def main() -> None:
    profile_name = parse_profile()
    p = load_profile(profile_name)
    client = anthropic.Anthropic()
    ids = load_ids()
    agents = ids.setdefault("agents", {})

    if "environment_id" not in ids:
        env = client.beta.environments.create(
            name="literate-engine env",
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

    fields = dict(name=p.AGENT_NAME, model=p.MODEL, system=p.SYSTEM_PROMPT, tools=p.TOOLS)
    if profile_name not in agents:
        agent = client.beta.agents.create(**fields)
        print(f"Агент «{p.AGENT_NAME}» создан: {agent.id} (версия {agent.version})")
    else:
        # Обновление создаёт новую версию агента, а не нового агента.
        current = client.beta.agents.retrieve(agents[profile_name])
        agent = client.beta.agents.update(agents[profile_name], version=current.version, **fields)
        print(f"Агент «{p.AGENT_NAME}» обновлён: {agent.id} (версия {agent.version})")
    agents[profile_name] = agent.id

    IDS_FILE.write_text(json.dumps(ids, indent=2))
    print(f"ID сохранены в {IDS_FILE.name}")


if __name__ == "__main__":
    main()
