# literate-engine — ИИ-агент на Claude

Универсальный ИИ-ассистент в терминале на базе **Claude Opus 5.5** и
**Claude Managed Agents**: Anthropic сам запускает цикл агента и выдаёт ему
изолированный контейнер, где агент может выполнять bash, читать/писать файлы
и запускать код. Пример собственного инструмента (`get_current_time`)
выполняется на вашем компьютере.

## Структура

| Файл | Назначение |
|---|---|
| `agent/config.py` | Модель, системный промпт, набор инструментов |
| `agent/tools.py` | Собственные инструменты (добавляйте свои в `HANDLERS`) |
| `agent/setup.py` | Один раз создаёт агента и окружение, сохраняет ID в `agent_ids.json` |
| `agent/chat.py` | Интерактивный чат в терминале |

## Запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

ant auth login          # вход через браузер (или: export ANTHROPIC_API_KEY=...)

python -m agent.setup   # один раз; повторный запуск обновит агента до новой версии
python -m agent.chat
```

## Как расширить

- **Свой инструмент:** опишите его в `TOOLS` (`agent/config.py`, тип `custom`)
  и добавьте функцию в `HANDLERS` (`agent/tools.py`), затем `python -m agent.setup`.
- **Доступ в интернет:** `ENABLE_WEB = True` в `agent/config.py`, затем
  `python -m agent.setup`. При сетевом режиме `limited` нужно также указать
  разрешённые сайты в `allowed_hosts` окружения.
- **Поведение:** правьте `SYSTEM_PROMPT`.

## Стоит знать

- Managed Agents — бета-функция. Оплачиваются токены и время работы сессии;
  история сессий хранится, пока вы её не удалите.
- Если инструмент нельзя однозначно оценить как безопасный, чат спросит у вас
  разрешение перед его вызовом.
