import re

from langgraph_fraud.database import fetch_all, fetch_one


def get_persona(actor_user_id: str) -> dict:
    persona = fetch_one(
        "SELECT user_id, name, role, department, manager_user_id FROM personas WHERE user_id = ?",
        (actor_user_id,),
    )
    if persona is None:
        raise ValueError(f"Actor user '{actor_user_id}' was not found in personas.csv.")
    return persona


def get_accessible_user_ids(persona: dict) -> list[str]:
    role = persona["role"]
    if role == "admin":
        rows = fetch_all("SELECT user_id FROM personas WHERE role = 'analyst' ORDER BY user_id")
        return [row["user_id"] for row in rows]
    if role == "manager":
        rows = fetch_all(
            "SELECT user_id FROM personas WHERE manager_user_id = ? OR user_id = ? ORDER BY user_id",
            (persona["user_id"], persona["user_id"]),
        )
        return [row["user_id"] for row in rows]
    return [persona["user_id"]]


def can_access_user(persona: dict, target_user_id: str) -> bool:
    return target_user_id in set(get_accessible_user_ids(persona))


def find_user_ids_in_text(text: str) -> list[str]:
    return sorted(set(re.findall(r"\buser_\d+\b", text.lower())))


def inaccessible_user_ids_in_text(text: str, accessible_user_ids: list[str]) -> list[str]:
    accessible = set(accessible_user_ids)
    mentioned = find_user_ids_in_text(text)
    return [user_id for user_id in mentioned if user_id not in accessible]

