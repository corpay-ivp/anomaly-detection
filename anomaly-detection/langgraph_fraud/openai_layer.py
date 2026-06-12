import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_env_file() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file()

DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
OPENAI_TIMEOUT_SECONDS = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "5"))


def get_openai_api_key() -> str | None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key.startswith("your_"):
        return None
    return api_key


def get_openai_model_name() -> str:
    return os.getenv("OPENAI_MODEL", DEFAULT_MODEL)


def _client():
    api_key = get_openai_api_key()
    if not api_key:
        return None
    try:
        from openai import OpenAI
    except ImportError:
        return None
    return OpenAI(timeout=OPENAI_TIMEOUT_SECONDS)


def _extract_json_object(text: str) -> dict | None:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def generate_sql_with_openai(question: str, accessible_user_ids: list[str]) -> str | None:
    client = _client()
    if client is None:
        return None

    allowed_users = ", ".join(accessible_user_ids)
    prompt = f"""
You generate a single SQLite SELECT query for a fraud transaction database.

Tables:
- transactions(transaction_id, user_id, card_id, amount, merchant_category, merchant_country,
  is_foreign_transaction, is_high_risk_country, card_present, transaction_hour,
  historical_avg_amount, historical_txn_count_24h, historical_merchant_diversity, label)
- personas(user_id, name, role, department, manager_user_id)

Rules:
- Output JSON only: {{"sql": "..."}}
- Use SELECT only.
- Do not use semicolons.
- Always include transactions.user_id in selected columns or grouped output.
- Always restrict transaction rows to these user ids: {allowed_users}.
- If the user asks only about their own persona/profile metadata, you may query personas.
- Persona-only queries must restrict personas.user_id to one of these user ids: {allowed_users}.
- The access list above is already resolved. Do not add manager_user_id or role filters.
- The label column is an integer where 1 means known fraud and 0 means normal.
- Boolean-like columns are stored as 1 or 0 in SQLite.
- Do not use placeholder values like 'your_user_id'.
- Limit row-level outputs to 20 rows unless the user asks for fewer.

Question: {question}
"""
    try:
        response = client.responses.create(
            model=DEFAULT_MODEL,
            input=prompt,
        )
    except Exception:
        return None

    payload = _extract_json_object(response.output_text)
    if not payload:
        return None
    sql = payload.get("sql")
    if not sql:
        return None

    lowered = sql.lower()
    if "your_user_id" in lowered:
        return None
    if "label = 'fraud'" in lowered or 'label = "fraud"' in lowered:
        sql = re.sub(r"label\s*=\s*['\"]fraud['\"]", "label = 1", sql, flags=re.IGNORECASE)
    return sql


def generate_final_response_with_openai(
    question: str,
    persona: dict,
    rows: list[dict],
    risk_reviews: list[dict],
) -> str | None:
    client = _client()
    if client is None:
        return None

    prompt = {
        "instruction": "Summarize the fraud query result for the requesting user. Be concise and do not reveal inaccessible data.",
        "requesting_persona": persona,
        "question": question,
        "rows": rows[:20],
        "risk_reviews": risk_reviews[:20],
    }
    try:
        response = client.responses.create(
            model=DEFAULT_MODEL,
            input=json.dumps(prompt),
        )
    except Exception:
        return None
    return response.output_text
