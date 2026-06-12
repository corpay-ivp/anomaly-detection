from langgraph_fraud.tool_gateway import get_static_transaction, review_transaction_risk


def classify_route(question: str) -> dict:
    question_l = question.lower()
    risk_terms = {"risk", "risky", "fraud", "fraudulent", "escalate", "suspicious", "high risk"}
    transaction_terms = {"transaction", "transactions", "payment", "payments", "spend", "amount"}
    summary_terms = {"summary", "count", "how many", "total", "average", "avg", "by user", "by country", "by category"}
    persona_terms = {"department", "role", "manager", "profile", "persona", "who am i"}

    if any(term in question_l for term in risk_terms):
        return {
            "route": "risk_review",
            "needs_sql": True,
            "needs_risk_review": True,
            "reason": "Question asks about risk/fraud/escalation.",
        }

    if any(term in question_l for term in summary_terms):
        return {
            "route": "summary_query",
            "needs_sql": True,
            "needs_risk_review": False,
            "reason": "Question asks for aggregate or summary information.",
        }

    if any(term in question_l for term in transaction_terms) or "latest" in question_l or "old" in question_l:
        return {
            "route": "transaction_lookup",
            "needs_sql": True,
            "needs_risk_review": False,
            "reason": "Question asks to retrieve transaction data, not review risk.",
        }

    if any(term in question_l for term in persona_terms):
        return {
            "route": "persona_lookup",
            "needs_sql": True,
            "needs_risk_review": False,
            "reason": "Question asks about persona/profile metadata.",
        }

    return {
        "route": "general_data_query",
        "needs_sql": True,
        "needs_risk_review": False,
        "reason": "Default route for data lookup.",
    }


def review_transaction_rows(rows: list[dict]) -> list[dict]:
    reviews = []
    for row in rows:
        if "transaction_id" not in row:
            continue
        if "amount" in row and "merchant_country" in row:
            transaction = row
        else:
            transaction = get_static_transaction(row["transaction_id"])
        review = review_transaction_risk(transaction)
        reviews.append({
            "transaction_id": row["transaction_id"],
            "user_id": row.get("user_id"),
            **review,
        })
    return reviews


def fallback_final_response(question: str, persona: dict, rows: list[dict], reviews: list[dict]) -> str:
    if not rows:
        return f"No accessible rows matched the question for {persona['name']}."

    if reviews:
        high_risk = [review for review in reviews if review["risk_level"] == "high"]
        medium_risk = [review for review in reviews if review["risk_level"] == "medium"]
        return (
            f"{persona['name']} can access {len(rows)} matching row(s). "
            f"Reviewed {len(reviews)} transaction(s): {len(high_risk)} high risk, "
            f"{len(medium_risk)} medium risk. Top result: {reviews[0]['transaction_id']} "
            f"with rule risk score {reviews[0]['risk_score']}/100."
        )

    if rows and "transaction_id" in rows[0]:
        return f"{persona['name']} can access {len(rows)} matching transaction row(s) for this question."

    return f"{persona['name']} can access {len(rows)} matching summary row(s) for this question."


def persona_lookup_response(rows: list[dict]) -> str | None:
    if not rows:
        return None

    row = rows[0]
    display_items = [
        (key, value)
        for key, value in row.items()
        if key != "user_id"
    ]
    if len(display_items) == 1:
        key, value = display_items[0]
        label = key.replace("_", " ")
        return f"Your {label} is {value}."

    if display_items:
        parts = [f"{key.replace('_', ' ')}: {value}" for key, value in display_items]
        return "Your profile details are: " + ", ".join(parts) + "."

    return None
