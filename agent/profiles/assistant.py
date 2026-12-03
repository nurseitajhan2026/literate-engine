"""Профиль: универсальный ассистент с bash, файлами и запуском кода."""

from datetime import datetime

AGENT_NAME = "Universal Assistant"
MODEL = {"id": "claude-opus-5-5", "effort": "high"}

SYSTEM_PROMPT = """Ты — универсальный ИИ-ассистент. Отвечай на языке пользователя.
У тебя есть своё рабочее окружение: bash, работа с файлами и запуск кода.
Используй инструменты, когда они реально помогают: посчитать, проверить код,
обработать данные, создать файл. Готовые файлы сохраняй в /mnt/session/outputs/.
Если задачу нельзя выполнить имеющимися инструментами — честно скажи об этом."""

# Веб-поиск и загрузка страниц выключены. Чтобы включить: True + python -m agent.setup
ENABLE_WEB = False

TOOLS = [
    {
        "type": "agent_toolset_20260401",
        "default_config": {"enabled": True, "permission_policy": {"type": "auto"}},
        "configs": [
            {"name": "web_fetch", "enabled": ENABLE_WEB},
            {"name": "web_search", "enabled": ENABLE_WEB},
        ],
    },
    {
        "type": "custom",
        "name": "get_current_time",
        "description": "Возвращает текущие дату и время на компьютере пользователя (ISO 8601).",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
]


def get_current_time(_: dict) -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


HANDLERS = {"get_current_time": get_current_time}
