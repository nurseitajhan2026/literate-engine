"""Интерактивный чат с агентом в терминале.

Запуск:  python -m agent.chat [--profile assistant|support]
"""

import anthropic

from agent.profiles import load_profile, run_custom_tool
from agent.setup import IDS_FILE, load_ids, parse_profile


def ask_approval(event) -> bool:
    """Инструмент, который сервер не смог однозначно оценить, ждёт решения человека."""
    print(f"\n[Агент хочет вызвать {event.name}: {event.input}]")
    return input("Разрешить? [y/N] ").strip().lower() in {"y", "yes", "д", "да"}


def run_turn(client: anthropic.Anthropic, profile, session_id: str, text: str) -> None:
    send = lambda events: client.beta.sessions.events.send(session_id=session_id, events=events)

    # Сначала открываем поток, потом отправляем сообщение — чтобы не пропустить события.
    with client.beta.sessions.events.stream(session_id=session_id) as stream:
        send([{"type": "user.message", "content": [{"type": "text", "text": text}]}])
        for event in stream:
            if event.type == "agent.message":
                for block in event.content:
                    if block.type == "text":
                        print(block.text, end="", flush=True)
            elif event.type == "agent.tool_use":
                print(f"\n  · {event.name}", flush=True)
                if event.evaluated_permission == "ask":
                    send([{
                        "type": "user.tool_confirmation",
                        "tool_use_id": event.id,
                        "result": "allow" if ask_approval(event) else "deny",
                    }])
            elif event.type == "agent.custom_tool_use":
                result, is_error = run_custom_tool(profile, event.name, event.input)
                send([{
                    "type": "user.custom_tool_result",
                    "custom_tool_use_id": event.id,
                    "content": [{"type": "text", "text": result}],
                    "is_error": is_error,
                }])
            elif event.type == "session.status_idle":
                if event.stop_reason.type != "requires_action":
                    print()
                    return
            elif event.type == "session.status_terminated":
                print("\n[Сессия завершена]")
                return


def main() -> None:
    profile_name = parse_profile()
    profile = load_profile(profile_name)
    agent_id = load_ids().get("agents", {}).get(profile_name)
    if agent_id is None:
        raise SystemExit(
            f"Агент «{profile_name}» не найден в {IDS_FILE.name}. "
            f"Сначала выполните: python -m agent.setup --profile {profile_name}"
        )

    client = anthropic.Anthropic()
    session = client.beta.sessions.create(
        agent=agent_id,
        environment_id=load_ids()["environment_id"],
        title=f"{profile.AGENT_NAME}: чат в терминале",
    )
    print(f"{profile.AGENT_NAME} · сессия {session.id}. Пишите сообщение (exit — выход).\n")

    while True:
        try:
            text = input("Вы: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"exit", "quit", "выход"}:
            break
        if not text:
            continue
        print("Агент: ", end="", flush=True)
        try:
            run_turn(client, profile, session.id, text)
        except anthropic.AuthenticationError:
            raise SystemExit("Нет доступа к API: выполните `ant auth login` или задайте ANTHROPIC_API_KEY.")
        except anthropic.RateLimitError:
            print("\n[Превышен лимит запросов, попробуйте чуть позже]")
        except anthropic.APIStatusError as exc:
            print(f"\n[Ошибка API {exc.status_code}: {exc.message}]")
        except anthropic.APIConnectionError:
            print("\n[Нет соединения с API]")


if __name__ == "__main__":
    main()
