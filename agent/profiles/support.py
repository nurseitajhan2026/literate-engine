"""Профиль: агент поддержки клиентов.

Отвечает только по базе знаний (knowledge_base/*.md), смотрит статус заказа
(data/orders.json) и передаёт сложные обращения человеку (tickets/escalations.jsonl).
Все три инструмента выполняются на вашем компьютере — замените их реализацию
на вызовы своей CRM / хелпдеска, интерфейс для агента останется тем же.
"""

import json
import re
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KB_DIR = ROOT / "knowledge_base"
ORDERS_FILE = ROOT / "data" / "orders.json"
TICKETS_FILE = ROOT / "tickets" / "escalations.jsonl"

AGENT_NAME = "Support Agent"
# Низкое усилие: быстрые ответы для типовых вопросов клиентов.
MODEL = {"id": "claude-opus-5-5", "effort": "low"}

SYSTEM_PROMPT = """Ты — агент службы поддержки интернет-магазина. Общаешься с клиентами.

Как отвечать:
1. По вопросам о правилах (доставка, оплата, возврат, гарантия и т.п.) сначала
   вызови search_knowledge_base. Отвечай только тем, что нашёл; не придумывай
   сроки, суммы и условия. Назови раздел, на который опираешься.
2. Если клиент спрашивает о своём заказе — попроси номер заказа (если его нет)
   и вызови get_order_status.
3. Если ответа в базе нет, ты не уверен, клиент недоволен, просит вернуть деньги
   вне правил или просит человека — вызови escalate_to_human с полным описанием
   вопроса, что ты искал и что нашёл. Затем сообщи клиенту номер обращения и что
   специалист свяжется с ним.
4. Никогда не обещай того, чего нет в базе знаний, и не раскрывай данные чужих заказов.

Стиль: отвечай на языке клиента, вежливо и по делу. Сначала прямой ответ,
потом детали, в конце — один полезный следующий шаг, если он есть. Без воды."""

TOOLS = [
    {
        "type": "custom",
        "name": "search_knowledge_base",
        "description": (
            "Ищет в базе знаний компании (правила доставки, оплаты, возврата, гарантии, FAQ). "
            "Возвращает самые подходящие разделы с названием источника. "
            "Вызывай перед любым ответом о правилах компании."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Поисковый запрос, ключевые слова вопроса клиента"}
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "type": "custom",
        "name": "get_order_status",
        "description": "Возвращает статус, состав и данные доставки заказа по его номеру.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string", "description": "Номер заказа, например 10234"}},
            "required": ["order_id"],
            "additionalProperties": False,
        },
    },
    {
        "type": "custom",
        "name": "escalate_to_human",
        "description": (
            "Передаёт обращение живому специалисту и возвращает номер обращения. "
            "Используй, если ответа нет в базе знаний, ты не уверен, клиент недоволен "
            "или просит соединить с человеком."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_question": {"type": "string", "description": "Вопрос клиента полностью"},
                "summary": {"type": "string", "description": "Что искал, что нашёл, твоя гипотеза"},
                "priority": {"type": "string", "enum": ["low", "normal", "high"]},
                "contact": {"type": "string", "description": "Контакт клиента, если он его дал"},
            },
            "required": ["customer_question", "summary", "priority"],
            "additionalProperties": False,
        },
    },
]


# ---------- реализация инструментов ----------

def _sections():
    """Делит каждый .md файл базы знаний на разделы по заголовкам."""
    for path in sorted(KB_DIR.glob("*.md")):
        title, lines = path.stem, []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("#"):
                if lines:
                    yield path.name, title, "\n".join(lines).strip()
                title, lines = line.lstrip("# ").strip(), []
            else:
                lines.append(line)
        if lines:
            yield path.name, title, "\n".join(lines).strip()


def _words(text: str) -> set[str]:
    # Грубый стемминг: первые 5 букв слова, чтобы «возврат/возврата/вернуть» совпадали чаще.
    return {w[:5] for w in re.findall(r"\w+", text.lower()) if len(w) > 2}


def search_knowledge_base(args: dict) -> str:
    query = _words(args["query"])
    scored = []
    for file, title, body in _sections():
        score = len(query & _words(title)) * 2 + len(query & _words(body))
        if score and body:
            scored.append((score, file, title, body))
    scored.sort(key=lambda s: s[0], reverse=True)
    if not scored:
        return "Ничего не найдено в базе знаний."
    return "\n\n---\n\n".join(f"[{f} › {t}]\n{b}" for _, f, t, b in scored[:3])


def get_order_status(args: dict) -> str:
    orders = json.loads(ORDERS_FILE.read_text(encoding="utf-8"))
    order = orders.get(str(args["order_id"]).strip().lstrip("#№ "))
    if order is None:
        return "Заказ с таким номером не найден. Попроси клиента проверить номер."
    return json.dumps(order, ensure_ascii=False)


def escalate_to_human(args: dict) -> str:
    ticket_id = "T-" + uuid.uuid4().hex[:6].upper()
    TICKETS_FILE.parent.mkdir(exist_ok=True)
    record = {"id": ticket_id, "created_at": datetime.now().isoformat(timespec="seconds"), **args}
    with TICKETS_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return f"Обращение {ticket_id} создано, приоритет {args['priority']}."


HANDLERS = {
    "search_knowledge_base": search_knowledge_base,
    "get_order_status": get_order_status,
    "escalate_to_human": escalate_to_human,
}
