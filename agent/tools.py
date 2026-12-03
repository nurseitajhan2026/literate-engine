"""Собственные (custom) инструменты, которые выполняются локально."""

from datetime import datetime


def get_current_time(_: dict) -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


HANDLERS = {
    "get_current_time": get_current_time,
}


def run_custom_tool(name: str, tool_input: dict) -> tuple[str, bool]:
    """Возвращает (текст результата, is_error)."""
    handler = HANDLERS.get(name)
    if handler is None:
        return f"Неизвестный инструмент: {name}", True
    try:
        return handler(tool_input or {}), False
    except Exception as exc:  # результат ошибки отдаём модели, а не роняем чат
        return f"Ошибка инструмента {name}: {exc}", True
