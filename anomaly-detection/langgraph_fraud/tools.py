from langgraph_fraud.access_control import (
    find_user_ids_in_text,
    get_accessible_user_ids,
    get_persona,
    inaccessible_user_ids_in_text,
)
from langgraph_fraud.database import execute_readonly_sql, fetch_one
from langgraph_fraud.decisioning import assess_transaction_risk
from langgraph_fraud.openai_layer import generate_sql_with_openai


def get_static_transaction(transaction_id: str) -> dict:
    """Get one transaction from the static transaction CSV."""
    row = fetch_one(
        "SELECT transaction_id, user_id, card_id, amount, merchant_category, merchant_country, "
        "is_foreign_transaction, is_high_risk_country, card_present, transaction_hour, "
        "historical_avg_amount, historical_txn_count_24h, historical_merchant_diversity "
        "FROM transactions WHERE transaction_id = ?",
        (transaction_id,),
    )
    if row is None:
        raise ValueError(f"Transaction id '{transaction_id}' was not found.")
    return row


def get_actor_access(actor_user_id: str) -> dict:
    """Get persona and accessible user ids for the requesting actor."""
    persona = get_persona(actor_user_id)
    accessible_user_ids = get_accessible_user_ids(persona)
    return {
        "persona": persona,
        "accessible_user_ids": accessible_user_ids,
    }


def _csv_list(values: list[str]) -> str:
    return ", ".join(f"'{value}'" for value in values)


def _fallback_sql(question: str, accessible_user_ids: list[str]) -> str:
    question_l = question.lower()
    mentioned_accessible_users = [
        user_id for user_id in find_user_ids_in_text(question)
        if user_id in set(accessible_user_ids)
    ]
    filter_user_ids = mentioned_accessible_users or accessible_user_ids
    user_filter = _csv_list(filter_user_ids)
    base_where = f"user_id IN ({user_filter})"

    if "department" in question_l:
        return f"SELECT user_id, department FROM personas WHERE {base_where} LIMIT 20"

    if "role" in question_l:
        return f"SELECT user_id, role FROM personas WHERE {base_where} LIMIT 20"

    if "manager" in question_l:
        return f"SELECT user_id, manager_user_id FROM personas WHERE {base_where} LIMIT 20"

    if "profile" in question_l or "persona" in question_l or "who am i" in question_l:
        return (
            "SELECT user_id, name, role, department, manager_user_id "
            f"FROM personas WHERE {base_where} LIMIT 20"
        )

    if "high risk" in question_l or "fraud" in question_l or "risky" in question_l:
        return (
            "SELECT transaction_id, user_id, amount, merchant_category, merchant_country, "
            "is_high_risk_country, card_present, transaction_hour, historical_avg_amount, "
            "historical_txn_count_24h, historical_merchant_diversity "
            f"FROM transactions WHERE {base_where} "
            "AND (is_high_risk_country = 1 OR amount >= 200 OR card_present = 0) "
            "ORDER BY amount DESC LIMIT 20"
        )

    if "count" in question_l or "summary" in question_l:
        return (
            "SELECT user_id, COUNT(*) AS transaction_count, ROUND(AVG(amount), 2) AS avg_amount, "
            "SUM(label) AS known_fraud_count "
            f"FROM transactions WHERE {base_where} GROUP BY user_id ORDER BY transaction_count DESC"
        )

    return (
        "SELECT transaction_id, user_id, amount, merchant_category, merchant_country, "
        "is_high_risk_country, card_present, transaction_hour, historical_avg_amount, "
        "historical_txn_count_24h, historical_merchant_diversity "
        f"FROM transactions WHERE {base_where} ORDER BY transaction_id LIMIT 20"
    )


def generate_access_scoped_sql(question: str, actor_user_id: str) -> dict:
    """Generate a read-only SQL query scoped to the actor's persona access."""
    access = get_actor_access(actor_user_id)
    accessible_user_ids = access["accessible_user_ids"]
    denied_user_ids = inaccessible_user_ids_in_text(question, accessible_user_ids)
    if denied_user_ids:
        return {
            "sql": None,
            "llm_used": False,
            "access_denied": True,
            "denied_user_ids": denied_user_ids,
            "denial_reason": (
                f"{actor_user_id} is not allowed to access data for: "
                f"{', '.join(denied_user_ids)}"
            ),
            **access,
        }

    sql = generate_sql_with_openai(question, accessible_user_ids)
    llm_used = sql is not None
    if not sql:
        sql = _fallback_sql(question, accessible_user_ids)
    return {
        "sql": sql,
        "llm_used": llm_used,
        "access_denied": False,
        "denied_user_ids": [],
        **access,
    }


def run_access_scoped_query(sql: str) -> list[dict]:
    """Run a validated read-only SQL query."""
    return execute_readonly_sql(sql)


def review_transaction_risk(transaction: dict) -> dict:
    """Create rule-based risk signals and a review decision for one transaction."""
    return assess_transaction_risk(transaction)

