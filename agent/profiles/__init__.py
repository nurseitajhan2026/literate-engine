"""Профили агентов. Каждый модуль задаёт AGENT_NAME, MODEL, SYSTEM_PROMPT, TOOLS, HANDLERS."""

import importlib

PROFILES = ("assistant", "support")


def load_profile(name: str):
    if name not in PROFILES:
        raise SystemExit(f"Неизвестный профиль {name!r}. Доступны: {', '.join(PROFILES)}")
    return importlib.import_module(f"agent.profiles.{name}")


def run_custom_tool(profile, name: str, tool_input: dict) -> tuple[str, bool]:
    """Выполняет локальный инструмент. Возвращает (текст результата, is_error)."""
    handler = profile.HANDLERS.get(name)
    if handler is None:
        return f"Неизвестный инструмент: {name}", True
    try:
        return handler(tool_input or {}), False
    except Exception as exc:  # ошибку отдаём модели, а не роняем чат
        return f"Ошибка инструмента {name}: {exc}", True
