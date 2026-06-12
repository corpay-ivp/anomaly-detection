HIGH_RISK_COUNTRIES = {"CN", "BR", "RU", "NG", "UA"}
LATE_NIGHT_HOURS = {0, 1, 2, 3, 4}


def decide_from_probability(probability: float) -> dict:
    if probability >= 0.80:
        return {
            "risk_level": "high",
            "decision": "decline",
            "recommended_action": "Block transaction and request customer verification.",
        }
    if probability >= 0.50:
        return {
            "risk_level": "medium",
            "decision": "challenge",
            "recommended_action": "Send step-up authentication or route to manual review.",
        }
    return {
        "risk_level": "low",
        "decision": "approve",
        "recommended_action": "Approve transaction and continue passive monitoring.",
    }


def assess_transaction_risk(transaction: dict) -> dict:
    signals = explain_transaction_signals(transaction)
    meaningful_signals = [
        signal for signal in signals
        if not signal.startswith("No strong rule-based")
    ]
    risk_score = min(100, len(meaningful_signals) * 18)

    if risk_score >= 72:
        risk_level = "high"
        decision = "escalate"
        recommended_action = "Escalate to fraud operations for immediate review."
    elif risk_score >= 36:
        risk_level = "medium"
        decision = "review"
        recommended_action = "Route to manual review or step-up verification."
    else:
        risk_level = "low"
        decision = "monitor"
        recommended_action = "No immediate action; continue passive monitoring."

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "decision": decision,
        "recommended_action": recommended_action,
        "risk_signals": signals,
        "explanation": summarize_rule_decision(decision, risk_score, signals),
    }


def explain_transaction_signals(transaction: dict) -> list[str]:
    signals = []

    amount = float(transaction.get("amount") or 0.0)
    historical_avg = float(transaction.get("historical_avg_amount") or 0.0)
    if historical_avg > 0:
        ratio = amount / historical_avg
        if ratio >= 3:
            signals.append(f"Amount is {ratio:.1f}x higher than the user's historical average.")
        elif ratio >= 2:
            signals.append(f"Amount is {ratio:.1f}x above the user's usual spend.")

    country = str(transaction.get("merchant_country") or "").upper()
    if transaction.get("is_high_risk_country") or country in HIGH_RISK_COUNTRIES:
        signals.append("Merchant country is treated as high risk.")

    if transaction.get("is_foreign_transaction"):
        signals.append("Transaction is foreign compared with the user's usual region.")

    if transaction.get("card_present") is False:
        signals.append("Card was not physically present.")

    if transaction.get("transaction_hour") in LATE_NIGHT_HOURS:
        signals.append("Transaction happened during late-night hours.")

    if int(transaction.get("historical_txn_count_24h") or 0) > 6:
        signals.append("User has unusually high transaction velocity in the last 24 hours.")

    if int(transaction.get("historical_merchant_diversity") or 0) >= 5:
        signals.append("User recently transacted across many merchant types.")

    if not signals:
        signals.append("No strong rule-based risk signal was found; decision is mainly model-driven.")

    return signals


def summarize_decision(decision: str, probability: float, signals: list[str]) -> str:
    top_signals = " ".join(signals[:3])
    return (
        f"Decision is {decision} because the model estimated fraud probability "
        f"at {probability:.2%}. {top_signals}"
    )


def summarize_rule_decision(decision: str, risk_score: int, signals: list[str]) -> str:
    top_signals = " ".join(signals[:3])
    return (
        f"Decision is {decision} based on a rule risk score of {risk_score}/100. "
        f"{top_signals}"
    )

